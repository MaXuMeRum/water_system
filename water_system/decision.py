"""
decision.py - simple decision support.
Exposes:
- recommend_actions(history, thresholds) -> list of recommendations
"""
import analysis, storage

DEFAULTS = {'high_level_pct':0.9, 'low_level_pct':0.2}

def recommend_actions(thresholds=None):
    thr = dict(DEFAULTS)
    if thresholds: thr.update(thresholds)
    recs = []
    hist = storage.get_history()
    for name, series in hist.items():
        if not series: continue
        # series items: (ts, level, meta)
        last = series[-1]
        level = last[1]
        cap = last[2].get('capacity') or 1.0
        pct = level / cap
        if pct >= thr['high_level_pct']:
            recs.append({'name':name,'action':'increase_outflow','reason':f'level {pct*100:.1f}% >= {thr["high_level_pct"]*100:.0f}%' })
        elif pct <= thr['low_level_pct']:
            recs.append({'name':name,'action':'decrease_outflow','reason':f'level {pct*100:.1f}% <= {thr["low_level_pct"]*100:.0f}%' })
    return recs
