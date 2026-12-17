"""Verifica el instalador ck y coteja el texto original de inglés y japonés."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from auditar_instalador import VistaDiferencia, leer_recursos
from construir_ranura_ck import INTERFAZ, INTERFAZ_US, INTERFAZ_CK, FUENTE_US, decodificar
from paquetes_fate import extraer_entrada, leer_indice
from rotulos_santuario import CATALOGOS, leer_rotulos_indexados
from tablas_fate import Tabla


def auditar(candidato, juego, codec, clave):
    informe = json.loads((candidato / "Auditoría de localización ck.json").read_text(encoding="utf-8-sig"))
    esperados = {}
    for registro in informe["incorporados"]:
        esperados.setdefault(registro["contenedor"], {})[registro["ruta"]] = registro["sha256_reemplazo"]
    exe = candidato / "Instalador/Fate-hollow-ataraxia-ES.exe"
    protegidos = 0
    selector = {}
    etiquetas_actualizadas = []
    observados = set()
    for paquete, delta in leer_recursos(exe):
        ruta = juego / paquete
        if delta != (candidato / f"{ruta.name}.delta").read_bytes():
            raise ValueError(f"El EXE contiene otra diferencia para {paquete}.")
        if paquete not in esperados:
            raise ValueError(f"El instalador incluye un paquete sin manifiesto: {paquete}.")
        observados.add(paquete)
        with ruta.open("rb") as original:
            longitud = ruta.stat().st_size
            _, _, indice_original = leer_indice(original, longitud, clave)
            cambiado = VistaDiferencia(original, longitud, delta)
            _, _, indice_cambiado = leer_indice(cambiado, cambiado.longitud, clave)
            if indice_original.keys() != indice_cambiado.keys():
                raise ValueError(f"Se alteró la lista de recursos del original: {paquete}.")
            activos = esperados[paquete]
            if paquete in CATALOGOS:
                nuevos = {n: sha256(datos).hexdigest() for n, datos in
                          leer_rotulos_indexados(cambiado, indice_cambiado, clave, activos, paquete)}
            else:
                nuevos = {n: sha256(extraer_entrada(cambiado, indice_cambiado[n], clave)).hexdigest() for n in activos}
            if nuevos != activos:
                raise ValueError(f"Los recursos incrustados difieren del manifiesto: {paquete}.")
            for nombre in indice_original:
                if not (("/locale/us/epk/" in nombre or nombre.startswith("root/data/epk/"))
                        and nombre.endswith(".epk") or nombre == FUENTE_US):
                    continue
                intacto = extraer_entrada(original, indice_original[nombre], clave)
                nuevo = extraer_entrada(cambiado, indice_cambiado[nombre], clave)
                if intacto != nuevo:
                    if nombre not in {INTERFAZ, INTERFAZ_US}:
                        raise ValueError(f"Cambió un texto original inglés o japonés: {nombre}.")
                    with TemporaryDirectory(prefix="cotejo-etiqueta-", dir=candidato) as temporal:
                        zona = Path(temporal)
                        antes = decodificar(codec, zona, intacto)
                        despues = decodificar(codec, zona, nuevo)
                        etiqueta, = [c for c in antes.exportar() if c["id"] == "10018" and c["columna"] == "string"]
                        sangria = etiqueta["original"][:len(etiqueta["original"]) - len(etiqueta["original"].lstrip(" "))]
                        etiqueta["traduccion"] = sangria + "Español"
                        esperado = antes.aplicar([etiqueta], antes.huella)
                        if sha256(esperado).hexdigest() != despues.huella:
                            raise ValueError(f"Cambió algo distinto de la etiqueta de idioma: {nombre}.")
                    etiquetas_actualizadas.append(nombre)
                else:
                    protegidos += 1
            if INTERFAZ_CK in activos:
                with TemporaryDirectory(prefix="cotejo-menu-", dir=candidato) as temporal:
                    zona = Path(temporal)
                    epk = zona / "uistring.epk"
                    epk.write_bytes(extraer_entrada(cambiado, indice_cambiado[INTERFAZ_CK], clave))
                    subprocess.run([str(codec), "dec", epk.name], cwd=zona, check=True, capture_output=True)
                    tabla = Tabla(epk.with_suffix(".epk_dec").read_bytes())
                    selector = {c["id"]: c["original"].strip() for c in tabla.exportar()
                                if c["id"] in {"10016", "10017", "10018"}}
    if observados != esperados.keys():
        raise ValueError("Faltan paquetes del manifiesto en el EXE.")
    if selector != {"10016": "日本語", "10017": "English", "10018": "Español"}:
        raise ValueError(f"Las opciones de idioma no coinciden: {selector!r}.")
    return {"sha256_exe": sha256(exe.read_bytes()).hexdigest(), "recursos_comprobados": len(informe["incorporados"]),
            "paquetes": sorted(observados), "textos_originales_ingleses_y_japoneses_cotejados": protegidos,
            "selector_en_variante_española": selector, "etiquetas_de_español_en_los_otros_menús": etiquetas_actualizadas,
            "rótulos_funcionales_compartidos": sum(bool(r.get("navegacion_compartida")) for r in informe["incorporados"]),
            "sin_variante_ck_en_el_original": sum(r["motivo"] == "sin variante ck en el original" for r in informe["pendientes"]),
            "desajustes_uistring": len(informe["desajustes_en_uistring"])}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for nombre in ("candidato", "juego", "codec", "clave"):
        cli.add_argument(nombre, type=Path)
    args = cli.parse_args()
    datos = auditar(args.candidato.resolve(), args.juego.resolve(), args.codec.resolve(), args.clave.read_bytes())
    texto = json.dumps(datos, ensure_ascii=False, indent=2) + "\n"
    (args.candidato / "Verificación del EXE y los idiomas originales.json").write_text(texto, encoding="utf-8")
    print(texto, end="")