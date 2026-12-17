param(
    [Parameter(Mandatory)][string]$Minijuegos,
    [Parameter(Mandatory)][string]$Salida
)

$ErrorActionPreference = 'Stop'
$proyecto = Split-Path -Parent $PSScriptRoot
$temporales = [IO.Path]::GetFullPath((Join-Path $proyecto 'Temporales')) + '\'
$carpeta = [IO.Path]::GetFullPath($Salida)
if (!$carpeta.StartsWith($temporales, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'La salida debe estar dentro de Temporales del proyecto.'
}
$anidados = Join-Path $carpeta 'anidados'
$null = New-Item -Path $anidados -ItemType Directory -Force
$ffmpeg = (Get-Command ffmpeg -ErrorAction Stop).Source

$definiciones = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'Rótulos de minijuegos.json') | ConvertFrom-Json
$avisos = @{
    'hf_600M_us' = @(1180, 52)
    'hf_notice2_us' = @(262, 32)
    'hf_notice3_us' = @(1152, 32)
}
# Repone el fondo degradado del rótulo del mapa tomando una franja sin texto.
$originalMapa = Join-Path $temporales 'Inventario FPD/Recursos gráficos de pack10d/wm_main01_us.webp'
$fondoMapa = Join-Path $anidados 'Fondo del rótulo del mapa.png'
& $ffmpeg -nostdin -y -v error -i $originalMapa -filter_complex 'format=rgba,split[base][origen];[origen]crop=340:2:176:46,scale=340:60:flags=neighbor[franja];[base][franja]overlay=176:49:format=rgb' -pix_fmt rgba $fondoMapa
if ($LASTEXITCODE) { throw 'No se pudo preparar el degradado del rótulo del mapa.' }

$escenasRevisadas = Join-Path $temporales 'Inventario FPD/Otras variantes de pack11d/Últimas variantes por cotejar'
$filtroFinal = 'delogo=x=1133:y=578:w=266:h=63,delogo=x=1487:y=581:w=239:h=59,delogo=x=1282:y=643:w=376:h=42,delogo=x=1362:y=685:w=370:h=41'
& $ffmpeg -nostdin -y -v error -i (Join-Path $escenasRevisadas '154.webp') -vf $filtroFinal (Join-Path $escenasRevisadas '154-limpio.png')
if ($LASTEXITCODE) { throw 'Falló la reconstrucción de la capa del final.' }

$plan = @(
    @{
        salida = 'anidados/wm_main01_us.webp'; escala = 1; ancho = 1914; alto = 424
        fondo_original = $fondoMapa; letra = 46; minimo = 34; fuente = 'Segoe UI'
        contorno = @{ color = '#234B36'; grosor = 5 }
        rotulos = @(@{ texto = 'Recepcionista'; x = 150; y = 48; ancho = 406; alto = 60; centrado = $true })
    }
    $tutorial = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'Rótulos del tutorial anidado.json') | ConvertFrom-Json
    $referencias = Join-Path $temporales 'Inventario FPD/Tutorial interno de Hanafuda'
    $referenciasAlternativas = Join-Path $temporales 'Inventario FPD/Otras variantes de pack11d/Originales del tutorial y del cuestionario'
    foreach ($lamina in ($tutorial | Where-Object archivo)) {
        $muestras = switch ($lamina.coleccion) {
            'tutorial alternativo' { $referenciasAlternativas }
            'escenas' { Join-Path $temporales 'Inventario FPD/Otras variantes de pack11d/Últimas variantes por cotejar' }
            'santuario y transiciones' { Join-Path $temporales 'Inventario FPD/Otras variantes de pack11d/Originales del santuario y transiciones' }
            default { $referencias }
        }
        @{
            salida = "anidados/$($lamina.nombre).webp"; escala = 1; ancho = $lamina.ancho; alto = $lamina.alto
            fondo_original = Join-Path $muestras "$($lamina.archivo).png"
            letra = 22; minimo = ($lamina.minimo ?? 11); fuente = ($lamina.fuente ?? 'Segoe UI Semibold'); contorno = $lamina.contorno; calidad_webp = 93; centrado = $true
            rotulos = @(
                foreach ($datos in $lamina.rotulos) {
                    @{
                        x = $datos[0]; y = $datos[1]; ancho = $datos[2]; alto = $datos[3]
                        texto = $datos[4]; letra = $datos[5]; fondo = $datos[6]; margen_fondo = 2; limpiar = !$datos[6] -and $datos.Count -lt 9; tachado = $datos.Count -gt 9 -and [bool]$datos[9]
                        color = if ($datos.Count -gt 7) { $datos[7] } else { '#FFFFFF' }
                    }
                }
            )
        }
    }
    foreach ($lamina in ($tutorial | Where-Object estilo -eq 'efecto de texto')) {
        @{
            salida = "anidados/$($lamina.nombre).webp"; escala = 1; ancho = $lamina.ancho; alto = $lamina.alto
            fuente = $lamina.fuente; letra = 22; minimo = 10; centrado = $true
            rotulos = @(
                if ($lamina.fondo) {
                    @{ texto = ' '; x = 0; y = 0; ancho = $lamina.ancho; alto = $lamina.alto; fondo = $lamina.fondo }
                }
                foreach ($datos in $lamina.rotulos) {
                    @{
                        x = $datos[0]; y = $datos[1]; ancho = $datos[2]; alto = $datos[3]
                        texto = $datos[4]; letra = $datos[5]; color = $datos[7]; centrado = $true
                        cursiva = $lamina.cursiva
                    }
                }
            )
        }
    }
    foreach ($lamina in ($tutorial | Where-Object estilo -eq 'subtitulo')) {
        $paso = [Math]::Floor($lamina.alto / $lamina.filas.Count)
        $rotulo = @{
            salida = "anidados/$($lamina.nombre).webp"; escala = 1; ancho = $lamina.ancho; alto = $lamina.alto
            fuente = $lamina.fuente; letra = $lamina.letra; minimo = 12; centrado = $true
            rotulos = @(
                for ($i = 0; $i -lt $lamina.filas.Count; $i++) {
                    @{ texto = $lamina.filas[$i]; x = 4; y = $i * $paso; ancho = $lamina.ancho - 8
                       alto = $paso; color = $lamina.color }
                }
            )
        }
        if ($lamina.grosor) { $rotulo.contorno = @{ color = $lamina.borde; grosor = $lamina.grosor } }
        $rotulo
    }
    foreach ($grupo in ($tutorial | Where-Object lote | Group-Object lote)) {
        $tabla = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot "Traducción/Interfaz/$($grupo.Name)") | ConvertFrom-Json
        foreach ($lamina in $grupo.Group) {
            $campos = @($tabla.entradas | Where-Object id -eq $lamina.id)
            if ($campos.Count -ne 1 -or !$campos[0].traduccion) { throw "Texto no encontrado para $($lamina.nombre)." }
            $filas = @($campos[0].traduccion.Trim() -split '\t')
            $rotulo = @{
                salida = "anidados/$($lamina.nombre).webp"; escala = 1; ancho = $lamina.ancho; alto = $lamina.alto
                letra = $lamina.letra; minimo = 14; fuente = 'Segoe UI'; centrado = $true
                margen = 6; paso = [Math]::Floor($lamina.alto / $filas.Count); filas = $filas
            }
            switch ($lamina.estilo) {
                'prólogo' { $rotulo.fuente = 'Segoe Script'; $rotulo.contorno = @{ color = '#569FBF'; grosor = 3 } }
                'encabezado' {
                    $rotulo.fuente = 'Segoe UI Semibold'
                    $rotulo.contorno = @{ color = '#2B180E'; grosor = 7 }
                    $rotulo.Remove('filas')
                    $rotulo.rotulos = @(@{ texto = $filas[0]; x = 12; y = 4; ancho = $lamina.ancho - 24
                                           alto = $lamina.alto - 8; centrado = $true; color = '#FFC146' })
                }
                'nota' { $rotulo.centrado = $false }
                default { throw "Estilo de tutorial desconocido: $($lamina.estilo)" }
            }
            $rotulo
        }
    }
    foreach ($nombre in $avisos.Keys) {
        $regla = @($definiciones | Where-Object ruta -like "*/face/$nombre.png")
        if ($regla.Count -ne 1 -or $regla[0].rotulos.Count -ne 1) { throw "Aviso sin definición única: $nombre" }
        $ancho, $alto = $avisos[$nombre]
        $aviso = @{
            salida = "anidados/$nombre.webp"; escala = 1; ancho = $ancho; alto = $alto
            letra = [Math]::Min($regla[0].letra, 24); minimo = $regla[0].minimo; fuente = 'Segoe UI'
            rotulos = @(@{ texto = $regla[0].rotulos[0].texto; x = 2; y = 1; ancho = $ancho - 4
                           alto = $alto - 2; color = '#F7F5FF'; centrado = $true })
        }
        if ($nombre -eq 'hf_notice2_us') { $aviso.contorno = @{ color = '#182132'; grosor = 1 } }
        $aviso
    }
    @{
        salida = 'anidados/jj_ret_us.webp'; escala = 1; ancho = 864; alto = 114
        letra = 42; minimo = 30; fuente = 'Segoe UI Semibold'
        contorno = @{ color = '#FFF3D5'; grosor = 4 }
        rotulos = @(
            $colores = '#28190F','#A52B21','#996009','#28190F'
            for ($indice = 0; $indice -lt $colores.Count; $indice++) {
                @{ texto = 'Volver'; x = 216 * $indice + 4; y = 3; ancho = 208; alto = 106
                   centrado = $true; color = $colores[$indice] }
            }
        )
    }
    @{
        salida = 'anidados/jj_money_us.webp'; escala = 1; ancho = 180; alto = 50
        letra = 36; minimo = 24; fuente = 'Segoe UI Semibold'
        contorno = @{ color = '#187655'; grosor = 4 }
        rotulos = @(@{ texto = 'Dinero'; x = 4; y = 0; ancho = 172; alto = 50
                       centrado = $true; color = '#EEFFD2' })
    }
    @{
        salida = 'anidados/jj_yen_us.webp'; escala = 1; ancho = 44; alto = 40
        letra = 14; minimo = 11; fuente = 'Segoe UI Semibold'
        contorno = @{ color = '#187655'; grosor = 2 }
        rotulos = @(@{ texto = 'yenes'; x = 1; y = 0; ancho = 42; alto = 40
                       centrado = $true; color = '#EEFFD2' })
    }
)
$rutaPlan = Join-Path $anidados 'Plan de rótulos anidados.json'
$plan | ConvertTo-Json -AsArray -Depth 8 | Set-Content -LiteralPath $rutaPlan -Encoding utf8
& (Join-Path $PSScriptRoot 'crear_rotulos_interfaz.ps1') -Plan $rutaPlan -Salida $carpeta

# El capítulo reserva un espacio fijo para cada aviso en el catálogo.
foreach ($nombre in 'hf_600M_us', 'hf_notice3_us', 'next01_us') {
    $png = Join-Path $anidados "$nombre.png"
    $webp = Join-Path $anidados "$nombre.webp"
    & $ffmpeg -nostdin -y -v error -i $png -c:v libwebp -lossless 1 -compression_level 6 -quality 100 $webp
    if ($LASTEXITCODE) { throw "No se pudo ajustar el tamaño del aviso: $nombre" }
}

# Los gráficos de color plano pequeños en disco conservan mejor su tamaño con WebP sin pérdida.
foreach ($lamina in ($tutorial | Where-Object compresion_sin_perdida)) {
    $png = Join-Path $anidados "$($lamina.nombre).png"
    $webp = Join-Path $anidados "$($lamina.nombre).webp"
    & $ffmpeg -nostdin -y -v error -i $png -c:v libwebp -lossless 1 -compression_level 6 -quality 100 $webp
    if ($LASTEXITCODE) { throw "No se pudo compactar el gráfico: $($lamina.nombre)" }
}

# Algunas apariciones del subtítulo rotan la textura completa en el original.
foreach ($lamina in ($tutorial | Where-Object invertido_de)) {
    $base = Join-Path $anidados "$($lamina.invertido_de).png"
    $webp = Join-Path $anidados "$($lamina.nombre).webp"
    & $ffmpeg -nostdin -y -v error -i $base -vf 'hflip,vflip' -c:v libwebp -lossless 1 $webp
    if ($LASTEXITCODE) { throw "No se pudo invertir el subtítulo: $($lamina.nombre)" }
}

# El catálogo anidado usa una versión de las ayudas 94 píxeles más estrecha.
foreach ($nombre in 'hf_役一覧_us', 'hf_札一覧_us') {
    $origen = Join-Path $Minijuegos "mge01/image/hanafuda-psp/$nombre.png"
    $destino = Join-Path $anidados "$nombre.webp"
    & $ffmpeg -nostdin -y -v error -i $origen -vf 'scale=2040:1200:flags=lanczos' -c:v libwebp -quality 91 $destino
    if ($LASTEXITCODE) { throw "No se pudo adaptar la ayuda: $nombre" }
}
