param(
    [Parameter(Mandatory = $true)][string]$PlanPath,
    [switch]$ValidateOnly
)

$ErrorActionPreference = 'Stop'
$stage = [IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($PlanPath))
$resultPath = Join-Path $stage 'result.json'
$download = Join-Path $stage 'update.exe'
$cancelPath = Join-Path $stage 'cancel'
$backup = $null
$candidate = $null
$target = $null
$replaced = $false
$parentExited = $false
$restartHidden = Test-Path -LiteralPath (Join-Path $stage 'restart-hidden')
$encoding = New-Object System.Text.UTF8Encoding($false)

function Write-Result([string]$state, [string]$message) {
    $result = @{ state = $state; message = $message; backup = $backup }
    [IO.File]::WriteAllText($resultPath, ($result | ConvertTo-Json -Compress), $encoding)
}

function Get-Sha256([string]$path) {
    # Windows PowerShell can inherit PowerShell 7's module path from a launcher.
    # Use .NET directly so verification does not depend on module discovery.
    $algorithm = [Security.Cryptography.SHA256]::Create()
    $stream = $null
    try {
        $stream = [IO.File]::OpenRead($path)
        return [BitConverter]::ToString($algorithm.ComputeHash($stream)).Replace('-', '').ToLowerInvariant()
    } finally {
        if ($null -ne $stream) { $stream.Dispose() }
        $algorithm.Dispose()
    }
}

function Start-UpdatedApp([string]$path) {
    $options = @{ FilePath = $path; WorkingDirectory = [IO.Path]::GetDirectoryName($path); WindowStyle = 'Normal'; PassThru = $true }
    if ($restartHidden) {
        $options.WindowStyle = 'Hidden'
        $options.ArgumentList = @('--update-background')
    }
    return Start-Process @options
}

try {
    if ([IO.Path]::GetFileName($PlanPath) -ne 'plan.json' -or
        [IO.Path]::GetFileName($stage) -notmatch '^[0-9a-f]{32}$') {
        throw 'Invalid update plan location.'
    }
    $plan = Get-Content -LiteralPath $PlanPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($plan.schema -ne 1 -or $plan.sha256 -notmatch '^[0-9a-fA-F]{64}$' -or $plan.parent_pid -le 0) {
        throw 'Invalid update plan.'
    }
    $target = [IO.Path]::GetFullPath([string]$plan.target)
    if ([IO.Path]::GetExtension($target) -ne '.exe') { throw 'The target is not an executable.' }
    foreach ($path in @($download, $target)) {
        if ((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw 'Update files must not be reparse points.'
        }
    }
    $parentProcess = [Diagnostics.Process]::GetProcessById([int]$plan.parent_pid)
    $parentPath = [IO.Path]::GetFullPath($parentProcess.MainModule.FileName)
    if (-not [string]::Equals($parentPath, $target, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'The target does not match the running application.'
    }
    $actualHash = Get-Sha256 $download
    if (-not [string]::Equals($actualHash, $plan.sha256, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Update checksum verification failed.'
    }
    if ($ValidateOnly) { exit 0 }
    if (Test-Path -LiteralPath $cancelPath) { throw 'Update cancelled.' }
    [IO.File]::WriteAllText((Join-Path $stage 'ready'), 'ready', $encoding)
    if (-not $parentProcess.WaitForExit(120000)) { throw 'The application did not exit; the installed copy was left unchanged.' }
    $parentExited = $true
    if (Test-Path -LiteralPath $cancelPath) { throw 'Update cancelled.' }

    # Copy beside the target first so atomic replacement also works when a
    # portable executable is on another drive than the protected staging area.
    $candidate = Join-Path ([IO.Path]::GetDirectoryName($target)) ('.SeeSyst-' + [guid]::NewGuid().ToString('N') + '.new')
    [IO.File]::Copy($download, $candidate, $false)
    if (-not [string]::Equals((Get-Sha256 $candidate), $plan.sha256, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'The staged executable failed checksum verification.'
    }
    # The one-file bootloader can hold the executable briefly after its Python
    # child exits. Never kill the process or delete the installed executable.
    $backup = Join-Path ([IO.Path]::GetDirectoryName($target)) ('.SeeSyst-' + [guid]::NewGuid().ToString('N') + '.previous')
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        if (Test-Path -LiteralPath $cancelPath) { throw 'Update cancelled.' }
        try {
            [IO.File]::Replace($candidate, $target, $backup, $true)
            $replaced = $true
            break
        } catch {
            if ($attempt -eq 59) { throw }
            Start-Sleep -Milliseconds 500
        }
    }
    # Manual confirmation or the user's automatic-update preference authorizes
    # restarting. Background installs do not bring the main window forward.
    $next = Start-UpdatedApp $target
    if ($next.WaitForExit(5000) -and $next.ExitCode -ne 0) { throw 'The updated application failed to start.' }
    $replaced = $false # Later status/cleanup errors must not roll back a running app.
    Write-Result 'installed' ('Updated to ' + [string]$plan.version + '. A backup of the previous executable was retained.')
    Remove-Item -LiteralPath $download -Force -ErrorAction SilentlyContinue
} catch {
    $message = $_.Exception.Message
    if ($replaced -and $backup -and (Test-Path -LiteralPath $backup)) {
        try {
            $failedCopy = Join-Path ([IO.Path]::GetDirectoryName($target)) ('.SeeSyst-' + [guid]::NewGuid().ToString('N') + '.failed')
            [IO.File]::Replace($backup, $target, $failedCopy, $true)
            Write-Result 'rolled_back' ('The update was rolled back: ' + $message)
            $null = Start-UpdatedApp $target
        } catch {
            Write-Result 'failed' ('Automatic rollback could not finish. Previous executable: ' + $backup)
        }
    } else {
        Write-Result 'failed' $message
        # If shutdown succeeded but replacement failed, resume the unchanged
        # app so a background update cannot silently stop monitoring.
        if ($parentExited -and $target -and (Test-Path -LiteralPath $target) -and -not (Test-Path -LiteralPath $cancelPath)) {
            try { $null = Start-UpdatedApp $target } catch { }
        }
    }
    exit 1
}
