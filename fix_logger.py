#!/usr/bin/env python3
"""
FARFAN Project - Fix Logger Utility
Provides logging functionality for tracking code fixes and system changes.
"""

import os
import sys
from datetime import datetime
from typing import Optional, Dict, Any
import json


class FixLogger:
    """Centralized logging system for tracking fixes and system changes."""
    
    def __init__(self, log_file: str = "fixes.log", recovery_script: str = "recovery.sh"):
        self.log_file = log_file
        self.recovery_script = recovery_script
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
    def log_fix(self, file_path: str, issue_description: str, 
                solution: Optional[str] = None, severity: str = "INFO") -> None:
        """
        Log a fix with timestamp and details.
        
        Args:
            file_path: Path to the file that was fixed
            issue_description: Description of the issue that was resolved
            solution: Optional description of the solution applied
            severity: Severity level (INFO, WARNING, ERROR, CRITICAL)
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Core log entry
        log_entry = f"{timestamp}: Fixed {file_path} - {issue_description}"
        
        # Extended entry with solution if provided
        if solution:
            extended_entry = {
                "timestamp": timestamp,
                "session_id": self.session_id,
                "file_path": file_path,
                "issue": issue_description,
                "solution": solution,
                "severity": severity
            }
            
            # Append detailed JSON entry
            detailed_entry = f"\n# DETAILED: {json.dumps(extended_entry, indent=2)}"
            log_entry += detailed_entry
        
        # Write to log file
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(log_entry + "\n")
        
        print(f"✅ Logged fix: {file_path} - {issue_description}")
    
    def log_command(self, command: str, description: str, 
                   success: bool = True, output: Optional[str] = None) -> None:
        """
        Log a command execution for the recovery script.
        
        Args:
            command: The command that was executed
            description: Human-readable description of what the command does
            success: Whether the command executed successfully
            output: Optional command output for debugging
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        status = "SUCCESS" if success else "FAILED"
        log_entry = f"{timestamp}: Command {status} - {description}"
        
        # Log the fix
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(log_entry + "\n")
            if output:
                f.write(f"# OUTPUT: {output}\n")
        
        # Add to recovery script if successful
        if success and command:
            self._add_to_recovery_script(command, description)
        
        print(f"{'✅' if success else '❌'} Command logged: {description}")
    
    def _add_to_recovery_script(self, command: str, description: str) -> None:
        """Add a successful command to the recovery script."""
        if not os.path.exists(self.recovery_script):
            return
        
        # Read existing recovery script
        with open(self.recovery_script, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Find insertion point (before final success message)
        insertion_point = content.rfind("echo \"✅ FARFAN Recovery completed successfully!\"")
        
        if insertion_point != -1:
            # Insert new command
            new_command = f'\nrun_with_log "{command}" "{description}"\n'
            updated_content = content[:insertion_point] + new_command + content[insertion_point:]
            
            # Write back to recovery script
            with open(self.recovery_script, "w", encoding="utf-8") as f:
                f.write(updated_content)
    
    def log_system_state(self, state_info: Dict[str, Any]) -> None:
        """Log current system state for debugging purposes."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        state_entry = {
            "timestamp": timestamp,
            "session_id": self.session_id,
            "type": "system_state",
            "state": state_info
        }
        
        log_entry = f"{timestamp}: System state captured"
        detailed_entry = f"\n# SYSTEM_STATE: {json.dumps(state_entry, indent=2)}"
        
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(log_entry + detailed_entry + "\n")
        
        print("📊 System state logged")
    
    def log_error(self, error: Exception, context: str, file_path: Optional[str] = None) -> None:
        """Log an error with full context for debugging."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        error_info = {
            "timestamp": timestamp,
            "session_id": self.session_id,
            "type": "error",
            "error_type": type(error).__name__,
            "error_message": str(error),
            "context": context,
            "file_path": file_path
        }
        
        log_entry = f"{timestamp}: ERROR - {context}"
        if file_path:
            log_entry += f" in {file_path}"
        
        detailed_entry = f"\n# ERROR_DETAILS: {json.dumps(error_info, indent=2)}"
        
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(log_entry + detailed_entry + "\n")
        
        print(f"❌ Error logged: {context}")
    
    def get_recent_fixes(self, hours: int = 24) -> list:
        """Get fixes from the last N hours."""
        if not os.path.exists(self.log_file):
            return []
        
        cutoff_time = datetime.now().timestamp() - (hours * 3600)
        recent_fixes = []
        
        with open(self.log_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("#") or not line.strip():
                    continue
                
                try:
                    # Extract timestamp from log entry
                    timestamp_str = line.split(":")[0] + ":" + line.split(":")[1]
                    entry_time = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M").timestamp()
                    
                    if entry_time >= cutoff_time:
                        recent_fixes.append(line.strip())
                except (ValueError, IndexError):
                    continue
        
        return recent_fixes
    
    def generate_summary_report(self) -> str:
        """Generate a summary report of all logged fixes."""
        if not os.path.exists(self.log_file):
            return "No fixes logged yet."
        
        total_fixes = 0
        error_count = 0
        command_count = 0
        
        with open(self.log_file, "r", encoding="utf-8") as f:
            content = f.read()
        
        lines = content.split("\n")
        
        for line in lines:
            if "Fixed" in line and not line.startswith("#"):
                total_fixes += 1
            elif "ERROR" in line and not line.startswith("#"):
                error_count += 1
            elif "Command" in line and not line.startswith("#"):
                command_count += 1
        
        report = f"""
FARFAN Project - Fix Summary Report
===================================
Session ID: {self.session_id}
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

Statistics:
- Total fixes applied: {total_fixes}
- Commands executed: {command_count}
- Errors logged: {error_count}

Recent fixes (last 24 hours):
{chr(10).join('- ' + fix for fix in self.get_recent_fixes())}

Log file: {self.log_file}
Recovery script: {self.recovery_script}
        """
        
        return report.strip()


def main():
    """Command-line interface for the fix logger."""
    if len(sys.argv) < 3:
        print("Usage: python fix_logger.py <file_path> <issue_description> [solution]")
        print("   or: python fix_logger.py --summary")
        print("   or: python fix_logger.py --recent [hours]")
        sys.exit(1)
    
    logger = FixLogger()
    
    if sys.argv[1] == "--summary":
        print(logger.generate_summary_report())
    elif sys.argv[1] == "--recent":
        hours = int(sys.argv[2]) if len(sys.argv) > 2 else 24
        recent = logger.get_recent_fixes(hours)
        print(f"Recent fixes (last {hours} hours):")
        for fix in recent:
            print(f"- {fix}")
    else:
        file_path = sys.argv[1]
        issue = sys.argv[2]
        solution = sys.argv[3] if len(sys.argv) > 3 else None
        
        logger.log_fix(file_path, issue, solution)


if __name__ == "__main__":
    main()