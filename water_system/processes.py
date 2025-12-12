"""
processes.py - orchestrates decision -> control.
- run_cycle() reads sensors, stores snapshot, runs decision, applies controls.
This can be invoked periodically by the UI or by a scheduler.
"""
import sensors, storage, decision, controllers, time

def run_cycle():
    snap = sensors.read_all()
    storage.append_snapshot(snap)
    recs = decision.recommend_actions()
    for r in recs:
        name = r['name']
        if r['action'] == 'increase_outflow':
            controllers.apply_control(name, outflow=5.0)
        elif r['action'] == 'decrease_outflow':
            controllers.apply_control(name, outflow=0.1)
    return {'snapshot':snap, 'recommendations':recs}
