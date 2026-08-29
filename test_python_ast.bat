@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe -m pytest tests/test_python_parser.py -v --tb=short
