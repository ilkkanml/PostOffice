# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the tutorial display the whole Turkish alphabet at gameplay size?
# Draw the HUD from its local strings, without shipping a desktop font file.
param([switch]$Walk)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$cards = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'GuideCards.json') -Raw -Encoding utf8 | ConvertFrom-Json
if ($cards.Count -ne 32){throw 'Expected a 4 by 8 sheet'}
$sheet = 'T_FirstSale.png'
if ($Walk) {
    $cards[0][2] = ''
    $cards[0][3] = $cards[0][3].Replace('git',('y'+[char]252+'r'+[char]252))
    $sheet = 'T_WalkGuide.png'
}
$bitmap = [System.Drawing.Bitmap]::new(4096,2048,[System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
function New-GuideBrush([string]$hex){
    return [System.Drawing.SolidBrush]::new([System.Drawing.ColorTranslator]::FromHtml($hex))
}
function Write-GuideLine($str,$x,$y,$w,$h,$pt,$brush,$strong=$false,$center=$false){
    $type=if($strong){[System.Drawing.FontStyle]::Bold}else{[System.Drawing.FontStyle]::Regular}
    $fmt=[System.Drawing.StringFormat]::GenericTypographic.Clone()
    $fmt.FormatFlags=[System.Drawing.StringFormatFlags]::NoWrap
    $fmt.LineAlignment=[System.Drawing.StringAlignment]::Center
    if($center){$fmt.Alignment=[System.Drawing.StringAlignment]::Center}
    $area=[System.Drawing.RectangleF]::new($x,$y,$w,$h)
    do {
        $font=[System.Drawing.Font]::new('Segoe UI',$pt,$type,[System.Drawing.GraphicsUnit]::Pixel)
        if($graphics.MeasureString([string]$str,$font,3000,$fmt).Width -lt $w){break}
        $font.Dispose()
        $pt--
        if($pt -lt 33){throw "Too long for the card $str"}
    }while($true)
    $graphics.DrawString([string]$str,$font,$brush,$area,$fmt)
    $font.Dispose()
    $fmt.Dispose()
}
$base=New-GuideBrush '#10201e'
$face=New-GuideBrush '#172b29'
$gold=New-GuideBrush '#f0c175'
$paper=New-GuideBrush '#fff2d7'
$muted=New-GuideBrush '#44504b'
$green=New-GuideBrush '#8cd8b5'
$border=New-GuideBrush '#a47a48'
for($i=0;$i -lt $cards.Count;$i++){
    $id,$step,$key,$title,$copy=$cards[$i]
    $graphics.ResetTransform()
    $graphics.TranslateTransform(1024*($i%4),256*[math]::Floor($i/4))
    if($step -eq 0){
        # Marker occupies the central half of a cell. UV crops stay well inside padding.
        $graphics.FillRectangle($gold,274,12,476,160)
        $graphics.FillRectangle($base,282,20,460,144)
        if($id -eq 'left' -or $id -eq 'right'){
            $arrow=if($id -eq 'left'){'<  '+$title}else{$title+'  >'}
            Write-GuideLine $arrow 292 16 440 144 69 $gold $true $true
        }else{
            Write-GuideLine $title 292 16 440 144 77 $paper $true $true
            $graphics.FillPolygon($gold,[System.Drawing.Point[]]@([System.Drawing.Point]::new(444,172),[System.Drawing.Point]::new(580,172),[System.Drawing.Point]::new(512,243)))
        }
        continue
    }
    $accent=if($id -eq 'complete'){$green}else{$gold}
    $graphics.FillRectangle($base,0,0,1024,256)
    $graphics.FillRectangle($face,0,0,1024,76)
    $graphics.FillRectangle($border,0,0,1024,3)
    $graphics.FillRectangle($accent,0,0,10,256)
    $caption=if($id -eq 'complete'){'TAMAMLANDI'}else{'İLK SATIŞ'}
    Write-GuideLine $caption 42 5 353 65 36 $accent $true
    Write-GuideLine ("0$step / 06") 836 6 174 64 36 $paper $true $true
    for($k=1;$k -le 6;$k++){
        $color=if($k -le $step){$accent}else{$muted}
        $graphics.FillRectangle($color,(370+($k-1)*78),34,65,10)
    }
    $left=42
    if($key){
        $graphics.FillRectangle($accent,42,97,67,65)
        Write-GuideLine $key 42 94 67 65 49 $base $true $true
        $left=135
    }
    Write-GuideLine $title $left 82 (990-$left) 87 57 $paper $true
    Write-GuideLine $copy 42 171 954 62 43 $paper $true
}
$graphics.Dispose()
$bitmap.Save((Join-Path $PSScriptRoot $sheet),[System.Drawing.Imaging.ImageFormat]::Png)
$bitmap.Dispose()
Write-Output 'GUIDE atlas complete, 25 cards and seven markers'
