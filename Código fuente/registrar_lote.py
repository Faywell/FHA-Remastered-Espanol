"""Registra un lote manual como cambios verificables sobre una tabla original."""

import argparse
import json
from pathlib import Path, PurePosixPath
import sys

from tablas_fate import Tabla
from construir_localizacion import CONTENEDORES


def registrar(contenedor, ruta, destino, traducciones):
    proyecto = Path(__file__).resolve().parents[1]
    carpeta = proyecto / "Código fuente" / "Traducción"
    destino = destino.resolve()
    if destino.suffix != ".json" or not destino.is_relative_to(carpeta.resolve()):
        raise ValueError("El lote debe quedar en la carpeta de traducción del proyecto.")
    nombre = PurePosixPath(ruta)
    if nombre.is_absolute() or ".." in nombre.parts or nombre.suffix != ".epk":
        raise ValueError("La ruta interna de la tabla no es válida.")
    if contenedor not in CONTENEDORES:
        raise ValueError("El contenedor indicado no está autorizado para lotes de texto.")
    original = proyecto / "Recursos en crudo" / "Extraídos del original" / "Tablas EPK" / contenedor
    tabla = Tabla((original / (ruta + ".dat")).read_bytes())
    cambios = []
    utilizadas = set()
    for campo in tabla.exportar():
        linea = str(campo["linea"])
        columna = campo["columna"]
        claves = [clave for clave in (linea, f"{linea}:{columna}") if clave in traducciones]
        if not claves:
            continue
        if len(claves) != 1 or claves[0] in utilizadas:
            raise ValueError(f"Selección ambigua para la línea {linea}. Indica línea:columna.")
        clave = claves[0]
        utilizadas.add(clave)
        cambios.append({**campo, "traduccion": traducciones[clave]})
    if utilizadas != traducciones.keys() or any(not isinstance(cambio["traduccion"], str) for cambio in cambios):
        raise ValueError("Hay campos inexistentes o sin traducción.")
    anteriores = []
    for archivo in carpeta.rglob("*.json"):
        lote = json.loads(archivo.read_text(encoding="utf-8-sig"))
        if lote.get("contenedor", "obb/pack00m.bin") == contenedor and lote["ruta_interna"] == ruta:
            if lote["sha256_origen"] != tabla.huella:
                raise ValueError(f"Hay un lote de otra versión de la tabla: {archivo.name}.")
            anteriores.extend(lote["entradas"])
    tabla.aplicar(anteriores + cambios, tabla.huella)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("x", encoding="utf-8") as salida:
        json.dump({"sha256_origen": tabla.huella, "contenedor": contenedor, "ruta_interna": ruta, "entradas": cambios},
                  salida, ensure_ascii=False, indent=2)
    return len(cambios), len(anteriores) + len(cambios)


def principal():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("tabla", help="Ruta interna de la tabla EPK.")
    cli.add_argument("lote", type=Path, help="Archivo JSON de salida.")
    cli.add_argument("--contenedor", choices=sorted(CONTENEDORES), default="obb/pack00m.bin")
    args = cli.parse_args()
    datos = json.load(sys.stdin)
    if not isinstance(datos, dict) or not datos:
        cli.error("La entrada debe ser un objeto JSON no vacío de líneas y traducciones.")
    nuevos, total = registrar(args.contenedor, args.tabla, args.lote, datos)
    print(f"{nuevos} campos añadidos; {total} campos revisados en esta tabla.")


if __name__ == "__main__":
    principal()
