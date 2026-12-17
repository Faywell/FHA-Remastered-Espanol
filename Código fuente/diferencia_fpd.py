"""Genera una diferencia compacta entre dos FPD con el mismo conjunto de entradas."""

import argparse
from hashlib import file_digest
from pathlib import Path
import struct

from paquetes_fate import leer_indice


CABECERA = struct.Struct("<8sQQ32s32s")
OPERACION = struct.Struct("<BQQ")
FIRMA = b"FHAPAT01"
BLOQUE = 1024 * 1024


def contenido_igual(antes, despues, posicion_antes, posicion_despues, cantidad):
    antes.seek(posicion_antes)
    despues.seek(posicion_despues)
    while cantidad:
        tamano = min(cantidad, BLOQUE)
        bloque = antes.read(tamano)
        if len(bloque) != tamano or bloque != despues.read(tamano):
            return False
        cantidad -= tamano
    return True


def operaciones(antes, despues, original, cambiado, longitud):
    actual = 0
    pendiente = None
    for entrada in sorted(cambiado.values(), key=lambda item: item.posicion):
        if entrada.posicion < actual:
            raise ValueError(f"Las entradas del FPD nuevo se superponen: {entrada.nombre}")
        previa = original.get(entrada.nombre)
        if previa is None or previa.tamano != entrada.tamano or not contenido_igual(
            antes, despues, previa.posicion, entrada.posicion, entrada.tamano
        ):
            continue
        if entrada.posicion > actual:
            if pendiente is not None:
                yield pendiente
                pendiente = None
            yield 1, actual, entrada.posicion - actual
        if pendiente is not None and pendiente[1] + pendiente[2] == previa.posicion:
            pendiente = 0, pendiente[1], pendiente[2] + entrada.tamano
        else:
            if pendiente is not None:
                yield pendiente
            pendiente = 0, previa.posicion, entrada.tamano
        actual = entrada.posicion + entrada.tamano
    if pendiente is not None:
        yield pendiente
    if actual < longitud:
        yield 1, actual, longitud - actual


def copiar_literal(despues, salida, inicio, cantidad):
    despues.seek(inicio)
    while cantidad:
        datos = despues.read(min(cantidad, BLOQUE))
        if not datos:
            raise ValueError("El FPD nuevo terminó durante la lectura de un rango literal.")
        salida.write(datos)
        cantidad -= len(datos)


def generar(original, cambiado, diferencia, clave):
    longitudinal_original = original.stat().st_size
    longitud_nueva = cambiado.stat().st_size
    with original.open("rb") as antes, cambiado.open("rb") as despues:
        hash_original = file_digest(antes, "sha256").digest()
        hash_nuevo = file_digest(despues, "sha256").digest()
        antes.seek(0)
        despues.seek(0)
        _, _, previo = leer_indice(antes, longitudinal_original, clave)
        _, _, posterior = leer_indice(despues, longitud_nueva, clave)
        if previo.keys() != posterior.keys():
            raise ValueError("Los FPD deben contener el mismo conjunto de entradas.")
        with diferencia.open("xb") as salida:
            try:
                salida.write(CABECERA.pack(FIRMA, longitudinal_original, longitud_nueva, hash_original, hash_nuevo))
                for tipo, inicio, tamano in operaciones(antes, despues, previo, posterior, longitud_nueva):
                    if not tamano:
                        continue
                    salida.write(OPERACION.pack(tipo, inicio if tipo == 0 else 0, tamano))
                    if tipo == 1:
                        copiar_literal(despues, salida, inicio, tamano)
            except BaseException:
                salida.close()
                diferencia.unlink()
                raise


def principal():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("nuevo", type=Path)
    parser.add_argument("diferencia", type=Path)
    parser.add_argument("--clave", type=Path, required=True)
    args = parser.parse_args()
    generar(args.original, args.nuevo, args.diferencia, args.clave.read_bytes())


if __name__ == "__main__":
    principal()
