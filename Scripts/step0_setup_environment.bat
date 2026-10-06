@echo off
echo ========================================================
echo Installing Dependencies for Multi-Agent Evacuation Router
echo ========================================================
python -m pip install --upgrade pip
pip install -r ..\requirements.txt
echo.
echo ========================================================
echo Installation Complete! You can now run the scripts.
echo ========================================================
pause
