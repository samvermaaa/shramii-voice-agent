# Runs PostgreSQL and MongoDB from portable zip files, for a Windows machine without Docker.
# Nothing is installed. Delete the .local folder to remove everything.
#   .\scripts\local_dbs.ps1 start
#   .\scripts\local_dbs.ps1 stop
param([Parameter(Mandatory)][ValidateSet("start", "stop")][string]$Action)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"   # makes Invoke-WebRequest much faster

$local = Join-Path (Split-Path $PSScriptRoot) ".local"
$pgBin = "$local\pgsql\bin"
$pgData = "$local\pgdata"
$mongoBin = "$local\mongodb-win32-x86_64-windows-7.0.26\bin"
$mongoData = "$local\mongodata"
$pidFile = "$local\mongo.pid"

if ($Action -eq "stop") {
    & "$pgBin\pg_ctl.exe" stop -D "$pgData" -m fast
    if (Test-Path $pidFile) {
        Stop-Process -Id (Get-Content $pidFile) -ErrorAction SilentlyContinue
        Remove-Item $pidFile
    }
    return
}

New-Item -ItemType Directory -Force "$local\dl", $mongoData | Out-Null
$downloads = @{
    $pgBin    = "https://get.enterprisedb.com/postgresql/postgresql-17.7-1-windows-x64-binaries.zip"
    $mongoBin = "https://fastdl.mongodb.org/windows/mongodb-windows-x86_64-7.0.26.zip"
}
foreach ($bin in $downloads.Keys) {
    if (Test-Path $bin) { continue }
    $url = $downloads[$bin]
    $zip = "$local\dl\" + (Split-Path $url -Leaf)
    if (-not (Test-Path $zip)) {
        Write-Host "Downloading $url"
        Invoke-WebRequest $url -OutFile $zip -UseBasicParsing
    }
    Write-Host "Unpacking $zip"
    tar -xf $zip -C $local
}

if (-not (Test-Path $pgData)) {
    # "trust" means no password check. That is fine here: it only listens on this computer and holds mock data.
    & "$pgBin\initdb.exe" -D "$pgData" -U postgres -E UTF8 --locale=C -A trust | Out-Null
}
& "$pgBin\pg_ctl.exe" status -D "$pgData" | Out-Null
if ($LASTEXITCODE -ne 0) {
    & "$pgBin\pg_ctl.exe" start -w -D "$pgData" -l "$local\postgres.log" -o "-p 5433 -c listen_addresses=127.0.0.1"
}
$exists = & "$pgBin\psql.exe" -h 127.0.0.1 -p 5433 -U postgres -tAc "SELECT 1 FROM pg_database WHERE datname = 'voice_agent'"
if ($exists -ne "1") { & "$pgBin\createdb.exe" -h 127.0.0.1 -p 5433 -U postgres voice_agent }

$running = (Test-Path $pidFile) -and (Get-Process -Id (Get-Content $pidFile) -ErrorAction SilentlyContinue)
if (-not $running) {
    $mongo = Start-Process "$mongoBin\mongod.exe" -PassThru -WindowStyle Hidden -ArgumentList `
        "--dbpath `"$mongoData`" --port 27018 --bind_ip 127.0.0.1 --logpath `"$local\mongo.log`" --logappend"
    $mongo.Id | Set-Content $pidFile
}
Write-Host "PostgreSQL is on port 5433 and MongoDB is on port 27018."
