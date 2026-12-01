# Exports a deck in slides/ to PDF with Microsoft PowerPoint. The default is the long backup deck.
#   powershell -NoProfile -ExecutionPolicy Bypass -File slides/src/export_pdf.ps1 [png_dir] [deck.pptx]
#   powershell -NoProfile -ExecutionPolicy Bypass -File slides/src/export_pdf.ps1 -Deck CIS4930_GROUP1_FINALPROJECT_SLIDES.pptx
# With png_dir, also writes one PNG per slide there (for checking the layout).
param([string]$PngDir = '', [string]$Deck = 'CIS4930_GROUP1_FINALPROJECT_BACKUP_SLIDES.pptx')
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$pptx = Resolve-Path (Join-Path $here (Join-Path '..' $Deck))
$pdf = [System.IO.Path]::ChangeExtension([string]$pptx, '.pdf')
$app = New-Object -ComObject PowerPoint.Application
$pres = $null
try {
    $pres = $app.Presentations.Open([string]$pptx, $true, $false, $false)
    $pres.SaveAs([string]$pdf, 32)
    if ($PngDir) {
        New-Item -ItemType Directory -Force $PngDir | Out-Null
        foreach ($s in $pres.Slides) { $s.Export((Join-Path $PngDir ('s{0:D2}.png' -f $s.SlideIndex)), 'PNG', 1600, 900) }
    }
    Write-Output "slides: $($pres.Slides.Count); wrote $pdf"
} finally {
    if ($pres) { $pres.Close() }
    $app.Quit()
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}
