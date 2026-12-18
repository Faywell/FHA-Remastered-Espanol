# 🌙 Fate/hollow ataraxia REMASTERED · Traducción al español

> 📖 Traducción al español · 🎮 PC

[Instalación](#-instalación) · [Capturas](#-el-juego-en-español) · [Descargar](#-descargar) · [Compilar](#-cómo-compilar)

---

**Diálogos, menús y minijuegos en español para la edición de PC.** El parche sustituye el chino simplificado por **Español** en el selector del juego. Los diálogos en inglés y japonés siguen disponibles.

## ⚙️ Instalación

1. Cierra el juego y abre `Fate-hollow-ataraxia-ES.exe`.
2. Pulsa **Examinar…** y elige `obb\pack00m.bin` en la carpeta del Remastered. En Steam puedes abrir la carpeta desde **Biblioteca → clic derecho sobre el juego → Administrar → Ver archivos locales**.
3. Pulsa **Aplicar traducción** y espera a que termine.
4. Abre el juego y elige **Español** en el selector de idioma.

<a href="capturas/instalador.png"><img src="capturas/instalador.png" alt="Ventana del instalador de la traducción" width="345"></a>
<a href="capturas/seleccion-en-steam.png"><img src="capturas/seleccion-en-steam.png" alt="Selección de pack00m.bin en la carpeta obb de Steam" width="490"></a>

## 🖼️ El juego en español

Haz clic en una captura para verla ampliada.

<a href="capturas/selector-de-idiomas.png"><img src="capturas/selector-de-idiomas.png" alt="Español en el selector de idioma del Remastered" width="460"></a>
<a href="capturas/dialogo-en-espanol.png"><img src="capturas/dialogo-en-espanol.png" alt="Diálogo del Remastered traducido al español" width="460"></a>
<a href="capturas/hanafuda.png"><img src="capturas/hanafuda.png" alt="Minijuego de Hanafuda con sus rótulos en español" width="460"></a>

## ↩️ Reinstalar o volver al original

Con el juego cerrado, vuelve a seleccionar `obb\pack00m.bin` en el instalador. **Reinstalar traducción** vuelve a aplicar el parche conservando el respaldo original. **Restaurar original** recupera los archivos que respaldó el instalador.

Algunos botones y encabezados que antes aparecían en inglés comparten el mismo recurso entre los idiomas. Esos rótulos quedan en español con cualquier opción del selector.

## ⬇️ Descargar

**Archivo** `Fate-hollow-ataraxia-ES.exe` · [GitHub v1.0.2](https://github.com/Faywell/FHA-Remastered-Espanol/releases/tag/v1.0.2) · [MediaFire v1.0.2](https://www.mediafire.com/file/pg4qyn6ihyws6in/Fate-hollow-ataraxia-ES.exe/file)

## ✨ Créditos

**By FaYwell** · Traducción e instalador con asistencia de IA. Proyecto de fans para Fate/hollow ataraxia REMASTERED.

## 🛠️ Cómo compilar

Necesitas **Windows**, **PowerShell**, **MSVC x64** y el **SDK de Windows** de Visual Studio Build Tools. Usa un Python con `pefile` para extraer el contenido del EXE. El script de compilación invoca además un Python para generar el icono.

1. Coloca el EXE publicado de este repositorio en `Producto terminado` dentro del clon. La reconstrucción rápida reutiliza del EXE las ocho diferencias binarias ya verificadas.
2. Abre `Código fuente/compilar_instalador.ps1` y ajusta `$python` y `$baseD` si tu intérprete o la carpeta de trabajo están en otra ubicación. La salida debe quedar dentro de la base configurada.
3. Desde la raíz del clon, ejecuta esto en PowerShell. La carpeta de diferencias debe ser nueva.

```powershell
$python = (Get-Command python.exe).Source
$publicado = '.\Producto terminado\Fate-hollow-ataraxia-ES.exe'
$diferencias = '.\Temporales\Diferencias publicadas'

& $python -B '.\Código fuente\extraer_diferencias_entrega.py' $publicado $diferencias
if ($LASTEXITCODE) { throw 'Falló la extracción de las diferencias.' }

& '.\Código fuente\compilar_instalador.ps1' `
  -Diferencias $diferencias -Salida '.\Temporales\Instalador español'
```

El resultado queda en `Temporales/Instalador español/Fate-hollow-ataraxia-ES.exe`. Para incorporar cambios en textos o gráficos hay que regenerar las diferencias correspondientes antes de recompilar. El [manual técnico de la traducción](Código%20fuente/Reconstrucción/Manual%20técnico.md) explica ese flujo.
