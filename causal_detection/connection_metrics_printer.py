# Python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from connection_pool import get_connection_manager

cm = get_connection_manager()
print(cm.current_metrics())
