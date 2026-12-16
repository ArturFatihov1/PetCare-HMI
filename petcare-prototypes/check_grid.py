# -*- coding: utf-8 -*-
"""Проверка прототипов главной страницы по строгой сетке.

Скрипт оставлен как короткая точка входа: подробная проверка лежит
в audit/grid_audit.py и проверяет не только края карточек, но и
вертикальный ритм 8 px. Здесь запускаются только три прототипа
главной страницы.

Запуск: python check_grid.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cmd = [sys.executable, str(ROOT / "audit" / "grid_audit.py"), "--pages=p1,p2,p3"]
    raise SystemExit(subprocess.call(cmd))
