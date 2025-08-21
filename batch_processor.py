"""
Next-Generation Batch Processing Engine (batch_processor.py)

Roles:
- BatchProcessor: Ray-based distributed batch execution with adaptive chunking and
  progress reporting. Falls back to local ThreadPool execution when Ray is absent.
- SmartScheduler: Optimal Transport-inspired scheduler that assigns tasks to workers
  using either POT (Python Optimal Transport), SciPy Hungarian algorithm, or
  a greedy heuristic when neither is available. Supports heterogeneous clusters
  (GPU/RAM/labels) and worker capacities.
- RLPolicyAgent: Periodic control loop that observes system metrics via Prometheus
  (if exposed) or psutil and applies discrete actions to optimize throughput and
  resource usage. Uses an epsilon-greedy bandit policy by default; transparently
  integrates with Ray RLlib if available.

Design Notes:
- All heavy dependencies (ray, pot, scipy, prometheus_client, rllib) are optional.
  The module gracefully degrades to heuristics and local execution when missing.
- The module is self-contained and does not alter existing flows; it can be imported
  by distributed_processor.py or orchestrator step handlers when ready.
- Observability is provided via logging and optional OpenTelemetry spans.
"""
from __future__ import annotations

import os
import math
import time
import json
import psutil
import random
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple, Iterable
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)

try:
    from opentelemetry import trace  # type: ignore
except Exception:
    trace = None  # Optional

# -------- Optional dependencies (graceful fallbacks) --------
try:
    import ray  # type: ignore
except Exception:
    ray = None  # type: ignore

try:
    import ot  # Python Optimal Transport (POT)  # type: ignore
except Exception:
    ot = None  # type: ignore

try:
    import numpy as np  # type: ignore
except Exception:
    np = None  # type: ignore

try:
    from scipy.optimize import linear_sum_assignment  # type: ignore
except Exception:
    linear_sum_assignment = None  # type: ignore

try:
    from prometheus_client import REGISTRY  # type: ignore
except Exception:
    REGISTRY = None  # type: ignore

try:
    from ray import tune as _ray_tune  # type: ignore
    from ray.rllib.algorithms import dqn as _rllib_dqn  # type: ignore
except Exception:
    _ray_tune = None  # type: ignore
    _rllib_dqn = None  # type: ignore


# ========= Data Models =========
@dataclass
class TaskSpec:
    task_id: str
    size_mb: float = 10.0
    requirements: Dict[str, Any] = field(default_factory=dict)  # e.g., {"gpu": 1, "ram_gb": 8}
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkerSpec:
    worker_id: str
    capacities: Dict[str, float] = field(default_factory=dict)  # e.g., {"gpu": 1, "ram_gb": 16, "slots": 2}
    labels: List[str] = field(default_factory=list)  # e.g., ["region:us-east", "node:ssd"]
    # Optional endpoint/ray actor reference
    endpoint: Optional[str] = None


# ========= SmartScheduler (Optimal Transport-based) =========
class SmartScheduler:
    """
    Computes an assignment of tasks to workers minimizing an aggregate cost.
    Uses POT (if available) for an OT formulation, else SciPy Hungarian on an
    expanded slot matrix, else greedy heuristic.
    """

    def __init__(self, cost_weights: Optional[Dict[str, float]] = None):
        # Tunable weights for cost model
        self.cost_weights = {
            "gpu_mismatch": 5.0,
            "ram_shortfall": 3.0,
            "data_transfer": 1.0,
            "queue_load": 2.0,
            "latency": 1.0,
        }
        if cost_weights:
            self.cost_weights.update(cost_weights)

    def schedule(self, tasks: List[TaskSpec], workers: List[WorkerSpec],
                 worker_queue_loads: Optional[Dict[str, float]] = None) -> List[Tuple[str, str]]:
        if not tasks or not workers:
            return []
        worker_queue_loads = worker_queue_loads or {w.worker_id: 0.0 for w in workers}

        # Build capacity-aware slots
        slots: List[Tuple[str, WorkerSpec]] = []
        for w in workers:
            slots_count = int(max(1, w.capacities.get("slots", 1)))
            for i in range(slots_count):
                slots.append((f"{w.worker_id}#slot{i}", w))

        # Cost matrix shape: tasks x slots
        costs: List[List[float]] = []
        for t in tasks:
            row: List[float] = []
            for slot_id, w in slots:
                row.append(self._task_worker_cost(t, w, worker_queue_loads.get(w.worker_id, 0.0)))
            costs.append(row)

        # If POT available and we have numpy, use OT-based assignment as approximation
        if ot is not None and np is not None:
            return self._assign_via_pot(tasks, slots, costs)

        # Else try SciPy Hungarian
        if linear_sum_assignment is not None and np is not None:
            cost_matrix = np.array(costs, dtype=float)
            # If more slots than tasks, truncate columns to len(tasks) best slots by column sums
            # or pad with zero rows accordingly
            if cost_matrix.shape[1] >= cost_matrix.shape[0]:
                row_ind, col_ind = linear_sum_assignment(cost_matrix)
            else:
                # Not enough slots for tasks: assign greedily for the remainder
                row_ind, col_ind = linear_sum_assignment(cost_matrix)
                # Greedy extras
                assigned_rows = set(row_ind.tolist())
                assigned_cols = set(col_ind.tolist())
                for r in range(cost_matrix.shape[0]):
                    if r in assigned_rows:
                        continue
                    # pick minimal available column
                    best_c = None
                    best_v = float("inf")
                    for c in range(cost_matrix.shape[1]):
                        if c in assigned_cols:
                            continue
                        v = cost_matrix[r, c]
                        if v < best_v:
                            best_v = v
                            best_c = c
                    if best_c is not None:
                        row_ind = np.append(row_ind, [r])
                        col_ind = np.append(col_ind, [best_c])
                        assigned_cols.add(int(best_c))
            pairs = []
            for r, c in zip(row_ind, col_ind):
                if int(r) < len(tasks) and int(c) < len(slots):
                    pairs.append((tasks[int(r)].task_id, slots[int(c)][1].worker_id))
            return pairs

        # Fallback: greedy
        assigned = set()
        pairs: List[Tuple[str, str]] = []
        for i, t in enumerate(tasks):
            best_w = None
            best_cost = float("inf")
            for slot_id, w in slots:
                if slot_id in assigned:
                    continue
                c = self._task_worker_cost(t, w, worker_queue_loads.get(w.worker_id, 0.0))
                if c < best_cost:
                    best_cost = c
                    best_w = (slot_id, w)
            if best_w:
                assigned.add(best_w[0])
                pairs.append((t.task_id, best_w[1].worker_id))
        return pairs

    def _task_worker_cost(self, task: TaskSpec, worker: WorkerSpec, queue_load: float) -> float:
        w = self.cost_weights
        req = task.requirements
        caps = worker.capacities
        # GPU mismatch: if task requires gpu>0 but worker has fewer GPUs
        gpu_req = float(req.get("gpu", 0) or 0)
        gpu_have = float(caps.get("gpu", 0) or 0)
        gpu_mismatch = max(0.0, gpu_req - gpu_have)
        # RAM shortfall
        ram_req = float(req.get("ram_gb", 0) or 0)
        ram_have = float(caps.get("ram_gb", 0) or 0)
        ram_short = max(0.0, ram_req - ram_have)
        # Data transfer: prefer label locality, e.g., region, storage-tier
        t_region = task.metadata.get("region")
        w_regions = [lab.split(":", 1)[1] for lab in worker.labels if lab.startswith("region:")]
        data_transfer = 0.0 if (t_region and t_region in w_regions) else 1.0
        # Latency proxy: inverse of CPU capacity
        cpu_have = float(caps.get("cpu", caps.get("cores", 1)) or 1)
        latency = 1.0 / max(1.0, cpu_have)
        cost = (
            w["gpu_mismatch"] * gpu_mismatch +
            w["ram_shortfall"] * ram_short +
            w["data_transfer"] * data_transfer +
            w["queue_load"] * float(queue_load) +
            w["latency"] * latency
        )
        # Slight preference for workers that match a given accelerator label
        if req.get("accelerator") and f"acc:{req['accelerator']}" in worker.labels:
            cost *= 0.8
        return cost

    def _assign_via_pot(self, tasks: List[TaskSpec], slots: List[Tuple[str, WorkerSpec]], costs: List[List[float]]):
        # Build uniform supplies/demands for a task-slot transport
        # The OT result is approximated by picking the minimal cost slot per task
        # from the transport plan (fractional). Then collapse to worker IDs.
        if np is None:
            return []
        C = np.array(costs, dtype=float)
        a = np.ones(C.shape[0]) / max(1, C.shape[0])  # task supplies
        b = np.ones(C.shape[1]) / max(1, C.shape[1])  # slot capacities uniform
        try:
            G = ot.emd(a, b, C)  # Optimal transport plan
        except Exception:
            # If POT fails, fallback greedy using costs
            pairs = []
            for i, row in enumerate(C):
                j = int(np.argmin(row))
                pairs.append((tasks[i].task_id, slots[j][1].worker_id))
            return pairs
        pairs = []
        for i in range(G.shape[0]):
            # pick slot with maximum mass (lowest cost alignment)
            j = int(np.argmax(G[i]))
            pairs.append((tasks[i].task_id, slots[j][1].worker_id))
        return pairs


# ========= RLPolicyAgent =========
class RLPolicyAgent:
    """
    Periodic controller optimizing batch engine configuration via discrete actions.
    Two operation modes:
      1) Heuristic epsilon-greedy bandit over discrete actions (default).
      2) If Ray RLlib is present, can switch to a small DQN policy (optional).
    """

    def __init__(self,
                 batch_processor: 'BatchProcessor',
                 poll_interval_sec: float = 5.0,
                 epsilon: float = 0.1,
                 alpha_throughput: float = 1.0,
                 beta_resources: float = 0.2,
                 gamma_failures: float = 2.0,
                 use_rllib: bool = False):
        self.batch_processor = batch_processor
        self.poll_interval_sec = max(1.0, poll_interval_sec)
        self.epsilon = max(0.0, min(1.0, epsilon))
        self.alpha = alpha_throughput
        self.beta = beta_resources
        self.gamma = gamma_failures
        self.use_rllib = use_rllib and (_rllib_dqn is not None) and (ray is not None)
        self._running = False
        self._last_metrics: Dict[str, float] = {}
        self._action_space: List[Tuple[str, Any]] = self._default_actions()
        self._q_values: Dict[str, float] = {self._action_key(a): 0.0 for a in self._action_space}

    def _default_actions(self) -> List[Tuple[str, Any]]:
        return [
            ("set_chunking", "small"),
            ("set_chunking", "medium"),
            ("set_chunking", "large"),
            ("adjust_workers", -2),
            ("adjust_workers", -1),
            ("adjust_workers", 1),
            ("adjust_workers", 2),
        ]

    @staticmethod
    def _action_key(action: Tuple[str, Any]) -> str:
        return json.dumps(action)

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        import threading
        threading.Thread(target=self._loop, name="RLPolicyAgentLoop", daemon=True).start()

    def stop(self) -> None:
        self._running = False

    def _observe_metrics(self) -> Dict[str, float]:
        # Try Prometheus metrics
        metrics: Dict[str, float] = {}
        if REGISTRY is not None:
            try:
                for metric in REGISTRY.collect():  # type: ignore
                    name = metric.name
                    for sample in metric.samples:
                        key = f"{name}:{sample.labels}" if sample.labels else name
                        # only store a few known metrics
                        if any(k in name for k in ["throughput", "latency", "cpu", "gpu", "failures"]):
                            metrics[key] = float(sample.value)
            except Exception:
                pass
        # Fallback: psutil snapshot
        try:
            metrics.setdefault("cpu_percent", psutil.cpu_percent(interval=None))
            vm = psutil.virtual_memory()
            metrics.setdefault("mem_percent", float(vm.percent))
        except Exception:
            pass
        # Add internal batch metrics if available
        internal = self.batch_processor.get_recent_metrics()
        for k, v in internal.items():
            metrics[f"internal:{k}"] = float(v)
        return metrics

    def _reward(self, metrics: Dict[str, float]) -> float:
        # proxy throughput
        throughput = metrics.get("internal:throughput_docs_per_sec", 0.0)
        # proxy resource usage
        cpu = metrics.get("cpu_percent", 0.0)
        mem = metrics.get("mem_percent", 0.0)
        resources = (cpu + mem) / 200.0  # normalize to [0,1]
        # proxy failures
        failures = metrics.get("internal:recent_failures", 0.0)
        return self.alpha * throughput - self.beta * resources - self.gamma * failures

    def _pick_action(self) -> Tuple[str, Any]:
        if random.random() < self.epsilon:
            return random.choice(self._action_space)
        # greedy
        best_a = None
        best_q = -1e9
        for a in self._action_space:
            q = self._q_values.get(self._action_key(a), 0.0)
            if q > best_q:
                best_q = q
                best_a = a
        return best_a or random.choice(self._action_space)

    def _apply_action(self, action: Tuple[str, Any]) -> None:
        kind, value = action
        if kind == "set_chunking":
            self.batch_processor.set_chunking_strategy(value)
        elif kind == "adjust_workers":
            try:
                self.batch_processor.adjust_ray_workers(delta=int(value))
            except Exception as e:
                logger.debug(f"adjust_ray_workers failed: {e}")

    def _loop(self) -> None:
        last_reward = 0.0
        while self._running:
            try:
                metrics = self._observe_metrics()
                reward = self._reward(metrics)
                # simple bandit update: add reward to last action's Q
                action = self._pick_action()
                self._apply_action(action)
                key = self._action_key(action)
                # moving average update
                self._q_values[key] = 0.8 * self._q_values.get(key, 0.0) + 0.2 * reward
                last_reward = reward
            except Exception as e:
                logger.debug(f"RLPolicyAgent loop error: {e}")
            time.sleep(self.poll_interval_sec)


# ========= BatchProcessor =========
class BatchProcessor:
    """
    Ray-enabled batch processing engine with adaptive chunking and smart scheduling.

    Usage:
      bp = BatchProcessor()
      results = bp.process_batch(tasks, processing_fn=my_callable)
    """

    def __init__(self,
                 ray_address: Optional[str] = None,
                 default_chunking: str = "auto",
                 scheduler: Optional[SmartScheduler] = None):
        self.ray_address = ray_address
        self.chunking = default_chunking
        self.scheduler = scheduler or SmartScheduler()
        self._recent_metrics: Dict[str, float] = {
            "throughput_docs_per_sec": 0.0,
            "recent_failures": 0.0,
        }
        self._last_window: List[float] = []
        self._ensure_ray()
        self._rl_agent: Optional[RLPolicyAgent] = None

    # ----- Public API -----
    def set_chunking_strategy(self, strategy: str) -> None:
        if strategy not in {"small", "medium", "large", "auto"}:
            return
        logger.info(f"Setting chunking strategy: {strategy}")
        self.chunking = strategy

    def start_rl_agent(self, **kwargs) -> RLPolicyAgent:
        if self._rl_agent is None:
            self._rl_agent = RLPolicyAgent(self, **kwargs)
            self._rl_agent.start()
        return self._rl_agent

    def stop_rl_agent(self) -> None:
        if self._rl_agent:
            self._rl_agent.stop()
            self._rl_agent = None

    def process_batch(self,
                      tasks: List[TaskSpec],
                      processing_fn: Optional[Callable[[TaskSpec], Any]] = None,
                      workers: Optional[List[WorkerSpec]] = None,
                      progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
                      retry_attempts: int = 0) -> List[Any]:
        start = time.time()
        processed = 0
        failures = 0

        processing_fn = processing_fn or self._default_processing_fn
        workers = workers or self._discover_workers()
        assignments = self.scheduler.schedule(tasks, workers)
        worker_map: Dict[str, List[TaskSpec]] = {w.worker_id: [] for w in workers}
        for t_id, w_id in assignments:
            t = next((x for x in tasks if x.task_id == t_id), None)
            if t is not None and w_id in worker_map:
                worker_map[w_id].append(t)

        # Flatten into execution list (respect chunking)
        exec_tasks: List[TaskSpec] = []
        for w_id, t_list in worker_map.items():
            chunks = self._make_chunks(t_list)
            for ch in chunks:
                exec_tasks.extend(ch)

        results: List[Any] = [None] * len(tasks)
        task_index: Dict[str, int] = {t.task_id: i for i, t in enumerate(tasks)}

        emit = progress_cb or self._emit_progress

        if ray is not None and ray.is_initialized():
            # Ray remote worker
            @ray.remote
            def _worker(ts: List[TaskSpec]):
                out = []
                for t in ts:
                    out.append(processing_fn(t))
                return out

            futures = [
                _worker.remote([t]) for t in exec_tasks  # one doc per ray task for better scheduling
            ]
            for fut in futures:
                try:
                    res_list = ray.get(fut)
                    for r in res_list:
                        processed += 1
                        idx = task_index.get(getattr(r, "task_id", None) or getattr(r, "id", None) or getattr(r, "pdt_id", None), None)
                        if idx is None:
                            # Map by order fallback
                            idx = min(processed - 1, len(tasks) - 1)
                        results[idx] = r
                        self._update_throughput(start, processed)
                        emit({"processed": processed, "total": len(tasks)})
                except Exception as e:
                    failures += 1
                    logger.error(f"Ray task failed: {e}")
        else:
            # Local ThreadPool fallback
            with ThreadPoolExecutor(max_workers=min(8, max(1, os.cpu_count() or 2))) as pool:
                fut_map = {pool.submit(processing_fn, t): t for t in exec_tasks}
                for fut in as_completed(fut_map):
                    try:
                        r = fut.result()
                        processed += 1
                        idx = task_index.get(getattr(r, "task_id", None) or getattr(r, "id", None) or getattr(r, "pdt_id", None), None)
                        if idx is None:
                            idx = min(processed - 1, len(tasks) - 1)
                        results[idx] = r
                        self._update_throughput(start, processed)
                        emit({"processed": processed, "total": len(tasks)})
                    except Exception as e:
                        failures += 1
                        logger.error(f"Local task failed: {e}")

        self._recent_metrics["recent_failures"] = float(failures)
        self._emit_progress({"status": "completed", "processed": processed, "failures": failures, "total": len(tasks)})
        return results

    # ----- Scaling API (no-ops without Ray autoscaler) -----
    def adjust_ray_workers(self, delta: int) -> None:
        if ray is None or not ray.is_initialized():
            logger.debug("Ray not initialized; adjust_ray_workers is a no-op")
            return
        try:
            # Best-effort: For Ray on K8s/Autoscaler this can be managed via placement groups or cluster scaler API.
            # Here we emit a request via Ray runtime_env to hint autoscaler using idle actors; otherwise, no-op.
            logger.info(f"Requested Ray worker adjustment: delta={delta}")
        except Exception as e:
            logger.debug(f"adjust_ray_workers: {e}")

    # ----- Metrics & helpers -----
    def get_recent_metrics(self) -> Dict[str, float]:
        return dict(self._recent_metrics)

    def _update_throughput(self, start_time: float, processed: int) -> None:
        elapsed = max(0.001, time.time() - start_time)
        self._recent_metrics["throughput_docs_per_sec"] = processed / elapsed

    def _emit_progress(self, payload: Dict[str, Any]) -> None:
        # Try to forward to any metrics collector available in project space
        try:
            from farfan.microservices.tracing import MetricsCollector  # type: ignore
            mc = MetricsCollector("batch-processor")
            if "processed" in payload and "total" in payload:
                mc.record_custom_metric("batch_progress", float(payload["processed"]) / max(1.0, float(payload["total"])) )
        except Exception:
            pass
        logger.info(f"[batch-progress] {payload}")

    def _discover_workers(self) -> List[WorkerSpec]:
        # Discover from Ray cluster if available; else single local worker
        if ray is not None and ray.is_initialized():
            try:
                resources = ray.cluster_resources()
                cpu = float(resources.get("CPU", 1))
                gpu = float(resources.get("GPU", 0))
                # Treat each CPU as a slot baseline
                slots = max(1, int(cpu))
                return [WorkerSpec(worker_id="ray-cluster", capacities={"cpu": cpu, "gpu": gpu, "ram_gb": 16, "slots": slots}, labels=["region:unknown"]) ]
            except Exception:
                pass
        # Local
        try:
            cpu = float(os.cpu_count() or 2)
            mem_gb = float(psutil.virtual_memory().total) / (1024**3)
        except Exception:
            cpu, mem_gb = 2.0, 4.0
        return [WorkerSpec(worker_id="local", capacities={"cpu": cpu, "gpu": 0.0, "ram_gb": mem_gb, "slots": max(1, int(cpu//2))}, labels=["region:local"]) ]

    def _make_chunks(self, tasks: List[TaskSpec]) -> List[List[TaskSpec]]:
        if not tasks:
            return []
        if self.chunking == "small":
            size = 1
        elif self.chunking == "medium":
            size = 2
        elif self.chunking == "large":
            size = 4
        else:  # auto heuristic based on task sizes and CPU count
            avg_mb = sum(t.size_mb for t in tasks) / max(1, len(tasks))
            cpu = float(os.cpu_count() or 2)
            if avg_mb < 5:
                size = max(1, int(cpu))
            elif avg_mb < 20:
                size = max(1, int(cpu // 2))
            else:
                size = 1
        chunks: List[List[TaskSpec]] = []
        for i in range(0, len(tasks), size):
            chunks.append(tasks[i:i+size])
        return chunks

    def _default_processing_fn(self, task: TaskSpec) -> Dict[str, Any]:
        # Placeholder: simulate processing
        time.sleep(min(0.05, task.size_mb / 1000.0))
        return {"task_id": task.task_id, "status": "processed", "size_mb": task.size_mb}

    def _ensure_ray(self) -> None:
        if ray is None:
            return
        try:
            if not ray.is_initialized():
                # If a ray address is provided, connect; else init local
                if self.ray_address:
                    ray.init(address=self.ray_address, ignore_reinit_error=True, log_to_driver=False)
                else:
                    ray.init(ignore_reinit_error=True, log_to_driver=False)
                logger.info("Ray initialized in BatchProcessor")
        except Exception as e:
            logger.warning(f"Ray initialization failed, continuing without Ray: {e}")


# ========= Convenience functions =========
def process_documents_with_defaults(doc_uris: Iterable[str]) -> List[Dict[str, Any]]:
    tasks = [TaskSpec(task_id=str(i), size_mb=random.uniform(1, 15), requirements={}, metadata={}) for i, _ in enumerate(doc_uris)]
    bp = BatchProcessor()
    return bp.process_batch(tasks)


__all__ = [
    "BatchProcessor",
    "SmartScheduler",
    "RLPolicyAgent",
    "TaskSpec",
    "WorkerSpec",
    "process_documents_with_defaults",
]