param([Parameter(Mandatory)][string]$Referencias, [Parameter(Mandatory)][string]$Salida)

$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot
$temporales = [IO.Path]::GetFullPath((Join-Path $raiz 'Temporales')) + '\'
$originales = (Resolve-Path -LiteralPath $Referencias).Path
$destino = [IO.Path]::GetFullPath($Salida)
if (!$originales.StartsWith($temporales, [StringComparison]::OrdinalIgnoreCase) -or
    !$destino.StartsWith($temporales, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Las muestras y la salida deben permanecer en Temporales del proyecto.'
}
$null = New-Item -ItemType Directory -Path $destino -Force
$ffmpeg = (Get-Command ffmpeg -ErrorAction Stop).Source
$registros = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $originales 'Índice.json') | ConvertFrom-Json

function Rotulo([int]$X, [int]$Y, [int]$Ancho, [int]$Alto, [string]$Texto, [int]$Letra,
                [string]$Color = '#FFFFFF', [string]$Fondo = '') {
    @{
        x = $X; y = $Y; ancho = $Ancho; alto = $Alto; texto = $Texto; letra = $Letra
        color = $Color; fondo = $Fondo; margen_fondo = 2; centrado = $true
    }
}

$plan = @(foreach ($original in $registros) {
    $nombre = [IO.Path]::GetFileName($original.ruta)
    $ancho = $original.ancho
    $alto = $original.alto
    $fondo = Join-Path $originales $original.archivo
    $contorno = $null
    switch -Regex ($nombre) {
        '^config_test' {
            # Conserva el marco, el icono y el estado visual del botón.
            $x = [int][Math]::Floor($ancho * 0.43)
            $y = [int][Math]::Floor($alto * 0.27)
            $w = [int][Math]::Ceiling($ancho * 0.39)
            $h = [int][Math]::Ceiling($alto * 0.47)
            $limpio = Join-Path $destino ("fondo-$($original.archivo)")
            $filtro = 'delogo=x={0}:y={1}:w={2}:h={3}' -f $x,$y,$w,$h
            & $ffmpeg -nostdin -y -v error -i $fondo -vf $filtro -pix_fmt rgba $limpio
            if ($LASTEXITCODE) { throw "No se pudo limpiar el botón $nombre." }
            $fondo = $limpio
            $rotulos = @(Rotulo ($x - 1) $y ($w + 2) $h 'Probar' ([int]($alto * 0.35)))
        }
        '^hf_ct-continue' {
            $contorno = @{ color = '#70210D'; grosor = 5 }
            $aviso = Rotulo 123 0 206 44 'Continuar' 25 '#FFF0A8'
            $aviso.limpiar = $true
            $rotulos = @($aviso)
        }
        '^ir_sys_marker' {
            $rotulos = @(Rotulo 24 19 80 42 'Jugador' 22 '#E72923' '#FFFFFF')
        }
        '^ir_sys_defense01' {
            $rotulos = @(
                Rotulo 151 3 147 90 'Éxito' 42 '#FFC7AD' '#8C190F'
                Rotulo 151 97 147 90 'Fallo' 42 '#B2E4FF' '#10216C'
            )
        }
        '^ir_sys_defense00' {
            $rotulos = @(
                Rotulo 24 10 111 70 'Fallo' 31 '#B2E4FF' '#10216C'
                Rotulo 392 12 113 70 'Éxito' 31 '#FFC7AD' '#8C190F'
                Rotulo 24 137 145 64 'Fallo' 32 '#B2E4FF' '#10216C'
                Rotulo 369 134 136 69 'Éxito' 33 '#FFC7AD' '#8C190F'
            )
        }
        '^ir_sys_defeat00' {
            $rotulos = @(
                Rotulo 24 10 77 46 'Pierdes' 17 '#B2E4FF' '#10216C'
                Rotulo 231 11 60 44 'Ganas' 18 '#FFC7AD' '#8C190F'
                Rotulo 24 105 77 45 'Pierdes' 17 '#B2E4FF' '#10216C'
                Rotulo 231 106 60 45 'Ganas' 18 '#FFC7AD' '#8C190F'
            )
        }
        default { throw "Control no identificado: $nombre." }
    }
    @{
        contenedor = $original.contenedor; ruta = $original.ruta
        salida = "$([IO.Path]::GetFileNameWithoutExtension($original.contenedor))/$($original.ruta)"
        ancho = $ancho; alto = $alto; escala = 1; centrado = $true; fuente = 'Segoe UI Semibold'
        letra = 21; minimo = 7; fondo_original = $fondo; rotulos = $rotulos; contorno = $contorno
    }
})
$rutaPlan = Join-Path $destino 'Plan.json'
$plan | ConvertTo-Json -AsArray -Depth 8 | Set-Content -LiteralPath $rutaPlan -Encoding utf8
& (Join-Path $PSScriptRoot 'crear_rotulos_interfaz.ps1') -Plan $rutaPlan -Salida $destino