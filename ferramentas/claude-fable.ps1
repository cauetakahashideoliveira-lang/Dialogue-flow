<#
Lançador do Claude Code para a conta do Fable, em paralelo com a conta principal.

Uso (num PowerShell comum):
  powershell -ExecutionPolicy Bypass -File $HOME\claude-fable.ps1 -Assinatura     # cobra do plano (Max)
  powershell -ExecutionPolicy Bypass -File $HOME\claude-fable.ps1                 # cobra da chave de API
  ... -Pasta C:\dev\dialogue-flow      abre noutra pasta (padrão: C:\dev)
  ... -Modelo opus                     outro modelo (padrão: fable)
  ... -SoMostrar                       só mostra o que faria, sem abrir o claude
  ... qualquer outro argumento         vai direto para o claude (ex.: --resume, -p "pergunta")

O que faz:
  - CLAUDE_CONFIG_DIR = %USERPROFILE%\.claude-fable: login, plugins, MCPs e CLAUDE.md global separados da conta
    principal, que continua em %USERPROFILE%\.claude. As duas contas rodam ao mesmo tempo sem uma deslogar a outra.
  - -Assinatura tira a ANTHROPIC_API_KEY SÓ deste processo. A variável do Windows continua valendo para o resto
    do PC (delegar.ps1 e a fábrica continuam na API). Sem -Assinatura, o claude cobra por token da chave.
  - Não muda nenhuma variável do Windows nem arquivo fora de %USERPROFILE%\.claude-fable.
Na primeira vez com -Assinatura: digite /login dentro do claude e entre com a conta do plano.
#>
param(
    [switch]$Assinatura,
    [string]$Pasta = 'C:\dev',
    [string]$Modelo = 'fable',
    [switch]$SoMostrar,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Resto
)
$ErrorActionPreference = 'Stop'

$env:CLAUDE_CONFIG_DIR = Join-Path $env:USERPROFILE '.claude-fable'
if (-not (Test-Path $env:CLAUDE_CONFIG_DIR)) {
    New-Item -ItemType Directory -Path $env:CLAUDE_CONFIG_DIR | Out-Null
}

if ($Assinatura) {
    Remove-Item Env:ANTHROPIC_API_KEY -ErrorAction SilentlyContinue
    Remove-Item Env:ANTHROPIC_AUTH_TOKEN -ErrorAction SilentlyContinue
    $cobranca = 'assinatura (plano da conta logada nesta config)'
}
elseif ($env:ANTHROPIC_API_KEY) {
    $cobranca = 'CHAVE DE API (cobra por token; precisa de crédito na conta da API)'
}
else {
    $cobranca = 'assinatura (não há ANTHROPIC_API_KEY neste processo)'
}

$claude = Get-Command claude -ErrorAction SilentlyContinue
if (-not $claude) {
    Write-Host 'O comando claude não está no PATH deste terminal.' -ForegroundColor Red
    exit 1
}
if (Test-Path $Pasta) {
    Set-Location $Pasta
}
else {
    Write-Host "Pasta não encontrada: $Pasta (fico em $(Get-Location))" -ForegroundColor Yellow
}

try { $Host.UI.RawUI.WindowTitle = "Claude Fable - $cobranca" } catch { }
Write-Host "Config:   $env:CLAUDE_CONFIG_DIR"
Write-Host "Cobrança: $cobranca"
Write-Host "Pasta:    $(Get-Location)"
Write-Host "Modelo:   $Modelo"
if ($SoMostrar) {
    Write-Host "Comando:  claude --model $Modelo $Resto"
    exit 0
}

& $claude.Source --model $Modelo @Resto
exit $LASTEXITCODE
