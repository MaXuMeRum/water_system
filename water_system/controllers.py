"""
controllers.py - exposes control API for reservoirs.
Functions:
- apply_control(reservoir_name, inflow=None, outflow=None, set_level=None)
- schedule_action(datetime, reservoir_name, action)
A simple safety check is included.
"""
from datetime import datetime
import threading, time
import storage, sensors

_LOCK = threading.RLock()

def apply_control(reservoir_name, inflow=None, outflow=None, set_level=None):
    \"\"\"Apply control commands: update sensor-adapter values and storage accordingly.\"\"\"
    with _LOCK:
        # safety limits
        if inflow is not None and (inflow < 0 or inflow > 1000):
            raise ValueError('inflow out of range')
        if outflow is not None and (outflow < 0 or outflow > 1000):
            raise ValueError('outflow out of range')
        # use sensors internal setter if available
        try:
            sensors._set_values(reservoir_name, inflow=inflow, outflow=outflow, level=set_level)
        except Exception:
            pass
        # push a fresh snapshot to storage
        snap = sensors.read_all()
        storage.append_snapshot(snap)
        return True

# simple scheduler (non-persistent)
_SCHEDULE = []
def schedule_action(ts, reservoir_name, action, params=None):
    \"\"\"ts: datetime or iso string; action: callable name like 'reduce_level'\"\"\"
    if isinstance(ts, str):
        ts = datetime.fromisoformat(ts)
    _SCHEDULE.append((ts, reservoir_name, action, params))
    return True

def run_pending():
    # naive runner; should be run in background
    now = datetime.now()
    to_run = [s for s in _SCHEDULE if s[0] <= now]
    for item in to_run:
        _, name, action, params = item
        if action == 'reduce_level':
            apply_control(name, outflow=5.0)
        _SCHEDULE.remove(item)
