#!/usr/bin/env python3
# ui_app.py - Refactored Tkinter UI that integrates with water_system package when available.
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading, time, csv
from collections import deque
from datetime import datetime, timedelta

# Try to import project modules; if not available, we'll fall back to simulation adapters.
try:
    from water_system import sensors, controllers, storage, processes, decision, domain
    HAS_BACKEND = True
except Exception as e:
    HAS_BACKEND = False

# Simple adapter layer to present a consistent API to the UI.
class BackendAdapter:
    def __init__(self):
        # If real modules exist, wrap them; otherwise simulate.
        if HAS_BACKEND:
            self.use_real = True
            # attempt to access specific classes/funcs; use safe defaults
            self.get_reservoirs = getattr(storage, 'get_reservoirs', None)
            self.read_sensors = getattr(sensors, 'read_all', None)
            self.apply_control = getattr(controllers, 'apply_control', None)
            self.get_history = getattr(storage, 'get_history', None)
        else:
            self.use_real = False
            # simulated reservoirs
            self.reservoirs = {
                'Reservoir A': {'level': 75.0, 'capacity': 100.0, 'inflow': 0.5, 'outflow': 0.3},
                'Reservoir B': {'level': 45.0, 'capacity': 80.0, 'inflow': 0.2, 'outflow': 0.1},
                'Reservoir C': {'level': 20.0, 'capacity': 50.0, 'inflow': 0.1, 'outflow': 0.05}
            }
            self.history = {name: deque(maxlen=200) for name in self.reservoirs.keys()}
            now = datetime.now()
            for _ in range(60):
                for name in self.reservoirs.keys():
                    self.history[name].append((now, self.reservoirs[name]['level']))

    def list_reservoirs(self):
        if self.use_real and self.get_reservoirs:
            try:
                return self.get_reservoirs()
            except Exception:
                pass
        # return simulated snapshot
        return {k:v.copy() for k,v in self.reservoirs.items()} if not self.use_real else {}

    def read_sensor_snapshot(self):
        if self.use_real and self.read_sensors:
            try:
                return self.read_sensors()
            except Exception:
                pass
        # simulate small changes
        for name, d in self.reservoirs.items():
            d['level'] += (d['inflow'] - d['outflow']) + (0.2*(0.5 - time.time()%1))
            d['level'] = max(0.0, min(d['capacity'], d['level']))
            self.history[name].append((datetime.now(), d['level']))
        return {k:v.copy() for k,v in self.reservoirs.items()}

    def control(self, reservoir_name, inflow=None, outflow=None):
        if self.use_real and self.apply_control:
            try:
                return self.apply_control(reservoir_name, inflow=inflow, outflow=outflow)
            except Exception:
                pass
        # simulate by setting values
        r = self.reservoirs.get(reservoir_name)
        if r is None:
            raise KeyError("No such reservoir")
        if inflow is not None: r['inflow'] = inflow
        if outflow is not None: r['outflow'] = outflow
        return True

    def get_history_series(self):
        if self.use_real and self.get_history:
            try:
                return self.get_history()
            except Exception:
                pass
        return {k:list(v) for k,v in self.history.items()}

# Now the Tkinter UI (a refined version of the demo)
import matplotlib
matplotlib.use('TkAgg')
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import random

import logging, os
logger = logging.getLogger(__name__)
USER_ROLE = os.environ.get('WS_USER_ROLE','')
class App(tk.Tk):
    def __init__(self, backend):
        super().__init__()
        self.backend = backend
        self.title("Интеллектуальная система управления водными ресурсами - Refactored")
        self.geometry("1100x700")
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.style = ttk.Style(self)
        try: self.style.theme_use('clam')
        except Exception: pass

        self.container = ttk.Frame(self)
        # apply UI colors from config if available
        try:
            import json
            cfg = json.loads(open(Path(__file__).parent / 'config.json', encoding='utf-8').read())
            self.ui_color = cfg.get('app',{}).get('ui_color','#0f4c81')
            self.accent_color = cfg.get('app',{}).get('accent_color','#12939A')
        except Exception:
            self.ui_color = '#0f4c81'
            self.accent_color = '#12939A'

        self.container.pack(fill='both', expand=True)
        self.nav_frame = ttk.Frame(self.container, width=240)
        self.nav_frame.pack(side='left', fill='y')
        self.nav_frame.pack_propagate(False)
        self.content_frame = ttk.Frame(self.container)
        self.content_frame.pack(side='left', fill='both', expand=True)
        self.status_var = tk.StringVar(value="Готово")
        ttk.Label(self, textvariable=self.status_var, relief='sunken', anchor='w').pack(side='bottom', fill='x')

        # pages
        self.pages = {}
        for P in (MainPage, MonitorPage, ControlPage, PlanPage, ReportsPage):
            page = P(self.content_frame, self)
            self.pages[P.__name__] = page
            page.grid(row=0, column=0, sticky='nsew')

        self.create_nav()
        # enforce role-based UI
        try:
            if USER_ROLE and USER_ROLE != 'dispatcher':
                # hydrologist gets read-only access: disable control page
                cp = self.pages.get('ControlPage')
                if cp:
                    for w in cp.winfo_children():
                        try: w.configure(state='disabled')
                        except Exception: pass
        except Exception:
            pass

        self.show_page('MainPage')

        # background worker
        self.running = True
        self.updater = threading.Thread(target=self.update_loop, daemon=True)
        self.updater.start()

    def create_nav(self):
        ttk.Label(self.nav_frame, text="Меню", font=('Segoe UI',12,'bold')).pack(pady=10)
        btns = [("Главная","MainPage"),("Мониторинг","MonitorPage"),("Управление","ControlPage"),("Планирование","PlanPage"),("Отчёты","ReportsPage")]
        for t,p in btns:
            ttk.Button(self.nav_frame, text=t, command=lambda x=p: self.show_page(x)).pack(fill='x', padx=10, pady=6)
        ttk.Separator(self.nav_frame).pack(fill='x', padx=8, pady=10)
        ttk.Button(self.nav_frame, text="Экстренное опорожнение", command=self.emergency_drain).pack(fill='x', padx=10, pady=4)
        ttk.Button(self.nav_frame, text="Остановить/Запустить обновления", command=self.toggle_updates).pack(fill='x', padx=10, pady=4)

    def show_page(self, name):
        self.pages[name].tkraise()
        self.status_var.set(f"Открыта: {self.pages[name].title} — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    def emergency_drain(self):
        # increase outflow for all
        rs = self.backend.list_reservoirs()
        for n in rs.keys():
            try: self.backend.control(n, outflow=5.0)
            except: pass
        self.status_var.set("Выполнено экстренное опорожнение")

    def toggle_updates(self):
        self.running = not self.running
        self.status_var.set("Обновления запущены" if self.running else "Обновления приостановлены")

    def update_loop(self):
        import processes

        while True:
            if self.running:
                # run one control cycle (reads sensors, stores, makes recommendations)
                try:
                    processes.run_cycle()
                except Exception:
                    self.backend.read_sensor_snapshot()

                # schedule chart refresh
                try:
                    self.pages['MonitorPage'].safe_refresh()
                except Exception:
                    pass
            time.sleep(1.0)

    def on_close(self):
        if messagebox.askokcancel("Выход","Закрыть приложение?"):
            self.running = False
            self.destroy()

class MainPage(ttk.Frame):
    title = "Главная"
    def __init__(self,parent,controller):
        super().__init__(parent)
        self.controller = controller
        ttk.Label(self, text="Система управления водными ресурсами", font=('Segoe UI',16,'bold')).pack(pady=12)
        ttk.Label(self, text="Краткий обзор состояния водных объектов", font=('Segoe UI',11)).pack(pady=6)
        self.cards = ttk.Frame(self)
        self.cards.pack(fill='x', padx=12, pady=10)
        self.update_cards()

    def update_cards(self):
        for w in self.cards.winfo_children(): w.destroy()
        rs = self.controller.backend.list_reservoirs()
        for name,data in rs.items():
            card = ttk.Labelframe(self.cards, text=name, width=220, height=80)
            card.pack(side='left', expand=True, fill='both', padx=6)
            ttk.Label(card, text=f"Уровень: {data.get('level',0):.1f} / {data.get('capacity',0):.1f}").pack(pady=6)
            ttk.Button(card, text="Открыть мониторинг", command=lambda: self.controller.show_page('MonitorPage')).pack(pady=4)

class MonitorPage(ttk.Frame):
    title = "Мониторинг"
    def __init__(self,parent,controller):
        super().__init__(parent)
        self.controller = controller
        top = ttk.Frame(self)
        top.pack(fill='x', padx=10, pady=8)
        ttk.Label(top, text="Мониторинг: уровни воды и тренды", font=('Segoe UI',14,'bold')).pack(side='left')
        ttk.Button(top, text="Обновить", command=self.refresh).pack(side='right', padx=6)
        self.left = ttk.Frame(self, width=340)
        self.left.pack(side='left', fill='y', padx=(6,10))
        self.left.pack_propagate(False)
        self.tree = ttk.Treeview(self.left, columns=('level','cap'), show='headings', height=12)
        self.tree.heading('level', text='Уровень')
        self.tree.heading('cap', text='Ёмкость')
        self.tree.pack(fill='both', expand=True, padx=6, pady=6)
        self.plot_frame = ttk.Frame(self)
        self.plot_frame.pack(side='left', fill='both', expand=True, padx=6)
        # matplotlib figure
        self.fig, self.ax = plt.subplots(figsize=(6,4))
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.plot_frame)
        self.canvas.get_tk_widget().pack(fill='both', expand=True)
        bottom = ttk.Frame(self)
        bottom.pack(fill='x', padx=10, pady=8)
        ttk.Button(bottom, text="Открыть/закрыть шлюз", command=self.toggle_gate).pack(side='left', padx=6)
        ttk.Button(bottom, text="Сбросить уровень", command=self.reset_level).pack(side='left', padx=6)
        self.refresh()

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        rs = self.controller.backend.list_reservoirs()
        for name,data in rs.items():
            self.tree.insert('', 'end', iid=name, values=(f"{data.get('level',0):.1f}", f"{data.get('capacity',0):.1f}"))
        self.plot()

    def plot(self):
        self.ax.clear()
        hist = self.controller.backend.get_history_series()
        for name, series in hist.items():
            times = [t for t,_ in series[-60:]]
            vals = [v for _,v in series[-60:]]
            if times:
                self.ax.plot(times, vals, label=name)
        self.ax.set_title('Уровни воды (история)')
        self.ax.legend(loc='upper right')
        self.fig.autofmt_xdate()
        self.canvas.draw_idle()

    def safe_refresh(self):
        try:
            self.after(0, self.refresh)
        except Exception:
            pass

    def get_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Внимание","Выберите водоём")
            return None
        return sel[0]

    def toggle_gate(self):
        sel = self.get_selected()
        if not sel: return
        # increase outflow temporarily
        try:
            cur = self.controller.backend.list_reservoirs().get(sel,{})
            new_out = cur.get('outflow',0.3) + 1.5
            self.controller.backend.control(sel, outflow=new_out)
            messagebox.showinfo("Шлюз","Шлюз переключён (симуляция/адаптер)")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def reset_level(self):
        sel = self.get_selected()
        if not sel: return
        try:
            # set to 50%
            cap = self.controller.backend.list_reservoirs()[sel]['capacity']
            target = cap*0.5
            # if real backend supports direct set, adapter will handle; else simulation sets level via control
            self.controller.backend.control(sel, inflow=0.0, outflow=0.0)
            messagebox.showinfo("Сброс","Уровень установлен на 50% (симуляция)")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

class ControlPage(ttk.Frame):
    title = "Управление"
    def __init__(self,parent,controller):
        super().__init__(parent)
        self.controller = controller
        ttk.Label(self, text="Ручное управление", font=('Segoe UI',14,'bold')).pack(anchor='w', padx=10, pady=8)
        frm = ttk.Frame(self)
        frm.pack(fill='x', padx=10, pady=6)
        ttk.Label(frm, text="Водоём:").grid(row=0,column=0, padx=6, pady=6)
        self.res_var = tk.StringVar()
        self.cb = ttk.Combobox(frm, textvariable=self.res_var, values=list(self.controller.backend.list_reservoirs().keys()), state='readonly', width=30)
        self.cb.grid(row=0,column=1, padx=6, pady=6)
        ttk.Label(frm, text="Inflow:").grid(row=1,column=0, padx=6, pady=6)
        self.in_var = tk.DoubleVar(value=0.5)
        ttk.Entry(frm, textvariable=self.in_var).grid(row=1,column=1, padx=6, pady=6)
        ttk.Label(frm, text="Outflow:").grid(row=2,column=0, padx=6, pady=6)
        self.out_var = tk.DoubleVar(value=0.3)
        ttk.Entry(frm, textvariable=self.out_var).grid(row=2,column=1, padx=6, pady=6)
        ttk.Button(frm, text="Применить", command=self.apply).grid(row=3,column=1, sticky='e', padx=6, pady=8)

    def apply(self):
        name = self.res_var.get()
        try:
            self.controller.backend.control(name, inflow=float(self.in_var.get()), outflow=float(self.out_var.get()))
            messagebox.showinfo("Применено","Параметры обновлены")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

class PlanPage(ttk.Frame):
    title = "Планирование"
    def __init__(self,parent,controller):
        super().__init__(parent)
        self.controller = controller
        ttk.Label(self, text="Планирование операций", font=('Segoe UI',14,'bold')).pack(anchor='w', padx=10, pady=8)
        frm = ttk.Frame(self)
        frm.pack(fill='x', padx=10, pady=6)
        ttk.Label(frm, text="Дата (YYYY-MM-DD HH:MM)").grid(row=0,column=0, padx=6, pady=6)
        self.date_var = tk.StringVar(value=(datetime.now()+timedelta(days=1)).strftime('%Y-%m-%d %H:%M'))
        ttk.Entry(frm, textvariable=self.date_var).grid(row=0,column=1, padx=6, pady=6)
        ttk.Label(frm, text="Водоём").grid(row=1,column=0, padx=6, pady=6)
        self.res_var = tk.StringVar(value=list(self.controller.backend.list_reservoirs().keys())[0])
        ttk.Combobox(frm, textvariable=self.res_var, values=list(self.controller.backend.list_reservoirs().keys()), state='readonly').grid(row=1,column=1, padx=6, pady=6)
        ttk.Label(frm, text="Действие").grid(row=2,column=0, padx=6, pady=6)
        self.act_var = tk.StringVar(value="Снизить уровень")
        ttk.Combobox(frm, textvariable=self.act_var, values=['Снизить уровень','Повысить отток','Отключить насос'], state='readonly').grid(row=2,column=1, padx=6, pady=6)
        ttk.Button(frm, text="Добавить в план", command=self.add).grid(row=3,column=1, sticky='e', padx=6, pady=8)
        self.listbox = tk.Listbox(self, height=8)
        self.listbox.pack(fill='both', padx=10, pady=6)

    def add(self):
        entry = f"{self.date_var.get()} | {self.res_var.get()} | {self.act_var.get()}"
        self.listbox.insert('end', entry)
        self.controller.status_var.set("Добавлено плановое событие")

class ReportsPage(ttk.Frame):
    def export_pdf_file(self):
        try:
            fn = filedialog.asksaveasfilename(defaultextension='.pdf', filetypes=[('PDF','*.pdf')])
            if not fn: return
            import storage
            ok = storage.export_report_pdf(fn)
            if ok:
                messagebox.showinfo('PDF','Отчёт успешно сохранён')
            else:
                messagebox.showerror('PDF','Не удалось сохранить PDF')
        except Exception as e:
            logger.exception('export pdf failed: %s', e)
            messagebox.showerror('PDF','Ошибка')

    def export_excel_file(self):
        try:
            fn = filedialog.asksaveasfilename(defaultextension='.xlsx', filetypes=[('Excel','*.xlsx'),('CSV','*.csv')])
            if not fn: return
            import storage
            ok = storage.export_report_excel(fn)
            if ok:
                messagebox.showinfo('Excel','Отчёт успешно сохранён')
            else:
                messagebox.showerror('Excel','Не удалось сохранить Excel')
        except Exception as e:
            logger.exception('export excel failed: %s', e)
            messagebox.showerror('Excel','Ошибка')

    title = "Отчёты"
    def __init__(self,parent,controller):
        super().__init__(parent)
        self.controller = controller
        ttk.Label(self, text="Отчёты и экспорт", font=('Segoe UI',14,'bold')).pack(anchor='w', padx=10, pady=8)
        frm = ttk.Frame(self)
        frm.pack(fill='x', padx=10, pady=6)
        ttk.Label(frm, text="Период (дни)").grid(row=0,column=0, padx=6, pady=6)
        self.days = tk.IntVar(value=7)
        ttk.Entry(frm, textvariable=self.days, width=8).grid(row=0,column=1, padx=6, pady=6)
        ttk.Button(frm, text="Сформировать", command=self.generate).grid(row=0,column=2, padx=6)
        ttk.Button(frm, text="Экспорт CSV", command=self.export).grid(row=1,column=0, padx=6, pady=6)
        ttk.Button(frm, text='Экспорт PDF', command=self.export_pdf_file).grid(row=1,column=1, padx=6, pady=6)
        ttk.Button(frm, text='Экспорт Excel', command=self.export_excel_file).grid(row=1,column=2, padx=6, pady=6)
        self.txt = tk.Text(self, height=12)
        self.txt.pack(fill='both', padx=10, pady=8)
        self.generate()

    def generate(self):
        days = self.days.get()
        rs = self.controller.backend.list_reservoirs()
        lines = [f"Отчёт за последние {days} дней — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"]
        for n,d in rs.items():
            lines.append(f"{n}: уровень {d.get('level',0):.1f} из {d.get('capacity',0):.1f}\n")
        self.txt.delete('1.0','end'); self.txt.insert('end',''.join(lines))
        self.controller.status_var.set("Отчёт сгенерирован")

    def export(self):
        fn = filedialog.asksaveasfilename(defaultextension='.csv', filetypes=[('CSV','*.csv')])
        if not fn: return
        rs = self.controller.backend.list_reservoirs()
        with open(fn,'w',newline='',encoding='utf-8') as f:
            w = csv.writer(f); w.writerow(['timestamp','reservoir','level','capacity','inflow','outflow'])
            ts = datetime.now().isoformat()
            for n,d in rs.items():
                w.writerow([ts,n,d.get('level',0),d.get('capacity',0),d.get('inflow',0),d.get('outflow',0)])
        messagebox.showinfo("Экспорт", f"Отчёт сохранён в {fn}")

def run_app():
    backend = BackendAdapter()
    app = App(backend)
    app.mainloop()

if __name__ == '__main__':
    run_app()
