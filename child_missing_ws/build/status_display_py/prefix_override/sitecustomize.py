import sys
if sys.prefix == '/usr':
    sys.real_prefix = sys.prefix
    sys.prefix = sys.exec_prefix = '/mnt/e/practice_ros2/child_missing_ws/install/status_display_py'
