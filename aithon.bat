@echo off

call config.bat

if not defined PythonPath (set PythonPath=python)

set AithonPath="./aithon.py"

%PythonPath% %AithonPath% %*