$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
  python -m venv .venv
}

& $Python -m pip install --upgrade pip
& $Python -m pip install -r requirements.txt pyinstaller

$BuildRoot = Join-Path $Root "build\desktop"
$ReleaseRoot = Join-Path $Root "release\ai-support-desktop"
$ZipPath = Join-Path $Root "dist\ai-support-windows-desktop.zip"

Remove-Item -Recurse -Force $BuildRoot -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force $ReleaseRoot -ErrorAction SilentlyContinue
Remove-Item -Force $ZipPath -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $BuildRoot, $ReleaseRoot, (Split-Path $ZipPath) | Out-Null

& $Python -m PyInstaller --noconfirm --clean --onefile `
  --name backend_server `
  --distpath $BuildRoot `
  --workpath (Join-Path $Root "build\pyinstaller-backend") `
  backend_server.py

& $Python -m PyInstaller --noconfirm --clean --onefile --windowed `
  --name "AI-Support" `
  --distpath $BuildRoot `
  --workpath (Join-Path $Root "build\pyinstaller-desktop") `
  --collect-all webview `
  desktop_app.py

Copy-Item (Join-Path $BuildRoot "AI-Support.exe") $ReleaseRoot
Copy-Item (Join-Path $BuildRoot "backend_server.exe") $ReleaseRoot
Copy-Item -Recurse "data" $ReleaseRoot
Copy-Item -Recurse "docs" $ReleaseRoot
Copy-Item ".env.example" $ReleaseRoot
Get-ChildItem -Path $Root -File -Filter "*.md" | ForEach-Object {
  Copy-Item $_.FullName $ReleaseRoot
}
Remove-Item -Force (Join-Path $ReleaseRoot ".env") -ErrorAction SilentlyContinue

Compress-Archive -Path (Join-Path $ReleaseRoot "*") -DestinationPath $ZipPath -Force

Write-Host "Desktop app package created:"
Write-Host $ZipPath
