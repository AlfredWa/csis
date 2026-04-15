@echo off
title CSIS Article Scraper Auto-Runner

echo ==========================================
echo CSIS Scraper - Auto VENV Setup ^& Run
echo ==========================================

rem Change to the directory where this batch file is located
cd /d "%~dp0"

rem Check if the virtual environment folder exists
if not exist "venv\Scripts\activate" (
    echo [INFO] Virtual environment not found. Creating a new one...
    python -m venv venv
    echo [INFO] Virtual environment created successfully.
    
    echo [INFO] Activating virtual environment...
    call venv\Scripts\activate
    
    echo [INFO] Installing required packages...
    if exist "requirements.txt" (
        pip install -r requirements.txt
        echo [INFO] Packages installed successfully.
    ) else (
        echo [WARN] requirements.txt not found. Skipping installation.
    )
) else (
    echo [INFO] Existing virtual environment found. Activating...
    call venv\Scripts\activate
)

echo.
echo ==========================================
echo Starting Python script (csis.py)...
echo ==========================================
echo.

python csis.py

echo.
echo ==========================================
echo Task Completed. Check the "input" folder.
echo ==========================================

rem Deactivate the virtual environment
deactivate
pause