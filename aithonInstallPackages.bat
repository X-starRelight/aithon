@echo off

call config.bat

if not defined PythonPath (set PythonPath=python)

set aithonInstallPackagesPath="./aithonInstallPackages.py"

%PythonPath% %aithonInstallPackagesPath% %*