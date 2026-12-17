"""Planifica y verifica los rótulos PNG de los minijuegos del remaster."""

import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import struct

from paquetes_fate import extraer_entrada, leer_indice


PAQUETES = ("obb/mge00.bin", "obb/mge01.bin")
FIRMA = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"


def medidas_png(datos):
    if not datos.startswith(FIRMA) or len(datos) < 33:
        raise ValueError("No hay una cabecera PNG válida.")
    return struct.unpack_from(">II", datos, 16)


def plan_minijuegos(juego, disenos, clave, muestras=None):
    pendientes = {}
    for diseno in disenos:
        contenedor = diseno["contenedor"]
        nombre = diseno["ruta"]
        ruta = PurePosixPath(nombre)
        identificador = (contenedor, nombre)
        if (contenedor not in PAQUETES or ruta.is_absolute() or ".." in ruta.parts
                or not ruta.name.endswith("_us.png") or identificador in pendientes):
            raise ValueError(f"Destino de minijuego no válido: {contenedor}/{nombre}")
        pendientes[identificador] = diseno

    plan = []
    for contenedor in PAQUETES:
        if not any(paquete == contenedor for paquete, _ in pendientes):
            continue
        base = juego / contenedor
        with base.open("rb") as f:
            _, _, indice = leer_indice(f, base.stat().st_size, clave)
            for nombre, entrada in indice.items():
                diseno = pendientes.pop((contenedor, nombre), None)
                if diseno is None:
                    continue
                original = extraer_entrada(f, entrada, clave)
                huella = sha256(original).hexdigest()
                if huella != diseno["sha256_origen"]:
                    raise ValueError(f"Cambió el original cotejado: {nombre}.")
                ancho, alto = medidas_png(original)
                corte_cian = diseno.get("limpiar_cian", 0)
                corte_blanco = diseno.get("limpiar_blanco", 0)
                if not 0 <= corte_blanco <= corte_cian <= alto or (corte_cian and not diseno.get("conservar_fondo")):
                    raise ValueError(f"La zona de limpieza queda fuera de {nombre}.")
                for cuadro in diseno["rotulos"]:
                    if (cuadro["x"] < 0 or cuadro["y"] < 0
                            or cuadro["x"] + cuadro["ancho"] > ancho
                            or cuadro["y"] + cuadro["alto"] > alto):
                        raise ValueError(f"El rótulo queda fuera de {nombre}.")
                registro = {**diseno, "escala": 1, "ancho": ancho, "alto": alto,
                            "salida": f"{PurePosixPath(contenedor).stem}/{nombre}"}
                if diseno.get("conservar_fondo") and muestras is not None:
                    base_grafica = muestras / (huella + ".png")
                    if sha256(base_grafica.read_bytes()).hexdigest() != huella:
                        raise ValueError(f"La capa de partida no coincide con {nombre}.")
                    registro["fondo_original"] = str(base_grafica.resolve())
                plan.append(registro)

    if pendientes:
        raise ValueError("Hay rutas de minijuego ausentes del juego original: " + ", ".join(
            nombre for _, nombre in pendientes))
    return plan


def verificar_minijuegos(juego, disenos, graficos, clave):
    for registro in plan_minijuegos(juego, disenos, clave):
        archivo = graficos / registro["salida"]
        datos = archivo.read_bytes()
        if medidas_png(datos) != (registro["ancho"], registro["alto"]):
            raise ValueError(f"Dimensiones incorrectas en {archivo.name}.")
        yield {"contenedor": registro["contenedor"], "ruta": registro["ruta"], "campos": 0,
               "sha256_reemplazo": sha256(datos).hexdigest()}, archivo


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for nombre in ("juego", "disenos", "clave", "muestras", "plan"):
        cli.add_argument(nombre, type=Path)
    args = cli.parse_args()
    disenos = json.loads(args.disenos.read_text(encoding="utf-8-sig"))
    plan = plan_minijuegos(args.juego, disenos, args.clave.read_bytes(), args.muestras)
    args.plan.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(plan)} PNG cotejados con los paquetes originales.")

