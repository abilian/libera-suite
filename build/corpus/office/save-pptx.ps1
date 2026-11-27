# Decks written elsewhere (decks.py), saved by PowerPoint: what is scored is what PowerPoint writes.
#
#   powershell -File save-pptx.ps1 FOLDER
#
# FOLDER\in\*.pptx are opened and saved again to FOLDER\docs; in a desktop
# session (a scheduled task with /it); what fails is said in log.txt, done.txt
# is written last.
param([string]$folder)
$ErrorActionPreference = "Stop"
$docs = Join-Path $folder "docs"
New-Item -ItemType Directory -Force $docs | Out-Null
Remove-Item -ErrorAction SilentlyContinue (Join-Path $folder "done.txt")
$log = Join-Path $folder "log.txt"
"" | Set-Content $log
function Say($text) { Add-Content $log $text }

$app = New-Object -ComObject PowerPoint.Application
$app.DisplayAlerts = 1
$saved = 0
$files = @(Get-ChildItem (Join-Path $folder "in") -Filter *.pptx)
foreach ($f in $files) {
    $target = Join-Path $docs $f.Name
    Remove-Item -ErrorAction SilentlyContinue $target
    try {
        $p = $app.Presentations.Open($f.FullName, 0, 0, 0)
        $p.SaveAs($target, 24)
        $p.Close()
        $saved++
        Say "$($f.Name) saved"
    } catch {
        Say "$($f.Name) FAILED: $_"
    }
}
$app.Quit()
[System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($app) | Out-Null
[GC]::Collect()
"$saved of $($files.Count)" | Set-Content (Join-Path $folder "done.txt")
