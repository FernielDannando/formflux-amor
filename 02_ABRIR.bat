@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Ejecuta primero 01_PREPARAR.bat.
    pause
    exit /b 1
)
echo Elige una figura:
echo 1. Rosa
echo 2. Mariposa
echo 3. Reloj
echo 4. Cerezo
echo 5. Astronauta
echo 6. Ramo de rosas
choice /c 123456 /n /m "Figura: "
if errorlevel 7 exit /b 1
if not errorlevel 1 exit /b 1
if errorlevel 6 (set "EPISODE=bouquet") else if errorlevel 5 (set "EPISODE=astronaut") else if errorlevel 4 (set "EPISODE=cherry") else if errorlevel 3 (set "EPISODE=watch") else if errorlevel 2 (set "EPISODE=butterfly") else (set "EPISODE=rose")
echo.
echo 1. Vista previa (una imagen a los 9.5 segundos; recomendado)
echo 2. Video completo (15-20 segundos de animacion)
choice /c 12 /n /m "Modo: "
if errorlevel 3 exit /b 1
if not errorlevel 1 exit /b 1
if errorlevel 2 goto video
".venv\Scripts\python.exe" -E -s render.py "%EPISODE%" --still 9.5
goto result
:video
echo Renderizando. OpenGL usa la GPU; la codificacion H.264 usa hasta 4 hilos de CPU.
".venv\Scripts\python.exe" -E -s render.py "%EPISODE%"
:result
if errorlevel 1 (
    echo Ocurrio un error. Revisa el mensaje anterior. Necesitas OpenGL 4.1 o superior.
    pause
    exit /b 1
)
echo Resultado en la carpeta out.
pause
