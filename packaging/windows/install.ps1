# Install or update KeyClick on Windows. In PowerShell:
#   irm https://raw.githubusercontent.com/mooosakhan/keyclick/main/packaging/windows/install.ps1 | iex
# Files fetched by PowerShell carry no Mark of the Web, so SmartScreen doesn't
# stop the unsigned installer, and it installs per-user, so there's no admin prompt.
# Runs through iex in the caller's session: no `exit`, and everything stays in one scope.

& {
  $ErrorActionPreference = "Stop"
  $ProgressPreference = "SilentlyContinue"  # the progress bar makes Invoke-WebRequest much slower
  [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

  if ($env:OS -ne "Windows_NT") {
    Write-Host "This installer is for Windows. See https://github.com/mooosakhan/keyclick for other systems."
    return
  }

  $url = "https://github.com/mooosakhan/keyclick/releases/latest/download/KeyClick-Setup.exe"
  $setup = Join-Path $env:TEMP "KeyClick-Setup.exe"

  Write-Host "Downloading KeyClick..."
  Invoke-WebRequest -Uri $url -OutFile $setup -UseBasicParsing

  Write-Host "Installing..."
  Get-Process KeyClick -ErrorAction SilentlyContinue | Stop-Process -Force
  # The installer opens KeyClick when it finishes.
  $p = Start-Process -FilePath $setup -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS" -Wait -PassThru
  Remove-Item $setup -ErrorAction SilentlyContinue
  if ($p.ExitCode -ne 0) {
    Write-Host "The installer stopped with code $($p.ExitCode). Download it from https://github.com/mooosakhan/keyclick/releases/latest instead."
    return
  }

  Write-Host ""
  Write-Host "Done. KeyClick is open and in your Start menu."
  Write-Host ""
  Write-Host "Enjoying KeyClick? A star on GitHub helps other people find it:"
  Write-Host "  https://github.com/mooosakhan/keyclick"
}
