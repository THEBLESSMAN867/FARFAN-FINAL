"""
Adaptive Feedback Control System for PDT Ingestion Engine

This package exposes the adaptive feedback control system and closes the feedback loop
between scoring, calibration, aggregation and orchestration components.

Key capabilities provided by this module:
- Unified feedback capture (implicit/explicit, multi-dimensional)
- Correlation of feedback with system decisions (scores, rankings, classifications)
- Drift detection and automatic recalibration hooks
- Feedback history persistence (in-memory with optional file-backed persistence)
- Event propagation through the orchestration EventBus (eventual consistency)
- Lightweight A/B testing harness
- Real-time quality metrics (precision, recall, F1)
- Actionable insights generation and consensus handling for contradictory feedback
- Optional REST API factory for manual feedback submission

The implementation here is intentionally lightweight and dependency-tolerant so it can
operate in environments where optional components may not be installed. All integrations
use best-effort strategies and fail gracefully.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import random
import threading
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Deque, Dict, List, Optional, Tuple

# Re-export existing system components used by tests and demos
from .metrics_collector import MetricsCollector
from .decision_engine import DecisionEngine  # ThresholdConfiguration, ScalingAction, MetricTrend are available in submodule
from .adaptive_controller import AdaptiveController
from .stream_processor import StreamProcessor
from .feedback_loop import FeedbackLoop  # FeedbackLoopConfiguration is available in submodule

# Optional integrations
try:
    from orchestration.event_bus import EventBus
    from orchestration.models import Event, EventType
except Exception:  # pragma: no cover - optional
    EventBus = None  # type: ignore
    Event = None  # type: ignore
    EventType = None  # type: ignore

try:
    from src.pdt_scoring_controller import PDTScoringController
except Exception:  # pragma: no cover - optional
    PDTScoringController = None  # type: ignore

try:
    from src.adaptive_scoring_engine import AdaptiveScoringEngine
except Exception:  # pragma: no cover - optional
    AdaptiveScoringEngine = None  # type: ignore

try:
    from src.continuous_analytical_calibration import ContinuousAnalyticalCalibration
except Exception:  # pragma: no cover - optional
    ContinuousAnalyticalCalibration = None  # type: ignore

try:
    from nlp_engine.aggregation_engine import AggregationEngine
except Exception:  # pragma: no cover - optional
    AggregationEngine = None  # type: ignore

logger = logging.getLogger("adaptive_feedback_system")


@dataclass
class FeedbackRecord:
    """Represents a single feedback event with multi-dimensional support."""
    item_id: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    # Implicit feedback
    time_on_page_ms: Optional[int] = None
    clicks: int = 0
    exports: int = 0
    # Explicit feedback
    rating: Optional[float] = None  # 0-1 range
    corrections: Optional[Dict[str, Any]] = None
    # Multi-dimensional scores/labels e.g., {"correctitud":1, "relevancia":0.8, "completitud":0.6}
    dimensions: Dict[str, float] = field(default_factory=dict)
    # Decision correlation metadata
    decision_id: Optional[str] = None
    score_id: Optional[str] = None
    model_version: Optional[str] = None
    variant: Optional[str] = None  # A/B testing variant
    metadata: Dict[str, Any] = field(default_factory=dict)


class ABTestManager:
    """Simple A/B testing assignment and tracking manager."""

    def __init__(self, variants: Optional[List[str]] = None, assignment_ratio: Optional[Dict[str, float]] = None):
        self.variants = variants or ["A", "B"]
        total = sum((assignment_ratio or {}).values()) if assignment_ratio else None
        self.assignment_ratio = assignment_ratio if assignment_ratio and total else {v: 1.0 for v in self.variants}
        self.metrics: Dict[str, Dict[str, float]] = defaultdict(lambda: defaultdict(float))

    def assign(self, session_id: Optional[str]) -> str:
        if not session_id:
            return random.choice(self.variants)
        # Deterministic assignment by hashing
        bucket = sum(ord(c) for c in session_id) % int(sum(self.assignment_ratio.values()))
        # Simple proportional mapping
        cumulative = 0
        for v in self.variants:
            cumulative += int(self.assignment_ratio[v])
            if bucket < cumulative:
                return v
        return self.variants[0]

    def record_outcome(self, variant: str, metric: str, value: float):
        self.metrics[variant][metric] += value

    def get_report(self) -> Dict[str, Dict[str, float]]:
        return {v: dict(m) for v, m in self.metrics.items()}


class OnlineQualityMetrics:
    """Tracks precision/recall/F1 in real time per dimension."""

    def __init__(self):
        # Confusion counts per label: {dimension: {"tp":int,"fp":int,"fn":int}}
        self.counts: Dict[str, Dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})

    def update(self, dimension: str, predicted_positive: bool, actual_positive: bool):
        if predicted_positive and actual_positive:
            self.counts[dimension]["tp"] += 1
        elif predicted_positive and not actual_positive:
            self.counts[dimension]["fp"] += 1
        elif not predicted_positive and actual_positive:
            self.counts[dimension]["fn"] += 1

    def get_metrics(self, dimension: Optional[str] = None) -> Dict[str, Dict[str, float]]:
        dims = [dimension] if dimension else list(self.counts.keys())
        result: Dict[str, Dict[str, float]] = {}
        for d in dims:
            c = self.counts[d]
            tp, fp, fn = c["tp"], c["fp"], c["fn"]
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
            result[d] = {"precision": precision, "recall": recall, "f1": f1, "tp": tp, "fp": fp, "fn": fn}
        return result


class FeedbackCollector:
    """Unified async collector for implicit and explicit feedback events."""

    def __init__(self, event_bus: Optional[EventBus] = None, ab_tester: Optional[ABTestManager] = None):
        self.queue: asyncio.Queue[FeedbackRecord] = asyncio.Queue()
        self.event_bus = event_bus
        self.ab_tester = ab_tester or ABTestManager()
        self._task: Optional[asyncio.Task] = None
        self._running = False

    async def start(self):
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._publisher_loop())

    async def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except Exception:
                pass

    async def submit(self, record: FeedbackRecord):
        # Assign A/B variant if not set
        if not record.variant:
            record.variant = self.ab_tester.assign(record.session_id)
        await self.queue.put(record)

    async def capture_implicit(self, item_id: str, session_id: Optional[str] = None, user_id: Optional[str] = None,
                               time_on_page_ms: Optional[int] = None, clicks: int = 0, exports: int = 0,
                               metadata: Optional[Dict[str, Any]] = None):
        rec = FeedbackRecord(item_id=item_id, session_id=session_id, user_id=user_id,
                             time_on_page_ms=time_on_page_ms, clicks=clicks, exports=exports,
                             metadata=metadata or {})
        await self.submit(rec)

    async def capture_explicit(self, item_id: str, rating: Optional[float] = None,
                               corrections: Optional[Dict[str, Any]] = None,
                               dimensions: Optional[Dict[str, float]] = None,
                               session_id: Optional[str] = None, user_id: Optional[str] = None,
                               metadata: Optional[Dict[str, Any]] = None):
        rec = FeedbackRecord(item_id=item_id, session_id=session_id, user_id=user_id,
                             rating=rating, corrections=corrections, dimensions=dimensions or {},
                             metadata=metadata or {})
        await self.submit(rec)

    async def _publisher_loop(self):
        while self._running:
            try:
                rec = await self.queue.get()
                if self.event_bus and Event and EventType:
                    event = Event(
                        type=EventType.WORKFLOW_STARTED,  # Use existing enum for compatibility
                        source="adaptive_feedback_system.FeedbackCollector",
                        data={"event_name": "feedback_received", "feedback": self._serialize_record(rec)}
                    )
                    await self.event_bus.publish(event)
            except Exception as e:
                logger.warning(f"FeedbackCollector publish error: {e}")
            await asyncio.sleep(0)  # yield

    @staticmethod
    def _serialize_record(r: FeedbackRecord) -> Dict[str, Any]:
        return {
            "item_id": r.item_id,
            "user_id": r.user_id,
            "session_id": r.session_id,
            "timestamp": r.timestamp.isoformat(),
            "time_on_page_ms": r.time_on_page_ms,
            "clicks": r.clicks,
            "exports": r.exports,
            "rating": r.rating,
            "corrections": r.corrections,
            "dimensions": r.dimensions,
            "decision_id": r.decision_id,
            "score_id": r.score_id,
            "model_version": r.model_version,
            "variant": r.variant,
            "metadata": r.metadata,
        }


class FeedbackProcessor:
    """Validates, enriches, correlates feedback, and persists history."""

    def __init__(self, scoring_controller: Optional[PDTScoringController] = None,
                 scoring_engine: Optional[AdaptiveScoringEngine] = None,
                 aggregation_engine: Optional[AggregationEngine] = None,
                 history_path: Optional[str] = "data/feedback_history.json",
                 consensus_weights: Optional[Dict[str, float]] = None):
        self.scoring_controller = scoring_controller or (PDTScoringController() if PDTScoringController else None)
        self.scoring_engine = scoring_engine or (AdaptiveScoringEngine() if AdaptiveScoringEngine else None)
        self.aggregation_engine = aggregation_engine
        self.history_path = history_path
        self.history: Deque[FeedbackRecord] = deque(maxlen=5000)
        self.quality = OnlineQualityMetrics()
        self.consensus_weights = consensus_weights or {"explicit": 0.7, "implicit": 0.3}
        self._lock = threading.Lock()
        # Map: item_id -> last decision/score info
        self._decision_index: Dict[str, Dict[str, Any]] = {}

    def index_decision(self, item_id: str, decision_info: Dict[str, Any]):
        self._decision_index[item_id] = decision_info

    def validate(self, record: FeedbackRecord) -> bool:
        if not record.item_id:
            return False
        if record.rating is not None and not (0.0 <= record.rating <= 1.0):
            return False
        for k, v in record.dimensions.items():
            try:
                if not (0.0 <= float(v) <= 1.0):
                    return False
            except Exception:
                return False
        return True

    def enrich(self, record: FeedbackRecord) -> FeedbackRecord:
        # Correlate with decision/score
        decision = self._decision_index.get(record.item_id)
        if decision:
            record.decision_id = decision.get("decision_id")
            record.score_id = decision.get("score_id")
            record.model_version = decision.get("model_version")
        return record

    def consensus(self, records: List[FeedbackRecord]) -> FeedbackRecord:
        # Simple weighted consensus between explicit rating and implicit engagement
        if not records:
            raise ValueError("No records for consensus")
        base = records[0]
        explicit_vals = [r.rating for r in records if r.rating is not None]
        implicit_vals = []
        for r in records:
            eng = 0.0
            if r.time_on_page_ms:
                eng += min(1.0, r.time_on_page_ms / 60000.0)
            eng += min(1.0, r.clicks / 10.0)
            eng += min(1.0, r.exports)
            implicit_vals.append(eng / 3.0)
        exp = sum(explicit_vals) / len(explicit_vals) if explicit_vals else None
        imp = sum(implicit_vals) / len(implicit_vals) if implicit_vals else 0.0
        if exp is not None:
            combined = self.consensus_weights["explicit"] * exp + self.consensus_weights["implicit"] * imp
        else:
            combined = imp
        base.rating = combined
        return base

    def record(self, record: FeedbackRecord):
        if not self.validate(record):
            logger.debug("Invalid feedback discarded")
            return
        enr = self.enrich(record)
        with self._lock:
            self.history.append(enr)
            # Persist append-only for basic durability
            try:
                if self.history_path:
                    os.makedirs(os.path.dirname(self.history_path), exist_ok=True)
                    with open(self.history_path, "a", encoding="utf-8") as f:
                        f.write(json.dumps(FeedbackCollector._serialize_record(enr)) + "\n")
            except Exception as e:
                logger.debug(f"Failed to persist feedback: {e}")

    def correlate_with_decisions(self, record: FeedbackRecord) -> Dict[str, Any]:
        info = self._decision_index.get(record.item_id, {}).copy()
        info.update({"feedback": FeedbackCollector._serialize_record(record)})
        return info


class CalibrationEngine:
    """Wrapper around ContinuousAnalyticalCalibration with drift detection hooks."""

    def __init__(self, repository_path: str = "data/calibration"):
        self.calibration = ContinuousAnalyticalCalibration(repository_path) if ContinuousAnalyticalCalibration else None
        self._err_window: Deque[float] = deque(maxlen=200)
        self._last_recalibration_at: Optional[datetime] = None
        self.drift_threshold = 0.15  # configurable

    def update_error(self, error_value: float):
        self._err_window.append(error_value)

    def detect_drift(self) -> bool:
        if not self._err_window:
            return False
        avg = sum(abs(x) for x in self._err_window) / len(self._err_window)
        return avg > self.drift_threshold

    def maybe_recalibrate(self, feedback_output: Optional[Dict[str, Any]] = None,
                          recommendation_output: Optional[Dict[str, Any]] = None,
                          trigger_type: str = "auto_drift") -> Optional[Dict[str, Any]]:
        if not self.calibration:
            return None
        if self.detect_drift():
            try:
                result = self.calibration.integrate_feedback_outputs(feedback_output, recommendation_output, trigger_type)
                self._last_recalibration_at = datetime.now(timezone.utc)
                return {"recalibrated": True, "details": result}
            except Exception as e:
                logger.warning(f"Calibration failed: {e}")
        return {"recalibrated": False}


class AdaptiveLearner:
    """Online learner that updates scoring engine based on feedback and tracks quality metrics."""

    def __init__(self, scoring_engine: Optional[AdaptiveScoringEngine] = None, calibration_engine: Optional[CalibrationEngine] = None):
        self.scoring_engine = scoring_engine or (AdaptiveScoringEngine() if AdaptiveScoringEngine else None)
        self.calibration_engine = calibration_engine or CalibrationEngine()
        self.quality = OnlineQualityMetrics()

    def update_from_feedback(self, record: FeedbackRecord):
        # Update online metrics using a simple threshold on rating as ground truth proxy
        if record.dimensions:
            for dim, val in record.dimensions.items():
                predicted_positive = (val >= 0.5)
                actual_positive = (record.rating is not None and record.rating >= 0.5)
                self.quality.update(dim, predicted_positive, actual_positive)
        # Track error for drift detection if possible
        if record.rating is not None and record.dimensions.get("global") is not None:
            err = float(record.dimensions.get("global", 0.0)) - float(record.rating)
            self.calibration_engine.update_error(err)


class FeedbackAnalyzer:
    """Generates insights from accumulated feedback and quality metrics."""

    def __init__(self, processor: FeedbackProcessor, learner: AdaptiveLearner):
        self.processor = processor
        self.learner = learner

    def get_quality_report(self) -> Dict[str, Any]:
        return {
            "metrics": self.learner.quality.get_metrics(),
            "history_size": len(self.processor.history),
        }

    def get_actionable_insights(self) -> List[Dict[str, Any]]:
        insights: List[Dict[str, Any]] = []
        metrics = self.learner.quality.get_metrics()
        for dim, vals in metrics.items():
            if vals["f1"] < 0.6:
                insights.append({
                    "dimension": dim,
                    "action": "review_model_parameters",
                    "reason": f"Low F1={vals['f1']:.2f}",
                })
        return insights


class WorkflowIntegration:
    """Optional glue to orchestration WorkflowEngine for coordinated updates."""

    def __init__(self, event_bus: Optional[EventBus] = None):
        self.event_bus = event_bus

    async def publish_update(self, name: str, payload: Dict[str, Any]):
        if not (self.event_bus and Event and EventType):
            return
        await self.event_bus.publish(Event(
            type=EventType.WORKFLOW_STARTED,
            source=f"adaptive_feedback_system.{name}",
            data={"event_name": name, "payload": payload}
        ))


class AdaptiveFeedbackSystem:
    """High-level façade that composes collector, processor, learner and calibration, and propagates events."""

    def __init__(self, event_bus: Optional[EventBus] = None):
        self.event_bus = event_bus
        self.collector = FeedbackCollector(event_bus=event_bus)
        self.processor = FeedbackProcessor()
        self.learner = AdaptiveLearner(calibration_engine=CalibrationEngine())
        self.analyzer = FeedbackAnalyzer(self.processor, self.learner)
        self.workflow = WorkflowIntegration(event_bus=event_bus)
        self._consumer_task: Optional[asyncio.Task] = None
        self._running = False

    async def start(self):
        if self._running:
            return
        self._running = True
        await self.collector.start()
        self._consumer_task = asyncio.create_task(self._consumer_loop())

    async def stop(self):
        self._running = False
        await self.collector.stop()
        if self._consumer_task:
            self._consumer_task.cancel()
            try:
                await self._consumer_task
            except Exception:
                pass

    async def _consumer_loop(self):
        # Consume records from collector queue and process
        queue = self.collector.queue
        while self._running:
            try:
                rec: FeedbackRecord = await queue.get()
                self.processor.record(rec)
                self.learner.update_from_feedback(rec)
                # Maybe recalibrate on drift
                recal = self.learner.calibration_engine.maybe_recalibrate()
                if recal and recal.get("recalibrated"):
                    await self.workflow.publish_update("calibration_update", recal)
                # Publish feedback processed event
                await self.workflow.publish_update("feedback_processed", self.processor.correlate_with_decisions(rec))
            except Exception as e:
                logger.warning(f"AdaptiveFeedbackSystem consumer error: {e}")
            await asyncio.sleep(0)

    # Manual API surface
    async def submit_feedback(self, record: FeedbackRecord):
        await self.collector.submit(record)

    def quality_report(self) -> Dict[str, Any]:
        return self.analyzer.get_quality_report()

    def insights(self) -> List[Dict[str, Any]]:
        return self.analyzer.get_actionable_insights()


# Optional FastAPI integration (factory)

def create_feedback_api(system: AdaptiveFeedbackSystem):  # pragma: no cover - optional
    try:
        from fastapi import FastAPI
        from pydantic import BaseModel
    except Exception:
        logger.info("FastAPI not available; feedback API not created.")
        return None

    app = FastAPI(title="Adaptive Feedback API")

    class FeedbackIn(BaseModel):
        item_id: str
        user_id: Optional[str] = None
        session_id: Optional[str] = None
        time_on_page_ms: Optional[int] = None
        clicks: int = 0
        exports: int = 0
        rating: Optional[float] = None
        corrections: Optional[Dict[str, Any]] = None
        dimensions: Optional[Dict[str, float]] = None
        metadata: Optional[Dict[str, Any]] = None

    @app.post("/feedback")
    async def post_feedback(data: FeedbackIn):
        rec = FeedbackRecord(
            item_id=data.item_id,
            user_id=data.user_id,
            session_id=data.session_id,
            time_on_page_ms=data.time_on_page_ms,
            clicks=data.clicks,
            exports=data.exports,
            rating=data.rating,
            corrections=data.corrections,
            dimensions=data.dimensions or {},
            metadata=data.metadata or {},
        )
        await system.submit_feedback(rec)
        return {"status": "accepted"}

    @app.get("/metrics")
    def get_metrics():
        return system.quality_report()

    @app.get("/insights")
    def get_insights():
        return {"insights": system.insights()}

    return app


__version__ = "1.1.0"
__all__ = [
    # Existing exports
    "MetricsCollector",
    "DecisionEngine",
    "AdaptiveController",
    "StreamProcessor",
    "FeedbackLoop",
    # New exports
    "FeedbackRecord",
    "FeedbackCollector",
    "FeedbackProcessor",
    "AdaptiveLearner",
    "CalibrationEngine",
    "FeedbackAnalyzer",
    "AdaptiveFeedbackSystem",
    "ABTestManager",
    "OnlineQualityMetrics",
    "create_feedback_api",
]