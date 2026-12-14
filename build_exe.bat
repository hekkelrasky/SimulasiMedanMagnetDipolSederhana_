@echo off
python -m pip install -r requirements-desktop.txt
python -m PyInstaller --onefile --windowed --name EarthMagneticFieldAnalyzer --hidden-import pyIGRF14 --hidden-import pyIGRF --collect-data pyIGRF14 GUI.py
echo.
echo Selesai. Aplikasi ada di: dist\EarthMagneticFieldAnalyzer.exe
pause
