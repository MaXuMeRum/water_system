"""
sensors.py - enhanced sensor layer with CSV historical import support.
Features:
- read_all() uses in-memory state or loads initial state from historical CSV if present.
- load_historical_csv(path) -> loads CSV rows into storage (for initial history)
"""
from datetime import datetime
import random, threading, csv, os, json, logging
logger = logging.getLogger(__name__)
_lock = threading.RLock()

# Default internal state (kept if no external CSV provided)
_RESERVOIRS = {
    'Reservoir A': {'level': 75.0, 'capacity': 100.0, 'inflow': 0.5, 'outflow': 0.3},
    'Reservoir B': {'level': 45.0, 'capacity': 80.0, 'inflow': 0.2, 'outflow': 0.1},
    'Reservoir C': {'level': 20.0, 'capacity': 50.0, 'inflow': 0.1, 'outflow': 0.05}
}

def load_historical_csv(path):
    \"\"\"Load CSV with rows: timestamp,reservoir,level,capacity,inflow,outflow\"\"\"
    if not os.path.exists(path):
        logger.info("Historical CSV %s not found", path)
        return False
    try:
        with open(path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                name = row.get('reservoir')
                if not name: continue
                with _lock:
                    _RESERVOIRS.setdefault(name, {})
                    _RESERVOIRS[name]['level'] = float(row.get('level', _RESERVOIRS[name].get('level',0)))
                    _RESERVOIRS[name]['capacity'] = float(row.get('capacity', _RESERVOIRS[name].get('capacity',100)))
                    _RESERVOIRS[name]['inflow'] = float(row.get('inflow', _RESERVOIRS[name].get('inflow',0.1)))
                    _RESERVOIRS[name]['outflow'] = float(row.get('outflow', _RESERVOIRS[name].get('outflow',0.1)))
        logger.info("Loaded historical CSV %s", path)
        return True
    except Exception as e:
        logger.exception("Failed to load historical CSV: %s", e)
        return False

def read_all():
    \"\"\"Return snapshot of all reservoir sensor data.\"\"\"
    with _lock:
        for name, st in list(_RESERVOIRS.items()):
            st.setdefault('capacity', st.get('capacity',100.0))
            st['inflow'] = max(0.0, st.get('inflow',0.1) + random.uniform(-0.02,0.02))
            st['outflow'] = max(0.0, st.get('outflow',0.1) + random.uniform(-0.02,0.02))
            delta = st['inflow'] - st['outflow'] + random.uniform(-0.05,0.05)
            st['level'] = max(0.0, min(st['capacity'], st.get('level',0.0) + delta))
            st.setdefault('quality', {})
            st['quality']['pH'] = round(7.0 + random.uniform(-0.3,0.3),2)
            st['quality']['turbidity'] = round(max(0.0, random.uniform(0,5)),2)
            st['timestamp'] = datetime.utcnow().isoformat()
        return {k: dict(v) for k,v in _RESERVOIRS.items()}

def read_sensor(reservoir_name):
    with _lock:
        st = _RESERVOIRS.get(reservoir_name)
        return dict(st) if st else None

def _set_values(reservoir_name, inflow=None, outflow=None, level=None):
    with _lock:
        st = _RESERVOIRS.get(reservoir_name)
        if st is None:
            raise KeyError(reservoir_name)
        if inflow is not None: st['inflow'] = float(inflow)
        if outflow is not None: st['outflow'] = float(outflow)
        if level is not None: st['level'] = float(level)
        st['timestamp'] = datetime.utcnow().isoformat()
        return dict(st)
