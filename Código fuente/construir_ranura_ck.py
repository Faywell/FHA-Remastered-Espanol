"""Construye y coteja una variante española sobre la ranura de chino simplificado."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from tempfile import TemporaryDirectory

from auditar_instalador import VistaDiferencia
from construir_localizacion import lotes_por_tabla
from diferencia_fpd import generar
from fuentes_es import FUENTE_US, FUENTE_ES as FUENTE_CK, TEXTO_KAG, configurar_gui, configurar_tipografia
from fuentes_es import FUENTES_MINIJUEGOS, ajustar_vocales_minijuegos
from paquetes_fate import extraer_entrada, leer_indice, reconstruir
from rotulos_calendario import medidas_webp
from rotulos_minijuegos import medidas_png
from rotulos_santuario import CATALOGOS, generar_rotulos_anidados, leer_recurso, leer_rotulos_indexados
from tablas_fate import Tabla, validar_campo


INTERFAZ = "root/data/epk/uistring.epk"
INTERFAZ_US = "root/data/locale/us/epk/uistring.epk"
INTERFAZ_CK = "root/data/locale/ck/epk/uistring.epk"
BOTONES_COMUNES = re.compile(r"/gui/textures/common/(?:btn_|dialog_com|menu_|sel_title)")
BOTONES_TITULO = re.compile(r"/gui/textures/02_title/t_(?:config|continue|entrance|exit|gallery|le|newgame|press|special)_")
INDICADOR_COMPARTIDO = "root/data/fuzz/release/root/resident/gui/layers/entrance_h.gutb"
TITULOS_HANAFUDA = {"324489", "324490"}
NOMBRES_HANAFUDA = re.compile(r"(?:^|/)hf_ps名前-.+_us\.png$")
CONTENEDOR_HANAFUDA = "obb/mge01.bin"
ETIQUETA_AVANCE = ("72003", "string")


def navegacion_compartida(ruta, activos):
    return ruta in activos and (ruta == INDICADOR_COMPARTIDO or
                                BOTONES_COMUNES.search(ruta) or BOTONES_TITULO.search(ruta))


def ruta_china(ruta):
    if "/locale/us/" in ruta:
        return ruta.replace("/locale/us/", "/locale/ck/")
    if "_us" in ruta:
        return ruta.replace("_us", "_ck")
    return re.sub(r"(@[^/.]+)?(\.[^.]+)$", r"_ck\1\2", ruta)


def catalogo_anidado(archivo, indice, clave, paquete):
    if paquete not in CATALOGOS:
        return {}
    ruta_catalogo, capa, _ = CATALOGOS[paquete]
    datos = extraer_entrada(archivo, indice[ruta_catalogo], clave).decode("utf-8")
    return {f"{capa}/{campos[0]}.{campos[1]}": campos
            for linea in datos.splitlines() if len(campos := linea.split("::")) >= 6
            and f"pack/{campos[2]}" == capa}


def extraer(archivo, indice, catalogo, clave, ruta):
    if ruta in catalogo:
        return leer_recurso(archivo, indice[ruta.rsplit("/", 1)[0]], catalogo[ruta], clave)[2]
    return extraer_entrada(archivo, indice[ruta], clave)


def variantes_dialogo(indice):
    for destino in indice:
        if "/common/dialog_com" not in destino or "_ck" not in destino:
            continue
        base = destino.replace("_ck", "")
        opciones = (base, base.replace("@v1", ""), base.replace(".webp", "@2x.webp"),
                    base.replace("@v1", "").replace(".webp", "@2x.webp"))
        for original in opciones:
            if original in indice:
                yield {"ruta": original, "destino_ck": destino, "campos": 0}
                break
        else:
            raise ValueError(f"No hay un equivalente funcional para {destino}.")


def nombres_hanafuda(indice):
    """Conserva los nombres propios y el dibujo de la variante inglesa."""
    for ruta in indice:
        if not NOMBRES_HANAFUDA.search(ruta):
            continue
        destino = ruta_china(ruta)
        if destino in indice:
            yield {"ruta": ruta, "destino_ck": destino, "campos": 0, "original": True}


def decodificar(codec, zona, datos):
    epk = zona / "uistring.epk"
    epk.write_bytes(datos)
    subprocess.run([str(codec), "dec", epk.name], cwd=zona, check=True, capture_output=True)
    return Tabla(epk.with_suffix(".epk_dec").read_bytes())


def codificar(codec, zona, tabla, novedades):
    cambios = []
    desajustes = []
    for campo in tabla.exportar():
        clave = (campo["id"], campo["columna"])
        if clave not in novedades:
            continue
        destino = novedades[clave]
        original = campo["original"]
        destino = original[:len(original) - len(original.lstrip(" "))] + destino.strip(" ")
        destino += original[len(original.rstrip(" ")):]
        try:
            validar_campo(original, destino, clave)
        except ValueError:
            desajustes.append({"id": campo["id"], "columna": campo["columna"]})
            continue
        cambios.append({**campo, "traduccion": destino})
    datos = tabla.aplicar(cambios, tabla.huella)
    claro = zona / "uistring.epk_dec"
    claro.write_bytes(datos)
    subprocess.run([str(codec), "enc", claro.name], cwd=zona, check=True, capture_output=True)
    cifrado = claro.with_suffix(".epk_enc").read_bytes()
    if decodificar(codec, zona, cifrado).huella != sha256(datos).hexdigest():
        raise ValueError("El códec no reprodujo la tabla de idioma.")
    return cifrado, len(cambios), desajustes


def adaptar_imagen(datos, original, ruta, ffmpeg, limite=None):
    if ruta.endswith(".webp"):
        medidas = medidas_webp
        codec = ["-c:v", "libwebp"]
    elif ruta.endswith(".png"):
        medidas = medidas_png
        codec = ["-c:v", "png"]
    else:
        return datos
    origen, destino = medidas(datos), medidas(original)
    if origen == destino and (limite is None or len(datos) <= limite):
        return datos
    ancho, alto = destino
    filtro = (f"format=rgba,scale={ancho}:{alto}:force_original_aspect_ratio=decrease,"
              f"pad={ancho}:{alto}:(ow-iw)/2:(oh-ih)/2:color=0x00000000")
    opciones = [[]] if ruta.endswith(".png") else [
        ["-lossless", "1", "-compression_level", "6"], ["-quality", "92"],
        ["-quality", "80"], ["-quality", "67"], ["-quality", "50"]]
    for opcion in opciones:
        imagen = subprocess.check_output([str(ffmpeg), "-nostdin", "-v", "error", "-threads", "1",
                 "-filter_threads", "1", "-i", "pipe:0", "-vf", filtro, "-threads", "1",
                 *codec, *opcion, "-f", "image2pipe", "pipe:1"], input=datos)
        if medidas(imagen) == destino and (limite is None or len(imagen) <= limite):
            return imagen
    return None


def construir(juego, piloto, fuentes, salida, codec, ffmpeg, clave, reutilizar=None, controles=None):
    registros = json.loads((piloto / "Traducciones incorporadas.json").read_text(encoding="utf-8-sig"))
    novedades = {}
    lotes_tabla = lotes_por_tabla(fuentes)
    interfaz_es = {
        (campo["id"], campo["columna"]): campo["traduccion"]
        for lote in lotes_tabla[("obb/pack00m.bin", PurePosixPath(INTERFAZ_US))]
        for campo in lote["entradas"] if campo["traduccion"] is not None
    }
    for (_, ruta), lotes in lotes_tabla.items():
        if ruta.as_posix() != INTERFAZ:
            continue
        for lote in lotes:
            for campo in lote["entradas"]:
                clave_campo = (campo["id"], campo["columna"])
                if (campo["traduccion"] is not None and clave_campo not in interfaz_es
                        and campo["id"] not in TITULOS_HANAFUDA):
                    novedades[clave_campo] = campo["traduccion"]
    novedades[ETIQUETA_AVANCE] = interfaz_es[ETIQUETA_AVANCE]
    novedades.update({("10016", "string"): "日本語", ("10017", "string"): "English", ("10018", "string"): "Español"})
    por_paquete = defaultdict(list)
    if controles is not None:
        controles = controles.resolve()
        for entrada in json.loads((controles / "Plan.json").read_text(encoding="utf-8-sig")):
            local = (controles / entrada["salida"]).resolve()
            if not local.is_relative_to(controles):
                raise ValueError("El gráfico de control se sale de la carpeta de recursos.")
            registros.append({"contenedor": entrada["contenedor"], "ruta": entrada["ruta"], "campos": 0,
                              "archivo_adicional": local, "destino_ck": entrada["ruta"]})
    for registro in registros:
        if registro["ruta"] != INTERFAZ:
            por_paquete[registro["contenedor"]].append(registro)
    salida.mkdir()
    incorporados, pendientes, diferencias_tabla = [], [], []
    anteriores = {}
    if reutilizar is not None:
        anteriores = json.loads((reutilizar / "Auditoría de localización ck.json").read_text(encoding="utf-8-sig"))
    with TemporaryDirectory(prefix="ranura-ck-", dir=salida) as nombre_zona:
        zona = Path(nombre_zona)
        for paquete, recursos in sorted(por_paquete.items()):
            base = juego / paquete
            if anteriores and paquete not in {"obb/pack00m.bin", "obb/pack00d.bin", CONTENEDOR_HANAFUDA} and not any(
                    r.get("archivo_adicional") for r in recursos):
                delta = reutilizar / (base.name + ".delta")
                if delta.is_file():
                    os.link(delta, salida / delta.name)
                incorporados.extend(r for r in anteriores["incorporados"] if r["contenedor"] == paquete)
                pendientes.extend(r for r in anteriores["pendientes"] if r["contenedor"] == paquete)
                continue
            diferencia = (piloto / (base.name + ".delta")).read_bytes()
            reemplazos, anidados = {}, {}
            with base.open("rb") as archivo:
                _, _, indice = leer_indice(archivo, base.stat().st_size, clave)
                catalogo = catalogo_anidado(archivo, indice, clave, paquete)
                virtual = VistaDiferencia(archivo, base.stat().st_size, diferencia)
                _, _, otro_indice = leer_indice(virtual, virtual.longitud, clave)
                otro_catalogo = catalogo_anidado(virtual, otro_indice, clave, paquete)
                if paquete == "obb/pack00m.bin":
                    # El cuerpo de la partida ck usa una fuente distinta de la de inglés.
                    recursos = [*recursos, {"ruta": FUENTE_US, "campos": 0, "original": True},
                                {"ruta": TEXTO_KAG, "destino_ck": TEXTO_KAG, "campos": 0, "original": True},
                                *({"ruta": fuente, "destino_ck": fuente, "campos": 0, "original": True}
                                  for fuente in FUENTES_MINIJUEGOS),
                                *({"ruta": nombre, "campos": 0, "etiqueta": True}
                                  for nombre in (INTERFAZ, INTERFAZ_US))]
                recursos = [*recursos, *variantes_dialogo(indice)]
                if paquete == CONTENEDOR_HANAFUDA:
                    recursos.extend(nombres_hanafuda(indice))
                registrados = set()
                for registro in recursos:
                    ruta = registro["ruta"]
                    etiqueta = registro.get("etiqueta", False)
                    destino_explicito = registro.get("destino_ck")
                    compartido = not destino_explicito and navegacion_compartida(ruta, indice)
                    ck = destino_explicito or (ruta if etiqueta or compartido else ruta_china(ruta))
                    if ck in registrados:
                        continue
                    registrados.add(ck)
                    if ck not in indice and ck not in catalogo:
                        pendientes.append({"contenedor": paquete, "ruta": ruta, "motivo": "sin variante ck en el original"})
                        continue
                    if registro.get("archivo_adicional"):
                        datos = registro["archivo_adicional"].read_bytes()
                    elif registro.get("original") or etiqueta:
                        datos = extraer_entrada(archivo, indice[ruta], clave)
                    else:
                        datos = extraer(virtual, otro_indice, otro_catalogo, clave, ruta)
                    campos = registro["campos"]
                    if etiqueta:
                        datos, campos, desajustes = codificar(codec, zona, decodificar(codec, zona, datos),
                                                            {("10018", "string"): "Español"})
                        if campos != 1 or desajustes:
                            raise ValueError(f"No se pudo renombrar la opción del selector en {ruta}.")
                    elif ruta == INTERFAZ_US:
                        datos, cantidad, desajustes = codificar(codec, zona, decodificar(codec, zona, datos), novedades)
                        campos += cantidad
                        diferencias_tabla.extend(desajustes)
                    elif ck == FUENTE_CK:
                        datos = configurar_gui(datos)
                    elif ck == TEXTO_KAG:
                        datos = configurar_tipografia(datos)
                    elif ck in FUENTES_MINIJUEGOS:
                        datos = ajustar_vocales_minijuegos(datos)
                    elif ck.endswith((".png", ".webp")):
                        original = extraer(archivo, indice, catalogo, clave, ck)
                        datos = adaptar_imagen(datos, original, ck, ffmpeg)
                        if datos is None:
                            pendientes.append({"contenedor": paquete, "ruta": ruta,
                                               "motivo": "la imagen no cabe en la reserva de la variante ck"})
                            continue
                    if ck in catalogo:
                        anidados[catalogo[ck][0]] = datos
                    else:
                        local = zona / f"{len(incorporados)}.bin"
                        local.write_bytes(datos)
                        reemplazos[ck] = local
                    incorporados.append({"contenedor": paquete, "ruta": ck, "origen_editorial": ruta,
                                         "campos": campos, "sha256_reemplazo": sha256(datos).hexdigest(),
                                         "navegacion_compartida": bool(compartido)})
            delta = salida / (base.name + ".delta")
            if anidados:
                if reemplazos:
                    raise ValueError(f"El paquete {paquete} necesita una reconstrucción mixta.")
                generar_rotulos_anidados(juego, None, delta, clave, paquete, anidados)
            elif reemplazos:
                modificado = zona / base.name
                reconstruir(base, modificado, clave, reemplazos)
                generar(base, modificado, delta, clave)
                modificado.unlink()
            if delta.exists():
                with base.open("rb") as archivo:
                    vista = VistaDiferencia(archivo, base.stat().st_size, delta.read_bytes())
                    _, _, final = leer_indice(vista, vista.longitud, clave)
                    afectados = {r["ruta"]: r["sha256_reemplazo"] for r in incorporados if r["contenedor"] == paquete}
                    if anidados:
                        leidos = {n: sha256(b).hexdigest() for n, b in
                                   leer_rotulos_indexados(vista, final, clave, afectados, paquete)}
                    else:
                        leidos = {n: sha256(extraer_entrada(vista, final[n], clave)).hexdigest() for n in afectados}
                    if afectados != leidos:
                        raise ValueError(f"El cotejo de destino no pasó para {paquete}.")
            print(f"{paquete}: {sum(r['contenedor'] == paquete for r in incorporados)} recursos comprobados", flush=True)
    auditoria = {"ranura": "ck", "incorporados": incorporados, "pendientes": pendientes,
                 "desajustes_en_uistring": diferencias_tabla,
                 "nombres_originales_preservados_en_hanafuda": sorted(TITULOS_HANAFUDA)}
    (salida / "Auditoría de localización ck.json").write_text(
        json.dumps(auditoria, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(incorporados)} incorporados, {len(pendientes)} pendientes y {len(diferencias_tabla)} desajustes de interfaz.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for nombre in ("juego", "piloto", "fuentes", "salida", "codec", "ffmpeg", "clave"):
        cli.add_argument(nombre, type=Path)
    cli.add_argument("--reutilizar", type=Path, help="Piloto ck verificado con los paquetes ajenos a la interfaz.")
    cli.add_argument("--controles", type=Path, help="Rótulos exclusivos de ck y su Plan.json.")
    args = cli.parse_args()
    construir(args.juego.resolve(), args.piloto.resolve(), args.fuentes.resolve(), args.salida.resolve(),
              args.codec.resolve(), args.ffmpeg.resolve(), args.clave.read_bytes(), args.reutilizar, args.controles)
