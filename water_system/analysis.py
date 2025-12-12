"""
analysis.py - basic analytics for reservoirs.
Provides functions:
- compute_trend(name, history) -> slope per time
- flood_risk(name, history, capacity) -> score 0..1
- forecast_level(name, history, minutes) -> simple linear forecast
"""
from datetime import datetime
import math

def compute_trend(name, series):
    # series: list of (ts, level, meta) or (ts, level)
    # compute simple slope (units per second) using last N points
    pts = series[-10:]
    if not pts or len(pts) < 2:
        return 0.0
    times = []
    vals = []
    for item in pts:
        if isinstance(item, tuple) and len(item) >= 2:
            ts = item[0]
            val = item[1]
        else:
            continue
        try:
            t = datetime.fromisoformat(ts) if isinstance(ts, str) else ts
            times.append(t.timestamp())
            vals.append(float(val))
        except Exception:
            continue
    if len(times) < 2:
        return 0.0
    # linear regression slope
    n = len(times)
    mean_t = sum(times)/n
    mean_v = sum(vals)/n
    num = sum((times[i]-mean_t)*(vals[i]-mean_v) for i in range(n))
    den = sum((times[i]-mean_t)**2 for i in range(n))
    if den == 0: return 0.0
    slope = num/den
    return slope

def forecast_level(name, series, seconds_ahead=3600):
    slope = compute_trend(name, series)
    if not series: return None
    last = series[-1]
    ts = last[0]
    lvl = last[1]
    try:
        t0 = datetime.fromisoformat(ts) if isinstance(ts, str) else ts
        return max(0.0, lvl + slope * seconds_ahead)
    except Exception:
        return lvl

def flood_risk(name, series, capacity):
    # combine current level and trend into a risk score
    if not series: return 0.0
    last = series[-1]
    lvl = last[1]
    slope = compute_trend(name, series)
    # normalized level
    norm = min(1.0, lvl / float(capacity) if capacity else 0.0)
    # if slope positive, increase risk
    slope_score = max(0.0, min(1.0, slope * 3600 / (capacity or 1.0)))
    score = min(1.0, norm + slope_score*0.5)
    return score
