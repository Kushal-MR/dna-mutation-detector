# Starts the scanner website with the real Logisim engine behind it. Double-click start-live.bat to run this.
param([string]$Jar = $env:LOGISIM_JAR)
$ErrorActionPreference = 'Stop'
$web = Split-Path $PSScriptRoot
$root = Split-Path $web

if (-not $Jar) {
  Write-Host 'Looking for Logisim-evolution on this computer...'
  $places = @($root, (Join-Path $HOME 'Downloads'), (Join-Path $HOME 'Desktop'), (Join-Path $HOME 'Documents'),
              $env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:LOCALAPPDATA) | Where-Object { $_ -and (Test-Path $_) }
  foreach ($p in $places) {
    $hit = Get-ChildItem $p -Recurse -Depth 5 -File -Filter 'logisim-evolution*.jar' -ErrorAction SilentlyContinue |
           Where-Object { $_.Length -gt 5MB } | Sort-Object Name -Descending | Select-Object -First 1
    if ($hit) { $Jar = $hit.FullName; break }
  }
}
if (-not $Jar -or -not (Test-Path $Jar)) {
  Write-Host 'Could not find logisim-evolution-...-all.jar. Put it in your Downloads folder and try again.' -ForegroundColor Yellow
  Write-Host 'You can still demo without it: open web\index.html in Chrome or Edge.'
  exit 1
}
$java = (Get-Command java -ErrorAction SilentlyContinue).Source
if (-not $java) {   # the Logisim installer ships its own Java
  $java = Get-ChildItem (Split-Path (Split-Path $Jar)) -Recurse -File -Filter 'java.exe' -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $java) { Write-Host 'Java 16 or newer is needed for live mode. web\index.html works without it.' -ForegroundColor Yellow; exit 1 }

Write-Host "Using $Jar"
$cp = $Jar + [IO.Path]::PathSeparator + (Join-Path $PSScriptRoot 'bridge.jar')
& $java -cp $cp LogisimBridge (Join-Path (Join-Path $root 'logisim') 'DNA_Detector.circ') $web 8086 --open
exit $LASTEXITCODE
