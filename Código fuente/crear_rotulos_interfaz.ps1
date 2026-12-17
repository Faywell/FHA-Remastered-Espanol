param(
    [Parameter(Mandatory)][string]$Plan,
    [Parameter(Mandatory)][string]$Salida
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing.Common
$ffmpeg = (Get-Command ffmpeg -ErrorAction Stop).Source
$proyecto = Split-Path -Parent $PSScriptRoot
$temporales = [IO.Path]::GetFullPath((Join-Path $proyecto 'Temporales')) + [IO.Path]::DirectorySeparatorChar
$carpeta = [IO.Path]::GetFullPath($Salida)
if (-not $carpeta.StartsWith($temporales, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Los rótulos deben generarse en Temporales dentro del proyecto.'
}

$formato = [Drawing.StringFormat]::new()
$formato.LineAlignment = [Drawing.StringAlignment]::Center
$formato.Trimming = [Drawing.StringTrimming]::None
$normal = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(247, 249, 255))
$resaltado = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(174, 242, 255))
$marca = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(255, 89, 192, 224))
$filasReducidas = [Collections.Generic.List[object]]::new()
$paletas = @{
    accion = @('#25314D', '#25547B', '#146965', '#30343D')
    casa   = @('#284736', '#266744')
    ciudad = @('#29455B', '#146584')
    templo = @('#493855', '#773B7A')
    santuario = @('#772D28', '#A84232', '#A85B21', '#3E3940')
}

function Dibujar-Boton($Dibujo, $Rectangulo, $Cuadro, $Paleta) {
    $color = [Drawing.ColorTranslator]::FromHtml($paletas[$Paleta][$Cuadro.estado])
    $fondo = [Drawing.SolidBrush]::new($color)
    $acento = [Drawing.Pen]::new([Drawing.Color]::FromArgb(165, 220, 239, 247), 1)
    try {
        if ($Cuadro.punta) {
            $medioX = [float]($Rectangulo.X + $Rectangulo.Width / 2)
            $medioY = [float]($Rectangulo.Y + $Rectangulo.Height / 2)
            $puntos = [Drawing.PointF[]]@(
                [Drawing.PointF]::new($medioX - 8, $medioY),
                [Drawing.PointF]::new($Cuadro.punta[0], $Cuadro.punta[1]),
                [Drawing.PointF]::new($medioX + 8, $medioY + 6)
            )
            $Dibujo.FillPolygon($fondo, $puntos)
            $Dibujo.DrawPolygon($acento, $puntos)
        }
        $Dibujo.FillRectangle($fondo, $Rectangulo)
        $Dibujo.DrawRectangle($acento, $Rectangulo.X + 1, $Rectangulo.Y + 1,
                              $Rectangulo.Width - 2, $Rectangulo.Height - 2)
        if ($Cuadro.estado -in 1, 2) {
            $Dibujo.FillRectangle($marca, $Rectangulo.X + 4, $Rectangulo.Y + 7, 3, $Rectangulo.Height - 14)
        }
    } finally {
        $acento.Dispose()
        $fondo.Dispose()
    }
}

try {
    $registros = Get-Content -Raw -Encoding UTF8 -LiteralPath $Plan | ConvertFrom-Json
    foreach ($registro in $registros) {
        $webp = [IO.Path]::GetFullPath((Join-Path $carpeta $registro.salida))
        if (-not $webp.StartsWith($carpeta.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)) {
            throw 'La ruta de una textura queda fuera de la carpeta de salida.'
        }
        [void][IO.Directory]::CreateDirectory((Split-Path -Parent $webp))
        $png = [IO.Path]::ChangeExtension($webp, '.png')
        $lienzo = [Drawing.Bitmap]::new([int]$registro.ancho, [int]$registro.alto, [Drawing.Imaging.PixelFormat]::Format32bppArgb)
        $dibujo = [Drawing.Graphics]::FromImage($lienzo)
        try {
            $dibujo.Clear([Drawing.Color]::Transparent)
            if ($registro.fondo_original) {
                $base = [IO.Path]::GetFullPath($registro.fondo_original)
                if (-not $base.StartsWith($temporales, [StringComparison]::OrdinalIgnoreCase)) {
                    throw 'La textura original debe proceder de una muestra dentro del proyecto.'
                }
                $capa = [Drawing.Bitmap]::FromFile($base)
                try {
                    if ($capa.Width -ne $lienzo.Width -or $capa.Height -ne $lienzo.Height) {
                        throw "La textura original cambió de tamaño: $base"
                    }
                    if ($registro.limpiar_cian) {
                        $sprite = $capa.Clone(
                            [Drawing.Rectangle]::new(0, 0, $capa.Width, $capa.Height),
                            [Drawing.Imaging.PixelFormat]::Format32bppArgb)
                        $capa.Dispose()
                        $capa = $sprite
                        for ($y = 0; $y -lt $registro.limpiar_cian; $y++) {
                            for ($x = 0; $x -lt $capa.Width; $x++) {
                                $pixel = $capa.GetPixel($x, $y)
                                if (($pixel.G -gt $pixel.R + 12 -and $pixel.B -gt $pixel.R + 18 -and $pixel.B -gt 75) -or
                                    ($y -lt $registro.limpiar_blanco -and $pixel.R -ge 150 -and
                                     [Math]::Abs($pixel.R - $pixel.G) -le 24 -and
                                     [Math]::Abs($pixel.R - $pixel.B) -le 24)) {
                                    $capa.SetPixel($x, $y, [Drawing.Color]::Transparent)
                                }
                            }
                        }
                    }
                    $area = [Drawing.Rectangle]::new(0, 0, $capa.Width, $capa.Height)
                    $dibujo.DrawImage($capa, $area, $area, [Drawing.GraphicsUnit]::Pixel)
                } finally {
                    $capa.Dispose()
                }
            }
            $dibujo.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
            $escala = [float]$registro.escala
            $dibujo.ScaleTransform($escala, $escala)
            $dibujo.SmoothingMode = [Drawing.Drawing2D.SmoothingMode]::AntiAlias
            $boton = $registro.modo -eq 'boton'
            $tinta = if ($registro.resaltado) { $resaltado } else { $normal }
            $cuadros = if ($registro.rotulos) {
                $registro.rotulos
            } else {
                for ($i = 0; $i -lt $registro.filas.Count; $i++) {
                    [pscustomobject]@{
                        texto = $registro.filas[$i]
                        x = $registro.margen
                        y = $i * $registro.paso
                        ancho = $registro.ancho / $escala - 2 * $registro.margen
                        alto = $registro.paso
                    }
                }
            }
            $cuadros = @($cuadros)
            for ($i = 0; $i -lt $cuadros.Count; $i++) {
                $cuadro = $cuadros[$i]
                $linea = $cuadro.texto
                if (!$linea) { continue }
                $formato.LineAlignment = if ($cuadro.alinear_arriba) { [Drawing.StringAlignment]::Near } else { [Drawing.StringAlignment]::Center }
                $formato.Alignment = if ($boton -or $registro.centrado -or $cuadro.centrado) {
                    [Drawing.StringAlignment]::Center
                } else {
                    [Drawing.StringAlignment]::Near
                }
                $rectangulo = [Drawing.RectangleF]::new($cuadro.x, $cuadro.y, $cuadro.ancho, $cuadro.alto)
                if ($cuadro.limpiar) {
                    $dibujo.CompositingMode = [Drawing.Drawing2D.CompositingMode]::SourceCopy
                    try {
                        $dibujo.FillRectangle([Drawing.Brushes]::Transparent, $rectangulo)
                    } finally {
                        $dibujo.CompositingMode = [Drawing.Drawing2D.CompositingMode]::SourceOver
                    }
                }
                if ($boton) {
                    Dibujar-Boton $dibujo $rectangulo $cuadro $registro.paleta
                    $rectangulo.Inflate(-10, -2)
                } elseif ($cuadro.fondo) {
                    $color = $cuadro.fondo
                    if ($registro.familia -eq 'guide' -and $registro.version -eq '@v1') {
                        $color = switch ($color) {
                            '#253953' { '#4B2B3F' }
                            '#18253C' { '#301C29' }
                            default { '#3B2334' }
                        }
                    }
                    $colorFondo = [Drawing.ColorTranslator]::FromHtml($color)
                    if ($null -ne $cuadro.opacidad) { $colorFondo = [Drawing.Color]::FromArgb([int]$cuadro.opacidad, $colorFondo) }
                    $fondo = [Drawing.SolidBrush]::new($colorFondo)
                    try {
                        $dibujo.FillRectangle($fondo, $rectangulo)
                    } finally {
                        $fondo.Dispose()
                    }
                    if (!$cuadro.giro) { $rectangulo.Inflate(-($cuadro.margen_fondo ?? 5), 0) }
                }
                $transformacion = $dibujo.Save()
                if ($cuadro.giro) {
                    $dibujo.TranslateTransform(($rectangulo.X + $rectangulo.Width / 2), ($rectangulo.Y + $rectangulo.Height / 2))
                    $dibujo.RotateTransform($cuadro.giro)
                    $rectangulo = [Drawing.RectangleF]::new(-$rectangulo.Height / 2, -$rectangulo.Width / 2, $rectangulo.Height, $rectangulo.Width)
                }
                $ancho = $rectangulo.Width
                $alto = $rectangulo.Height
                $letra = if ($cuadro.letra) { [float]$cuadro.letra } else { [float]$registro.letra }
                $preferida = $letra
                $minimo = if ($registro.minimo) { $registro.minimo } else { 14 }
                $familiaFuente = if ($registro.fuente) { $registro.fuente } else { 'Segoe UI' }
                $estiloFuente = if ($cuadro.tachado) { [Drawing.FontStyle]::Strikeout } elseif ($cuadro.cursiva) { [Drawing.FontStyle]::Italic } else { [Drawing.FontStyle]::Regular }
                do {
                    $fuente = [Drawing.Font]::new($familiaFuente, $letra, $estiloFuente, [Drawing.GraphicsUnit]::Pixel)
                    $medida = $dibujo.MeasureString($linea, $fuente, [int]$ancho, $formato)
                    if ($medida.Height -le $alto - 2 -and $medida.Width -le $ancho) { break }
                    $fuente.Dispose()
                    $letra--
                    if ($letra -lt $minimo) { throw "El texto de la fila $i no cabe en $webp" }
                } while ($true)
                $colorTexto = $tinta
                if ($cuadro.color) {
                    $color = [Drawing.ColorTranslator]::FromHtml($cuadro.color)
                    if ($null -ne $cuadro.opacidad) { $color = [Drawing.Color]::FromArgb([int]$cuadro.opacidad, $color) }
                    $colorTexto = [Drawing.SolidBrush]::new($color)
                }
                try {
                    if ($letra -lt $preferida) { $filasReducidas.Add(@{ textura = $registro.salida; fila = $i; letra = $letra }) }
                    if ($registro.resaltado -and $registro.margen -ge 8) {
                        $dibujo.FillRectangle($marca, 2, ($cuadro.y + 0.21 * $alto), 2, (0.58 * $alto))
                    }
                    if ($registro.contorno) {
                        $trazo = [Drawing.Drawing2D.GraphicsPath]::new()
                        $borde = [Drawing.Pen]::new(
                            [Drawing.ColorTranslator]::FromHtml($registro.contorno.color),
                            [float]$registro.contorno.grosor
                        )
                        try {
                            $borde.LineJoin = [Drawing.Drawing2D.LineJoin]::Round
                            $trazo.AddString($linea, $fuente.FontFamily, [int]$fuente.Style, $letra, $rectangulo, $formato)
                            $dibujo.DrawPath($borde, $trazo)
                            $dibujo.FillPath($colorTexto, $trazo)
                        } finally {
                            $borde.Dispose()
                            $trazo.Dispose()
                        }
                    } else {
                        $dibujo.DrawString($linea, $fuente, $colorTexto, $rectangulo, $formato)
                    }
                } finally {
                    $dibujo.Restore($transformacion)
                    $fuente.Dispose()
                    if ($cuadro.color) { $colorTexto.Dispose() }
                }
            }
            $lienzo.Save($png, [Drawing.Imaging.ImageFormat]::Png)
        } finally {
            $dibujo.Dispose()
            $lienzo.Dispose()
        }
        if ([IO.Path]::GetExtension($webp) -eq '.png') { continue }
        $filtros = @()
        if ($registro.desenfoque) {
            $sigma = (1.6 * $registro.escala).ToString([Globalization.CultureInfo]::InvariantCulture)
            $filtros = @('-vf', "gblur=sigma=$sigma")
        }
        $compresion = if ($registro.calidad_webp) { @('-quality', $registro.calidad_webp) } else { @('-lossless', '1') }
        & $ffmpeg -nostdin -y -v error -i $png @filtros -c:v libwebp @compresion $webp
        if ($LASTEXITCODE) { throw "No se pudo codificar $webp" }
    }
    $filasReducidas | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath (Join-Path $carpeta 'Ajustes de tipografía.json') -Encoding UTF8
    "$($registros.Count) texturas generadas."
} finally {
    $marca.Dispose()
    $resaltado.Dispose()
    $normal.Dispose()
    $formato.Dispose()
}
