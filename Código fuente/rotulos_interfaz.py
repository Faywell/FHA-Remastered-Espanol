"""Planifica y verifica las texturas localizadas de la interfaz."""

import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath

from paquetes_fate import extraer_entrada, leer_indice
from rotulos_calendario import CONTENEDORES, medidas_webp


TEXTURAS = "root/data/fuzz/release/root/resident/gui/textures/"
SUFIJOS = {1: "", 1.5: "@2x", 3: "@4x"}


def plan_interfaz(juego, definiciones, clave):
    especificaciones = {}
    for datos in definiciones:
        for estado in ("normal", "seleccion"):
            nombre = datos.get(estado)
            if not nombre:
                continue
            for version in datos.get("versiones", ("",)):
                for escala in datos.get("escalas", SUFIJOS):
                    idioma = datos.get("sufijo_idioma", "_us")
                    ruta = f"{TEXTURAS}{datos['familia']}/{nombre}{idioma}{version}{SUFIJOS[escala]}.webp"
                    if ruta in especificaciones:
                        raise ValueError(f"Hay dos diseños para {ruta}.")
                    especificaciones[ruta] = {**datos, "escala": escala, "version": version,
                                              "resaltado": estado == "seleccion" or datos.get("resaltado_fijo", False)}
    registros = []
    for contenedor in CONTENEDORES:
        paquete = juego / contenedor
        with paquete.open("rb") as origen:
            _, _, indice = leer_indice(origen, paquete.stat().st_size, clave)
            for ruta in sorted(especificaciones.keys() & indice.keys()):
                opciones = especificaciones.pop(ruta)
                ancho, alto = medidas_webp(extraer_entrada(origen, indice[ruta], clave))
                imagen = PurePosixPath(ruta)
                escala = opciones["escala"]
                if "lienzo_base" in opciones:
                    base_ancho, base_alto = opciones["lienzo_base"]
                    if ancho * base_alto != alto * base_ancho:
                        raise ValueError(f"La proporción del original cambió en {imagen.name}.")
                    escala = ancho / base_ancho
                if "rotulos" in opciones:
                    for cuadro in opciones["rotulos"]:
                        if (cuadro["x"] < 0 or cuadro["y"] < 0
                                or (cuadro["x"] + cuadro["ancho"]) * escala > ancho
                                or (cuadro["y"] + cuadro["alto"]) * escala > alto):
                            raise ValueError(f"El rótulo queda fuera de {imagen.name}.")
                        if "punta" in cuadro:
                            x, y = cuadro["punta"]
                            if not (0 <= x * escala < ancho and 0 <= y * escala < alto):
                                raise ValueError(f"El indicador queda fuera de {imagen.name}.")
                elif len(opciones["filas"]) * opciones["paso"] * escala > alto:
                    raise ValueError(f"Los rótulos no caben en {imagen.name}.")
                registros.append({**opciones, "contenedor": contenedor, "ruta": ruta,
                                  "salida": f"{imagen.parent.name}/{imagen.name}",
                                  "ancho": ancho, "alto": alto, "escala": escala})
    if especificaciones:
        raise ValueError("Faltan texturas originales: " + ", ".join(especificaciones))
    return registros


def verificar_interfaz(juego, definiciones, graficos, clave):
    for registro in plan_interfaz(juego, definiciones, clave):
        archivo = graficos / registro["salida"]
        datos = archivo.read_bytes()
        if medidas_webp(datos) != (registro["ancho"], registro["alto"]):
            raise ValueError(f"Dimensiones incorrectas en {archivo.name}.")
        yield {"contenedor": registro["contenedor"], "ruta": registro["ruta"], "campos": 0,
               "sha256_reemplazo": sha256(datos).hexdigest()}, archivo


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for nombre in ("juego", "definiciones", "clave", "plan"):
        cli.add_argument(nombre, type=Path)
    args = cli.parse_args()
    configuracion = json.loads(args.definiciones.read_text(encoding="utf-8-sig"))
    plan = plan_interfaz(args.juego, configuracion, args.clave.read_bytes())
    args.plan.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(plan)} texturas con geometría probada contra el original.")
