"""
Performance monitoring utilities for testing
"""
import time
import psutil
import threading
import statistics
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from contextlib import contextmanager
import gc
import json
from datetime import datetime, timezone


@dataclass
class PerformanceMetrics:
    """Performance metrics collected during testing"""
    start_time: float
    end_time: float
    elapsed_time: float
    memory_initial: int
    memory_peak: int
    memory_final: int
    cpu_usage_samples: List[float]
    cpu_usage_avg: float
    cpu_usage_peak: float
    disk_io_initial: Dict[str, int]
    disk_io_final: Dict[str, int]
    network_io_initial: Dict[str, int]
    network_io_final: Dict[str, int]
    gc_collections: Dict[str, int]


class PerformanceMonitor:
    """Real-time performance monitoring for tests"""
    
    def __init__(self, sampling_interval: float = 0.1):
        self.sampling_interval = sampling_interval
        self.process = psutil.Process()
        self._monitoring = False
        self._monitor_thread = None
        self._metrics_data = {}
        
    @contextmanager
    def measure(self):
        """Context manager for performance measurement"""
        # Force garbage collection before measurement
        gc.collect()
        
        # Initialize metrics collection
        metrics = self._initialize_metrics()
        
        # Start monitoring thread
        self._start_monitoring(metrics)
        
        try:
            yield metrics
        finally:
            # Stop monitoring and finalize metrics
            self._stop_monitoring(metrics)
    
    def _initialize_metrics(self) -> PerformanceMetrics:
        """Initialize performance metrics collection"""
        current_time = time.time()
        memory_info = self.process.memory_info()
        disk_io = self.process.io_counters()
        
        # Get network I/O if available
        try:
            network_io = psutil.net_io_counters()._asdict()
        except (AttributeError, PermissionError):
            network_io = {'bytes_sent': 0, 'bytes_recv': 0}
        
        # Get initial GC stats
        gc_stats = {f'gen_{i}': gc.get_stats()[i]['collections'] for i in range(3)} if hasattr(gc, 'get_stats') else {}
        
        return PerformanceMetrics(
            start_time=current_time,
            end_time=0,
            elapsed_time=0,
            memory_initial=memory_info.rss,
            memory_peak=memory_info.rss,
            memory_final=0,
            cpu_usage_samples=[],
            cpu_usage_avg=0,
            cpu_usage_peak=0,
            disk_io_initial=disk_io._asdict(),
            disk_io_final={},
            network_io_initial=network_io,
            network_io_final={},
            gc_collections=gc_stats
        )
    
    def _start_monitoring(self, metrics: PerformanceMetrics):
        """Start background monitoring thread"""
        self._monitoring = True
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            args=(metrics,),
            daemon=True
        )
        self._monitor_thread.start()
    
    def _stop_monitoring(self, metrics: PerformanceMetrics):
        """Stop monitoring and finalize metrics"""
        self._monitoring = False
        
        if self._monitor_thread:
            self._monitor_thread.join(timeout=1.0)
        
        # Finalize measurements
        end_time = time.time()
        memory_info = self.process.memory_info()
        disk_io = self.process.io_counters()
        
        try:
            network_io = psutil.net_io_counters()._asdict()
        except (AttributeError, PermissionError):
            network_io = {'bytes_sent': 0, 'bytes_recv': 0}
        
        # Update final metrics
        metrics.end_time = end_time
        metrics.elapsed_time = end_time - metrics.start_time
        metrics.memory_final = memory_info.rss
        metrics.disk_io_final = disk_io._asdict()
        metrics.network_io_final = network_io
        
        # Calculate CPU usage statistics
        if metrics.cpu_usage_samples:
            metrics.cpu_usage_avg = statistics.mean(metrics.cpu_usage_samples)
            metrics.cpu_usage_peak = max(metrics.cpu_usage_samples)
        
        # Get final GC stats
        if hasattr(gc, 'get_stats'):
            final_gc_stats = {f'gen_{i}': gc.get_stats()[i]['collections'] for i in range(3)}
            for key in metrics.gc_collections:
                metrics.gc_collections[key] = final_gc_stats.get(key, 0) - metrics.gc_collections.get(key, 0)
    
    def _monitor_loop(self, metrics: PerformanceMetrics):
        """Background monitoring loop"""
        while self._monitoring:
            try:
                # Sample CPU usage
                cpu_percent = self.process.cpu_percent()
                if cpu_percent is not None:
                    metrics.cpu_usage_samples.append(cpu_percent)
                
                # Sample memory usage
                memory_info = self.process.memory_info()
                metrics.memory_peak = max(metrics.memory_peak, memory_info.rss)
                
                time.sleep(self.sampling_interval)
                
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                # Process might have ended or access denied
                break
            except Exception:
                # Continue monitoring despite errors
                continue


class LoadTestRunner:
    """Runner for load testing scenarios"""
    
    def __init__(self):
        self.results = []
        self.monitor = PerformanceMonitor()
    
    async def run_load_test(self, 
                           test_func,
                           concurrent_users: int,
                           duration_seconds: int,
                           ramp_up_seconds: int = 0) -> Dict[str, Any]:
        """
        Run a load test with specified parameters
        
        Args:
            test_func: Async function to execute for each user
            concurrent_users: Number of concurrent users to simulate
            duration_seconds: Duration of the test in seconds
            ramp_up_seconds: Time to gradually ramp up users
        
        Returns:
            Load test results with performance metrics
        """
        import asyncio
        
        start_time = time.time()
        results = []
        active_tasks = []
        
        with self.monitor.measure() as metrics:
            # Ramp up users gradually if specified
            if ramp_up_seconds > 0:
                users_per_second = concurrent_users / ramp_up_seconds
                for second in range(ramp_up_seconds):
                    users_this_second = int(users_per_second * (second + 1)) - len(active_tasks)
                    
                    for _ in range(users_this_second):
                        task = asyncio.create_task(self._run_user_session(test_func, duration_seconds))
                        active_tasks.append(task)
                    
                    await asyncio.sleep(1)
            else:
                # Start all users immediately
                for _ in range(concurrent_users):
                    task = asyncio.create_task(self._run_user_session(test_func, duration_seconds))
                    active_tasks.append(task)
            
            # Wait for all tasks to complete
            if active_tasks:
                results = await asyncio.gather(*active_tasks, return_exceptions=True)
        
        # Analyze results
        successful_operations = sum(1 for r in results if not isinstance(r, Exception))
        failed_operations = len(results) - successful_operations
        total_time = time.time() - start_time
        
        return {
            'total_operations': len(results),
            'successful_operations': successful_operations,
            'failed_operations': failed_operations,
            'success_rate': successful_operations / len(results) if results else 0,
            'total_time': total_time,
            'throughput': successful_operations / total_time if total_time > 0 else 0,
            'concurrent_users': concurrent_users,
            'performance_metrics': metrics,
            'errors': [str(r) for r in results if isinstance(r, Exception)][:10]  # First 10 errors
        }
    
    async def _run_user_session(self, test_func, duration_seconds: int):
        """Run a single user session"""
        end_time = time.time() + duration_seconds
        operations = 0
        
        while time.time() < end_time:
            try:
                await test_func()
                operations += 1
            except Exception as e:
                raise e
            
            # Small delay to avoid overwhelming the system
            await asyncio.sleep(0.01)
        
        return operations


class BenchmarkRunner:
    """Runner for benchmark comparisons"""
    
    def __init__(self):
        self.monitor = PerformanceMonitor()
    
    def run_benchmark(self, 
                     test_scenarios: Dict[str, callable],
                     iterations: int = 10) -> Dict[str, Dict[str, Any]]:
        """
        Run benchmark tests comparing different scenarios
        
        Args:
            test_scenarios: Dict mapping scenario names to test functions
            iterations: Number of iterations per scenario
        
        Returns:
            Benchmark results for each scenario
        """
        results = {}
        
        for scenario_name, test_func in test_scenarios.items():
            scenario_results = []
            
            for iteration in range(iterations):
                with self.monitor.measure() as metrics:
                    start_time = time.time()
                    
                    try:
                        test_result = test_func()
                        success = True
                        error = None
                    except Exception as e:
                        test_result = None
                        success = False
                        error = str(e)
                    
                    execution_time = time.time() - start_time
                
                scenario_results.append({
                    'iteration': iteration,
                    'execution_time': execution_time,
                    'success': success,
                    'error': error,
                    'memory_used': metrics.memory_peak - metrics.memory_initial,
                    'cpu_avg': metrics.cpu_usage_avg
                })
            
            # Calculate statistics for this scenario
            successful_runs = [r for r in scenario_results if r['success']]
            
            if successful_runs:
                execution_times = [r['execution_time'] for r in successful_runs]
                memory_usage = [r['memory_used'] for r in successful_runs]
                cpu_usage = [r['cpu_avg'] for r in successful_runs if r['cpu_avg'] > 0]
                
                results[scenario_name] = {
                    'iterations': len(scenario_results),
                    'successful_runs': len(successful_runs),
                    'success_rate': len(successful_runs) / len(scenario_results),
                    'avg_execution_time': statistics.mean(execution_times),
                    'min_execution_time': min(execution_times),
                    'max_execution_time': max(execution_times),
                    'p95_execution_time': sorted(execution_times)[int(0.95 * len(execution_times))],
                    'avg_memory_used': statistics.mean(memory_usage),
                    'max_memory_used': max(memory_usage),
                    'avg_cpu_usage': statistics.mean(cpu_usage) if cpu_usage else 0,
                    'errors': [r['error'] for r in scenario_results if not r['success']]
                }
            else:
                results[scenario_name] = {
                    'iterations': len(scenario_results),
                    'successful_runs': 0,
                    'success_rate': 0,
                    'errors': [r['error'] for r in scenario_results]
                }
        
        return results


class PerformanceReporter:
    """Generate performance test reports"""
    
    @staticmethod
    def generate_json_report(results: Dict[str, Any], output_path: str):
        """Generate JSON performance report"""
        report = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'system_info': PerformanceReporter._get_system_info(),
            'results': results
        }
        
        with open(output_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
    
    @staticmethod
    def generate_markdown_report(results: Dict[str, Any], output_path: str):
        """Generate Markdown performance report"""
        lines = [
            "# Performance Test Report",
            "",
            f"**Generated:** {datetime.now(timezone.utc).isoformat()}",
            "",
            "## System Information",
            ""
        ]
        
        # Add system info
        system_info = PerformanceReporter._get_system_info()
        for key, value in system_info.items():
            lines.append(f"- **{key}:** {value}")
        
        lines.extend(["", "## Test Results", ""])
        
        # Add test results
        for test_name, test_results in results.items():
            lines.extend([
                f"### {test_name}",
                ""
            ])
            
            if isinstance(test_results, dict):
                for metric, value in test_results.items():
                    if isinstance(value, (int, float)):
                        lines.append(f"- **{metric}:** {value:.3f}")
                    else:
                        lines.append(f"- **{metric}:** {value}")
            
            lines.append("")
        
        with open(output_path, 'w') as f:
            f.write('\n'.join(lines))
    
    @staticmethod
    def _get_system_info() -> Dict[str, Any]:
        """Get system information for reports"""
        return {
            'CPU Count': psutil.cpu_count(logical=True),
            'Physical CPU Count': psutil.cpu_count(logical=False),
            'Total Memory (GB)': round(psutil.virtual_memory().total / (1024**3), 2),
            'Available Memory (GB)': round(psutil.virtual_memory().available / (1024**3), 2),
            'Platform': psutil.os.name,
            'Python Version': f"{psutil.sys.version_info.major}.{psutil.sys.version_info.minor}.{psutil.sys.version_info.micro}"
        }