"""Verifica los lotes de traducción frente a las tablas originales."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re

from construir_localizacion import lotes_por_tabla
from tablas_fate import COMANDO, ETIQUETA, MARCADOR, Tabla


HONORIFICO = re.compile(r"\b[\w’']+-(?:sama|senpai|sensei|chan|kun|san|nee|nii|dono|shi|tan)\b", re.IGNORECASE)


def patrones_del_glosario():
    glosario = Path(__file__).with_name("Glosario editorial.md").read_text(encoding="utf-8-sig")
    patrones = {}
    for linea in glosario.splitlines():
        if linea.startswith("| ") and not linea.startswith("| Grafía oficial |"):
            for termino in linea.split("|")[1].strip().split(", "):
                patrones[termino] = re.compile(r"(?<!\w)" + re.escape(termino) + r"(?!\w)")
    return patrones


def comprobar(fuentes, extraidos):
    patrones = patrones_del_glosario()
    por_tabla = lotes_por_tabla(fuentes)
    por_contenedor = Counter()
    tablas = []
    honorificos = 0
    for (contenedor, nombre), grupos in por_tabla.items():
        origen = extraidos / contenedor / (nombre.as_posix() + ".dat")
        tabla = Tabla(origen.read_bytes())
        if any(lote["sha256_origen"] != tabla.huella for lote in grupos):
            raise ValueError(f"Hay lotes de {nombre} para otra versión del juego.")
        cambios = [entrada for lote in grupos for entrada in lote["entradas"] if entrada["traduccion"] is not None]
        verificada = Tabla(tabla.aplicar(cambios, tabla.huella))
        for entrada in cambios:
            originales = Counter(HONORIFICO.findall(entrada["original"]))
            traducidos = Counter(HONORIFICO.findall(entrada["traduccion"]))
            if originales - traducidos:
                raise ValueError(f"Falta un honorífico exacto en {nombre}, línea {entrada['linea']}.")
            honorificos += sum(originales.values())
            for termino, patron in patrones.items():
                if patron.search(entrada["original"]) and not patron.search(entrada["traduccion"]):
                    raise ValueError(f"Falta el término «{termino}» en {nombre}, línea {entrada['linea']}.")
        esperadas = {(entrada["linea"], entrada["columna"]): entrada["traduccion"] for entrada in cambios}
        for numero, (campos, salto) in tabla.filas.items():
            nuevos, salto_nuevo = verificada.filas[numero]
            if salto != salto_nuevo or any(
                nuevo != esperadas.get((numero, columna), original)
                for columna, original, nuevo in zip(tabla.columnas, campos, nuevos, strict=True)
            ):
                raise ValueError(f"Se modificó un campo inesperado de {nombre}, línea {numero}.")
        disponibles = list(tabla.exportar())
        pendientes = [campo for campo in disponibles if (campo["linea"], campo["columna"]) not in esperadas]
        sin_alfabeto = sum(no_contiene_letras(campo["original"]) for campo in pendientes)
        por_contenedor[contenedor] += len(cambios)
        tablas.append({
            "contenedor": contenedor,
            "tabla": nombre.as_posix(),
            "campos_traducidos": len(cambios),
            "campos_disponibles": len(disponibles),
            "campos_sin_letras_entre_los_pendientes": sin_alfabeto,
            "sha256_original": tabla.huella,
        })
    return {"total_guardado": sum(por_contenedor.values()), "honorificos_cotejados": honorificos,
            "contenedores": por_contenedor, "tablas": tablas}


def no_contiene_letras(contenido):
    for patron in (COMANDO, ETIQUETA, MARCADOR):
        contenido = patron.sub("", contenido)
    return not any(caracter.isalpha() for caracter in contenido)


def principal():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("lotes", type=Path)
    cli.add_argument("extraidos", type=Path)
    cli.add_argument("informe", type=Path)
    args = cli.parse_args()
    datos = comprobar(args.lotes, args.extraidos)
    args.informe.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f'{datos["total_guardado"]} campos cotejados en {len(datos["tablas"])} tablas.')


if __name__ == "__main__":
    principal()
