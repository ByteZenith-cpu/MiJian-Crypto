"""Select native desktop integrations once at startup."""
import sys, ctypes as c
applock = None
MAC=sys.platform=='darwin'
if MAC:
    import mac_native as startup
    from mac_native import Tray
else:
    import applock
    import startup
    from tray import Tray
if sys.platform=='darwin':import mac_native as d
else:import desktop as d
u=d if MAC else c.windll.user32
