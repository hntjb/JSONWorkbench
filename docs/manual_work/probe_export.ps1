param([string]$Name = 'nofooter')
$ErrorActionPreference='Stop'
$app=New-Object -ComObject Word.Application
$app.Visible=$false
$app.DisplayAlerts=0
try {
 $d=$app.Documents.Open((Join-Path $PSScriptRoot "$Name.docx"))
 Write-Output "Opened $Name"
 $d.ExportAsFixedFormat((Join-Path $PSScriptRoot "$Name.pdf"),17)
 Write-Output "Exported $Name"
 $d.Close(0)
} finally { $app.Quit() }
