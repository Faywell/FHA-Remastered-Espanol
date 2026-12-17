"""Identifica rótulos del calendario y valida la geometría de los WebP."""

from hashlib import sha256
from pathlib import Path, PurePosixPath
import argparse
import json
import re

from paquetes_fate import extraer_entrada, leer_indice


RUTA_CALENDARIO = "root/data/fuzz/release/root/resident/gui/textures/mapdate/"
FRANJA = re.compile(r"ec_day[1-4]-(?:午前|午後|放課後)b?_us(?:@(?:2|4)x)?\.webp")
CONTENEDORES = ("obb/pack00m.bin", "obb/pack00d.bin")


def medidas_webp(datos):
    if len(datos) < 30 or datos[:4] != b"RIFF" or datos[8:12] != b"WEBP":
        raise ValueError("No hay una cabecera WebP válida.")
    formato = datos[12:16]
    if formato == b"VP8X":
        return tuple(1 + int.from_bytes(datos[i:i + 3], "little") for i in (24, 27))
    if formato == b"VP8L" and datos[20] == 0x2F:
        campo = int.from_bytes(datos[21:25], "little")
        return 1 + (campo & 0x3FFF), 1 + ((campo >> 14) & 0x3FFF)
    if formato == b"VP8 " and datos[23:26] == b"\x9d\x01\x2a":
        return tuple(int.from_bytes(datos[i:i + 2], "little") & 0x3FFF for i in (26, 28))
    raise ValueError("Formato de cabecera WebP desconocido.")


def verificar_calendario(juego, graficos, clave):
    registros = []
    for contenedor in CONTENEDORES:
        paquete = juego / contenedor
        with paquete.open("rb") as origen:
            _, _, indice = leer_indice(origen, paquete.stat().st_size, clave)
            for ruta, entrada in indice.items():
                nombre = PurePosixPath(ruta).name
                if not ruta.startswith(RUTA_CALENDARIO) or not FRANJA.fullmatch(nombre):
                    continue
                original = extraer_entrada(origen, entrada, clave)
                localizado = (graficos / nombre).read_bytes()
                esperado = medidas_webp(original)
                actual = medidas_webp(localizado)
                if esperado != actual:
                    raise ValueError(f"{nombre} mide {actual}; se esperaba {esperado}.")
                registros.append({"contenedor": contenedor, "ruta": ruta, "campos": 0,
                                  "ancho": esperado[0], "alto": esperado[1],
                                  "sha256_reemplazo": sha256(localizado).hexdigest()})
    if len(registros) != 72:
        raise ValueError(f"El original debe contener 72 variantes de franjas del calendario. Se encontraron {len(registros)}.")
    return registros


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description=__doc__)
    for nombre in ("juego", "graficos", "clave", "informe"):
        argumentos.add_argument(nombre, type=Path)
    opciones = argumentos.parse_args()
    filas = verificar_calendario(opciones.juego, opciones.graficos, opciones.clave.read_bytes())
    opciones.informe.write_text(json.dumps(filas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(filas)} rótulos WebP cotejados con sus dimensiones originales.")
