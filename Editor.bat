@echo off

call config.bat

if not defined PythonPath (set PythonPath=python)

set EditorPath="./Editor.py"

%PythonPath% %EditorPath% %*