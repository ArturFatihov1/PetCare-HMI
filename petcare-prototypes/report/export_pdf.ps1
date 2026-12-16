$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$docx = Join-Path $root "Отчёт_ЛР1_Фатихов.docx"
$pdf = Join-Path $root "Отчёт_ЛР1_Фатихов.pdf"
$tmpDir = Join-Path $env:LOCALAPPDATA "Temp\opencode"
New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null
$tmpDocx = Join-Path $tmpDir "final_report.docx"
$tmpPdf = Join-Path $tmpDir "final_report.pdf"

Copy-Item $docx $tmpDocx -Force
if (Test-Path $tmpPdf) { Remove-Item $tmpPdf -Force }

& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "pdf_export_generic.ps1") -In $tmpDocx
if ($LASTEXITCODE -ne 0) { throw "Word export failed with code $LASTEXITCODE" }
if (-not (Test-Path $tmpPdf)) { throw "PDF not created in temp" }

Copy-Item $tmpPdf $pdf -Force
$info = Get-Item $pdf
Write-Output "saved $($info.FullName) size=$($info.Length)"
