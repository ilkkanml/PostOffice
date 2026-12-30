# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can the campaign print Turkish labels at arbitrary quantities?
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$bmp=[Drawing.Bitmap]::new(1024,1024)
$g=[Drawing.Graphics]::FromImage($bmp)
$g.Clear([Drawing.Color]::Black)
$g.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$font=[Drawing.Font]::new('Consolas',49,[Drawing.FontStyle]::Bold,[Drawing.GraphicsUnit]::Pixel)
$f=[Drawing.StringFormat]::new()
$f.Alignment=$f.LineAlignment=[Drawing.StringAlignment]::Center
$letters=@(286,287,304,305,350,351,8217,8211,8212,8594,8220,8221,8230,8226,8593,8595)
foreach($i in 32..255){
    $k=if($i -ge 128 -and $i -lt 144){$letters[$i-128]}else{$i}
    $g.DrawString([string][char]$k,$font,[Drawing.Brushes]::White,[Drawing.RectangleF]::new(($i%16)*64,[math]::Floor($i/16)*64,64,64),$f)
}
$g.Dispose()
$bmp.Save((Join-Path $PSScriptRoot 'T_Ledger.png'),[Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
