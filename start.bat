@echo off
echo Starting OCR Service...
echo.

REM Check if virtual environment exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Start the service
echo.
echo Starting Flask development server...
echo Server will run on: http://localhost:5000
echo.
python run.py

pause