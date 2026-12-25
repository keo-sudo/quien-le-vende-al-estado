# Descarga los datos nuevos, recalcula todo y publica el resultado en GitHub.
# La web se actualiza sola despues del push.
$raiz = Split-Path $PSScriptRoot -Parent
Set-Location $raiz
$env:PYTHONUTF8 = "1"
$python = Join-Path $raiz ".venv\Scripts\python.exe"
$dbt = Join-Path $raiz ".venv\Scripts\dbt.exe"

function Paso($nombre, [scriptblock]$orden) {
    Write-Host "== $nombre"
    & $orden | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "Fallo el paso: $nombre" }
}

New-Item -ItemType Directory -Force "data" | Out-Null
Start-Transcript -Path "data\actualizar.log" | Out-Null
$salida = 0
$exportado = $false
try {
    if ((git branch --show-current) -ne "main") { throw "La rama actual no es main" }

    docker info *> $null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "== Abriendo Docker Desktop"
        docker desktop start | Out-Host
        $limite = (Get-Date).AddMinutes(5)
        do {
            Start-Sleep -Seconds 5
            docker info *> $null
        } while ($LASTEXITCODE -ne 0 -and (Get-Date) -lt $limite)
        if ($LASTEXITCODE -ne 0) { throw "Docker no inicio" }
    }

    Paso "Base de datos" { docker compose up -d --wait db }
    Paso "Descargar datos del OECE" { & $python etl/descargar.py }
    Paso "Cargar a PostgreSQL" { & $python etl/cargar.py }
    Set-Location "dbt"
    Paso "Tipos de cambio" { & $dbt seed }
    Paso "Tablas con dbt" { & $dbt run --exclude riesgo_adjudicaciones }
    Set-Location $raiz
    Paso "Machine learning" { & $python ml/entrenar.py }
    Set-Location "dbt"
    Paso "Riesgo" { & $dbt run --select riesgo_adjudicaciones }
    Paso "Pruebas de datos" { & $dbt test }
    Set-Location $raiz
    $exportado = $true
    Paso "Exportar" { & $python etl/exportar.py }
    Paso "Comprobar" { & $python etl/verificar.py }
    Paso "Pagina web" { & $python etl/web.py }

    git diff --quiet -- publicado docs/datos
    if ($LASTEXITCODE -eq 0) {
        Write-Host "No hay datos nuevos"
    } else {
        $fecha = Get-Date -Format "yyyy-MM-dd"
        Paso "Guardar cambios" { git commit -m "Actualiza los datos ($fecha)" -- publicado docs/datos }
        Paso "Publicar en GitHub" { git push origin main }
    }
    Write-Host "LISTO: actualizacion terminada"
} catch {
    Write-Host "ERROR: $($_.Exception.Message)"
    Set-Location $raiz
    if ($exportado) { git checkout -- publicado docs/datos }
    $salida = 1
} finally {
    Stop-Transcript | Out-Null
}
exit $salida
