$ErrorActionPreference = 'Stop'
$folder = Split-Path -Parent $PSScriptRoot
$finalDocx = (Get-ChildItem -LiteralPath $folder -Filter 'Qudo_JSON_*.docx' | Select-Object -First 1).FullName
$finalDoc = [System.IO.Path]::ChangeExtension($finalDocx, '.doc')
$docxPath = Join-Path $PSScriptRoot 'manual.docx'
$docPath = Join-Path $PSScriptRoot 'manual.doc'
Copy-Item -LiteralPath $finalDocx -Destination $docxPath -Force
$pdfPath = Join-Path $PSScriptRoot 'manual_word.pdf'
$legacyPdf = Join-Path $PSScriptRoot 'manual_legacy.pdf'
Write-Output 'Creating document renderer'
$wordApp = New-Object -ComObject KWPS.Application
Write-Output 'Document renderer created'
$wordApp.Visible = $false
$wordApp.DisplayAlerts = 0
$wordApp.ScreenUpdating = $false
$wordDoc = $null
try {
    $wordDoc = $wordApp.Documents.Open($docxPath, $false, $false)
    Write-Output 'Opened document'
    Write-Output 'Exporting PDF'
    $wordDoc.ExportAsFixedFormat($pdfPath, 17)
    Write-Output "DOCX pages: $($wordDoc.ComputeStatistics(2))"
    $wordDoc.SaveAs2($docPath, 0)
    $wordDoc.ExportAsFixedFormat($legacyPdf, 17)
    Write-Output "DOC pages: $($wordDoc.ComputeStatistics(2))"
    $wordDoc.Close(0)
    $wordDoc = $null
    Copy-Item -LiteralPath $docxPath -Destination $finalDocx -Force
    Copy-Item -LiteralPath $docPath -Destination $finalDoc -Force
} finally {
    if ($null -ne $wordDoc) { $wordDoc.Close(0) }
    $wordApp.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($wordApp) | Out-Null
}
