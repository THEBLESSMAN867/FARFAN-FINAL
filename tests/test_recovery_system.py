"""
Test suite for the F.A.R.F.A.N recovery and rollback system
"""

import pytest
import os
import tempfile
import shutil
from unittest.mock import patch, Mock
from farfan.utils.recovery import (
    optional, 
    GitCheckpointManager, 
    RecoveryManager,
    create_checkpoint,
    list_checkpoints,
    restore_checkpoint
)


class TestOptionalDecorator:
    """Test cases for the @optional decorator"""
    
    def test_optional_decorator_success(self):
        """Test that optional decorator passes through successful execution"""
        @optional(log_errors=False)
        def successful_function(x):
            return x * 2
        
        result = successful_function(5)
        assert result == 10
    
    def test_optional_decorator_failure_with_default(self):
        """Test that optional decorator returns default on failure"""
        @optional(log_errors=False, default_return="default_value")
        def failing_function():
            raise ValueError("Test error")
        
        result = failing_function()
        assert result == "default_value"
    
    def test_optional_decorator_critical_failure(self):
        """Test that optional decorator re-raises when critical=True"""
        @optional(log_errors=False, critical=True)
        def failing_function():
            raise ValueError("Critical error")
        
        with pytest.raises(ValueError, match="Critical error"):
            failing_function()
    
    def test_optional_decorator_async_function(self):
        """Test that optional decorator works with async functions"""
        import asyncio
        
        @optional(log_errors=False, default_return="async_default")
        async def async_failing_function():
            raise ValueError("Async error")
        
        async def run_test():
            result = await async_failing_function()
            return result
        
        result = asyncio.run(run_test())
        assert result == "async_default"


class TestGitCheckpointManager:
    """Test cases for Git checkpoint management"""
    
    @patch('subprocess.run')
    def test_create_checkpoint_success(self, mock_run):
        """Test successful checkpoint creation"""
        # Mock git diff to show changes
        mock_run.side_effect = [
            Mock(returncode=1),  # Changes detected
            Mock(returncode=0, stderr="")  # Stash successful
        ]
        
        result = GitCheckpointManager.create_checkpoint("test")
        assert result is True
        assert mock_run.call_count == 2
    
    @patch('subprocess.run')
    def test_create_checkpoint_no_changes(self, mock_run):
        """Test checkpoint creation when no changes exist"""
        # Mock git diff to show no changes
        mock_run.return_value = Mock(returncode=0)
        
        result = GitCheckpointManager.create_checkpoint("test")
        assert result is True
        assert mock_run.call_count == 1
    
    @patch('subprocess.run')
    def test_list_checkpoints(self, mock_run):
        """Test listing checkpoints"""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="stash@{0}: checkpoint_1629123456_test\nstash@{1}: other_stash\n"
        )
        
        checkpoints = GitCheckpointManager.list_checkpoints()
        assert len(checkpoints) == 1
        assert "checkpoint_1629123456_test" in checkpoints[0]
    
    @patch('subprocess.run')
    def test_restore_checkpoint(self, mock_run):
        """Test checkpoint restoration"""
        mock_run.return_value = Mock(returncode=0, stderr="")
        
        result = GitCheckpointManager.restore_checkpoint("stash@{0}")
        assert result is True


class TestRecoveryManager:
    """Test cases for the recovery manager"""
    
    def test_recovery_manager_initialization(self):
        """Test recovery manager initializes properly"""
        manager = RecoveryManager()
        assert manager.checkpoint_manager is not None
        assert len(manager.recovery_strategies) > 0
    
    def test_trigger_recovery_action_success(self):
        """Test triggering a valid recovery action"""
        manager = RecoveryManager()
        
        # Mock the checkpoint creation
        with patch.object(manager.checkpoint_manager, 'create_checkpoint', return_value=True):
            result = manager.trigger_recovery_action('compilation_success')
            assert result is True
    
    def test_trigger_recovery_action_unknown(self):
        """Test triggering an unknown recovery action"""
        manager = RecoveryManager()
        
        result = manager.trigger_recovery_action('unknown_event')
        assert result is False


class TestConvenienceFunctions:
    """Test cases for convenience functions"""
    
    @patch.object(GitCheckpointManager, 'create_checkpoint')
    def test_create_checkpoint_function(self, mock_create):
        """Test the create_checkpoint convenience function"""
        mock_create.return_value = True
        
        result = create_checkpoint("test_operation")
        assert result is True
        mock_create.assert_called_once_with("test_operation")
    
    @patch.object(GitCheckpointManager, 'list_checkpoints')
    def test_list_checkpoints_function(self, mock_list):
        """Test the list_checkpoints convenience function"""
        mock_list.return_value = ["checkpoint1", "checkpoint2"]
        
        result = list_checkpoints()
        assert len(result) == 2
        mock_list.assert_called_once()
    
    @patch.object(GitCheckpointManager, 'restore_checkpoint')
    def test_restore_checkpoint_function(self, mock_restore):
        """Test the restore_checkpoint convenience function"""
        mock_restore.return_value = True
        
        result = restore_checkpoint("stash@{0}")
        assert result is True
        mock_restore.assert_called_once_with("stash@{0}")


class TestRecoveryIntegration:
    """Integration tests for the recovery system"""
    
    def test_optional_with_recovery_manager(self):
        """Test integration between optional decorator and recovery manager"""
        manager = RecoveryManager()
        
        @optional(log_errors=False)
        def function_that_might_fail(should_fail=False):
            if should_fail:
                raise Exception("Simulated failure")
            return "success"
        
        # Test success case
        result = function_that_might_fail(False)
        assert result == "success"
        
        # Test failure case with graceful handling
        result = function_that_might_fail(True)
        assert result is None  # Default return value
    
    def test_checkpoint_after_successful_operation(self):
        """Test creating checkpoints after successful operations"""
        with patch.object(GitCheckpointManager, 'create_checkpoint', return_value=True) as mock_create:
            # Simulate successful operation
            @optional(log_errors=False)
            def successful_operation():
                # After success, create checkpoint
                create_checkpoint("operation_success")
                return "completed"
            
            result = successful_operation()
            assert result == "completed"
            mock_create.assert_called_once_with("operation_success")


if __name__ == "__main__":
    pytest.main([__file__])