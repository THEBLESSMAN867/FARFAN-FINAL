"""
Distributed Processing System for Policy Document Analysis

A robust system for parallel processing of large PDF documents using multiprocessing
with proper resource management, error handling, and progress tracking.
"""

import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor, as_completed
import queue
import threading
import time
import logging
import psutil
import gc
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Callable
from pathlib import Path
import json


@dataclass
class ProcessingConfig:
    """Configuration for the distributed processing system."""
    max_workers: int = None
    max_memory_per_worker: float = 1.0  # GB
    chunk_size: int = 1
    timeout: int = 300  # seconds
    retry_attempts: int = 3
    enable_progress_tracking: bool = True
    log_level: str = "INFO"


@dataclass
class DocumentTask:
    """Represents a document processing task."""
    document_id: str
    file_path: str
    priority: int = 1
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class ProcessingResult:
    """Results from document processing."""
    document_id: str
    success: bool
    result: Any = None
    error: str = None
    processing_time: float = 0.0
    memory_used: float = 0.0


class ProgressTracker:
    """Thread-safe progress tracking for document processing."""
    
    def __init__(self, total_tasks: int):
        self.total_tasks = total_tasks
        self.completed = 0
        self.failed = 0
        self.in_progress = 0
        self.start_time = time.time()
        self._lock = threading.Lock()
        self.task_status = {}
    
    def start_task(self, task_id: str):
        """Mark a task as started."""
        with self._lock:
            self.in_progress += 1
            self.task_status[task_id] = "in_progress"
    
    def complete_task(self, task_id: str, success: bool = True):
        """Mark a task as completed."""
        with self._lock:
            self.in_progress -= 1
            if success:
                self.completed += 1
                self.task_status[task_id] = "completed"
            else:
                self.failed += 1
                self.task_status[task_id] = "failed"
    
    def get_progress(self) -> Dict[str, Any]:
        """Get current progress statistics."""
        with self._lock:
            elapsed_time = time.time() - self.start_time
            progress_pct = (self.completed + self.failed) / self.total_tasks * 100
            
            return {
                "total_tasks": self.total_tasks,
                "completed": self.completed,
                "failed": self.failed,
                "in_progress": self.in_progress,
                "remaining": self.total_tasks - self.completed - self.failed,
                "progress_percentage": progress_pct,
                "elapsed_time": elapsed_time,
                "estimated_total_time": elapsed_time / (progress_pct / 100) if progress_pct > 0 else 0
            }


def process_document(task: DocumentTask, processor_func: Callable) -> ProcessingResult:
    """
    Process a single document with memory monitoring and error handling.
    
    Args:
        task: Document task to process
        processor_func: Function to process the document
        
    Returns:
        ProcessingResult with outcome
    """
    start_time = time.time()
    process = psutil.Process()
    initial_memory = process.memory_info().rss / 1024 / 1024  # MB
    
    try:
        # Process the document
        result = processor_func(task.file_path, task.metadata)
        
        # Clean up memory
        gc.collect()
        
        end_time = time.time()
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        return ProcessingResult(
            document_id=task.document_id,
            success=True,
            result=result,
            processing_time=end_time - start_time,
            memory_used=final_memory - initial_memory
        )
        
    except Exception as e:
        gc.collect()  # Clean up even on error
        return ProcessingResult(
            document_id=task.document_id,
            success=False,
            error=str(e),
            processing_time=time.time() - start_time
        )


class TaskQueueManager:
    """Manages the task queue with priority support."""
    
    def __init__(self):
        self.queue = queue.PriorityQueue()
        self.completed_tasks = []
        self.failed_tasks = []
        self._lock = threading.Lock()
    
    def add_task(self, task: DocumentTask):
        """Add a task to the queue."""
        # Priority queue uses min-heap, so lower numbers = higher priority
        self.queue.put((task.priority, time.time(), task))
    
    def add_tasks(self, tasks: List[DocumentTask]):
        """Add multiple tasks to the queue."""
        for task in tasks:
            self.add_task(task)
    
    def get_task(self) -> Optional[DocumentTask]:
        """Get the next task from the queue."""
        try:
            _, _, task = self.queue.get_nowait()
            return task
        except queue.Empty:
            return None
    
    def mark_completed(self, result: ProcessingResult):
        """Mark a task as completed."""
        with self._lock:
            if result.success:
                self.completed_tasks.append(result)
            else:
                self.failed_tasks.append(result)
    
    def is_empty(self) -> bool:
        """Check if the queue is empty."""
        return self.queue.empty()
    
    def size(self) -> int:
        """Get the current queue size."""
        return self.queue.qsize()


class DistributedDocumentProcessor:
    """Main distributed processing system for policy documents."""
    
    def __init__(self, config: ProcessingConfig = None):
        self.config = config or ProcessingConfig()
        self.setup_logging()
        self.setup_workers()
        self.task_manager = TaskQueueManager()
        self.progress_tracker = None
        
    def setup_logging(self):
        """Configure logging for the processor."""
        logging.basicConfig(
            level=getattr(logging, self.config.log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def setup_workers(self):
        """Configure worker processes based on system resources."""
        if self.config.max_workers is None:
            # Use 70% of available cores, leaving some for system processes
            self.config.max_workers = max(1, int(mp.cpu_count() * 0.7))
        
        # Check available memory
        available_memory = psutil.virtual_memory().available / (1024**3)  # GB
        max_memory_total = self.config.max_workers * self.config.max_memory_per_worker
        
        if max_memory_total > available_memory * 0.8:  # Keep 20% buffer
            adjusted_workers = max(1, int(available_memory * 0.8 / self.config.max_memory_per_worker))
            self.logger.warning(
                f"Reducing workers from {self.config.max_workers} to {adjusted_workers} "
                f"due to memory constraints"
            )
            self.config.max_workers = adjusted_workers
        
        self.logger.info(f"Configured {self.config.max_workers} worker processes")
    
    def create_tasks_from_files(self, file_paths: List[str]) -> List[DocumentTask]:
        """Create document tasks from file paths."""
        tasks = []
        for i, file_path in enumerate(file_paths):
            task = DocumentTask(
                document_id=f"doc_{i:04d}",
                file_path=file_path,
                priority=1,
                metadata={"file_size": Path(file_path).stat().st_size if Path(file_path).exists() else 0}
            )
            tasks.append(task)
        return tasks
    
    def process_documents(self, 
                         tasks: List[DocumentTask], 
                         processor_func: Callable) -> List[ProcessingResult]:
        """
        Process documents in parallel with proper resource management.
        
        Args:
            tasks: List of document tasks to process
            processor_func: Function to process each document
            
        Returns:
            List of processing results
        """
        # Initialize progress tracking
        if self.config.enable_progress_tracking:
            self.progress_tracker = ProgressTracker(len(tasks))
        
        # Add tasks to queue
        self.task_manager.add_tasks(tasks)
        
        results = []
        retry_queue = []
        
        self.logger.info(f"Starting processing of {len(tasks)} documents with {self.config.max_workers} workers")
        
        with ProcessPoolExecutor(
            max_workers=self.config.max_workers,
            mp_context=mp.get_context('spawn')  # More stable for complex processing
        ) as executor:
            
            # Submit initial batch
            futures = {}
            
            # Keep submitting tasks until all are processed
            while not self.task_manager.is_empty() or futures or retry_queue:
                
                # Submit new tasks if we have capacity
                while len(futures) < self.config.max_workers and not self.task_manager.is_empty():
                    task = self.task_manager.get_task()
                    if task:
                        if self.progress_tracker:
                            self.progress_tracker.start_task(task.document_id)
                        
                        future = executor.submit(process_document, task, processor_func)
                        futures[future] = task
                
                # Submit retry tasks
                while len(futures) < self.config.max_workers and retry_queue:
                    task, attempts = retry_queue.pop(0)
                    if self.progress_tracker:
                        self.progress_tracker.start_task(task.document_id)
                    
                    future = executor.submit(process_document, task, processor_func)
                    futures[future] = (task, attempts)
                
                # Process completed futures
                if futures:
                    for future in as_completed(futures, timeout=1):
                        task_info = futures.pop(future)
                        
                        if isinstance(task_info, tuple):
                            task, attempts = task_info
                        else:
                            task = task_info
                            attempts = 0
                        
                        try:
                            result = future.result(timeout=self.config.timeout)
                            
                            # Handle failures with retry logic
                            if not result.success and attempts < self.config.retry_attempts:
                                self.logger.warning(
                                    f"Retrying task {task.document_id} "
                                    f"(attempt {attempts + 1}/{self.config.retry_attempts}): {result.error}"
                                )
                                retry_queue.append((task, attempts + 1))
                                if self.progress_tracker:
                                    self.progress_tracker.complete_task(task.document_id, success=False)
                            else:
                                results.append(result)
                                self.task_manager.mark_completed(result)
                                
                                if self.progress_tracker:
                                    self.progress_tracker.complete_task(task.document_id, result.success)
                                
                                if result.success:
                                    self.logger.info(
                                        f"Completed {task.document_id} in {result.processing_time:.2f}s"
                                    )
                                else:
                                    self.logger.error(
                                        f"Failed {task.document_id} after {self.config.retry_attempts} attempts: "
                                        f"{result.error}"
                                    )
                        
                        except Exception as e:
                            # Handle executor-level errors
                            error_result = ProcessingResult(
                                document_id=task.document_id,
                                success=False,
                                error=f"Executor error: {str(e)}"
                            )
                            results.append(error_result)
                            self.task_manager.mark_completed(error_result)
                            
                            if self.progress_tracker:
                                self.progress_tracker.complete_task(task.document_id, success=False)
        
        self.logger.info(
            f"Processing completed. Success: {len([r for r in results if r.success])}, "
            f"Failed: {len([r for r in results if not r.success])}"
        )
        
        return results
    
    def get_progress_report(self) -> Dict[str, Any]:
        """Get current progress report."""
        if not self.progress_tracker:
            return {"message": "Progress tracking not enabled"}
        
        return self.progress_tracker.get_progress()
    
    def save_results(self, results: List[ProcessingResult], output_file: str):
        """Save processing results to a JSON file."""
        results_data = []
        for result in results:
            result_dict = {
                "document_id": result.document_id,
                "success": result.success,
                "error": result.error,
                "processing_time": result.processing_time,
                "memory_used": result.memory_used
            }
            # Only include serializable result data
            if result.success and result.result:
                try:
                    json.dumps(result.result)  # Test if serializable
                    result_dict["result"] = result.result
                except (TypeError, ValueError):
                    result_dict["result_summary"] = str(result.result)[:500] + "..." if len(str(result.result)) > 500 else str(result.result)
            
            results_data.append(result_dict)
        
        with open(output_file, 'w') as f:
            json.dump(results_data, f, indent=2, default=str)
        
        self.logger.info(f"Results saved to {output_file}")


# Example processor function for PDF documents
def sample_pdf_processor(file_path: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sample processor function for PDF documents.
    Replace this with your actual document processing logic.
    """
    import hashlib
    
    # Simulate processing time based on file size
    file_size = metadata.get("file_size", 1000000)
    processing_delay = min(file_size / 10000000, 5)  # Max 5 seconds
    time.sleep(processing_delay)
    
    # Simulate some processing result
    file_hash = hashlib.md5(file_path.encode()).hexdigest()
    
    return {
        "file_path": file_path,
        "hash": file_hash,
        "file_size": file_size,
        "pages_processed": 200,  # Simulate 200 pages
        "processing_timestamp": time.time()
    }


def main():
    """Example usage of the distributed processing system."""
    
    # Configuration for processing 170 documents of 200 pages each
    config = ProcessingConfig(
        max_workers=None,  # Auto-detect based on system
        max_memory_per_worker=2.0,  # 2GB per worker for large PDFs
        timeout=600,  # 10 minutes per document
        retry_attempts=2,
        enable_progress_tracking=True,
        log_level="INFO"
    )
    
    # Initialize processor
    processor = DistributedDocumentProcessor(config)
    
    # Create sample tasks (replace with actual file paths)
    sample_files = [f"policy_document_{i:03d}.pdf" for i in range(170)]
    tasks = processor.create_tasks_from_files(sample_files)
    
    # Start processing with progress monitoring
    def progress_monitor():
        while processor.progress_tracker and processor.progress_tracker.completed + processor.progress_tracker.failed < len(tasks):
            progress = processor.get_progress_report()
            print(f"Progress: {progress['progress_percentage']:.1f}% "
                  f"({progress['completed']}/{progress['total_tasks']} completed, "
                  f"{progress['failed']} failed, {progress['in_progress']} in progress)")
            time.sleep(10)
    
    # Start progress monitoring in background
    monitor_thread = threading.Thread(target=progress_monitor, daemon=True)
    monitor_thread.start()
    
    # Process documents
    results = processor.process_documents(tasks, sample_pdf_processor)
    
    # Save results
    processor.save_results(results, "processing_results.json")
    
    # Print final statistics
    successful = len([r for r in results if r.success])
    failed = len([r for r in results if not r.success])
    avg_time = sum(r.processing_time for r in results if r.success) / max(successful, 1)
    
    print(f"\nProcessing Complete!")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(f"Average processing time: {avg_time:.2f} seconds")


if __name__ == "__main__":
    main()