param([ValidateSet('Install','Restore','Check')][string]$Mode='Check')
$ErrorActionPreference = 'Stop'
$files = [ordered]@{
    Arrow='normal_select'; Help='help_select'; AppStarting='working_in_background'; Wait='busy'
    Crosshair='precision_select'; IBeam='text_select'; NWPen='handwriting'; No='unavailable'
    SizeNS='vertical_resize'; SizeWE='horizontal_resize'; SizeNWSE='diagonal_resize_nwse'
    SizeNESW='diagonal_resize_nesw'; SizeAll='move'; UpArrow='alternate_select'
    Hand='link_select'; Pin='location_select'; Person='person_select'
}
$roles = @('') + @($files.Keys)
$dir = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Cursors\NezhaFengHuo'
$backup = Join-Path $dir 'previous.clixml'
if (-not ('NezhaAnimatedCursor' -as [type])) { Add-Type -TypeDefinition @'
using System.Runtime.InteropServices;
public static class NezhaAnimatedCursor {
    [DllImport("user32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    public static extern bool SystemParametersInfo(uint a, uint b, System.IntPtr c, uint d);
    [DllImport("user32.dll", CharSet=CharSet.Unicode, ExactSpelling=true, SetLastError=true)]
    public static extern System.IntPtr LoadCursorFromFileW(string path);
    [DllImport("user32.dll", ExactSpelling=true)]
    public static extern bool DestroyCursor(System.IntPtr cursor);
}
'@
}
if ($Mode -ne 'Restore') {
    foreach ($file in $files.Values) {
        $path = Join-Path $PSScriptRoot ($file + '.ani')
        $stream = [IO.File]::OpenRead($path)
        try {
            $header = New-Object byte[] 12
            if ($stream.Read($header,0,12) -ne 12 -or
                [Text.Encoding]::ASCII.GetString($header,0,4) -ne 'RIFF' -or
                [Text.Encoding]::ASCII.GetString($header,8,4) -ne 'ACON' -or
                [BitConverter]::ToUInt32($header,4) -ne $stream.Length - 8) {
                throw "Invalid RIFF/ACON cursor: $path"
            }
        } finally { $stream.Dispose() }
        $handle = [NezhaAnimatedCursor]::LoadCursorFromFileW($path)
        if ($handle -eq [IntPtr]::Zero) {
            throw "Windows could not load $path (Win32 error $([Runtime.InteropServices.Marshal]::GetLastWin32Error()))."
        }
        [void][NezhaAnimatedCursor]::DestroyCursor($handle)
    }
}
if ($Mode -eq 'Check') { Write-Output 'Windows loaded all 17 animated cursor resources.'; return }
$registry = [Microsoft.Win32.Registry]::CurrentUser
$key = $registry.OpenSubKey('Control Panel\Cursors',$true)
if ($null -eq $key) { throw 'Current user cursor settings are unavailable.' }
function Read-Previous {
    $values=@(Import-Clixml -LiteralPath $backup)
    if ($values.Count -ne $roles.Count -or (@($values | Select-Object -ExpandProperty Name -Unique)).Count -ne $roles.Count) { throw 'Invalid cursor backup.' }
    foreach ($v in $values) { if($roles -notcontains $v.Name) {throw 'Unexpected entry in cursor backup.'} }
    return $values
}
function Restore-Previous {
    foreach ($v in (Read-Previous)) {
        if ($v.Exists) {$key.SetValue($v.Name,$v.Value,[Microsoft.Win32.RegistryValueKind]$v.Kind)}
        else {$key.DeleteValue($v.Name,$false)}
    }
}
function Refresh-Cursors {
    if(![NezhaAnimatedCursor]::SystemParametersInfo(0x57,0,[IntPtr]::Zero,2)){throw 'Windows could not refresh the cursor scheme.'}
}
try {
    if ($Mode -eq 'Restore') {
        if(!(Test-Path -LiteralPath $backup)){ Write-Output 'No active backup to restore.'; return }
        Restore-Previous
        Refresh-Cursors
        $archive = Join-Path $dir ('previous-restored-' + [guid]::NewGuid() + '.clixml')
        [IO.File]::Move($backup,$archive)
        Write-Output "Previous cursors restored. Backup retained in $archive"
        return
    }
    [IO.Directory]::CreateDirectory($dir) | Out-Null
    foreach($file in $files.Values) {
        $name=$file+'.ani'
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $name) -Destination (Join-Path $dir $name) -Force
    }
    if(!(Test-Path -LiteralPath $backup)){
        $previous=foreach($role in $roles) {
            $exists=$key.GetValueNames() -contains $role
            [pscustomobject]@{Name=$role; Exists=$exists; Kind=if($exists){$key.GetValueKind($role).ToString()}; Value=$key.GetValue($role,$null,[Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)}
        }
        $staging=$backup+'.'+[guid]::NewGuid().ToString('N')
        $previous | Export-Clixml -LiteralPath $staging
        [IO.File]::Move($staging,$backup)
    }
    $null=Read-Previous
    try {
        $key.SetValue('','Nezha - Feng Huo')
        foreach($role in $files.Keys){$key.SetValue($role,(Join-Path $dir ($files[$role]+'.ani')))}
        Refresh-Cursors
    } catch {Restore-Previous; throw}
    Write-Output 'Nezha cursors applied. Use restore.cmd to switch back.'
} finally {$key.Dispose()}
