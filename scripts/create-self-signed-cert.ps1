# Create a self-signed code signing certificate and export to .pfx
# Run in PowerShell (as Administrator if using -StoreLocation LocalMachine)
# Usage: .\scripts\create-self-signed-cert.ps1 [-OutputDir "path"] [-Password "secret"] [-Subject "CN=Your Name"]

param(
    [string]$OutputDir = ".",
    [string]$Password = "change-me",
    [string]$Subject = "CN=ComfyRunner",
    [int]$ValidMonths = 36
)

$cert = New-SelfSignedCertificate `
    -Type CodeSigningCert `
    -Subject $Subject `
    -CertStoreLocation "Cert:\CurrentUser\My" `
    -NotAfter (Get-Date).AddMonths($ValidMonths) `
    -KeyUsage DigitalSignature `
    -KeyAlgorithm RSA `
    -KeyLength 2048

$thumbprint = $cert.Thumbprint
$pfxPath = Join-Path (Resolve-Path $OutputDir) "comfyrunner-code-sign.pfx"

$securePassword = ConvertTo-SecureString -String $Password -Force -AsPlainText
Export-PfxCertificate -Cert $cert -FilePath $pfxPath -Password $securePassword | Out-Null

# Remove from store so it only exists in the .pfx file
Remove-Item -Path "Cert:\CurrentUser\My\$thumbprint" -Force

Write-Host "Created: $pfxPath"
Write-Host "Subject: $Subject"
Write-Host "Password: $Password"
Write-Host ""
Write-Host "Build with:"
Write-Host "  `$env:CSC_LINK = `"$((Resolve-Path $pfxPath).Path)`""
Write-Host "  `$env:CSC_KEY_PASSWORD = `"$Password`""
Write-Host "  npm run build"
Write-Host ""
Write-Host "Note: Self-signed certs show 'Unknown publisher' on other PCs unless the cert is installed in Trusted Publishers (internal/testing only)."
