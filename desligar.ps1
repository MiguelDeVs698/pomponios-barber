# Faz o backup do banco e depois o desliga. Use no lugar do "pg_ctl stop" (veja o README).
# Encerre o site (Ctrl+C) antes. Não canalize nem redirecione a saída deste script.
$ErrorActionPreference = 'Continue'
Set-Location $PSScriptRoot
$pgctl = '.\.local\pgsql\bin\pg_ctl.exe'

& $pgctl -D .local\manual-postgres status *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host 'O banco já está desligado. Nenhum backup foi feito.'
    exit 0
}

Write-Host 'Fazendo backup...'
& .\.venv\Scripts\python.exe -m app.backup criar
$backupOk = $LASTEXITCODE -eq 0

# O banco é desligado mesmo se o backup falhar: um desligamento abrupto do Windows seria pior.
& $pgctl -D .local\manual-postgres -m fast -w stop

if (-not $backupOk) {
    Write-Host ''
    Write-Host '############################################################' -ForegroundColor Red
    Write-Host '  ATENÇÃO: o backup FALHOU (veja a mensagem acima).' -ForegroundColor Red
    Write-Host '  O banco foi desligado normalmente; nenhum dado foi perdido,' -ForegroundColor Red
    Write-Host '  mas resolva o problema antes da próxima sessão.' -ForegroundColor Red
    Write-Host '############################################################' -ForegroundColor Red
    exit 1
}
