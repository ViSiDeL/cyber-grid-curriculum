if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python -m pip install -q zensical==0.1.7
.\.venv\Scripts\python build_pages.py
.\.venv\Scripts\zensical serve
