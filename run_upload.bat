@echo off
rem Batch wrapper script to run the Google Drive Uploader
cd /d "%~dp0"
echo Starting upload to Google Drive...
".venv\Scripts\python.exe" upload.py "Joydipta_Chakraborty_CDO.pdf"
pause
