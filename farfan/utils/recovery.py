"""
Rollback and Recovery System for F.A.R.F.A.N
Implements automated checkpoint creation and graceful error handling
"""
import os
import subprocess
import logging
import functools
import time
from typing import Callable, Any, Optional, Dict
from datetime import datetime
import traceback


logger = logging.getLogger(__name__)


class GitCheckpointManager:
    """Manages automated Git checkpoints after successful operations"""
    
    @staticmethod
    def create_checkpoint(operation_type: str = "automatic") -> bool:
        """
        Create automated Git checkpoint using git stash
        
        Args:
            operation_type: Type of operation that triggered checkpoint
            
        Returns:
            bool: True if checkpoint was created successfully
        """
        try:
            timestamp = int(time.time())
            checkpoint_message = f"checkpoint_{timestamp}_{operation_type}"
            
            # Check if there are changes to stash
            result = subprocess.run(
                ["git", "diff", "--quiet"],
                capture_output=True,
                cwd=os.getcwd()
            )
            
            # If there are changes (exit code != 0), create stash
            if result.returncode != 0:
                stash_result = subprocess.run(
                    ["git", "stash", "save", checkpoint_message],
                    capture_output=True,
                    text=True,
                    cwd=os.getcwd()
                )
                
                if stash_result.returncode == 0:
                    logger.info(f"Git checkpoint created: {checkpoint_message}")
                    return True
                else:
                    logger.error(f"Failed to create checkpoint: {stash_result.stderr}")
                    return False
            else:
                logger.info("No changes detected, skipping checkpoint creation")
                return True
                
        except Exception as e:
            logger.error(f"Exception during checkpoint creation: {e}")
            return False
    
    @staticmethod
    def list_checkpoints() -> list:
        """List all available checkpoints"""
        try:
            result = subprocess.run(
                ["git", "stash", "list"],
                capture_output=True,
                text=True,
                cwd=os.getcwd()
            )
            
            if result.returncode == 0:
                checkpoints = []
                for line in result.stdout.strip().split('\n'):
                    if 'checkpoint_' in line:
                        checkpoints.append(line.strip())
                return checkpoints
            else:
                logger.error(f"Failed to list checkpoints: {result.stderr}")
                return []
                
        except Exception as e:
            logger.error(f"Exception listing checkpoints: {e}")
            return []
    
    @staticmethod
    def restore_checkpoint(checkpoint_id: str) -> bool:
        """
        Restore from a specific checkpoint
        
        Args:
            checkpoint_id: Stash ID (e.g., "stash@{0}")
            
        Returns:
            bool: True if restoration was successful
        """
        try:
            result = subprocess.run(
                ["git", "stash", "apply", checkpoint_id],
                capture_output=True,
                text=True,
                cwd=os.getcwd()
            )
            
            if result.returncode == 0:
                logger.info(f"Successfully restored checkpoint: {checkpoint_id}")
                return True
            else:
                logger.error(f"Failed to restore checkpoint: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Exception during checkpoint restoration: {e}")
            return False


def optional(func: Optional[Callable] = None, *, 
            log_errors: bool = True, 
            default_return: Any = None,
            critical: bool = False) -> Callable:
    """
    Decorator that gracefully handles failures in non-critical functions
    
    Args:
        func: Function to decorate
        log_errors: Whether to log exceptions
        default_return: Value to return on failure
        critical: If True, re-raises exceptions after logging
        
    Returns:
        Decorated function that handles errors gracefully
    """
    def decorator(f: Callable) -> Callable:
        @functools.wraps(f)
        def sync_wrapper(*args, **kwargs):
            try:
                return f(*args, **kwargs)
            except Exception as e:
                if log_errors:
                    logger.warning(
                        f"Non-critical function '{f.__name__}' failed: {str(e)}",
                        extra={
                            'function': f.__name__,
                            'args': str(args)[:200],  # Limit log size
                            'kwargs': str(kwargs)[:200],
                            'exception_type': type(e).__name__,
                            'traceback': traceback.format_exc()
                        }
                    )
                
                if critical:
                    raise e
                    
                return default_return
        
        @functools.wraps(f)
        async def async_wrapper(*args, **kwargs):
            try:
                return await f(*args, **kwargs)
            except Exception as e:
                if log_errors:
                    logger.warning(
                        f"Non-critical async function '{f.__name__}' failed: {str(e)}",
                        extra={
                            'function': f.__name__,
                            'args': str(args)[:200],
                            'kwargs': str(kwargs)[:200],
                            'exception_type': type(e).__name__,
                            'traceback': traceback.format_exc()
                        }
                    )
                
                if critical:
                    raise e
                    
                return default_return
        
        # Return appropriate wrapper based on function type
        import asyncio
        if asyncio.iscoroutinefunction(f):
            return async_wrapper
        else:
            return sync_wrapper
    
    # Support both @optional and @optional()
    if func is None:
        return decorator
    else:
        return decorator(func)


class RecoveryManager:
    """Manages system recovery operations"""
    
    def __init__(self):
        self.checkpoint_manager = GitCheckpointManager()
        self.recovery_strategies = {
            'compilation_success': self._handle_compilation_success,
            'test_success': self._handle_test_success,
            'processing_error': self._handle_processing_error,
            'system_failure': self._handle_system_failure
        }
    
    def trigger_recovery_action(self, event_type: str, context: Dict[str, Any] = None) -> bool:
        """
        Trigger appropriate recovery action based on event type
        
        Args:
            event_type: Type of event that occurred
            context: Additional context for the recovery action
            
        Returns:
            bool: True if recovery action was successful
        """
        context = context or {}
        
        if event_type in self.recovery_strategies:
            try:
                return self.recovery_strategies[event_type](context)
            except Exception as e:
                logger.error(f"Recovery strategy '{event_type}' failed: {e}")
                return False
        else:
            logger.warning(f"No recovery strategy defined for event: {event_type}")
            return False
    
    def _handle_compilation_success(self, context: Dict[str, Any]) -> bool:
        """Handle successful compilation by creating checkpoint"""
        logger.info("Compilation successful, creating checkpoint")
        return self.checkpoint_manager.create_checkpoint("compilation")
    
    def _handle_test_success(self, context: Dict[str, Any]) -> bool:
        """Handle successful test run by creating checkpoint"""
        logger.info("Tests successful, creating checkpoint")
        return self.checkpoint_manager.create_checkpoint("tests")
    
    def _handle_processing_error(self, context: Dict[str, Any]) -> bool:
        """Handle processing errors with graceful degradation"""
        logger.warning("Processing error detected, attempting graceful recovery")
        
        # Log error details
        error_msg = context.get('error', 'Unknown error')
        component = context.get('component', 'Unknown component')
        
        logger.error(f"Processing error in {component}: {error_msg}")
        
        # Could implement additional recovery logic here
        # For now, just log and continue
        return True
    
    def _handle_system_failure(self, context: Dict[str, Any]) -> bool:
        """Handle critical system failures"""
        logger.critical("System failure detected, initiating emergency procedures")
        
        # Create emergency checkpoint if possible
        checkpoint_created = self.checkpoint_manager.create_checkpoint("emergency")
        
        # Log failure details
        error_msg = context.get('error', 'Critical system failure')
        logger.critical(f"System failure: {error_msg}")
        
        return checkpoint_created


# Global recovery manager instance
recovery_manager = RecoveryManager()


# Convenience functions
def create_checkpoint(operation_type: str = "manual") -> bool:
    """Create a Git checkpoint"""
    return GitCheckpointManager.create_checkpoint(operation_type)


def list_checkpoints() -> list:
    """List available checkpoints"""
    return GitCheckpointManager.list_checkpoints()


def restore_checkpoint(checkpoint_id: str) -> bool:
    """Restore from checkpoint"""
    return GitCheckpointManager.restore_checkpoint(checkpoint_id)


def trigger_recovery(event_type: str, context: Dict[str, Any] = None) -> bool:
    """Trigger recovery action"""
    return recovery_manager.trigger_recovery_action(event_type, context)