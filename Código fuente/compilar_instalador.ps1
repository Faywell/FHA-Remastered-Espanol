param(
    [Parameter(Mandatory)] [string] $Diferencias,
    [Parameter(Mandatory)] [string] $Salida,
    [switch] $Piloto
)

$ErrorActionPreference = 'Stop'
$fuentes = $PSScriptRoot
$deltas = (Resolve-Path -LiteralPath $Diferencias).Path
$destino = [IO.Path]::GetFullPath($Salida)
$baseD = 'D:\Entornos CLI\Chatpgt\'
if (-not $destino.StartsWith($baseD, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'La compilación debe quedar dentro de la base de proyectos en D:.'
}
[void][IO.Directory]::CreateDirectory($destino)
$local = (Resolve-Path -LiteralPath $destino).Path
if (-not $local.StartsWith($baseD, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'La carpeta de salida queda fuera de la base de proyectos.'
}
$atributos = (Get-Item -LiteralPath $local).Attributes
if ($atributos -band [IO.FileAttributes]::ReparsePoint) { throw 'La salida debe ser una carpeta física.' }

$python = 'D:\Entornos CLI\Chatpgt\Herramientas\Instaladas\Python\3.13.15\python.exe'
$vswhere = Join-Path ([Environment]::GetEnvironmentVariable('ProgramFiles(x86)')) 'Microsoft Visual Studio\Installer\vswhere.exe'
$visualStudio = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (-not $visualStudio) { throw 'No se encontró un compilador C++ de Visual Studio.' }

$icono = Join-Path $local 'fate-es.ico'
$env:TEMP = $local
$env:TMP = $local
& $python -B (Join-Path $fuentes 'icono_instalador.py') $icono
if ($LASTEXITCODE) { throw 'No se pudo crear el icono.' }

$mapa = [ordered]@{ 'pack00m.bin.delta'=101; 'smashboot.dat.delta'=102; 'boot.dat.delta'=103; 'pack10d.bin.delta'=104; 'pack00d.bin.delta'=105; 'mge00.bin.delta'=106; 'mge01.bin.delta'=107; 'pack11d.bin.delta'=108 }
$recursos = [Collections.Generic.List[string]]::new()
$recursos.Add('100 ICON "fate-es.ico"')
foreach ($nombre in $mapa.Keys) {
    $ruta = Join-Path $deltas $nombre
    if (Test-Path -LiteralPath $ruta -PathType Leaf) {
        $recursos.Add(('{0} RCDATA "{1}"' -f $mapa[$nombre], $ruta.Replace('\', '/')))
    }
}
if ($recursos.Count -eq 1) { throw 'No se encontraron diferencias binarias para incorporar.' }
[IO.File]::WriteAllLines((Join-Path $local 'recursos.rc'), $recursos, [Text.UTF8Encoding]::new($false))


$env:FATE_FUENTES = $fuentes
$env:FATE_VS = Join-Path $visualStudio 'VC\Auxiliary\Build\vcvars64.bat'

$env:FATE_DEFINICIONES = if ($Piloto) { '/DFATE_PILOTO' } else { '' }
$env:FATE_EXE = 'Fate-hollow-ataraxia-ES.exe'
$compilar = @'
@echo off
call "%FATE_VS%" >nul
if errorlevel 1 exit /b 1
rc.exe /nologo /c65001 /fo instalador.res recursos.rc
if errorlevel 1 exit /b 1
cl.exe /nologo /std:c++20 /W4 /WX /EHsc /utf-8 /O2 /MT %FATE_DEFINICIONES% "%FATE_FUENTES%\motor_instalador.cpp" "%FATE_FUENTES%\ventana_instalador.cpp" instalador.res /Fe:%FATE_EXE% /link /SUBSYSTEM:WINDOWS bcrypt.lib user32.lib gdi32.lib ole32.lib shell32.lib comctl32.lib
if errorlevel 1 exit /b 1
dumpbin.exe /dependents %FATE_EXE% > dependencias.txt
'@
$cmd = Join-Path $local 'compilar.cmd'
Set-Content -LiteralPath $cmd -Value $compilar -Encoding ascii
Push-Location -LiteralPath $local
try {
    cmd.exe /d /c compilar.cmd
    if ($LASTEXITCODE) { throw 'Falló la compilación del instalador.' }
} finally {
    Pop-Location
}
Get-Item -LiteralPath (Join-Path $local $env:FATE_EXE)
