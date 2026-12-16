param([string]$In = "C:\Users\laten\AppData\Local\Temp\opencode\report_noimg.docx")
$pdf = [System.IO.Path]::ChangeExtension($In, ".pdf")
if (Test-Path $pdf) { Remove-Item $pdf -Force }
function Log($m) { Write-Output ("[{0:HH:mm:ss}] {1}" -f (Get-Date), $m) }
$word = New-Object -ComObject Word.Application
$word.Visible = $false; $word.DisplayAlerts = 0; $word.AutomationSecurity = 3
try {
    Log "open $In"
    $doc = $word.Documents.Open($In, $false, $true)
    Log "opened"
    $doc.Fields.Update() | Out-Null
    Log ("pages=" + $doc.ComputeStatistics(2))
    $doc.ExportAsFixedFormat($pdf, 17, $false, 1, 0, 0, 0, 0, $true, $true, 0, $true, $true, $false)
    Log "export returned"
    $doc.Close($false)
} finally { $word.Quit() }
if (Test-Path $pdf) { Log "pdf size $((Get-Item $pdf).Length)" } else { Log "no pdf" }
