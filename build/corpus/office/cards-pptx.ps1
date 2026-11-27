# PowerPoint's cards: one small deck per feature, written by PowerPoint.
#
#   powershell -File cards-pptx.ps1 FOLDER
#
# FOLDER has pictures\ (prepare.py); the decks go to FOLDER\docs. In a desktop
# session (a scheduled task with /it), as references.ps1. A card that fails is
# said in log.txt and the others are made; done.txt is written last.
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

# COM's colours are BGR.
function Rgb($r, $g, $b) { [int]($r + 256 * $g + 65536 * $b) }
$navy = Rgb 31 56 100; $teal = Rgb 0 128 128; $orange = Rgb 237 125 49
$grey = Rgb 166 166 166; $light = Rgb 242 242 242; $white = Rgb 255 255 255; $black = Rgb 0 0 0

function Start-PowerPoint { $a = New-Object -ComObject PowerPoint.Application; $a.DisplayAlerts = 1; $a }
# The Excels that charts' data opens are left running: those that were not
# there before are stopped at the end, and no others.
$before = @(Get-Process EXCEL -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
$app = Start-PowerPoint

# A deck of 16:9 whose theme's fonts are fonts both sides have.
function New-Deck {
    $p = $app.Presentations.Add(-1)
    $fonts = $p.SlideMaster.Theme.ThemeFontScheme
    $fonts.MajorFont.Item(1).Name = "Georgia"
    $fonts.MinorFont.Item(1).Name = "Arial"
    $p
}
function Blank($p) { $p.Slides.Add($p.Slides.Count + 1, 12) }
function TitleOnly($p, $title) { $s = $p.Slides.Add($p.Slides.Count + 1, 11); $s.Shapes.Item(1).TextFrame.TextRange.Text = $title; $s }
function Box($s, $l, $t, $w, $h, $text, $size = 18) {
    $b = $s.Shapes.AddTextbox(1, $l, $t, $w, $h)
    $b.TextFrame.TextRange.Text = $text
    $b.TextFrame.TextRange.Font.Size = $size
    $b
}
# A chart of PowerPoint's, with its sample data (Category 1, Series 1): a card asks how a kind of chart is
# drawn, which needs no data of ours. Editing it from outside, through the chart's Excel, crashed PowerPoint,
# left charts with their sample's values anyway, and once hung (2026-11-27).
function Chart($s, $type, $l = 60, $t = 110, $w = 840, $h = 400) { $s.Shapes.AddChart2(-1, $type, $l, $t, $w, $h, $true) }
function SmartArt($s, $id, $texts) {
    $layout = $null
    $layouts = $app.SmartArtLayouts
    for ($i = 1; $i -le $layouts.Count -and -not $layout; $i++) { if ($layouts.Item($i).Id -like "*/$id") { $layout = $layouts.Item($i) } }
    if (-not $layout) { throw "no SmartArt layout $id among $($layouts.Count)" }
    $shape = $s.Shapes.AddSmartArt($layout, 80, 110, 800, 380)
    $nodes = $shape.SmartArt.AllNodes
    while ($nodes.Count -lt $texts.Count) { $shape.SmartArt.Nodes.Add() | Out-Null; $nodes = $shape.SmartArt.AllNodes }
    while ($nodes.Count -gt $texts.Count) { $nodes.Item($nodes.Count).Delete(); $nodes = $shape.SmartArt.AllNodes }
    for ($i = 0; $i -lt $texts.Count; $i++) { $nodes.Item($i + 1).TextFrame2.TextRange.Text = $texts[$i] }
    $shape
}

$cards = [ordered]@{
    "pc01" = @("title slide, its placeholders", {
        param($p) $s = $p.Slides.Add(1, 1)
        $s.Shapes.Item(1).TextFrame.TextRange.Text = "Annual review of the garden"
        $s.Shapes.Item(2).TextFrame.TextRange.Text = "Prepared for the committee, spring" })
    "pc02" = @("bullets in three levels, in the body placeholder", {
        param($p) $s = $p.Slides.Add(1, 2)
        $s.Shapes.Item(1).TextFrame.TextRange.Text = "What we planted"
        $t = $s.Shapes.Item(2).TextFrame.TextRange
        $t.Text = "Vegetables`rTomatoes, three kinds`rCherry tomatoes grown on the south wall`rBeans`rFlowers`rRoses along the path`rHerbs"
        foreach ($i in 2, 4) { $t.Paragraphs($i).IndentLevel = 2 }
        $t.Paragraphs(3).IndentLevel = 3; $t.Paragraphs(6).IndentLevel = 2 })
    "pc03" = @("line spacing: single, 1.5 and double, over three lines", {
        param($p) $s = Blank $p
        $x = 40
        foreach ($space in 1.0, 1.5, 2.0) {
            $b = Box $s $x 60 280 400 "Line spacing of $space times the line, in a box that wraps its text over three lines at least." 20
            $b.TextFrame.TextRange.ParagraphFormat.SpaceWithin = $space; $b.Line.Visible = -1; $x += 300 } })
    "pc04" = @("space before and after paragraphs, in points", {
        param($p) $s = Blank $p
        $b = Box $s 80 60 800 420 "First paragraph, no space around it.`rSecond, twelve points before.`rThird, twenty-four after.`rFourth, as the first." 22
        $r = $b.TextFrame.TextRange
        $r.Paragraphs(2).ParagraphFormat.SpaceBefore = 12; $r.Paragraphs(3).ParagraphFormat.SpaceAfter = 24; $b.Line.Visible = -1 })
    "pc05" = @("text anchored top, middle and bottom, with insets", {
        param($p) $s = Blank $p
        $x = 40
        foreach ($anchor in 1, 3, 4) {
            $r = $s.Shapes.AddShape(1, $x, 120, 280, 300)
            $r.Fill.ForeColor.RGB = $light; $r.Line.ForeColor.RGB = $navy
            $f = $r.TextFrame; $f.TextRange.Text = "Anchored, with an inset of 18 points"; $f.TextRange.Font.Color.RGB = $black
            $f.VerticalAnchor = $anchor; $f.MarginLeft = 18; $f.MarginTop = 18; $f.MarginBottom = 18; $f.MarginRight = 18
            $x += 300 } })
    "pc06" = @("text shrunk to fit its shape", {
        param($p) $s = Blank $p
        $r = $s.Shapes.AddShape(1, 200, 100, 560, 260)
        $r.TextFrame2.TextRange.Text = ("A long text that does not fit the shape it is in, and is made smaller to fit. " * 6)
        $r.TextFrame2.AutoSize = 2; $r.TextFrame2.TextRange.Font.Size = 28 })
    "pc07" = @("a text box of two columns", {
        param($p) $s = Blank $p
        $b = $s.Shapes.AddTextbox(1, 60, 60, 840, 420)
        $b.TextFrame2.TextRange.Text = ("A garden is a planned space, usually outdoors, set aside for the cultivation, display and enjoyment of plants. " * 5)
        $b.TextFrame2.Column.Number = 2; $b.TextFrame2.Column.Spacing = 36; $b.TextFrame2.TextRange.Font.Size = 18 })
    "pc08" = @("character formats: bold, italic, underline, strike, small caps, superscript, spacing", {
        param($p) $s = Blank $p
        $b = Box $s 60 60 840 420 "Bold`rItalic`rUnderlined`rStruck through`rSmall capitals`rE = mc2`rSpaced by four points" 28
        $t = $b.TextFrame2.TextRange
        $t.Paragraphs(1).Font.Bold = -1; $t.Paragraphs(2).Font.Italic = -1; $t.Paragraphs(3).Font.UnderlineStyle = 1
        $t.Paragraphs(4).Font.Strike = 1; $t.Paragraphs(5).Font.Smallcaps = -1
        $t.Paragraphs(6).Characters(7, 1).Font.Superscript = -1; $t.Paragraphs(7).Font.Spacing = 4 })
    "pc09" = @("preset shapes", {
        param($p) $s = Blank $p
        $i = 0
        foreach ($kind in 1, 5, 9, 7, 52, 51, 33, 92, 105, 61, 17, 56) {
            $l = 40 + ($i % 6) * 150; $t = 60 + [math]::Floor($i / 6) * 220
            $sh = $s.Shapes.AddShape($kind, $l, $t, 130, 130); $sh.Fill.ForeColor.RGB = $teal; $i++ } })
    "pc10" = @("fills: transparent, linear and radial gradients, pattern", {
        param($p) $s = Blank $p
        $a = $s.Shapes.AddShape(1, 40, 120, 200, 200); $a.Fill.ForeColor.RGB = $navy; $a.Fill.Transparency = 0.5
        $b = $s.Shapes.AddShape(1, 270, 120, 200, 200); $b.Fill.TwoColorGradient(1, 1); $b.Fill.ForeColor.RGB = $navy; $b.Fill.BackColor.RGB = $orange
        $c = $s.Shapes.AddShape(9, 500, 120, 200, 200); $c.Fill.TwoColorGradient(7, 1); $c.Fill.ForeColor.RGB = $white; $c.Fill.BackColor.RGB = $teal
        $d = $s.Shapes.AddShape(1, 730, 120, 200, 200); $d.Fill.Patterned(10); $d.Fill.ForeColor.RGB = $navy; $d.Fill.BackColor.RGB = $white })
    "pc11" = @("lines: dashes, widths, arrowheads, an elbow connector", {
        param($p) $s = Blank $p
        $y = 60
        foreach ($dash in 1, 4, 5, 7) {
            $l = $s.Shapes.AddLine(60, $y, 500, $y); $l.Line.DashStyle = $dash; $l.Line.Weight = 1 + $dash; $l.Line.ForeColor.RGB = $navy
            $l.Line.EndArrowheadStyle = 2; $l.Line.BeginArrowheadStyle = (($dash % 3) + 1); $y += 60 }
        $a = $s.Shapes.AddShape(1, 600, 80, 120, 70); $b = $s.Shapes.AddShape(1, 780, 330, 120, 70)
        $c = $s.Shapes.AddConnector(2, 0, 0, 10, 10); $c.ConnectorFormat.BeginConnect($a, 3); $c.ConnectorFormat.EndConnect($b, 2)
        $c.Line.EndArrowheadStyle = 2; $c.Line.Weight = 2 })
    "pc12" = @("effects: shadow, glow, soft edges, reflection", {
        param($p) $s = Blank $p
        $a = $s.Shapes.AddShape(5, 40, 150, 190, 190); $a.Fill.ForeColor.RGB = $teal; $a.Shadow.Visible = -1; $a.Shadow.OffsetX = 8; $a.Shadow.OffsetY = 8; $a.Shadow.Blur = 10
        $b = $s.Shapes.AddShape(9, 270, 150, 190, 190); $b.Fill.ForeColor.RGB = $teal; $b.Glow.Radius = 14; $b.Glow.Color.RGB = $orange
        $c = $s.Shapes.AddShape(1, 500, 150, 190, 190); $c.Fill.ForeColor.RGB = $teal; $c.SoftEdge.Radius = 12
        $d = $s.Shapes.AddShape(1, 730, 120, 190, 190); $d.Fill.ForeColor.RGB = $teal; $d.Reflection.Type = 2 })
    "pc13" = @("a group of shapes, turned and flipped", {
        param($p) $s = Blank $p
        $a = $s.Shapes.AddShape(1, 300, 150, 200, 100); $a.Fill.ForeColor.RGB = $navy
        $b = $s.Shapes.AddShape(7, 520, 150, 120, 100); $b.Fill.ForeColor.RGB = $orange
        $c = $s.Shapes.AddTextbox(1, 300, 270, 340, 40); $c.TextFrame.TextRange.Text = "Grouped, turned by 20 degrees"
        $g = $s.Shapes.Range([object[]]@($a.Name, $b.Name, $c.Name)).Group(); $g.Rotation = 20
        $f = $s.Shapes.AddShape(7, 700, 350, 120, 100); $f.Flip(0); $f.Fill.ForeColor.RGB = $teal })
    "pc14" = @("a table in a built-in style, with merged cells", {
        param($p) $s = TitleOnly $p "Plants by bed"
        $t = $s.Shapes.AddTable(5, 4, 60, 120, 840, 300).Table
        $t.ApplyStyle("{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}")
        $words = @("Bed", "Spring", "Summer", "Autumn", "North", "Tulips", "Roses", "Asters", "South", "Crocus", "Lavender", "Sedum", "East", "Daffodils", "Lilies", "Dahlias", "West", "Hyacinth", "Peonies", "Heather")
        for ($i = 0; $i -lt 20; $i++) { $t.Cell([math]::Floor($i / 4) + 1, ($i % 4) + 1).Shape.TextFrame.TextRange.Text = $words[$i] }
        $t.Cell(5, 2).Merge($t.Cell(5, 3)) })
    "pc15" = @("a dense table of our own borders and fills, numbers to the right", {
        param($p) $s = TitleOnly $p "Costs by quarter, in thousands"
        $t = $s.Shapes.AddTable(7, 6, 60, 110, 840, 340).Table
        $t.ApplyStyle("{5940675A-B579-460E-94D1-54222C63F5DA}")
        for ($r = 1; $r -le 7; $r++) { for ($c = 1; $c -le 6; $c++) {
            $cell = $t.Cell($r, $c); $tr = $cell.Shape.TextFrame.TextRange; $tr.Font.Size = 12
            if ($r -eq 1) { $tr.Text = @("Item", "Q1", "Q2", "Q3", "Q4", "Total")[$c - 1]; $tr.Font.Bold = -1; $cell.Shape.Fill.ForeColor.RGB = $navy; $tr.Font.Color.RGB = $white }
            elseif ($c -eq 1) { $tr.Text = @("Seeds", "Tools", "Water", "Labour", "Fences", "Total")[$r - 2] }
            else { $tr.Text = [string](($r * 7 + $c * 13) % 90 + 10); $tr.ParagraphFormat.Alignment = 3 }
            if ($r -eq 7) { $tr.Font.Bold = -1; $cell.Borders.Item(1).Weight = 2; $cell.Borders.Item(1).ForeColor.RGB = $black } } } })
    "pc16" = @("chart: clustered columns, data labels, axis titles", {
        param($p) $s = TitleOnly $p "Harvest by quarter"
        $c = (Chart $s 51).Chart
        $c.SeriesCollection(1).HasDataLabels = $true
        $c.Axes(2).HasTitle = $true; $c.Axes(2).AxisTitle.Text = "Kilograms" })
    "pc17" = @("chart: stacked bars to 100 %, legend at the bottom", {
        param($p) $s = TitleOnly $p "Share of each bed"
        $c = (Chart $s 59).Chart; $c.HasLegend = $true; $c.Legend.Position = -4107 })
    "pc18" = @("chart: lines with markers, one on a second axis", {
        param($p) $s = TitleOnly $p "Rain and sun"
        $c = (Chart $s 65).Chart; $c.SeriesCollection(2).AxisGroup = 2 })
    "pc19" = @("charts: a pie and a doughnut, with percentages", {
        param($p) $s = TitleOnly $p "Where the water goes"
        $a = (Chart $s 5 40 110 430 380).Chart; $a.ApplyDataLabels(3)
        $b = (Chart $s -4120 490 110 430 380).Chart; $b.ApplyDataLabels(3) })
    "pc20" = @("chart: a waterfall", {
        param($p) $s = TitleOnly $p "From budget to spend"
        Chart $s 119 | Out-Null })
    "pc21" = @("chart: scatter with a trend line", {
        param($p) $s = TitleOnly $p "Height against water"
        $c = (Chart $s -4169).Chart; $c.SeriesCollection(1).Trendlines().Add(-4132) | Out-Null })
    "pc22" = @("SmartArt: a basic process", {
        param($p) $s = TitleOnly $p "From seed to table"
        SmartArt $s "process1" @("Sow", "Water", "Grow", "Harvest") | Out-Null })
    "pc23" = @("SmartArt: an organisation chart", {
        param($p) $s = TitleOnly $p "Who does what"
        SmartArt $s "orgChart1" @("Head gardener", "Vegetables", "Flowers", "Trees") | Out-Null })
    "pc24" = @("pictures: cropped, in a rounded frame, with a border", {
        param($p) $s = Blank $p
        $a = $s.Shapes.AddPicture($picture, 0, -1, 40, 120, 270, 180); $a.PictureFormat.CropLeft = 40; $a.PictureFormat.CropTop = 20
        $b = $s.Shapes.AddPicture($picture2, 0, -1, 340, 120, 270, 180); $b.AutoShapeType = 5
        $c = $s.Shapes.AddPicture($picture, 0, -1, 640, 120, 270, 180); $c.Line.Visible = -1; $c.Line.Weight = 6; $c.Line.ForeColor.RGB = $navy })
    "pc25" = @("backgrounds: a gradient, a picture", {
        param($p) $s = Blank $p
        $s.FollowMasterBackground = 0; $s.Background.Fill.TwoColorGradient(1, 1); $s.Background.Fill.ForeColor.RGB = $navy; $s.Background.Fill.BackColor.RGB = $teal
        Box $s 80 200 800 100 "A slide on a gradient" 40 | Out-Null
        $t = Blank $p; $t.FollowMasterBackground = 0; $t.Background.Fill.UserPicture($picture)
        Box $t 80 200 800 100 "A slide on a picture" 40 | Out-Null })
    "pc26" = @("footer, slide number, a fixed date", {
        param($p) $s = TitleOnly $p "With a footer"
        $h = $s.HeadersFooters; $h.Footer.Visible = -1; $h.Footer.Text = "The garden committee"
        $h.SlideNumber.Visible = -1; $h.DateAndTime.Visible = -1; $h.DateAndTime.UseFormat = 0; $h.DateAndTime.Text = "1 April" })
    "pc27" = @("text effects: outline, gradient fill, shadow", {
        param($p) $s = Blank $p
        $b = Box $s 60 80 840 380 "Outlined`rGradient`rShadowed" 72
        $t = $b.TextFrame2.TextRange
        $t.Paragraphs(1).Font.Line.Visible = -1; $t.Paragraphs(1).Font.Line.ForeColor.RGB = $navy; $t.Paragraphs(1).Font.Line.Weight = 2; $t.Paragraphs(1).Font.Fill.ForeColor.RGB = $white
        $t.Paragraphs(2).Font.Fill.TwoColorGradient(1, 1); $t.Paragraphs(2).Font.Fill.ForeColor.RGB = $navy; $t.Paragraphs(2).Font.Fill.BackColor.RGB = $orange
        $t.Paragraphs(3).Font.Shadow.Visible = -1; $t.Paragraphs(3).Font.Shadow.OffsetX = 4; $t.Paragraphs(3).Font.Shadow.OffsetY = 4 })
    "pc28" = @("text turned: vertical, and a box turned by 30 degrees", {
        param($p) $s = Blank $p
        $a = Box $s 60 60 80 420 "Written from top to bottom" 24; $a.TextFrame.Orientation = 5
        $b = Box $s 300 200 500 80 "A box turned by thirty degrees" 28; $b.Rotation = 30 })
    "pc29" = @("a hyperlink in a sentence", {
        param($p) $s = Blank $p
        $b = Box $s 80 200 800 100 "More is on the website of the garden." 28
        $b.TextFrame.TextRange.Characters(14, 7).ActionSettings.Item(1).Hyperlink.Address = "https://example.org/garden" })
    "pc30" = @("Arabic, from right to left", {
        param($p) $s = Blank $p
        $b = Box $s 80 160 800 200 ([string]::Concat([char[]](0x0627,0x0644,0x062D,0x062F,0x064A,0x0642,0x0629,0x0020,0x062C,0x0645,0x064A,0x0644,0x0629,0x0020,0x0641,0x064A,0x0020,0x0627,0x0644,0x0631,0x0628,0x064A,0x0639))) 36
        $b.TextFrame2.TextRange.ParagraphFormat.TextDirection = 2; $b.TextFrame2.TextRange.ParagraphFormat.Alignment = 3 })
}

$made = @()
# -only pc19,pc21: from a command line, one string.
$only = @($only | ForEach-Object { $_ -split "," } | Where-Object { $_ })
# Whether the PowerPoint we hold is alive: dead, its Presentations is null, and a null's Count is 0,
# so there is no error to catch.
function Alive { $a = $false; try { $a = $null -ne $app.Presentations } catch {}; $a }

foreach ($id in $cards.Keys) {
    if ($only.Count -and -not ($only -contains $id)) { continue }
    $file = Join-Path $docs "$id.pptx"
    # A card has three tries, with another PowerPoint where it died: it did, editing charts' data.
    $done = $false
    for ($try = 1; -not $done -and $try -le 3; $try++) {
        $p = $null
        try {
            # What was there is gone first: read too soon, the file was the last run's, and passed.
            Remove-Item -ErrorAction SilentlyContinue $file
            $p = New-Deck
            & $cards[$id][1] $p
            $p.SaveAs($file, 24); $p.Close(); $p = $null
            for ($wait = 0; -not (Test-Path $file) -and $wait -lt 40; $wait++) { Start-Sleep -Milliseconds 250 }
            $done = $true
        } catch {
            Say "  $id, try $try`: $_ $($_.InvocationInfo.PositionMessage)"
        } finally {
            if ($p) { try { $p.Close() } catch {} }
        }
        if (-not (Alive)) { Say "  PowerPoint started again"; $app = Start-PowerPoint }
    }
    if ($done) { $made += $id; Say "$id made" } else { Remove-Item -ErrorAction SilentlyContinue $file; Say "$id FAILED" }
}
$app.Quit()
[System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($app) | Out-Null
[GC]::Collect()
Get-Process EXCEL -ErrorAction SilentlyContinue | Where-Object { $before -notcontains $_.Id } | Stop-Process -ErrorAction SilentlyContinue
"$($made.Count) of $($cards.Count)" | Set-Content (Join-Path $folder "done.txt")
