# Build the Linux standalone executable from Windows using Docker Desktop.
#
#   1. Install Docker Desktop and make sure it is running.
#   2. In PowerShell:  ./build_in_docker.ps1
#   3. Result:         dist/outlook-mail-bot   (ship this single file)
#
$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot

$image     = 'outlook-mail-bot-build'
$container = 'omb-extract'

# Verify Docker is available.
try { docker version --format '{{.Server.Version}}' | Out-Null }
catch { Write-Error "Docker is not running. Start Docker Desktop and try again."; exit 1 }

Write-Host "Building Linux binary inside Docker (first run downloads Ubuntu ~ a few minutes)..."
docker build -f Dockerfile.build -t $image .
if ($LASTEXITCODE -ne 0) { Write-Error "Docker build failed."; exit 1 }

# Copy the built binary out of the image onto the Windows host.
docker rm -f $container 2>$null | Out-Null
docker create --name $container $image | Out-Null
New-Item -ItemType Directory -Force -Path dist | Out-Null
docker cp "${container}:/app/dist/outlook-mail-bot" "dist/outlook-mail-bot"
docker rm $container | Out-Null

Write-Host ""
Write-Host "Done. Linux executable: dist\outlook-mail-bot"
Write-Host "Send that one file to Ubuntu users. They run it with:"
Write-Host "    chmod +x outlook-mail-bot && ./outlook-mail-bot"
