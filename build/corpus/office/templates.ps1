# Documents from the templates Office for Windows installs, made as File > New makes them, and saved.
#
#   powershell -File templates.ps1 FOLDER
#
# Microsoft's designs, part of the Office installed on the builder: not ours,
# so not in git; office.py manifest keeps their names and hashes. Word's and
# PowerPoint's from Templates\1033, but the two that only restyle a document
# as an old Word did. They go to FOLDER\docs as tw01.docx.. and tp01.pptx..,
# in the order of their names; names.txt says which is which. In a desktop
# session (a scheduled task with /it); done.txt is written last.
param([string]$folder)
$ErrorActionPreference = "Stop"
$docs = Join-Path $folder "docs"
New-Item -ItemType Directory -Force $docs | Out-Null
Remove-Item -ErrorAction SilentlyContinue (Join-Path $folder "done.txt")
$log = Join-Path $folder "log.txt"
"" | Set-Content $log
"" | Set-Content (Join-Path $folder "names.txt")
function Say($text) { Add-Content $log $text }

$templates = "C:\Program Files\Microsoft Office\root\Templates\1033"
$all = Get-ChildItem $templates | Sort-Object Name
$words = @($all | Where-Object { $_.Extension -eq ".dotx" -and $_.Name -notlike "*look.dotx" })
$decks = @($all | Where-Object { $_.Extension -eq ".potx" })
$made = 0

$word = New-Object -ComObject Word.Application; $word.Visible = $false; $word.DisplayAlerts = 0
for ($i = 0; $i -lt $words.Count; $i++) {
    $id = "tw{0:D2}" -f ($i + 1)
    try {
        $d = $word.Documents.Add([string]$words[$i].FullName)
        # The path as a string: as Join-Path gives it, SaveAs2 never came back.
        $d.SaveAs2([string](Join-Path $docs "$id.docx"), 12); $d.Close(0)
        Add-Content (Join-Path $folder "names.txt") "$id`t$($words[$i].BaseName)"
        $made++; Say "$id made"
    } catch { Say "$id FAILED: $_" }
}
$word.Quit()

$pp = New-Object -ComObject PowerPoint.Application; $pp.DisplayAlerts = 1
for ($i = 0; $i -lt $decks.Count; $i++) {
    $id = "tp{0:D2}" -f ($i + 1)
    try {
        # Untitled, as File > New opens a template.
        $p = $pp.Presentations.Open([string]$decks[$i].FullName, 0, -1, 0)
        $p.SaveAs([string](Join-Path $docs "$id.pptx"), 24); $p.Close()
        Add-Content (Join-Path $folder "names.txt") "$id`t$($decks[$i].BaseName)"
        $made++; Say "$id made"
    } catch { Say "$id FAILED: $_" }
}
$pp.Quit()
"$made of $($words.Count + $decks.Count)" | Set-Content (Join-Path $folder "done.txt")
