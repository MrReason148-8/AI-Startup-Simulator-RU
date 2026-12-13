"""Write installer scripts (PowerShell + bat) and README into dist/ru_patch."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'dist', 'ru_patch')
os.makedirs(OUT, exist_ok=True)

INSTALL_PS1 = r'''# Evil Corp. — русская локализация AI Startup Simulator
param(
    [switch]$Undo,
    [switch]$Quiet,
    [string]$GamePath,
    [switch]$NoAutoDetect
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$dataDir = Join-Path $root 'data'
$manifest = Get-Content (Join-Path $dataDir 'manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json

$GOLD = 'DarkYellow'
$RED = 'Red'
$DIM = 'DarkGray'
$GOOD = 'Green'
$BAD = 'Red'

function Banner {
    Write-Host ''
    Write-Host '  ==============================================================' -ForegroundColor $GOLD
    Write-Host '    E V I L   C O R P .' -ForegroundColor $RED
    Write-Host '    русская локализация AI Startup Simulator        v1.0' -ForegroundColor Gray
    Write-Host '  ==============================================================' -ForegroundColor $GOLD
    Write-Host ''
}

function Step([int]$n, [int]$total, [string]$text) {
    Write-Host ''
    Write-Host ("  [{0}/{1}] " -f $n, $total) -ForegroundColor $GOLD -NoNewline
    Write-Host $text -ForegroundColor White
}

function Detail([string]$text) {
    Write-Host ("        {0}" -f $text) -ForegroundColor $DIM
}

function Good([string]$text) {
    Write-Host ("        {0}" -f $text) -ForegroundColor $GOOD
}

function Bad([string]$text) {
    Write-Host ("        {0}" -f $text) -ForegroundColor $BAD
}

function Pause-Exit([int]$code) {
    if (-not $Quiet) { Write-Host ''; Read-Host '  Нажмите Enter для выхода' | Out-Null }
    exit $code
}

function Get-CommonDirs {
    $libs = @()
    $vdf = 'C:\Program Files (x86)\Steam\steamapps\libraryfolders.vdf'
    if (Test-Path $vdf) {
        $txt = Get-Content $vdf -Raw
        foreach ($m in [regex]::Matches($txt, '"path"\s*"([^"]+)"')) {
            $libs += $m.Groups[1].Value.Replace('\\\\', '\')
        }
    }
    $libs += @('C:\Program Files (x86)\Steam', 'C:\Program Files\Steam')
    $common = @()
    foreach ($lib in $libs) { $common += (Join-Path $lib 'steamapps\common') }
    return $common
}

function Resolve-GamePath([string]$p) {
    if (-not $p) { return $null }
    $p = $p.Trim().Trim('"').Trim("'")
    if (-not $p) { return $null }
    if (Test-Path -LiteralPath $p -PathType Leaf) {
        if ($p -like '*.exe') { $p = Split-Path -Parent $p } else { return $null }
    }
    if (-not (Test-Path -LiteralPath $p)) { return $null }
    $item = Get-Item -LiteralPath $p
    if ($item.Name -like '*_Data') { $p = Split-Path -Parent $p }
    $direct = Join-Path $p 'AI Startup Simulator_Data\resources.assets'
    if (Test-Path -LiteralPath $direct) { return $direct }
    foreach ($sub in Get-ChildItem -LiteralPath $p -Directory -Filter '*_Data' -ErrorAction SilentlyContinue) {
        $cand = Join-Path $sub.FullName 'resources.assets'
        if (Test-Path -LiteralPath $cand) { return $cand }
    }
    return $null
}

function Find-Game {
    foreach ($common in Get-CommonDirs) {
        if (-not (Test-Path $common)) { continue }
        foreach ($d in Get-ChildItem $common -Directory -ErrorAction SilentlyContinue) {
            if ($d.Name -notlike 'AI Startup Simulator*') { continue }
            foreach ($sub in Get-ChildItem $d.FullName -Directory -Filter '*_Data' -ErrorAction SilentlyContinue) {
                $cand = Join-Path $sub.FullName 'resources.assets'
                if (Test-Path $cand) { return $cand }
            }
        }
    }
    return $null
}

function Ask-GamePath {
    Write-Host ''
    Write-Host '  Игра не найдена автоматически.' -ForegroundColor $GOLD
    Write-Host '  Перетащите папку игры в это окно или вставьте путь.' -ForegroundColor Gray
    Write-Host '  Например: C:\Games\AI Startup Simulator' -ForegroundColor $DIM
    for ($i = 1; $i -le 3; $i++) {
        Write-Host ''
        Write-Host '  Путь: ' -ForegroundColor $GOLD -NoNewline
        $typed = Read-Host
        $resolved = Resolve-GamePath $typed
        if ($resolved) { return $resolved }
        Write-Host '  В этой папке нет папки *_Data\resources.assets.' -ForegroundColor $BAD
        if ($i -lt 3) { Write-Host '  Попробуйте ещё раз.' -ForegroundColor Gray }
    }
    return $null
}

Banner

# --- 1. поиск игры ---------------------------------------------------------
Step 1 4 'Поиск игры'
$target = $null
if ($GamePath) { $target = Resolve-GamePath $GamePath }
if (-not $target -and -not $NoAutoDetect) { $target = Find-Game }

if ($target) {
    Good 'найдена'
    Detail $target
} else {
    Write-Host '        в библиотеках Steam не найдена' -ForegroundColor $GOLD
    if ($Quiet) { Pause-Exit 1 }
    $target = Ask-GamePath
    if (-not $target) {
        Bad 'не удалось определить папку игры'
        Detail 'проверьте, что игра установлена, и запустите установщик снова'
        Pause-Exit 1
    }
    Good 'принято'
    Detail $target
}

# --- закрытая игра ---------------------------------------------------------
foreach ($n in @('AI Startup Simulator', 'AI Startup Simulator Demo')) {
    if (Get-Process -Name $n -ErrorAction SilentlyContinue) {
        Write-Host ''
        Write-Host '  Игра запущена — закройте её и запустите установщик снова.' -ForegroundColor $BAD
        Pause-Exit 1
    }
}

# --- 2. проверка версии ----------------------------------------------------
Step 2 4 'Проверка версии игры'
$size = (Get-Item -LiteralPath $target).Length
if ($size -ne [int64]$manifest.size) {
    Bad 'версия не совпадает'
    Detail ("ожидалось {0:N0} байт, получено {1:N0}" -f [int64]$manifest.size, $size)
    Write-Host ''
    Write-Host '  Похоже, игра обновилась — нужен патч под новую сборку.' -ForegroundColor $GOLD
    Write-Host '  Сообщите об этом в комментариях к руководству.' -ForegroundColor Gray
    Pause-Exit 2
}
Detail ("размер совпадает: {0:N0} байт" -f $size)

$canWrite = $true
try {
    $probe = [System.IO.File]::Open($target, 'Open', 'Write', 'Read')
    $probe.Close()
} catch {
    $canWrite = $false
}
if (-not $canWrite) {
    Write-Host ''
    Write-Host '  Нужны права администратора — запрашиваю...' -ForegroundColor $GOLD
    $argLine = '-NoProfile -ExecutionPolicy Bypass -File "' + $PSCommandPath + '"'
    if ($Undo) { $argLine += ' -Undo' }
    if ($GamePath) { $argLine += ' -GamePath "' + $GamePath + '"' }
    try {
        Start-Process powershell -Verb RunAs -ArgumentList $argLine | Out-Null
    } catch {
        Write-Host '  Запрос прав отменён.' -ForegroundColor $BAD
    }
    exit 0
}

Detail 'сверяю контрольную сумму (до минуты)...'
$hash = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLower()

if (-not $Undo -and $hash -eq $manifest.sha_patched) {
    Good 'перевод уже установлен'
    Detail 'делать нечего'
    Pause-Exit 0
}
if ($Undo -and $hash -eq $manifest.sha_original) {
    Good 'оригинал на месте'
    Detail 'откатывать нечего'
    Pause-Exit 0
}

$expected = if ($Undo) { $manifest.sha_patched } else { $manifest.sha_original }
if ($hash -ne $expected) {
    Bad 'контрольная сумма не совпала'
    Detail 'игра обновлена или изменена сторонним патчем'
    Write-Host ''
    Write-Host '  Нужен свежий патч под текущую сборку.' -ForegroundColor $GOLD
    Pause-Exit 2
}
Good ("OK, build {0}" -f $manifest.buildid)

# --- 3. применение ---------------------------------------------------------
$segments = @($manifest.segments)
$verb = if ($Undo) { 'Откат перевода' } else { 'Установка перевода' }
Step 3 4 $verb
Detail ("участков: {0}" -f $segments.Count)
$binName = if ($Undo) { 'undo.bin' } else { 'patch.bin' }
$bytes = [System.IO.File]::ReadAllBytes((Join-Path $dataDir $binName))

$fs = [System.IO.File]::Open($target, 'Open', 'Write', 'Read')
try {
    $i = 0
    foreach ($s in $segments) {
        $fs.Seek([int64]$s.offset, [System.IO.SeekOrigin]::Begin) | Out-Null
        $fs.Write($bytes, [int]$s.part, [int]$s.length)
        $i++
        if ($i % 25 -eq 0 -and -not $Quiet) {
            Write-Host ("        {0} из {1}" -f $i, $segments.Count) -ForegroundColor $DIM
        }
    }
} finally {
    $fs.Close()
}

# --- 4. проверка -----------------------------------------------------------
Step 4 4 'Проверка результата'
$hash2 = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLower()
$want = if ($Undo) { $manifest.sha_original } else { $manifest.sha_patched }
if ($hash2 -ne $want) {
    Bad 'файл не совпал с ожидаемым'
    Detail 'в Steam: Свойства → Установленные файлы → Проверить целостность'
    Pause-Exit 3
}
Good 'OK'

Write-Host ''
Write-Host '  ==============================================================' -ForegroundColor $GOLD
if ($Undo) {
    Write-Host '    Готово. Оригинальные файлы восстановлены.' -ForegroundColor $GOOD
} else {
    Write-Host '    Готово. Перевод установлен.' -ForegroundColor $GOOD
    Write-Host '    Запускайте игру через Steam.' -ForegroundColor Gray
    Write-Host '    Язык: Настройки → Геймплей → Язык → Русский' -ForegroundColor $DIM
}
Write-Host '  ==============================================================' -ForegroundColor $GOLD
Pause-Exit 0
'''

INSTALL_BAT = '''@echo off
chcp 65001 >nul
title Evil Corp. - russkaya lokalizatsiya AI Startup Simulator
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
'''

RESTORE_BAT = '''@echo off
chcp 65001 >nul
title Evil Corp. - vosstanovlenie originala AI Startup Simulator
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" -Undo
'''

README = '''Evil Corp. — русская локализация AI Startup Simulator
=====================================================

Ручной перевод вместо встроенного машинного: 8308 строк — интерфейс,
обучение, задания, почта, магазин, исследования.

В архиве только установщик и данные патча. Файлов игры внутри нет.


УСТАНОВКА
---------
1. Закройте игру.
2. Распакуйте архив в любую папку.
3. Запустите "Установить.bat" и дождитесь надписи "Готово".
4. Запустите игру через Steam.
   Если язык не переключился: Настройки -> Геймплей -> Язык -> Русский.

Если игра установлена не в Steam-библиотеку, установщик не найдёт её сам
и попросит указать папку — можно просто перетащить папку игры в окно.


УДАЛЕНИЕ
--------
1. Закройте игру.
2. Запустите "Восстановить оригинал.bat".
3. Либо в Steam: Свойства -> Установленные файлы ->
   Проверить целостность файлов игры.


ВАЖНО
-----
* Патч меняет один файл: AI Startup Simulator_Data\\resources.assets.
* В архиве лежат и прямые, и обратные данные, поэтому откат занимает
  около полуминуты и ничего не скачивает.
* Сохранения и достижения не затрагиваются.
* После обновления игры патч слетает: Steam вернёт оригинал. Запустите
  установщик снова (когда выйдет версия патча под новую сборку).
* Если установщик пишет, что версия игры не совпадает — игра обновилась,
  нужен свежий патч.


ТРЕБОВАНИЯ
----------
Windows 10/11, Steam-версия игры. Python, .NET и что-либо ещё не нужны.
'''


def write(path, text, bom=False):
    data = text.encode('utf-8')
    if bom:
        data = b'\xef\xbb\xbf' + data
    with open(path, 'wb') as f:
        f.write(data)


write(os.path.join(OUT, 'install.ps1'), INSTALL_PS1, bom=True)
write(os.path.join(OUT, 'Установить.bat'), INSTALL_BAT)
write(os.path.join(OUT, 'Восстановить оригинал.bat'), RESTORE_BAT)
write(os.path.join(OUT, 'Прочитай меня.txt'), README, bom=True)
print('scripts written to', OUT)
