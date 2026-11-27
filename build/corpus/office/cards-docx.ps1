# Word's cards: one small document per feature, written by Word.
#
#   powershell -File cards-docx.ps1 FOLDER [ID,ID...]
#
# As cards-pptx.ps1: FOLDER has pictures\ (office.py pictures); the documents go
# to FOLDER\docs; in a desktop session; a card that fails is said in log.txt
# and the others are made; done.txt is written last.
param([string]$folder, [string[]]$only = @())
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
    # By its name: Word on the builder is in English. By its built-in number (-2 for Heading 1), Word found
    # no such style, as PowerShell passes it.
    if ($style) { $p.Style = $d.Styles.Item($style) }
    $p
}
function Last($d) { $d.Paragraphs.Item($d.Paragraphs.Count).Range }

$cards = [ordered]@{
    "dc01" = @("headings of three levels, the title style, body text", {
        param($d)
        Add $d "The garden" "Title" | Out-Null
        Add $d "What we planted" "Heading 1" | Out-Null; Add $d $garden | Out-Null
        Add $d "Vegetables" "Heading 2" | Out-Null; Add $d $garden | Out-Null
        Add $d "Tomatoes" "Heading 3" | Out-Null; Add $d $garden | Out-Null })
    "dc02" = @("lists: bullets and numbers in three levels", {
        param($d)
        foreach ($t in "Vegetables", "Tomatoes", "Cherry tomatoes", "Beans", "Flowers", "Roses") { Add $d $t | Out-Null }
        # Word's defaults: through its list galleries (ApplyListTemplate), Word stopped and said nothing.
        $r = $d.Range($d.Paragraphs.Item(1).Range.Start, $d.Paragraphs.Item(6).Range.End)
        $r.ListFormat.ApplyBulletDefault()
        # A level by indenting the item: setting ListLevelNumber, Word refused (0x800A1200).
        foreach ($i in 2, 3, 3, 4, 6) { $d.Paragraphs.Item($i).Range.ListFormat.ListIndent() }
        foreach ($t in "Sow", "Water", "Harvest") { Add $d $t | Out-Null }
        $n = $d.Range($d.Paragraphs.Item(7).Range.Start, $d.Paragraphs.Item(9).Range.End)
        $n.ListFormat.ApplyNumberDefault() })
    "dc03" = @("line spacing: single, 1.5, double, exactly 20 points", {
        param($d)
        foreach ($rule in 0, 1, 2, 4) { $p = Add $d $garden; $p.ParagraphFormat.LineSpacingRule = $rule; if ($rule -eq 4) { $p.ParagraphFormat.LineSpacing = 20 } } })
    "dc04" = @("space before and after, keep with next", {
        param($d)
        $a = Add $d $garden; $a.ParagraphFormat.SpaceAfter = 24
        $b = Add $d $garden; $b.ParagraphFormat.SpaceBefore = 18; $b.ParagraphFormat.SpaceAfter = 0
        $c = Add $d $garden; $c.ParagraphFormat.KeepWithNext = -1 })
    "dc05" = @("indents: first line, hanging, left and right", {
        param($d)
        $a = Add $d $garden; $a.ParagraphFormat.FirstLineIndent = 36
        $b = Add $d $garden; $b.ParagraphFormat.LeftIndent = 36; $b.ParagraphFormat.FirstLineIndent = -36
        $c = Add $d $garden; $c.ParagraphFormat.LeftIndent = 72; $c.ParagraphFormat.RightIndent = 72 })
    "dc06" = @("tab stops: left, centred, right, decimal, with leaders", {
        param($d)
        foreach ($t in "Seeds`tspring`t12.50", "Tools`tall year`t140.00", "Water`tsummer`t8.75") {
            $p = Add $d $t; $f = $p.ParagraphFormat.TabStops
            $f.Add(144, 1, 1) | Out-Null; $f.Add(360, 3, 2) | Out-Null }
        $p = Add $d "Contents`t3"; $p.ParagraphFormat.TabStops.Add(432, 2, 1) | Out-Null })
    "dc07" = @("alignment: left, centred, right, justified", {
        param($d)
        foreach ($a in 0, 1, 2, 3) { $p = Add $d $garden; $p.ParagraphFormat.Alignment = $a } })
    "dc08" = @("character formats: weights, underlines, caps, positions, spacing, highlight, colour", {
        param($d)
        $p = Add $d "Bold, italic, double underline, wavy underline, struck, small capitals, all capitals, E = mc2, H2O, spaced, highlighted, in colour."
        $s = $p.Start
        function Fmt($from, $len) { $d.Range($s + $from, $s + $from + $len) }
        (Fmt 0 4).Font.Bold = -1; (Fmt 6 6).Font.Italic = -1; (Fmt 14 16).Font.Underline = 3; (Fmt 32 15).Font.Underline = 11
        (Fmt 49 6).Font.StrikeThrough = -1; (Fmt 57 14).Font.SmallCaps = -1; (Fmt 73 12).Font.AllCaps = -1
        (Fmt 94 1).Font.Superscript = -1; (Fmt 98 1).Font.Subscript = -1; (Fmt 102 6).Font.Spacing = 3
        (Fmt 110 11).HighlightColorIndex = 7; (Fmt 126 6).Font.Color = $orange })
    "dc09" = @("a table in a built-in style, with a header row", {
        param($d)
        Add $d "Plants by bed" | Out-Null
        $t = $d.Tables.Add((Last $d), 5, 4)
        $t.Style = "Grid Table 4 - Accent 1"
        $words = @("Bed", "Spring", "Summer", "Autumn", "North", "Tulips", "Roses", "Asters", "South", "Crocus", "Lavender", "Sedum", "East", "Daffodils", "Lilies", "Dahlias", "West", "Hyacinth", "Peonies", "Heather")
        for ($i = 0; $i -lt 20; $i++) { $t.Cell([math]::Floor($i / 4) + 1, ($i % 4) + 1).Range.Text = $words[$i] } })
    "dc10" = @("a table of our own: merged cells, shading, borders, turned text", {
        param($d)
        Add $d "Costs" | Out-Null
        $t = $d.Tables.Add((Last $d), 5, 4); $t.Borders.Enable = -1
        for ($r = 1; $r -le 5; $r++) { for ($c = 1; $c -le 4; $c++) { $t.Cell($r, $c).Range.Text = "R$r C$c" } }
        $t.Cell(1, 1).Shading.BackgroundPatternColor = $navy; $t.Cell(1, 1).Range.Font.Color = (Rgb 255 255 255)
        # Before the cells are merged: after, Word has no rows to give, merged as they are down a column.
        $t.Rows.Item(1).Borders.Item(-3).LineStyle = 7
        $t.Cell(2, 1).Merge($t.Cell(4, 1)); $t.Cell(2, 1).Range.Orientation = 1
        $t.Cell(5, 2).Merge($t.Cell(5, 4)); $t.Cell(5, 2).Shading.BackgroundPatternColor = $light })
    "dc11" = @("a table over two pages, its header row repeated", {
        param($d)
        Add $d "Every plant" | Out-Null
        $t = $d.Tables.Add((Last $d), 60, 3); $t.Style = "Grid Table 1 Light"
        $t.Rows.Item(1).HeadingFormat = -1
        $t.Cell(1, 1).Range.Text = "Plant"; $t.Cell(1, 2).Range.Text = "Bed"; $t.Cell(1, 3).Range.Text = "Count"
        for ($r = 2; $r -le 60; $r++) { $t.Cell($r, 1).Range.Text = "Plant $r"; $t.Cell($r, 2).Range.Text = @("North", "South", "East", "West")[$r % 4]; $t.Cell($r, 3).Range.Text = [string]($r * 3) } })
    "dc12" = @("a table in a table's cell", {
        param($d)
        Add $d "Nested" | Out-Null
        $t = $d.Tables.Add((Last $d), 2, 2); $t.Borders.Enable = -1
        $t.Cell(1, 1).Range.Text = "Outer"; $inner = $t.Cell(2, 2).Tables.Add($t.Cell(2, 2).Range, 2, 2); $inner.Borders.Enable = -1
        $inner.Cell(1, 1).Range.Text = "Inner" })
    "dc13" = @("a picture in the line, its caption under it", {
        param($d)
        Add $d $garden | Out-Null; $p = Add $d ""
        $d.InlineShapes.AddPicture($picture, $false, $true, $p) | Out-Null
        $c = Add $d "Figure 1: The hills behind the garden" "Caption" })
    "dc14" = @("a picture floating left, text wrapped square around it", {
        param($d)
        $p = Add $d $long
        $s = $d.Shapes.AddPicture($picture, $false, $true, 0, 0, 180, 120, $p)
        $s.WrapFormat.Type = 0; $s.Left = -999998 })
    "dc15" = @("pictures wrapped tight, and top and bottom", {
        param($d)
        $p = Add $d $long
        $a = $d.Shapes.AddPicture($picture, $false, $true, 0, 0, 150, 100, $p); $a.WrapFormat.Type = 1; $a.Left = -999995
        $q = Add $d $long
        $b = $d.Shapes.AddPicture($picture2, $false, $true, 0, 0, 200, 130, $q); $b.WrapFormat.Type = 4; $b.Left = -999995 })
    "dc16" = @("a text box with a border and a fill, floating right", {
        param($d)
        $p = Add $d $long
        $b = $d.Shapes.AddTextbox(1, 300, 40, 160, 120, $p)
        $b.TextFrame.TextRange.Text = "The garden opens on the first of April."; $b.Fill.ForeColor.RGB = $light; $b.Line.ForeColor.RGB = $navy; $b.Line.Weight = 2
        $b.WrapFormat.Type = 0 })
    "dc17" = @("shapes with text: a callout, a banner, an arrow", {
        param($d)
        $p = Add $d $garden
        $a = $d.Shapes.AddShape(105, 60, 160, 180, 90, $p); $a.TextFrame.TextRange.Text = "Open in April"
        $b = $d.Shapes.AddShape(52, 260, 160, 180, 90, $p); $b.Fill.ForeColor.RGB = $teal
        $c = $d.Shapes.AddShape(33, 60, 280, 380, 60, $p); $c.Fill.ForeColor.RGB = $orange; $c.TextFrame.TextRange.Text = "This way" })
    "dc18" = @("two columns, a line between them, a column break", {
        param($d)
        Add $d $long | Out-Null; Add $d $long | Out-Null
        $d.PageSetup.TextColumns.SetCount(2); $d.PageSetup.TextColumns.LineBetween = -1
        $d.Paragraphs.Item(2).Range.InsertBreak(8) })
    "dc19" = @("a section in landscape between two in portrait", {
        param($d)
        Add $d $long | Out-Null
        (Last $d).InsertBreak(2)
        Add $d $long | Out-Null
        $d.Sections.Item(2).PageSetup.Orientation = 1
        (Last $d).InsertBreak(2)
        Add $d $long | Out-Null
        $d.Sections.Item(3).PageSetup.Orientation = 0 })
    "dc20" = @("header and footer, page numbers, a different first page", {
        param($d)
        for ($i = 0; $i -lt 3; $i++) { Add $d $long | Out-Null; (Last $d).InsertBreak(7) }
        $s = $d.Sections.Item(1); $s.PageSetup.DifferentFirstPageHeaderFooter = -1
        $s.Headers.Item(1).Range.Text = "The garden committee"
        $f = $s.Footers.Item(1).Range; $f.Text = "Page "; $f.Collapse(0); $d.Fields.Add($f, 33) | Out-Null
        $s.Headers.Item(2).Range.Text = "First page" })
    "dc21" = @("footnotes and endnotes", {
        param($d)
        $p = Add $d $garden
        $r = $d.Range($p.Start + 8, $p.Start + 14); $d.Footnotes.Add($r, [Type]::Missing, "Of the old kind, walled.") | Out-Null
        $q = Add $d $garden
        $r = $d.Range($q.Start + 20, $q.Start + 26); $d.Endnotes.Add($r, [Type]::Missing, "Since 1890.") | Out-Null })
    "dc22" = @("a table of contents, updated", {
        param($d)
        $toc = Add $d ""
        foreach ($h in "Spring", "Summer", "Autumn") { Add $d $h "Heading 1" | Out-Null; Add $d $long | Out-Null }
        $d.TablesOfContents.Add($d.Paragraphs.Item(1).Range, $true, 1, 3) | Out-Null
        $d.TablesOfContents.Item(1).Update() })
    "dc23" = @("a drop cap of three lines", {
        param($d)
        $p = Add $d $long
        $d.Paragraphs.Item(1).DropCap.Position = 1; $d.Paragraphs.Item(1).DropCap.LinesToDrop = 3 })
    "dc24" = @("a border around the page", {
        param($d)
        Add $d $long | Out-Null
        $b = $d.Sections.Item(1).Borders; $b.Enable = -1; $b.OutsideLineStyle = 1; $b.OutsideLineWidth = 12; $b.OutsideColor = $navy })
    "dc25" = @("SmartArt: a basic process", {
        param($d)
        $p = Add $d "From seed to table"
        $layout = $null; $layouts = $app.SmartArtLayouts
        for ($i = 1; $i -le $layouts.Count -and -not $layout; $i++) { if ($layouts.Item($i).Id -like "*/process1") { $layout = $layouts.Item($i) } }
        $s = $d.Shapes.AddSmartArt($layout, 40, 120, 420, 160, $p)
        $s.WrapFormat.Type = 4 })
    "dc26" = @("an equation, built up", {
        param($d)
        $p = Add $d "x=(-b+sqrt(b^2-4ac))/2a"
        $m = $d.OMaths.Add($p); $m.OMaths.Item(1).BuildUp() })
    "dc27" = @("a hyperlink, and a fixed date field", {
        param($d)
        $p = Add $d "More is on the website of the garden."
        $r = $d.Range($p.Start + 15, $p.Start + 22); $d.Hyperlinks.Add($r, "https://example.org/garden") | Out-Null })
    "dc28" = @("Arabic, from right to left", {
        param($d)
        $p = Add $d ([string]::Concat([char[]](0x0627,0x0644,0x062D,0x062F,0x064A,0x0642,0x0629,0x0020,0x062C,0x0645,0x064A,0x0644,0x0629,0x0020,0x0641,0x064A,0x0020,0x0627,0x0644,0x0631,0x0628,0x064A,0x0639)))
        $p.ParagraphFormat.ReadingOrder = 0; $p.ParagraphFormat.Alignment = 2 })
    "dc29" = @("widows and orphans over a page break", {
        param($d)
        for ($i = 0; $i -lt 9; $i++) { $p = Add $d $long; $p.ParagraphFormat.WidowControl = -1 } })
    "dc30" = @("a chart: clustered columns, Word's sample data", {
        param($d)
        $p = Add $d "Harvest by quarter"
        $s = $d.InlineShapes.AddChart2(-1, 51, $p)
        try { $s.Chart.ChartData.Workbook.Close() } catch {} })
}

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
