@echo off
REM Skrypt do generowania cache masek kolizji dla gry Drift4PE
REM Można uruchomić przed grą żeby przyspieszyć ładowanie

echo ===========================================
echo   Generator Cache Masek Kolizji - Drift4PE
echo ===========================================
echo.

cd /d "%~dp0"

echo Uruchamianie generatora cache...
echo.

python generate_collision_cache.py

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ===========================================
    echo   Cache zostal wygenerowany pomyslnie!
    echo   Gra bedzie teraz uruchamiac się szybciej
    echo ===========================================
) else (
    echo.
    echo ===========================================
    echo   Wystapil bład podczas generowania cache
    echo ===========================================
)

echo.
echo Nacisnij dowolny klawisz aby zamknąć...
pause >nul
