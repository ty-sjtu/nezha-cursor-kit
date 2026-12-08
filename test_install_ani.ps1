$ErrorActionPreference = 'Stop'
$stockDir = Join-Path $env:WINDIR 'Cursors'
$ani = Get-ChildItem -LiteralPath $stockDir -Filter '*.ani' -File | Select-Object -First 1
$cur = Get-ChildItem -LiteralPath $stockDir -Filter '*.cur' -File | Select-Object -First 1
if (!$ani -or !$cur) { throw 'This Windows test requires one stock ANI and one stock CUR.' }
$names = @('normal_select','help_select','working_in_background','busy','precision_select',
    'text_select','handwriting','unavailable','vertical_resize','horizontal_resize',
    'diagonal_resize_nwse','diagonal_resize_nesw','move','alternate_select','link_select',
    'location_select','person_select')
$temp = New-Item -Type Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ('nezha-ani-test-' + [guid]::NewGuid()))
try {
    $script = Join-Path $temp.FullName 'theme.ps1'
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'theme.ps1') -Destination $script
    foreach ($name in $names) {
        Copy-Item -LiteralPath $ani.FullName -Destination (Join-Path $temp.FullName ($name + '.ani'))
    }
    & $script -Mode Check
    $last = Join-Path $temp.FullName 'person_select.ani'
    foreach ($invalid in 'static','empty-animation','missing') {
        if ($invalid -eq 'static') { Copy-Item -LiteralPath $cur.FullName -Destination $last -Force }
        elseif ($invalid -eq 'empty-animation') {
            # Syntactically valid RIFF/ACON wrapper, with no animation data for Windows to load.
            [IO.File]::WriteAllBytes($last, [byte[]](82,73,70,70,4,0,0,0,65,67,79,78))
        }
        else { Remove-Item -LiteralPath $last }
        $rejected = $false
        try { & $script -Mode Check } catch {
            if ($invalid -eq 'empty-animation' -and $_.Exception.Message -notlike 'Windows could not load *') { throw }
            $rejected = $true
        }
        if (!$rejected) { throw "Check accepted a $invalid animated cursor." }
    }
    Write-Output 'PASS: Windows ANI accepted; renamed CUR, empty animation and missing cursor rejected.'
} finally {
    Get-ChildItem -LiteralPath $temp.FullName -File | ForEach-Object { Remove-Item -LiteralPath $_.FullName }
    [IO.Directory]::Delete($temp.FullName)
}
