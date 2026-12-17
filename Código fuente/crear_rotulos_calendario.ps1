param([Parameter(Mandatory)][string]$Salida)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing.Common
$ffmpeg = (Get-Command ffmpeg -ErrorAction Stop).Source
$carpeta = [IO.Path]::GetFullPath($Salida)
$proyecto = Split-Path -Parent $PSScriptRoot
$temporales = [IO.Path]::GetFullPath((Join-Path $proyecto 'Temporales')) + [IO.Path]::DirectorySeparatorChar
if (-not $carpeta.StartsWith($temporales, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Los rótulos deben generarse en Temporales dentro del proyecto.'
}
[void][IO.Directory]::CreateDirectory($carpeta)

$franjas = [ordered]@{ '午前' = 'Mañana'; '午後' = 'Tarde'; '放課後' = 'Después de clases' }
$centrado = [Drawing.StringFormat]::new()
$centrado.Alignment = [Drawing.StringAlignment]::Center
$centrado.LineAlignment = [Drawing.StringAlignment]::Center
$tinta = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(38, 40, 47))
$acento = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(56, 77, 110))

try {
    $resoluciones = [ordered]@{ base = 1; '@2x' = 1.5; '@4x' = 3 }
    foreach ($variante in $resoluciones.Keys) {
        $escala = $resoluciones[$variante]
        $sufijo = if ($variante -eq 'base') { '' } else { $variante }
        foreach ($dia in 1..4) {
            foreach ($periodo in $franjas.Keys) {
                $nombre = "ec_day$dia-$periodo"
                $ancho = [int](620 * $escala)
                $alto = [int](100 * $escala)
                $lienzo = [Drawing.Bitmap]::new($ancho, $alto, [Drawing.Imaging.PixelFormat]::Format32bppArgb)
                $dibujo = [Drawing.Graphics]::FromImage($lienzo)
                $principal = [Drawing.Font]::new('Segoe UI', 35, [Drawing.FontStyle]::Regular, [Drawing.GraphicsUnit]::Pixel)
                $numero = [Drawing.Font]::new('Segoe UI', 29, [Drawing.FontStyle]::Bold, [Drawing.GraphicsUnit]::Pixel)
                try {
                    $dibujo.ScaleTransform($escala, $escala)
                    $dibujo.Clear([Drawing.Color]::White)
                    $dibujo.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
                    $dibujo.DrawString($franjas[$periodo], $principal, $tinta, [Drawing.RectangleF]::new(8, 0, 401, 100), $centrado)
                    $dibujo.FillRectangle($acento, 420, 28, 2, 44)
                    $dibujo.DrawString("Día $dia", $numero, $acento, [Drawing.RectangleF]::new(422, 0, 190, 100), $centrado)
                    $png = Join-Path $carpeta ($nombre + $sufijo + '.png')
                    $lienzo.Save($png, [Drawing.Imaging.ImageFormat]::Png)
                } finally {
                    $numero.Dispose()
                    $principal.Dispose()
                    $dibujo.Dispose()
                    $lienzo.Dispose()
                }
                $normal = Join-Path $carpeta ($nombre + '_us' + $sufijo + '.webp')
                $desenfocado = Join-Path $carpeta ($nombre + 'b_us' + $sufijo + '.webp')
                & $ffmpeg -nostdin -y -v error -i $png -c:v libwebp -lossless 1 $normal
                if ($LASTEXITCODE) { throw "No se pudo codificar $normal" }
                & $ffmpeg -nostdin -y -v error -i $png -vf ('gblur=sigma=' + (1.6 * $escala).ToString([Globalization.CultureInfo]::InvariantCulture)) -c:v libwebp -lossless 1 $desenfocado
                if ($LASTEXITCODE) { throw "No se pudo codificar $desenfocado" }
            }
        }
    }
} finally {
    $acento.Dispose()
    $tinta.Dispose()
    $centrado.Dispose()
}
