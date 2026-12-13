@echo off
cd /d "%~dp0"
D:\book_app\node\node.exe ui-server.js
if errorlevel 1 pause