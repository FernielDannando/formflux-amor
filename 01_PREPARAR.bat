@echo off
setlocal
cd /d "%~dp0"
echo Preparando FormFlux en un entorno aislado de Python 3.12...
where uv >nul 2>&1
if not errorlevel 1 goto useuv
where py >nul 2>&1
if errorlevel 1 goto missing
py -3.12 -I -m venv .venv
if errorlevel 1 goto missing
set "PIP_CONFIG_FILE=NUL"
".venv\Scripts\python.exe" -I -m pip --isolated install --disable-pip-version-check --index-url https://pypi.org/simple --only-binary=:all: --require-hashes -r requirements-windows.lock
if errorlevel 1 goto failed
goto done
:useuv
set "UV_INDEX="
set "UV_EXTRA_INDEX_URL="
set "UV_INDEX_URL="
set "UV_FIND_LINKS="
uv --no-config venv --python 3.12 .venv
if errorlevel 1 goto failed
uv --no-config pip install --python ".venv\Scripts\python.exe" --default-index https://pypi.org/simple --only-binary=:all: --require-hashes -r requirements-windows.lock
if errorlevel 1 goto failed
:done
echo Listo. Ejecuta 02_ABRIR.bat.
pause
exit /b 0
:missing
echo Instala Python 3.12 de 64 bits desde https://www.python.org/downloads/ o uv desde https://docs.astral.sh/uv/getting-started/installation/
echo Despues vuelve a abrir este archivo.
pause
exit /b 1
:failed
echo La instalacion no termino. No ejecutes el render hasta que termine correctamente.
pause
exit /b 1
