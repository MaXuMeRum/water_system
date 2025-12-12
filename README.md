# Intelligent Water Resources Management - ЛР №6 (Final)
Полный многомодульный проект демонстрационной интеллектуальной системы управления водными ресурсами.

Структура:
- water_system/ (пакет)
  - __init__.py
  - domain.py
  - sensors.py
  - actuators.py
  - controllers.py
  - storage.py
  - analysis.py
  - decision.py
  - users.py
  - processes.py
  - views.py
  - app.py     # GUI entry wrappers
- main.py
- requirements.txt
- .gitignore

Запуск:
```bash
python main.py
```
GUI использует tkinter (входит в стандартную библиотеку).

Проект демонстрационный: устройства симулируются; данные сохраняются в папке data/.
