# Build script for Disk2Fly portable executable
# Usage: .\build.ps1

Write-Host "Building Disk2Fly portable executable..." -ForegroundColor Cyan

# Clean previous build
Write-Host "Cleaning previous build..." -ForegroundColor Yellow
Remove-Item -Path "build" -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -Path "dist" -Recurse -Force -ErrorAction SilentlyContinue

# Build with PyInstaller
Write-Host "Building with PyInstaller..." -ForegroundColor Yellow
pyinstaller --clean Disk2Fly.spec

if ($LASTEXITCODE -eq 0) {
    Write-Host "Build successful!" -ForegroundColor Green
    
    # Copy README
    Copy-Item "README.txt" "dist\README.txt" -ErrorAction SilentlyContinue
    
    # Show size
    $size = (Get-Item "dist\Disk2Fly.exe").Length
    Write-Host "Executable size: $([math]::Round($size/1MB, 2)) MB" -ForegroundColor Green
    Write-Host "Output: dist\Disk2Fly.exe" -ForegroundColor Green
    
    # Create ZIP archive
    Write-Host "Creating portable ZIP archive..." -ForegroundColor Yellow
    Compress-Archive -Path "dist\*" -DestinationPath "Disk2Fly-portable.zip" -Force
    Write-Host "Archive created: Disk2Fly-portable.zip" -ForegroundColor Green
} else {
    Write-Host "Build failed!" -ForegroundColor Red
    exit 1
}
