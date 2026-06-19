# PowerShell wrapper script to run the Google Drive Uploader
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $ScriptDir

Write-Host "Starting upload to Google Drive..." -ForegroundColor Cyan
& ".\.venv\Scripts\python.exe" upload.py "Joydipta_Chakraborty_CDO.pdf"
Write-Host "Press any key to exit..." -ForegroundColor Yellow
$null = [System.Console]::ReadKey($true)
