#!/usr/bin/env python3
# main.py - launcher with logging and optional login
import logging, json, os, sys
from pathlib import Path
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("water_system_app")
_cfg = {}
_cfg_path = Path(__file__).parent / 'config.json'
if _cfg_path.exists():
    try:
        _cfg = json.loads(_cfg_path.read_text(encoding='utf-8'))
    except Exception:
        _cfg = {}
# Simple login dialog before launching UI
def prompt_login(users):
    # If running in non-interactive env, skip and return default role
    try:
        from tkinter import simpledialog, Tk, messagebox
        root = Tk()
        root.withdraw()
        user = simpledialog.askstring("Login","Введите имя пользователя (dispatcher/hydrologist):")
        if not user:
            return None
        pwd = simpledialog.askstring("Password","Введите пароль:", show='*')
        root.destroy()
        if users.get(user) == pwd:
            return user
        else:
            try: 
                from tkinter import messagebox; root=Tk(); root.withdraw(); messagebox.showerror("Ошибка","Неверные учетные данные"); root.destroy()
            except Exception:
                pass
            return None
    except Exception:
        return None

LOGIN_DIALOG = True
user_role = None
if _cfg.get('users'):
    user = prompt_login(_cfg.get('users'))
    if user:
        user_role = user
    else:
        user_role = _cfg.get('app',{}).get('default_role')
else:
    user_role = _cfg.get('app',{}).get('default_role')
# Export user_role to environment for ui_app to read
os.environ['WS_USER_ROLE'] = user_role or ''
# end header

#!/usr/bin/env python3
# main.py - launcher for refactored UI. It will try to use original backend modules when possible.
from ui_app import run_app

if __name__ == '__main__':
    run_app()
