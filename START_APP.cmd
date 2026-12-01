@echo off
cd /d "%~dp0"
py -3.12 -m streamlit run app.py --server.address 127.0.0.1 --server.port 8517 --server.headless true --server.fileWatcherType none --browser.gatherUsageStats false
pause
