# PROTOTYPE - NOT FOR PRODUCTION
# Run from CoopHost.cmd or CoopJoin.cmd. -CheckOnly never starts an editor.
param(
    [Parameter(Mandatory)][ValidateSet('Host','Guest')][string]$Role,
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'

function Test-CoopAddress([string]$Address) {
    # Require an unambiguous decimal IPv4 literal, even on older .NET versions.
    if ($Address -cnotmatch '^(0|[1-9][0-9]{0,2})(\.(0|[1-9][0-9]{0,2})){3}$') { return $false }
    $octets = [int[]]($Address.Split('.'))
    if ($octets -gt 255) { return $false }
    return ($Address -eq '127.0.0.1' -or $octets[0] -eq 10 -or
        ($octets[0] -eq 192 -and $octets[1] -eq 168) -or
        ($octets[0] -eq 172 -and $octets[1] -ge 16 -and $octets[1] -le 31) -or
        ($octets[0] -eq 100 -and $octets[1] -ge 64 -and $octets[1] -le 127))
}

function Get-CoopAddresses {
    $addresses = foreach ($adapter in [Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces()) {
        if ($adapter.OperationalStatus -ne 'Up') { continue }
        foreach ($entry in $adapter.GetIPProperties().UnicastAddresses) {
            $ip = $entry.Address.ToString()
            if ($ip -ne '127.0.0.1' -and (Test-CoopAddress $ip)) { $ip }
        }
    }
    $addresses | Sort-Object -Unique
    '127.0.0.1'
}

function Test-CoopInstance([string]$Line, [string]$ProjectPath, [string]$InstanceName) {
    $exactPath = '(?:^|\s)"?' + [regex]::Escape($ProjectPath.Replace('/','\')) + '"?(?=\s|$)'
    $exactRole = '(?:^|\s)-' + [regex]::Escape($InstanceName) + '(?=\s|$)'
    return ($Line.Replace('/','\') -match $exactPath -and $Line -match $exactRole)
}

function New-CoopCode {
    $bytes = New-Object byte[] 16
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    return [BitConverter]::ToString($bytes).Replace('-','').ToLowerInvariant()
}

$engineRoot = if ($env:UE_58_ROOT) { $env:UE_58_ROOT } else { "$env:ProgramFiles\Epic Games\UE_5.8" }
$editor = Join-Path $engineRoot 'Engine\Binaries\Win64\UnrealEditor.exe'
$project = Join-Path $PSScriptRoot 'PostOffice.uproject'
if (-not (Test-Path -LiteralPath $editor -PathType Leaf)) { throw 'Unreal Editor 5.8 bulunamadı. UE_58_ROOT yolunu kontrol edin.' }
if (-not (Test-Path -LiteralPath $project -PathType Leaf)) { throw 'PostOffice.uproject bulunamadı. Oyun klasörünün tamamını kopyalayın.' }

$isHostRole = $Role -eq 'Host'
$instance = if ($isHostRole) { 'CoopHost' } else { 'CoopGuest' }
if ($CheckOnly) {
    $address = '127.0.0.1'
    $code = New-CoopCode
} elseif ($isHostRole) {
    Write-Host 'PostOffice  |  Ortak vardiya aç'
    Write-Host 'Arkadaşınızın ulaşabildiği yerel ağ veya özel ağ adresini seçin.'
    $options = @(Get-CoopAddresses)
    for ($i = 0; $i -lt $options.Count; $i++) {
        $note = if ($options[$i] -eq '127.0.0.1') { '  (yalnızca bu bilgisayar)' } else { '' }
        Write-Host ('  {0}) {1}{2}' -f ($i + 1), $options[$i], $note)
    }
    $pick = 0
    if (-not [int]::TryParse((Read-Host 'Adres numarası'), [ref]$pick) -or $pick -lt 1 -or $pick -gt $options.Count) {
        throw 'Listede yer alan bir adres numarası seçin.'
    }
    $address = $options[$pick - 1]
    $code = New-CoopCode
} else {
    Write-Host 'PostOffice  |  Ortak vardiyaya katıl'
    $invite = (Read-Host 'Davet satırını veya ev sahibinin özel IPv4 adresini girin').Trim() -split '\s+', 2
    $address = $invite[0]
    if (-not (Test-CoopAddress $address)) { throw 'Yalnızca yerel veya özel ağ IPv4 adresi kullanın.' }
    $code = if ($invite.Count -eq 2) { $invite[1] } else { (Read-Host 'Oturum kodu').Trim() }
    if ($code -notmatch '^[0-9a-f]{32}$') { throw 'Oturum kodu 32 karakter olmalı. Güncel davet satırını isteyin.' }
}

$userDir = $PSScriptRoot.Replace('\','/') + '/Saved/' + $instance + '/'
$startInfo = New-Object System.Diagnostics.ProcessStartInfo
$startInfo.FileName = $editor
$startInfo.WorkingDirectory = $PSScriptRoot
$startInfo.UseShellExecute = $false
$startInfo.EnvironmentVariables['POST_COOP_ROLE'] = $Role.ToLowerInvariant()
$startInfo.EnvironmentVariables['POST_COOP_IP'] = $address
$startInfo.EnvironmentVariables['POST_COOP_CODE'] = $code.ToLowerInvariant()
$startInfo.Arguments = @(
    ('"{0}" "/Game/Night/ArchiveShiftTillNightEchoLobbyStudioCampaign"' -f $project)
    '-Campaign -game -PostShift -NightShift -RoomEchoes -LobbyMail -LayeredPaper -HallVisibility'
    ('-Coop -{0} -UserDir="{1}" -abslog="{1}Saved/Logs/{0}.log"' -f $instance, $userDir)
    '-windowed -ResX=1440 -ResY=810 -NoSplash -NoLiveCoding -NoP4 -NoAnalytics -NoAutoReimport'
    '-NoAssetRegistryCacheWrite -ExecCmds="t.IdleWhenNotForeground 0"'
) -join ' '
if ($CheckOnly) { Write-Host $startInfo.Arguments; return }

# Serialize the check and spawn so two quick double-clicks cannot open two writers.
$gate = New-Object Threading.Mutex($false, ('Local\PostOffice-Launch-' + $instance))
try {
    try { $acquired = $gate.WaitOne(10000) } catch [Threading.AbandonedMutexException] { $acquired = $true }
    if (-not $acquired) { throw 'Başlatıcı meşgul. Tekrar deneyin.' }
    $running = Get-CimInstance Win32_Process -Filter "Name = 'UnrealEditor.exe'" | Where-Object {
        $_.CommandLine -and (Test-CoopInstance $_.CommandLine $project $instance)
    }
    if ($running) { throw 'Bu klasörde aynı oyuncu zaten açık.' }
    $game = [Diagnostics.Process]::Start($startInfo)
    $game.Dispose()
} finally {
    if ($acquired) { $gate.ReleaseMutex() }
    $gate.Dispose()
}
if ($isHostRole) {
    Write-Host 'TCP 47651  |  Davet satırını yalnızca arkadaşınıza özel olarak gönderin.'
    Write-Host "$address $code" -ForegroundColor Cyan
    Write-Host 'Oturum açık kaldıkça aynı davetle yeniden katılabilir.'
    [void](Read-Host 'Bu pencereyi kapatmak için Enter tuşuna basın. Oyun açık kalır')
}
