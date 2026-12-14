param([switch]$CheckMail)

$ErrorActionPreference = 'Stop'
$server = Join-Path $PSScriptRoot 'lab8\build\vs\x64\Debug\ConcurrentServer.exe'
if (-not $CheckMail -and -not (Test-Path -LiteralPath $server -PathType Leaf)) {
    throw 'Build ConcurrentServer in Debug/x64 first. Keep this script in the repository root.'
}
$python = 'py'
$options = @('-3')
if ($CheckMail -and $env:OS -ne 'Windows_NT') {
    $python = 'python3'
    $options = @()
}
& $python @options --version
if ($LASTEXITCODE -ne 0) { throw 'Python 3 is required.' }

$keys = @('LAB8_IMAP_HOST', 'LAB8_IMAP_USER', 'LAB8_SCHEDULE_SENDER', 'LAB8_IMAP_PASSWORD', 'LAB8_IMAP_PORT')
$previous = @{}
foreach ($key in $keys) { $previous[$key] = [Environment]::GetEnvironmentVariable($key) }
$file = Join-Path $PSScriptRoot '.env'
$passwordPointer = [IntPtr]::Zero
try {
    if (Test-Path -LiteralPath $file -PathType Leaf) {
        $settings = @{}
        foreach ($line in [IO.File]::ReadAllLines($file)) {
            $pair = $line -split '=', 2
            if ($pair.Count -eq 2 -and $keys -contains $pair[0].Trim()) {
                $settings[$pair[0].Trim()] = $pair[1].Trim()
            }
        }
        if (-not $settings['LAB8_IMAP_PORT']) { $settings['LAB8_IMAP_PORT'] = '993' }
        foreach ($key in $keys) {
            if (-not $settings[$key]) { throw "Missing $key in .env" }
            [Environment]::SetEnvironmentVariable($key, $settings[$key])
        }
    } else {
        $env:LAB8_IMAP_HOST = (Read-Host 'IMAP host').Trim()
        $env:LAB8_IMAP_USER = (Read-Host 'Server mailbox email').Trim()
        $env:LAB8_SCHEDULE_SENDER = (Read-Host 'Administrator email').Trim()
        $secret = Read-Host 'Mailbox app password' -AsSecureString
        $passwordPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
        $env:LAB8_IMAP_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($passwordPointer)
    }
    Push-Location $PSScriptRoot
    try {
        if ($CheckMail) {
            $body = & $python @options lab8/read_schedule_mail.py
            if ($LASTEXITCODE -ne 0) { throw 'IMAP check failed.' }
            if ($body) { Write-Host 'IMAP OK: schedule message found (not validated by C++).' }
            else { Write-Host 'IMAP OK: no matching schedule message.' }
            return
        }
        & $server 9301 ServiceLibrary.dll '\\.\pipe\TestConsole' 9300 TestServer 180000 10
        if ($LASTEXITCODE -ne 0) { throw "Server exited with code $LASTEXITCODE" }
    } finally { Pop-Location }
} finally {
    foreach ($key in $keys) { [Environment]::SetEnvironmentVariable($key, $previous[$key]) }
    if ($passwordPointer -ne [IntPtr]::Zero) {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($passwordPointer)
        $secret.Dispose()
    }
}
