# Word's documents, written by Word: the harness. The documents are in a
# script of their own, which defines $cards with the helpers here.
#
#   powershell -File word.ps1 FOLDER DEFINITIONS [ID,ID...]
#
# DEFINITIONS is cards-docx.ps1 or brochures-docx.ps1, beside this one. FOLDER
# has pictures\ (office.py pictures); the documents go to FOLDER\docs. In a
# desktop session (a scheduled task with /it), as references.ps1. A document
# that fails is said in log.txt and the others are made; done.txt is written last.
param([string]$folder, [string]$definitions, [string[]]$only = @())
$ErrorActionPreference = "Stop"
$docs = Join-Path $folder "docs"
New-Item -ItemType Directory -Force $docs | Out-Null
Remove-Item -ErrorAction SilentlyContinue (Join-Path $folder "done.txt")
$log = Join-Path $folder "log.txt"
"" | Set-Content $log
function Say($text) { Add-Content $log $text }
$picture = Join-Path $folder "pictures\hills1.png"
$picture2 = Join-Path $folder "pictures\hills2.png"

function Rgb($r, $g, $b) { [int]($r + 256 * $g + 65536 * $b) }
$navy = Rgb 31 56 100; $teal = Rgb 0 128 128; $orange = Rgb 237 125 49; $light = Rgb 242 242 242

$garden = "A garden is a planned space, usually outdoors, set aside for the cultivation, display and enjoyment of plants and other forms of nature. "
$long = $garden * 6

# The Excel a chart's data opens is left running: what was not there before is stopped at the end.
$before = @(Get-Process EXCEL -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
$words = @(Get-Process WINWORD -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
function Start-Word { $a = New-Object -ComObject Word.Application; $a.Visible = $false; $a.DisplayAlerts = 0; $a }

# Word once stopped on a card with nothing to say (a dialog in its hidden window, likely): the script beats,
# and a watchdog stops a Word this script started when the beat is two minutes old. The card's call fails
# then, and it has its next try with another Word.
$beat = Join-Path $folder "beat.txt"
function Beat { Set-Content $beat "" }
Beat
$watchdog = Start-Job -ArgumentList $beat, (Join-Path $folder "done.txt"), $words -ScriptBlock {
    param($beat, $done, $words)
    while (-not (Test-Path $done)) {
        Start-Sleep 10
        if (((Get-Date) - (Get-Item $beat).LastWriteTime).TotalSeconds -gt 120) {
            Get-Process WINWORD -ErrorAction SilentlyContinue | Where-Object { $words -notcontains $_.Id } | Stop-Process -ErrorAction SilentlyContinue
            Set-Content $beat ""
        }
    }
}
$app = Start-Word
function Alive { $a = $false; try { $a = $null -ne $app.Documents } catch {}; $a }

# A document whose theme's fonts are fonts both sides have: Word 365's are Aptos.
function New-Document {
    $d = $app.Documents.Add()
    $fonts = $d.DocumentTheme.ThemeFontScheme
    $fonts.MajorFont.Item(1).Name = "Georgia"
    $fonts.MinorFont.Item(1).Name = "Arial"
    $d
}
# Paragraphs, each of its text, at the end of the document; the last one's range.
function Add($d, $text, $style = $null) {
    $end = $d.Content
    if ($end.Text.Length -gt 1) { $end.InsertParagraphAfter() }
    $p = $d.Paragraphs.Item($d.Paragraphs.Count).Range
    $p.Text = $text
    $p = $d.Paragraphs.Item($d.Paragraphs.Count).Range
    # A new paragraph has the formatting of the one before: a title's 340 points of space before it were every
    # paragraph's after it. Back to its style.
    $p.ParagraphFormat.Reset(); $p.Font.Reset()
    # By its name: Word on the builder is in English. By its built-in number (-2 for Heading 1), Word found
    # no such style, as PowerShell passes it.
    if ($style) { $p.Style = $d.Styles.Item($style) }
    $p
}
function Last($d) { $d.Paragraphs.Item($d.Paragraphs.Count).Range }
# A break at the end of the document, as Word's own kinds: 7 a page, 8 a column, 2 a section on a new page.
# InsertBreak puts a break in place of its range: on the last paragraph, it took that paragraph's text and the
# pictures anchored to it; so it is given a paragraph of its own, empty, at the end. Not "Break": that is
# PowerShell's keyword, which left the script, and Word running with nobody to drive it.
function Add-Break($d, $kind) { $e = Add $d ""; $e.Collapse(1); $e.InsertBreak($kind) }



# Placed on the page, as brochures place things: A4, bands of colour behind the
# text, words and pictures where they are put. Positions in points from the
# page's corner; a shape is anchored to a paragraph of its page ($at).
function A4($d, $landscape = $false, $margin = 54) {
    $s = $d.PageSetup; $s.PaperSize = 7
    if ($landscape) { $s.Orientation = 1 }
    $s.TopMargin = $margin; $s.BottomMargin = $margin; $s.LeftMargin = $margin; $s.RightMargin = $margin
}
# wrap: 0 square, 1 tight, 3 in front of the text, 4 top and bottom, 5 behind it.
function Place($s, $l, $t, $wrap) {
    $s.WrapFormat.Type = $wrap
    $s.RelativeHorizontalPosition = 1; $s.RelativeVerticalPosition = 1
    $s.Left = $l; $s.Top = $t
    $s
}
function Band($d, $at, $l, $t, $w, $h, $colour, $kind = 1) {
    $s = $d.Shapes.AddShape($kind, $l, $t, $w, $h, $at)
    $s.Fill.ForeColor.RGB = $colour; $s.Line.Visible = 0
    Place $s $l $t 5
}
function Words($d, $at, $l, $t, $w, $h, $text, $size, $font = "Arial", $colour = 0, $bold = $false, $align = 0) {
    $s = $d.Shapes.AddTextbox(1, $l, $t, $w, $h, $at)
    $s.Fill.Visible = 0; $s.Line.Visible = 0
    $f = $s.TextFrame; $f.MarginLeft = 0; $f.MarginRight = 0; $f.MarginTop = 0; $f.MarginBottom = 0
    $r = $f.TextRange; $r.Text = $text
    $r.Font.Name = $font; $r.Font.Size = [single]$size; $r.Font.Color = $colour; $r.Font.Bold = [int]$bold
    $r.ParagraphFormat.Alignment = $align; $r.ParagraphFormat.SpaceAfter = 0
    Place $s $l $t 3
}
function Picture($d, $at, $file, $l, $t, $w, $h, $wrap = 0) {
    $s = $d.Shapes.AddPicture($file, $false, $true, $l, $t, $w, $h, $at)
    Place $s $l $t $wrap
}


. (Join-Path $PSScriptRoot $definitions)

$made = @()
$only = @($only | ForEach-Object { $_ -split "," } | Where-Object { $_ })
foreach ($id in $cards.Keys) {
    if ($only.Count -and -not ($only -contains $id)) { continue }
    $file = Join-Path $docs "$id.docx"
    # A card has three tries, with another Word where it died.
    $done = $false
    for ($try = 1; -not $done -and $try -le 3; $try++) {
        $d = $null
        Beat; Say "  $id, try $try"
        try {
            Remove-Item -ErrorAction SilentlyContinue $file
            $d = New-Document
            & $cards[$id][1] $d
            # The path as a string, as references.ps1 gives it: as Join-Path returns it, SaveAs2 never came back.
            $d.SaveAs2([string]$file, 12); $d.Close(0); $d = $null
            for ($wait = 0; -not (Test-Path $file) -and $wait -lt 40; $wait++) { Start-Sleep -Milliseconds 250 }
            $done = $true
        } catch {
            Say "  $id, try $try`: $_ $($_.InvocationInfo.PositionMessage)"
        } finally {
            if ($d) { try { $d.Close(0) } catch {} }
        }
        if (-not (Alive)) { Say "  Word started again"; $app = Start-Word }
    }
    if ($done) { $made += $id; Say "$id made" } else { Remove-Item -ErrorAction SilentlyContinue $file; Say "$id FAILED" }
}
$app.Quit()
[System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($app) | Out-Null
[GC]::Collect()
Get-Process EXCEL -ErrorAction SilentlyContinue | Where-Object { $before -notcontains $_.Id } | Stop-Process -ErrorAction SilentlyContinue
"$($made.Count) of $($cards.Count)" | Set-Content (Join-Path $folder "done.txt")
Stop-Job $watchdog; Remove-Job $watchdog
