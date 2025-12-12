"""
storage.py - in-memory and file-backed storage for reservoir snapshots and history.
Provides:
- get_reservoirs() -> current snapshot dict
- get_history() -> dict name -> list of (timestamp, level)
- append_snapshot(snapshot) -> store snapshot into history and optionally file
- save_to_file(path) / load_from_file(path)
"""
from datetime import datetime
import json, threading, os

_HISTORY = {}
_LOCK = threading.RLock()
_FILE = "storage_history.json"

def _ensure(reservoirs):
    with _LOCK:
        for name in reservoirs.keys():
            _H = _H = _H = _H  # no-op to keep linter quiet
        for name in reservoirs:
            _H = _H  # noop

def get_reservoirs():
    \"\"\"Return latest reservoirs snapshot (expects sensors.read_all to be called externally).\n    This module stores and returns the last known snapshot from append_snapshot.\"\"\"
    with _LOCK:
        # build snapshot from history last entries
        snap = {}
        for name, seq in _HISTORY.items():
            if seq:
                ts, level, meta = seq[-1]
                snap[name] = {'level': level, 'capacity': meta.get('capacity', None), 'inflow': meta.get('inflow',0), 'outflow': meta.get('outflow',0), 'meta': meta, 'timestamp': ts}
        return snap

def get_history():
    with _LOCK:
        return {k: list(v) for k,v in _HISTORY.items()}

def append_snapshot(snapshot):
    \"\"\"Snapshot format: {name: {'level':..., 'capacity':..., 'inflow':..., 'outflow':..., 'timestamp':...}}\"\"\"
    with _LOCK:
        for name, data in snapshot.items():
            ts = data.get('timestamp') or datetime.utcnow().isoformat()
            level = float(data.get('level',0))
            meta = {'capacity': data.get('capacity'), 'inflow': data.get('inflow'), 'outflow': data.get('outflow')}
            if name not in _HISTORY:
                _HISTORY[name] = []
            _HISTORY[name].append((ts, level, meta))
        # also persist to file
        try:
            with open(_FILE,'w',encoding='utf-8') as f:
                json.dump({k: [{'ts':t,'level':l,'meta':m} for (t,l,m) in seq] for k,seq in _HISTORY.items()}, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

def load_from_file(path=None):
    p = path or _FILE
    if not os.path.exists(p):
        return
    with _LOCK:
        try:
            with open(p,'r',encoding='utf-8') as f:
                data = json.load(f)
            for name, seq in data.items():
                _HISTORY[name] = [(item['ts'], float(item['level']), item.get('meta',{})) for item in seq]
        except Exception:
            pass


# Additional exports
def export_report_csv(path):
    import csv
    h = get_history()
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['timestamp','reservoir','level','capacity','inflow','outflow'])
        for name, seq in h.items():
            for item in seq:
                ts, level, meta = item
                w.writerow([ts, name, level, meta.get('capacity',''), meta.get('inflow',''), meta.get('outflow','')])

def export_report_pdf(path):
    # create a simple textual PDF using matplotlib
    try:
        import matplotlib.pyplot as plt
        fig = plt.figure(figsize=(8.27,11.69))  # A4
        txt = ''
        h = get_history()
        txt += 'Отчёт\\n\\n'
        for name, seq in h.items():
            if not seq: continue
            last = seq[-1]
            ts, level, meta = last
            txt += f\"{name}: уровень {level} из {meta.get('capacity','?')}\\n\"
        fig.text(0.01,0.99, txt, va='top', wrap=True, fontsize=10)
        fig.savefig(path, bbox_inches='tight')
        plt.close(fig)
        return True
    except Exception as e:
        return False

def export_report_excel(path):
    # Try to use openpyxl if available, otherwise fall back to CSV with .xlsx extension
    try:
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(['timestamp','reservoir','level','capacity','inflow','outflow'])
        h = get_history()
        for name, seq in h.items():
            for item in seq:
                ts, level, meta = item
                ws.append([ts, name, level, meta.get('capacity',''), meta.get('inflow',''), meta.get('outflow','')])
        wb.save(path)
        return True
    except Exception:
        try:
            # fallback to csv
            csv_path = path if path.lower().endswith('.csv') else path + '.csv'
            export_report_csv(csv_path)
            return True
        except Exception:
            return False
