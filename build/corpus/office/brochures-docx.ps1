# Word's real-life documents (tier 2 of the plan): brochures, a flyer, a
# newsletter, a CV, a report, a letter, an invoice, a menu, a product sheet, a
# programme. Designed here, written by Word.
#
#   powershell -File word.ps1 FOLDER brochures-docx.ps1 [ID,ID...]
#
# Read by word.ps1, whose helpers it uses (A4, Band, Words, Picture, Add...).
# Invented, CC0; nobody's name, no brand. Saved with a byte-order mark: without
# one, Windows PowerShell reads a script as Windows-1252, and the bytes of an
# en dash hold a curly quote, which ends a string.

$ink = Rgb 31 42 68; $sea = Rgb 0 110 140; $sand = Rgb 238 229 210; $rust = Rgb 192 80 40
$moss = Rgb 70 110 60; $paper = Rgb 248 246 240; $white = Rgb 255 255 255; $grey = Rgb 110 110 110

function Body($d, $text, $size = 10.5, $font = "Arial", $after = 6) {
    $p = Add $d $text
    # A size is a single to Word: 10.5 as PowerShell's double is refused (a whole number passes).
    $p.Font.Name = $font; $p.Font.Size = [single]$size; $p.ParagraphFormat.SpaceAfter = $after
    $p
}
function Heading($d, $text, $size = 14, $colour = $ink, $font = "Georgia") {
    $p = Add $d $text
    $p.Font.Name = $font; $p.Font.Size = [single]$size; $p.Font.Bold = 1; $p.Font.Color = $colour
    $p.ParagraphFormat.SpaceBefore = 6; $p.ParagraphFormat.SpaceAfter = 4; $p.ParagraphFormat.KeepWithNext = -1
    $p
}

$walks = "The coast path runs for twelve kilometres between the harbour and the lighthouse, over cliffs, through two small woods and along three beaches. "
$lake = "The lake lies in a bowl of hills, and its water is clear enough to see the stones on the bottom from the boat. In the morning, mist rises from it and the far shore disappears. "
$bake = "Our bread is made from flour milled twenty kilometres away, with a starter we have kept alive for eleven years. "

$cards = [ordered]@{
    "dt01" = @("a tri-fold brochure: A4 landscape, three columns, panels, pictures", {
        param($d)
        A4 $d $true 36
        $d.PageSetup.TextColumns.SetCount(3); $d.PageSetup.TextColumns.Spacing = 72
        $first = Heading $d "Walking the coast" 20 $sea
        Body $d ($walks * 2) | Out-Null
        Heading $d "What to bring" | Out-Null
        foreach ($t in "Good shoes, the path is rocky", "Water: there is none after the harbour", "A coat, even in summer", "The tide tables") { $b = Body $d $t; $b.ListFormat.ApplyBulletDefault() }
        Heading $d "Getting there" | Out-Null
        Body $d "The bus from the station stops at the harbour every hour from eight. There is parking above the beach, which fills by ten in August." | Out-Null
        $p = Add $d ""; $d.InlineShapes.AddPicture($picture, $false, $true, $p) | Out-Null
        Add-Break $d 8
        Heading $d "The walks" 20 $sea | Out-Null
        foreach ($w in "Harbour to the cove, 3 km", "Cove to the woods, 4 km", "Woods to the lighthouse, 5 km") { Heading $d $w 12 $rust "Arial" | Out-Null; Body $d $walks | Out-Null }
        Add-Break $d 8
        Band $d $first.Paragraphs.Item(1).Range 560 0 282 595 $sea | Out-Null
        Words $d $first.Paragraphs.Item(1).Range 590 120 220 200 "THE COAST`rPATH" 36 "Georgia" $white $true | Out-Null
        Words $d $first.Paragraphs.Item(1).Range 590 330 220 80 "Twelve kilometres of cliffs, woods and beaches" 14 "Arial" $white | Out-Null
        Picture $d $first.Paragraphs.Item(1).Range $picture2 590 420 220 140 3 | Out-Null })
    "dt02" = @("an event flyer: a picture across the top, a large title, a band of dates", {
        param($d)
        A4 $d $false 54
        # The title starts under the band, the picture and the band anchored to it: with a paragraph to make
        # the room, Word took the title and all after it to a second page.
        $t = Heading $d "Summer Fair on the Green" 40 $ink
        $t.ParagraphFormat.Alignment = 1; $t.ParagraphFormat.SpaceBefore = 340; $t.ParagraphFormat.KeepWithNext = 0
        Picture $d $t $picture 0 0 595 300 5 | Out-Null
        Band $d $t 0 300 595 70 $rust | Out-Null
        Words $d $t 54 316 490 40 "SATURDAY 14 JUNE  ·  10:00 TO 18:00" 20 "Arial" $white $true 1 | Out-Null
        $s = Body $d "Music, games, a cake competition and the best plants of the season, for the whole village and its friends." 14
        $s.ParagraphFormat.Alignment = 1
        $table = $d.Tables.Add((Add $d ""), 3, 2)
        $rows = @(@("Music", "The brass band at eleven, the choir at three"), @("Games", "Tug of war, egg and spoon, the coconut shy"), @("Food", "Tea and cakes in the hall, the barbecue from noon"))
        for ($r = 0; $r -lt 3; $r++) { $table.Cell($r + 1, 1).Range.Text = $rows[$r][0]; $table.Cell($r + 1, 2).Range.Text = $rows[$r][1]; $table.Cell($r + 1, 1).Range.Font.Bold = 1; $table.Cell($r + 1, 1).Range.Font.Color = $rust }
        $table.Range.Font.Size = 13; $table.Columns.Item(1).Width = 100
        $f = Body $d "Entry free · The Green, behind the church" 12
        $f.ParagraphFormat.Alignment = 1; $f.ParagraphFormat.SpaceBefore = 30; $f.Font.Color = $grey })
    "dt03" = @("a newsletter: masthead, three columns, a pull quote, pictures wrapped", {
        param($d)
        # The page's text starts under the masthead, every column's: with the first paragraph pushed down
        # alone, the second column ran under it.
        A4 $d $false 42; $d.PageSetup.TopMargin = 130
        $top = Add $d " "
        Band $d $top 0 0 595 110 $ink | Out-Null
        Words $d $top 42 30 400 50 "The Lake Letter" 34 "Georgia" $white $true | Out-Null
        Words $d $top 42 76 500 20 "News from the valley · Spring · Number 23" 11 "Arial" $white | Out-Null
        Body $d ($lake * 2) 12 "Georgia" | Out-Null
        foreach ($h in "The new jetty", "Fish counts are up", "Winter storms", "The boat club") { Heading $d $h 13 $sea | Out-Null; Body $d ($lake * 3) 10 | Out-Null }
        $d.PageSetup.TextColumns.SetCount(3)
        $at = $d.Paragraphs.Item(6).Range
        Picture $d $at $picture 220 300 160 105 0 | Out-Null
        $q = $d.Shapes.AddTextbox(1, 400, 520, 150, 110, $at)
        $q.TextFrame.TextRange.Text = [char]0x201C + "The water has never been so clear in March." + [char]0x201D; $q.TextFrame.TextRange.Font.Name = "Georgia"; $q.TextFrame.TextRange.Font.Size = 15; $q.TextFrame.TextRange.Font.Italic = 1; $q.TextFrame.TextRange.Font.Color = $sea
        $q.Line.Visible = 0; $q.Fill.ForeColor.RGB = $paper
        Place $q 400 520 0 | Out-Null })
    "dt04" = @("a CV: two columns as a table, a shaded side, dates at a right tab", {
        param($d)
        A4 $d $false 40
        $name = Heading $d "Alex Moreau" 28 $ink
        $role = Body $d "Landscape architect" 13; $role.Font.Color = $sea
        $t = $d.Tables.Add((Add $d ""), 1, 2)
        $t.Borders.Enable = 0
        $t.Columns.Item(1).Width = 170; $t.Columns.Item(2).Width = 345
        $side = $t.Cell(1, 1); $side.Shading.BackgroundPatternColor = $sand
        $side.Range.Text = "CONTACT`rmail@example.org`r+00 0000 0000`r`rSKILLS`rSite design`rPlanting plans`rSurveying`rDrawing by hand`r`rLANGUAGES`rFrench`rEnglish`rGerman"
        $side.Range.Font.Size = 10; $side.Range.Font.Name = "Arial"
        foreach ($i in 1, 6, 12) { $side.Range.Paragraphs.Item($i).Range.Font.Bold = 1; $side.Range.Paragraphs.Item($i).Range.Font.Color = $ink }
        $main = $t.Cell(1, 2).Range
        $main.Text = "EXPERIENCE`rSenior designer, a regional parks office`t2019 – now`rLed the replanting of four public gardens and their paths.`rDesigner, a small studio`t2014 – 2019`rPlanting plans for private gardens, from sketch to site.`r`rEDUCATION`rMaster in landscape architecture`t2014`rBachelor in horticulture`t2011"
        $main.Font.Size = [single]10.5; $main.Font.Name = "Arial"
        foreach ($p in $main.Paragraphs) { $p.TabStops.Add(340, 2) | Out-Null }
        foreach ($i in 1, 7) { $main.Paragraphs.Item($i).Range.Font.Bold = 1; $main.Paragraphs.Item($i).Range.Font.Color = $sea }
        foreach ($i in 2, 4, 8, 9) { $main.Paragraphs.Item($i).Range.Font.Bold = 1 } })
    "dt05" = @("a report: a cover page, contents, headings, a table, notes, page numbers", {
        param($d)
        A4 $d $false 72
        $c = Add $d " "; $c.ParagraphFormat.SpaceBefore = 200
        Band $d $c 0 0 595 842 $paper | Out-Null
        Band $d $c 0 160 18 260 $moss | Out-Null
        Words $d $c 72 170 450 120 "The State of the Valley's Woods" 34 "Georgia" $ink $true | Out-Null
        Words $d $c 72 300 450 40 "Annual report of the woodland survey" 15 "Arial" $moss | Out-Null
        Picture $d $c $picture 72 420 450 300 3 | Out-Null
        Add-Break $d 7
        # Its number, not its range: a range grows with what is added after it, and the contents replaced the body.
        Add $d "" | Out-Null; $toc = $d.Paragraphs.Count
        Add-Break $d 7
        foreach ($h in "Summary", "Method", "Findings", "What to do next") {
            Add $d $h "Heading 1" | Out-Null
            $b = Body $d ($lake * 3) 11 "Georgia"
            if ($h -eq "Findings") {
                $tb = $d.Tables.Add((Add $d ""), 5, 3); $tb.Style = "Grid Table 4 - Accent 6"
                $v = @("Wood", "Area, ha", "Change", "North", "120", "+4 %", "Hill", "85", "-2 %", "River", "40", "+9 %", "Lake", "62", "0 %")
                for ($i = 0; $i -lt 15; $i++) { $tb.Cell([math]::Floor($i / 3) + 1, ($i % 3) + 1).Range.Text = $v[$i] }
                Add $d "Table 1: Area of each wood, and its change since last year" "Caption" | Out-Null
            }
            $r = $d.Range($b.Start + 4, $b.Start + 9); $d.Footnotes.Add($r, [Type]::Missing, "Counted in March, before the leaves.") | Out-Null
        }
        $d.TablesOfContents.Add($d.Paragraphs.Item($toc).Range, $true, 1, 2) | Out-Null; $d.TablesOfContents.Item(1).Update()
        $s = $d.Sections.Item(1); $s.PageSetup.DifferentFirstPageHeaderFooter = -1
        $f = $s.Footers.Item(1).Range; $f.Text = "The State of the Valley's Woods`t"; $f.ParagraphFormat.TabStops.Add(451, 2) | Out-Null
        $f.Collapse(0); $d.Fields.Add($f, 33) | Out-Null })
    "dt06" = @("a letter on letterhead: a header with a mark, an address block, a footer of details", {
        param($d)
        A4 $d $false 72
        $s = $d.Sections.Item(1); $s.PageSetup.DifferentFirstPageHeaderFooter = -1
        $h = $s.Headers.Item(2)
        $mark = $h.Shapes.AddShape(9, 72, 36, 36, 36, $h.Range); $mark.Fill.ForeColor.RGB = $sea; $mark.Line.Visible = 0
        $h.Range.Text = "            Valley Bakery Cooperative"; $h.Range.Font.Name = "Georgia"; $h.Range.Font.Size = 16; $h.Range.Font.Color = $ink
        $foot = $s.Footers.Item(2).Range
        $foot.Text = "Valley Bakery Cooperative · 3 Mill Lane · Riverside · mail@example.org"; $foot.Font.Size = 8; $foot.Font.Color = $grey; $foot.ParagraphFormat.Alignment = 1
        $foot.ParagraphFormat.Borders.Item(-1).LineStyle = 1
        foreach ($l in "The Secretary", "Riverside Garden Club", "12 Church Street", "Riverside") { $a = Body $d $l 11 "Arial" 0 }
        $date = Body $d "2 April" 11; $date.ParagraphFormat.SpaceBefore = 24; $date.ParagraphFormat.Alignment = 2
        $o = Body $d "Dear Secretary," 11; $o.ParagraphFormat.SpaceBefore = 24
        foreach ($i in 1..3) { Body $d ($bake * 3) 11 "Arial" 10 | Out-Null }
        Body $d "Yours faithfully," 11 | Out-Null
        $sig = Body $d "Sam Okafor`vBaker in chief" 11; $sig.ParagraphFormat.SpaceBefore = 36 })
    "dt07" = @("an invoice: a heading block, lines with decimal tabs, totals, a shaded header", {
        param($d)
        A4 $d $false 60
        $t = Heading $d "INVOICE" 30 $sea "Arial"
        Body $d "Number 2026-041`tDate 3 March" 10 | Out-Null
        Body $d "To: Riverside Garden Club, 12 Church Street, Riverside" 10 | Out-Null
        $tb = $d.Tables.Add((Add $d ""), 7, 4); $tb.Borders.Enable = 0
        $rows = @(@("Item", "Quantity", "Price", "Amount"), @("Sourdough loaves", "40", "4.50", "180.00"), @("Seed rolls, dozen", "12", "6.20", "74.40"), @("Fruit cake, large", "3", "22.00", "66.00"), @("Delivery", "1", "15.00", "15.00"), @("", "", "Tax 5.5 %", "18.45"), @("", "", "Total", "353.85"))
        for ($r = 0; $r -lt 7; $r++) { for ($c = 0; $c -lt 4; $c++) { $cell = $tb.Cell($r + 1, $c + 1); $cell.Range.Text = $rows[$r][$c]; if ($c -gt 0) { $cell.Range.ParagraphFormat.Alignment = 2 } } }
        $tb.Rows.Item(1).Shading.BackgroundPatternColor = $ink; $tb.Rows.Item(1).Range.Font.Color = $white; $tb.Rows.Item(1).Range.Font.Bold = 1
        $tb.Rows.Item(7).Range.Font.Bold = 1; $tb.Rows.Item(7).Borders.Item(-1).LineStyle = 1; $tb.Rows.Item(7).Borders.Item(-1).LineWidth = 12
        $tb.Columns.Item(1).Width = 220
        $n = Body $d "Payment within thirty days, to the account on our letters. Thank you for your order." 9; $n.ParagraphFormat.SpaceBefore = 24; $n.Font.Color = $grey })
    "dt08" = @("a menu: centred serif, dotted leaders to the prices, a border around the page", {
        param($d)
        A4 $d $false 72
        $b = $d.Sections.Item(1).Borders; $b.Enable = -1; $b.OutsideLineStyle = 7; $b.OutsideColor = $rust
        $t = Heading $d "Le Moulin" 36 $rust; $t.ParagraphFormat.Alignment = 1
        $s = Body $d "Menu du printemps" 14 "Georgia"; $s.ParagraphFormat.Alignment = 1; $s.Font.Italic = 1
        foreach ($course in @(@("Entrées", "Velouté de petits pois, menthe", "9", "Asperges, œuf mollet", "12"), @("Plats", "Truite du lac, beurre blanc", "24", "Agneau de sept heures", "26", "Risotto aux morilles", "22"), @("Desserts", "Tarte fine aux pommes", "9", "Fraises, crème de la ferme", "8"))) {
            $h = Heading $d $course[0] 16 $ink; $h.ParagraphFormat.Alignment = 1; $h.ParagraphFormat.SpaceBefore = 18
            $h.ParagraphFormat.Borders.Item(-3).LineStyle = 1; $h.ParagraphFormat.Borders.Item(-3).Color = $rust
            for ($i = 1; $i -lt $course.Count; $i += 2) {
                $l = Body $d "$($course[$i])`t$($course[$i + 1])" 12 "Georgia"
                $l.ParagraphFormat.TabStops.Add(451, 2, 1) | Out-Null } } })
    "dt09" = @("a product sheet: a picture right, specifications, three tiles, a box to act", {
        param($d)
        A4 $d $false 54
        $t = Heading $d "The Field Bench" 30 $moss
        $p = Body $d ($bake + $lake) 11
        Picture $d $t $picture 330 120 210 140 0 | Out-Null
        Heading $d "Specifications" | Out-Null
        $tb = $d.Tables.Add((Add $d ""), 5, 2); $tb.Style = "Grid Table 1 Light"
        $v = @("Length", "180 cm", "Weight", "24 kg", "Wood", "Oak, from the valley", "Finish", "Oil, no varnish", "Seats", "Three")
        for ($i = 0; $i -lt 10; $i++) { $tb.Cell([math]::Floor($i / 2) + 1, ($i % 2) + 1).Range.Text = $v[$i] }
        $last = Body $d " " 11; $last.ParagraphFormat.SpaceBefore = 150
        $x = 54
        foreach ($w in "Made here", "Ten years", "Repaired free") {
            Band $d $last $x 560 150 90 $sand 5 | Out-Null
            Words $d $last ($x + 15) 590 120 40 $w 14 "Georgia" $ink $true 1 | Out-Null
            $x += 170 }
        Band $d $last 54 690 487 60 $moss | Out-Null
        Words $d $last 74 708 447 30 "Order before May for delivery in June" 15 "Arial" $white $true 1 | Out-Null })
    "dt10" = @("a programme over two pages: a table of times, rows in stripes, in German", {
        param($d)
        A4 $d $false 54
        $t = Heading $d "Gartentage am See" 28 $sea
        Body $d "Programm für Samstag und Sonntag, vom Hafen bis zur alten Mühle." 12 | Out-Null
        foreach ($day in "Samstag", "Sonntag") {
            Heading $d $day 16 $rust | Out-Null
            $tb = $d.Tables.Add((Add $d ""), 9, 3); $tb.Borders.Enable = 0
            $tb.Rows.Item(1).HeadingFormat = -1
            $tb.Cell(1, 1).Range.Text = "Zeit"; $tb.Cell(1, 2).Range.Text = "Programmpunkt"; $tb.Cell(1, 3).Range.Text = "Ort"
            $tb.Rows.Item(1).Range.Font.Bold = 1; $tb.Rows.Item(1).Shading.BackgroundPatternColor = $sea; $tb.Rows.Item(1).Range.Font.Color = $white
            $items = "Führung durch den Rosengarten", "Vortrag: Wasser im Garten", "Mittagessen am Hafen", "Werkstatt: Obstbäume schneiden", "Konzert des Chors", "Markt der Gärtnereien", "Kinderprogramm", "Abschluss am See"
            for ($r = 2; $r -le 9; $r++) {
                $tb.Cell($r, 1).Range.Text = "$(8 + $r):00"; $tb.Cell($r, 2).Range.Text = $items[$r - 2]; $tb.Cell($r, 3).Range.Text = @("Hafen", "Mühle", "Rathaus", "Garten")[$r % 4]
                if ($r % 2) { $tb.Rows.Item($r).Shading.BackgroundPatternColor = $paper } }
            $tb.Columns.Item(1).Width = 60; $tb.Columns.Item(2).Width = 300
            Body $d ($walks * 2) 10.5 | Out-Null
            if ($day -eq "Samstag") { Add-Break $d 7 } } })
}
