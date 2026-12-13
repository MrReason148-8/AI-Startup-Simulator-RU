param(
    [Parameter(Mandatory = $true)][string]$Version,
    [switch]$Github,
    [string]$Notes = "",
    [string]$Payload = ""
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

if (-not $Payload) { $Payload = Join-Path $root 'dist\ru_patch' }
$payload = $Payload

if (-not (Test-Path $payload)) {
    Write-Host "Нет папки с патчем: $payload" -ForegroundColor Red
    Write-Host 'Сначала соберите патч:' -ForegroundColor Gray
    Write-Host '  python tools\full_patch.py'
    Write-Host '  python tools\build_dist.py'
    Write-Host '  python tools\build_scripts.py'
    exit 1
}

$zip = Join-Path $root "dist\AI_Startup_Simulator_RU.zip"
$distDir = Split-Path -Parent $zip
if (-not (Test-Path $distDir)) { New-Item -ItemType Directory -Path $distDir | Out-Null }
if (Test-Path $zip) { Remove-Item $zip -Force }

Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::CreateFromDirectory(
    $payload, $zip,
    [System.IO.Compression.CompressionLevel]::Optimal,
    $false)

$size = (Get-Item $zip).Length / 1MB
$hash = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower()
Write-Host ''
Write-Host ("  Собрано: {0}" -f $zip) -ForegroundColor Green
Write-Host ("  Размер:  {0:N1} МБ" -f $size) -ForegroundColor Gray
Write-Host ("  SHA-256: {0}" -f $hash) -ForegroundColor Gray
Write-Host ''

if (-not $Github) {
    Write-Host '  Дальше: загрузите архив в новый релиз на GitHub.' -ForegroundColor Gray
    Write-Host ("  gh release create v{0} `"{1}`" --title `"v{0}`" --notes `"...`"" -f $Version, $zip) -ForegroundColor DarkGray
    exit 0
}

$gh = Get-Command gh -ErrorAction SilentlyContinue
if (-not $gh) {
    Write-Host '  gh CLI не найден — загрузите архив через веб-интерфейс GitHub.' -ForegroundColor Yellow
    exit 1
}
if (-not $Notes) { $Notes = "Русская локализация AI Startup Simulator, версия $Version" }

& gh release create "v$Version" $zip --title "v$Version" --notes $Notes
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host '  Релиз опубликован.' -ForegroundColor Green
