<#
.SYNOPSIS
  Hands your Star Citizen hauling contracts to the planner.

  A web page can't read the game folder itself, so this copies the few log lines the
  planner needs into log-data.js (next to index.html), opens the planner, and keeps that
  file current while you play. It only reads the game folder (and the telemetry files SC Profile
  Manager records in Documents\SC Telemetry, if there are any), and sends nothing anywhere.

.EXAMPLE
  .\scripts\watch_logs.ps1 -GameFolder "D:\Games\StarCitizen\LIVE"
#>
param(
  [string]$GameFolder,     # your ...\StarCitizen\LIVE folder, if it isn't found by itself
  [int]$Days = 3,          # how far back to read older logs in logbackups
  [int]$Seconds = 10,      # how often to look for new log lines
  [switch]$Once            # write log-data.js once and stop (no browser, no watching)
)
$ErrorActionPreference = 'Stop'

$app      = Split-Path -Parent $PSScriptRoot
$teleFolder = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'SC Telemetry'   # SC Profile Manager's recorder
$dataFile = Join-Path $app 'log-data.js'
$remember = Join-Path $app 'log-folder.txt'

# The only lines the planner reads.
$wanted = [regex]'<CLocalMissionPhaseMarker::CreateMarker>|Added notification "(Contract (Accepted|Complete|Failed)|New Objective: Deliver|Awarded )|<EndMission>|Projected Start Location is |releasing control token for'

function Test-GameFolder([string]$folder) {
  return [bool]$folder -and [System.IO.File]::Exists([System.IO.Path]::Combine($folder, 'Game.log'))
}

function Find-GameFolder {
  if (Test-Path -LiteralPath $remember) {
    $saved = [string](Get-Content -LiteralPath $remember -TotalCount 1)
    if (Test-GameFolder $saved) { return $saved }
  }
  $tails = 'Program Files\Roberts Space Industries\StarCitizen\LIVE',
           'Roberts Space Industries\StarCitizen\LIVE',
           'Games\Roberts Space Industries\StarCitizen\LIVE',
           'StarCitizen\LIVE',
           'Games\StarCitizen\LIVE'
  foreach ($drive in [System.IO.DriveInfo]::GetDrives()) {
    foreach ($tail in $tails) {
      $folder = [System.IO.Path]::Combine($drive.Name, $tail)
      if (Test-GameFolder $folder) { return $folder }
    }
  }
  return $null
}

# Reads the complete lines added to a log since byte $Offset.Value, even while the game has
# it open, and returns the ones the planner needs (account name and number removed).
function Read-Wanted([string]$Path, [ref]$Offset) {
  $share = [System.IO.FileShare]::ReadWrite -bor [System.IO.FileShare]::Delete
  $stream = [System.IO.File]::Open($Path, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, $share)
  try {
    $length = [int]($stream.Length - $Offset.Value)
    if ($length -le 0) { return }
    $bytes = New-Object byte[] $length
    [void]$stream.Seek($Offset.Value, [System.IO.SeekOrigin]::Begin)
    $read = 0
    while ($read -lt $length) {
      $n = $stream.Read($bytes, $read, $length - $read)
      if ($n -eq 0) { break }
      $read += $n
    }
  } finally {
    $stream.Dispose()
  }
  if ($read -eq 0) { return }
  $last = [System.Array]::LastIndexOf($bytes, [byte]10, $read - 1)
  if ($last -lt 0) { return }                       # a line still being written
  $Offset.Value = $Offset.Value + $last + 1
  foreach ($line in [System.Text.Encoding]::UTF8.GetString($bytes, 0, $last + 1).Split("`n")) {
    if ($wanted.IsMatch($line)) {
      $line.TrimEnd("`r") -replace 'Player\[[^\]]*\]', 'Player[]' -replace 'PlayerId\[\d+\]', 'PlayerId[]'
    }
  }
}

# The first bytes of a log hold its start time, which changes when the game starts a new one.
function Get-LogStart([string]$Path) {
  $share = [System.IO.FileShare]::ReadWrite -bor [System.IO.FileShare]::Delete
  $stream = [System.IO.File]::Open($Path, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, $share)
  try {
    $bytes = New-Object byte[] 64
    $n = $stream.Read($bytes, 0, 64)
    return [System.Text.Encoding]::UTF8.GetString($bytes, 0, $n)
  } finally {
    $stream.Dispose()
  }
}

function Get-OlderLogs {
  $folder = Join-Path $GameFolder 'logbackups'
  if (-not (Test-Path -LiteralPath $folder)) { return }
  $since = (Get-Date).AddDays(-$Days)
  Get-ChildItem -LiteralPath $folder -Filter '*.log' |
    Where-Object { $_.LastWriteTime -gt $since } |
    Sort-Object LastWriteTime |
    ForEach-Object {
      $offset = 0
      $lines = @(Read-Wanted $_.FullName ([ref]$offset))
      if ($lines.Count) { @{ name = $_.Name; text = ($lines -join "`n") } }
    }
}

# Telemetry files from the last few days, whole lines only. They're small: a line is written
# only when your location, balance, ship or tracked contract changes.
function Get-Telemetry {
  if (-not (Test-Path -LiteralPath $teleFolder)) { return }
  $since = (Get-Date).AddDays(-$Days)
  $share = [System.IO.FileShare]::ReadWrite -bor [System.IO.FileShare]::Delete
  Get-ChildItem -LiteralPath $teleFolder -Filter 'sc-telemetry-*.jsonl' |
    Where-Object { $_.LastWriteTime -gt $since } |
    Sort-Object LastWriteTime |
    ForEach-Object {
      $stream = [System.IO.File]::Open($_.FullName, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, $share)
      try {
        $reader = New-Object System.IO.StreamReader($stream, [System.Text.Encoding]::UTF8)
        $text = $reader.ReadToEnd()
      } finally {
        $stream.Dispose()
      }
      $end = $text.LastIndexOf("`n")
      if ($end -gt 0) { @{ name = $_.Name; text = $text.Substring(0, $end).Replace("`r", '') } }
    }
}

# Changes whenever a telemetry file grows or a new one starts
function Get-TelemetryStamp {
  if (-not (Test-Path -LiteralPath $teleFolder)) { return '' }
  (Get-ChildItem -LiteralPath $teleFolder -Filter 'sc-telemetry-*.jsonl' | ForEach-Object { "$($_.Name):$($_.Length)" }) -join '|'
}

function Write-Data($older, $current) {
  $files = @($older) + @(@{ name = 'Game.log'; text = ($current -join "`n") }) + @(Get-Telemetry)
  $json = @{ updated = (Get-Date).ToUniversalTime().ToString('o'); files = $files } | ConvertTo-Json -Depth 4 -Compress
  $temp = "$dataFile.tmp"
  [System.IO.File]::WriteAllText($temp, "window.SC_LOG_DATA=$json;", (New-Object System.Text.UTF8Encoding $false))
  Move-Item -LiteralPath $temp -Destination $dataFile -Force
}

if (-not $GameFolder) { $GameFolder = Find-GameFolder }
if (-not (Test-GameFolder $GameFolder)) {
  Write-Host "Couldn't find Game.log."
  Write-Host "In the RSI Launcher, the gear next to LIVE has 'Show game folder'."
  $GameFolder = ([string](Read-Host 'Paste the path of your StarCitizen\LIVE folder')).Trim().Trim('"')
  if (-not (Test-GameFolder $GameFolder)) { Write-Host "There is no Game.log in '$GameFolder'."; exit 1 }
}
Set-Content -LiteralPath $remember -Value $GameFolder -Encoding UTF8

$gameLog = Join-Path $GameFolder 'Game.log'
$started = $null
$older = @()
$current = New-Object 'System.Collections.Generic.List[string]'
$offset = 0
$opened = $false
$teleStamp = $null

while ($true) {
  try {
    $changed = $false
    $start = Get-LogStart $gameLog
    if ($start -ne $started -or (Get-Item -LiteralPath $gameLog).Length -lt $offset) {
      # first pass, or the game restarted and moved the previous log into logbackups
      $started = $start
      $offset = 0
      $current.Clear()
      $older = @(Get-OlderLogs)
      $changed = $true
    }
    foreach ($line in @(Read-Wanted $gameLog ([ref]$offset))) { $current.Add($line); $changed = $true }
    $stamp = Get-TelemetryStamp
    if ($stamp -ne $teleStamp) { $teleStamp = $stamp; $changed = $true }
    if ($changed) {
      Write-Data $older $current
      Write-Host ("{0:HH:mm:ss}  updated ({1} lines from the current log)" -f (Get-Date), $current.Count)
    }
  } catch {
    if ($Once -or -not $opened) { throw }
    Write-Host "Couldn't read the log just now: $($_.Exception.Message)"
    $started = $null
  }
  if ($Once) { break }
  if (-not $opened) {
    Write-Host "Reading $GameFolder"
    Write-Host 'Keep this window open while you play. Close it whenever you like.'
    Start-Process (Join-Path $app 'index.html')
    $opened = $true
  }
  Start-Sleep -Seconds $Seconds
}
