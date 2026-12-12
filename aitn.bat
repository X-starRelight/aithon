@echo off

call config.bat

if not defined PythonPath (set PythonPath=python)

set AitnPath="./aitn.py"

%PythonPath% %AitnPath% %*