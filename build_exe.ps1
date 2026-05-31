$ErrorActionPreference = "Stop"

python -m pip install pyinstaller
pyinstaller --onefile --windowed --name LANternChat app.py

Write-Host ""
Write-Host "Built dist\LANternChat.exe"
