# Python
from connection_pool import get_connection_manager

cm = get_connection_manager()
print(cm.current_metrics())
