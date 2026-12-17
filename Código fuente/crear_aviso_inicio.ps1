param([Parameter(Mandatory)][string]$Salida)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing.Common

$lienzo = [Drawing.Bitmap]::new(1920, 1080, [Drawing.Imaging.PixelFormat]::Format24bppRgb)
$dibujo = [Drawing.Graphics]::FromImage($lienzo)
$titulo = [Drawing.Font]::new('Segoe UI', 68, [Drawing.FontStyle]::Bold, [Drawing.GraphicsUnit]::Pixel)
$texto = [Drawing.Font]::new('Segoe UI', 41, [Drawing.FontStyle]::Regular, [Drawing.GraphicsUnit]::Pixel)
$tinta = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(27, 33, 43))
$acento = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(48, 81, 134))

$parrafos = @(
    'Este juego es una obra de ficción. Los nombres y grupos que aparecen son producto de la imaginación del autor o se usan de manera ficticia. Cualquier parecido con personas o grupos reales, vivos o fallecidos, es pura coincidencia.'
    'Este juego contiene escenas gráficas que pueden resultar perturbadoras para algunas personas.'
    'Queda estrictamente prohibido grabar y distribuir imágenes, audio o video de este juego sin el permiso expreso de los titulares de los derechos. Se permite grabar o transmitir el juego mediante la función de grabación de tu plataforma, excepto en las secuencias donde dichas funciones estén restringidas.'
    'Por lo demás, disfruta del juego dentro de los límites de la ley.'
)

try {
    $dibujo.Clear([Drawing.Color]::FromArgb(250, 250, 249))
    $dibujo.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $dibujo.DrawString('Aviso', $titulo, $tinta, 192, 124)
    $dibujo.FillRectangle($acento, 200, 220, 1520, 4)
    $y = 267
    foreach ($parrafo in $parrafos) {
        $alto = [Math]::Ceiling($dibujo.MeasureString($parrafo, $texto, 1520).Height)
        if ($y + $alto -gt 994) { throw 'El aviso supera el área de lectura.' }
        $area = [Drawing.RectangleF]::new(194, $y, 1520, $alto + 4)
        $dibujo.DrawString($parrafo, $texto, $tinta, $area)
        $y += $alto + 36
    }
    $lienzo.Save($Salida, [Drawing.Imaging.ImageFormat]::Png)
} finally {
    $acento.Dispose()
    $tinta.Dispose()
    $texto.Dispose()
    $titulo.Dispose()
    $dibujo.Dispose()
    $lienzo.Dispose()
}
