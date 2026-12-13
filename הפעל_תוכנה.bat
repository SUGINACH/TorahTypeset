@echo off
cd /d "C:\TorahTypeset"
D:\book_app\node\node.exe node ui-server.js
if errorlevel 1 pause