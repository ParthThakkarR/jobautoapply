@echo off
title ApplyPilot
cd /d "%~dp0"

echo ========================================
echo  ApplyPilot - Job Application Pipeline
echo ========================================
echo.

:: Check Python venv
if not exist "venv\Scripts\activate.bat" (
    echo [ERROR] Python venv not found. Run: python -m venv venv
    pause
    exit /b 1
)

:: Check frontend dependencies
set DASHBOARD_DIR=frontend\web_dashboard
if not exist "%DASHBOARD_DIR%\node_modules" (
    echo [INFO] Installing frontend dependencies...
    pushd "%DASHBOARD_DIR%"
    call npm install
    if %errorlevel% neq 0 (
        echo [ERROR] npm install failed
        pause
        exit /b 1
    )
    popd
)

:: Start backend (from backend/ so pyproject.toml is found)
echo [BACKEND] Starting API server on http://localhost:8000...
start "ApplyPilot-Backend" cmd /c "cd /d backend && ..\venv\Scripts\python -m uvicorn placementflow.main:app --host 0.0.0.0 --port 8000 --reload"

:: Wait a moment
timeout /t 3 /nobreak >nul

:: Start frontend
echo [FRONTEND] Starting web dashboard on http://localhost:5173...
start "ApplyPilot-Frontend" cmd /c "cd /d %DASHBOARD_DIR% && npm run dev"

echo.
echo ========================================
echo  Backend:  http://localhost:8000
echo  Dashboard: http://localhost:5173
echo  API docs: http://localhost:8000/docs
echo ========================================
echo.
echo Close this window to stop both servers.
