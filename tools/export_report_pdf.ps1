param([Parameter(Mandatory)][string]$DocxPath, [Parameter(Mandatory)][string]$PdfPath, [Parameter(Mandatory)][int]$ExpectedFigures)
$ErrorActionPreference = 'Stop'
$word = $null
$document = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $word.AutomationSecurity = 3
    $document = $word.Documents.Open([ref]$DocxPath, [ref]$false, [ref]$true, [ref]$false)
    $document.Repaginate()
    if ($document.InlineShapes.Count -ne $ExpectedFigures) { throw "Word opened $($document.InlineShapes.Count) of $ExpectedFigures inline figures." }
    $document.ExportAsFixedFormat($PdfPath, 17)
    Write-Output ("Microsoft Word {0}, build {1}" -f $word.Version, $word.Build)
} finally {
    if ($null -ne $document) {
        $document.Close([ref]0)
        [void][Runtime.InteropServices.Marshal]::ReleaseComObject($document)
    }
    if ($null -ne $word) {
        $word.Quit([ref]0)
        [void][Runtime.InteropServices.Marshal]::ReleaseComObject($word)
    }
}
