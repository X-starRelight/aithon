@echo off

call config.bat

if not defined PythonPath (set PythonPath=python)

set AIIPath="./aiip.py"

%PythonPath% %AIIPPath% %*