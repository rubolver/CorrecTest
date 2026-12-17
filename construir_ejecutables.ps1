# Reconstruye CorrecTest.exe (portable) y CorrecTest_Instalador.exe en la carpeta dist/ del proyecto.
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$dist = Join-Path $root 'dist'
$venv = Join-Path $root '.venv'
$py = Join-Path $venv 'Scripts\python.exe'
$icono = Join-Path $root 'correctest\recursos\CorrecTest.ico'
$logo = Join-Path $root 'correctest\recursos\logo_EHU.png'
$datos_icono = "$icono;correctest/recursos"
$datos_logo = "$logo;correctest/recursos"
$datos_licencia = "$(Join-Path $root 'LICENSE');."

function Probar-Python($exe) {
    if (-not $exe) { return $false }
    if (-not (Test-Path -LiteralPath $exe) -and -not (Get-Command $exe -ErrorAction SilentlyContinue)) { return $false }
    & $exe -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" 2>$null | Out-Null
    return ($LASTEXITCODE -eq 0)
}

function Buscar-Python {
    $candidatos = @()
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($v in '3.14', '3.13', '3.12', '3.11') {
            $exe = & py "-$v" -c "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $exe) { $candidatos += $exe.Trim() }
        }
    }
    $enPath = Get-Command python -ErrorAction SilentlyContinue
    if ($enPath) { $candidatos += $enPath.Source }
    foreach ($dir in (Join-Path $env:APPDATA 'uv\python'), (Join-Path $env:LOCALAPPDATA 'uv\python')) {
        if (Test-Path -LiteralPath $dir) {
            $candidatos += Get-ChildItem -LiteralPath $dir -Directory -Filter 'cpython-3.*' -ErrorAction SilentlyContinue |
                Sort-Object Name -Descending | ForEach-Object { Join-Path $_.FullName 'python.exe' }
        }
    }
    foreach ($c in $candidatos) { if (Probar-Python $c) { return $c } }
    return $null
}

if (-not (Test-Path -LiteralPath $py)) {
    $base = Buscar-Python
    if (-not $base) {
        throw 'No se encuentra Python 3.11 o superior. Instálalo (marcando "Add Python to PATH") y vuelve a ejecutar el script.'
    }
    Write-Host "Creando entorno virtual con $base ..."
    & $base -m venv $venv
    if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el entorno virtual .venv (código $LASTEXITCODE)." }
}

& $py -c "import PyInstaller, numpy, cv2, pypdfium2, pypdf, reportlab, PIL, openpyxl" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host 'Instalando dependencias del proyecto y PyInstaller en .venv ...'
    & $py -m pip install --disable-pip-version-check -e $root pyinstaller 2>&1 | ForEach-Object { Write-Host $_ }
    if ($LASTEXITCODE -ne 0) { throw "No se pudieron instalar las dependencias (código $LASTEXITCODE)." }
}

$infoVersion = Join-Path $root 'build_pyinstaller\version_info.txt'
& $py (Join-Path $root 'generar_version_info.py') $infoVersion
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $infoVersion)) {
    throw 'No se pudo generar el recurso de versión del ejecutable.'
}

$puerto = @(
    '--noconfirm', '--onefile', '--windowed', '--name', 'CorrecTest',
    '--icon', $icono, '--add-data', $datos_icono, '--add-data', $datos_logo,
    '--add-data', $datos_licencia, '--version-file', $infoVersion,
    '--distpath', $dist,
    '--workpath', (Join-Path $root 'build_pyinstaller'),
    '--specpath', (Join-Path $root 'build_pyinstaller'),
    (Join-Path $root 'correctest_app.py')
)
& $py -m PyInstaller @puerto 2>&1 | ForEach-Object { Write-Host $_ }
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falló al crear la versión portable (código $LASTEXITCODE)." }

$instalable = @(
    '--noconfirm', '--onedir', '--windowed', '--name', 'CorrecTest',
    '--icon', $icono, '--add-data', $datos_icono, '--add-data', $datos_logo,
    '--add-data', $datos_licencia, '--version-file', $infoVersion,
    '--distpath', (Join-Path $root 'build_pyinstaller\onedir_dist'),
    '--workpath', (Join-Path $root 'build_pyinstaller\onedir_work'),
    '--specpath', (Join-Path $root 'build_pyinstaller\onedir_spec'),
    (Join-Path $root 'correctest_app.py')
)
& $py -m PyInstaller @instalable 2>&1 | ForEach-Object { Write-Host $_ }
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falló al crear la versión instalable (código $LASTEXITCODE)." }

$iscc = @(
    (Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe'),
    'C:\Program Files (x86)\Inno Setup 6\ISCC.exe',
    'C:\Program Files\Inno Setup 6\ISCC.exe'
) | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $iscc) {
    throw 'No se encuentra Inno Setup 6 (ISCC.exe). Instálalo para generar el instalador.'
}
& $iscc (Join-Path $root 'instalador\CorrecTest.iss') 2>&1 | ForEach-Object { Write-Host $_ }
if ($LASTEXITCODE -ne 0) { throw "Inno Setup falló al crear el instalador (código $LASTEXITCODE)." }
Write-Host "Listo: $dist\CorrecTest.exe y $dist\CorrecTest_Instalador.exe"
