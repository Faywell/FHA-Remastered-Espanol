"""Actualiza los rótulos de Hanafuda y del Santuario del catálogo anidado."""

import argparse
from hashlib import md5, sha256
import json
from pathlib import Path
import zlib

from diferencia_fpd import BLOQUE, CABECERA, FIRMA, OPERACION
from paquetes_fate import CABECERA as CABECERA_FPD, DESCRIPTOR, combinar_xor, extraer_entrada, leer_indice
from rotulos_calendario import medidas_webp


CONTENEDOR = "obb/pack11d.bin"
CATALOGO = "pack/fileinfo_ex_pack2.txt"
ANIDADO = "pack/ex_pack2.dat"
COMPARTIDOS = ("jj_account_us", "jj_back_us", "jj_ema_us", "jj_omikuji_us")
ADAPTADOS = ("hf_600M_us", "hf_notice2_us", "hf_notice3_us", "hf_役一覧_us", "hf_札一覧_us",
             "jj_ret_us", "jj_money_us", "jj_yen_us")
DISENOS_TUTORIAL = Path(__file__).with_name("Rótulos del tutorial anidado.json")
TUTORIAL = tuple(d["nombre"] for d in json.loads(DISENOS_TUTORIAL.read_text(encoding="utf-8-sig")))
ROTULOS = COMPARTIDOS + ADAPTADOS + TUTORIAL
MAPA = "obb/pack10d.bin"
CATALOGOS = {
    CONTENEDOR: (CATALOGO, ANIDADO, ROTULOS),
    MAPA: ("pack/fileinfo_ex_pack.txt", "pack/ex_pack.dat", ("wm_main01_us",)),
}


def leer_recurso(archivo, contenedor, campos, clave):
    posicion, longitud = map(int, campos[3:5])
    if campos[1:3] != ["webp", contenedor.nombre.rsplit("/", 1)[-1]] or contenedor.expandido or not (
        0 <= posicion < posicion + longitud <= contenedor.tamano
    ):
        raise ValueError(f"Recurso fuera del catálogo esperado: {campos[0]}")
    archivo.seek(contenedor.posicion + posicion)
    giro = posicion % len(clave)
    clave_alineada = clave[giro:] + clave[:giro]
    datos = combinar_xor(archivo.read(longitud), clave_alineada)
    if md5(datos).hexdigest() != campos[5]:
        raise ValueError(f"El recurso no coincide con la huella del catálogo: {campos[0]}")
    return posicion, clave_alineada, datos


def leer_rotulos(paquete, clave, rutas=None, contenedor_raiz=CONTENEDOR):
    with paquete.open("rb") as archivo:
        _, _, indice = leer_indice(archivo, paquete.stat().st_size, clave)
        yield from leer_rotulos_indexados(archivo, indice, clave, rutas, contenedor_raiz)


def leer_rotulos_indexados(archivo, indice, clave, rutas=None, paquete=CONTENEDOR):
    ruta_catalogo, ruta_anidada, rotulos = CATALOGOS[paquete]
    catalogo = extraer_entrada(archivo, indice[ruta_catalogo], clave).decode("utf-8")
    for linea in catalogo.splitlines():
        campos = linea.split("::")
        ruta = f"{ruta_anidada}/{campos[0]}.webp"
        elegido = ruta in rutas if rutas is not None else campos[0] in rotulos
        if elegido:
            _, _, datos = leer_recurso(archivo, indice[ruta_anidada], campos, clave)
            yield ruta, datos


def generar_rotulos_anidados(juego, graficos, diferencia, clave, contenedor_raiz=CONTENEDOR, reemplazos=None):
    paquete = juego / contenedor_raiz
    ruta_catalogo, ruta_anidada, rotulos = CATALOGOS[contenedor_raiz]
    if reemplazos is not None:
        rotulos = reemplazos.keys()
    longitud = paquete.stat().st_size
    ediciones = []
    registros = []
    with paquete.open("rb") as archivo:
        cabecera, nombres, indice = leer_indice(archivo, longitud, clave)
        catalogo = extraer_entrada(archivo, indice[ruta_catalogo], clave).decode("utf-8")
        contenedor = indice[ruta_anidada]
        if not indice[ruta_catalogo].expandido:
            raise ValueError("El formato del catálogo anidado cambió.")
        encontrados = set()
        extension = bytearray()
        fin_anidado = contenedor.posicion + contenedor.tamano
        lineas = catalogo.split("\n")
        for numero, linea in enumerate(lineas):
            campos = linea.split("::")
            nombre = campos[0]
            if nombre not in rotulos:
                continue
            if nombre in encontrados:
                raise ValueError(f"Rótulo duplicado en el catálogo: {nombre}")
            encontrados.add(nombre)
            posicion, clave_alineada, original = leer_recurso(archivo, contenedor, campos, clave)
            familia = "special" if nombre in COMPARTIDOS else "anidados"
            nuevos = (graficos / familia / f"{nombre}.webp").read_bytes() if reemplazos is None else reemplazos[nombre]
            if medidas_webp(nuevos) != medidas_webp(original):
                raise ValueError(f"El rótulo cambió de dimensiones: {nombre}")
            if len(nuevos) > len(original):
                if reemplazos is None:
                    raise ValueError(f"El rótulo no cabe en el espacio del original: {nombre}")
                extension.extend(bytes((-(contenedor.tamano + len(extension))) % 16))
                posicion = contenedor.tamano + len(extension)
                giro = posicion % len(clave)
                extension.extend(combinar_xor(nuevos, clave[giro:] + clave[:giro]))
                campos[3] = str(posicion)
            else:
                ediciones.append((contenedor.posicion + posicion, len(nuevos),
                                  combinar_xor(nuevos, clave_alineada)))
            campos[4:6] = [str(len(nuevos)), md5(nuevos).hexdigest()]
            lineas[numero] = "::".join(campos)
            registros.append({"contenedor": contenedor_raiz, "ruta": f"{ruta_anidada}/{nombre}.webp", "campos": 0,
                              "sha256_reemplazo": sha256(nuevos).hexdigest()})
        if encontrados != set(rotulos):
            raise ValueError("Faltan rótulos en el catálogo anidado.")
        claro = "\n".join(lineas).encode("utf-8")
        almacenado = combinar_xor(zlib.compress(claro), clave)
        _, _, _, inicio, _ = CABECERA_FPD.unpack(cabecera)
        tabla = bytearray()
        if extension:
            extension.extend(bytes((-len(extension)) % 16))
        crecimiento = len(extension)
        for nombre, entrada in indice.items():
            posicion, tamano, expandido = entrada.posicion, entrada.tamano, entrada.expandido
            if nombre == ruta_catalogo:
                posicion, tamano, expandido = longitud + crecimiento, len(almacenado), len(claro)
            elif nombre == ruta_anidada:
                tamano += crecimiento
            elif posicion >= fin_anidado:
                posicion += crecimiento
            elif posicion + tamano > fin_anidado:
                raise ValueError("El catálogo no permite ampliar esta entrada sin solaparla.")
            tabla.extend(DESCRIPTOR.pack(entrada.posicion_nombre, posicion - inicio, tamano, expandido))
        metadatos = combinar_xor(tabla + nombres, clave)
        ediciones.append((CABECERA_FPD.size, len(metadatos), metadatos))
        if extension:
            ediciones.append((fin_anidado, 0, extension))
        ediciones.append((longitud, 0, almacenado))

        with diferencia.open("xb") as salida:
            try:
                salida.write(bytes(CABECERA.size))
                anterior, posterior = sha256(), sha256()
                archivo.seek(0)
                cursor = total = 0
                for posicion, longitud_previa, nuevos in sorted(ediciones, key=lambda edicion: edicion[0]):
                    if posicion < cursor:
                        raise ValueError("Las sustituciones se superponen.")
                    if posicion > cursor:
                        salida.write(OPERACION.pack(0, cursor, posicion - cursor))
                        total += posicion - cursor
                        while cursor < posicion:
                            mismos = archivo.read(min(BLOQUE, posicion - cursor))
                            if not mismos:
                                raise ValueError("Se truncó el paquete original.")
                            anterior.update(mismos)
                            posterior.update(mismos)
                            cursor += len(mismos)
                    previos = archivo.read(longitud_previa)
                    if len(previos) != longitud_previa:
                        raise ValueError("Se truncó una región sustituida del paquete original.")
                    anterior.update(previos)
                    posterior.update(nuevos)
                    salida.write(OPERACION.pack(1, 0, len(nuevos)))
                    salida.write(nuevos)
                    cursor = posicion + longitud_previa
                    total += len(nuevos)
                salida.seek(0)
                salida.write(CABECERA.pack(FIRMA, longitud, total, anterior.digest(), posterior.digest()))
            except BaseException:
                salida.close()
                diferencia.unlink()
                raise
    return registros


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("juego", type=Path)
    cli.add_argument("graficos", type=Path)
    cli.add_argument("diferencia", type=Path, nargs="?")
    cli.add_argument("clave", type=Path)
    extraccion = cli.add_mutually_exclusive_group()
    extraccion.add_argument("--extraer-mapa", action="store_true",
                            help="Extrae el WebP original del rótulo localizado del mapa.")
    extraccion.add_argument("--extraer-tutorial-alternativo", action="store_true",
                            help="Extrae los WebP de referencia de la segunda familia del tutorial.")
    extraccion.add_argument("--extraer-tutorial", action="store_true",
                     help="Extrae los WebP de referencia en el directorio indicado en gráficos.")
    args = cli.parse_args()
    clave = args.clave.read_bytes()
    if args.extraer_tutorial or args.extraer_tutorial_alternativo or args.extraer_mapa:
        destino = args.graficos.resolve()
        temporales = Path(__file__).resolve().parent.parent / "Temporales"
        if not destino.is_relative_to(temporales.resolve()):
            cli.error("El directorio de extracción debe estar dentro de Temporales.")
        if args.extraer_mapa:
            paquete = MAPA
            _, ruta_anidada, nombres = CATALOGOS[MAPA]
            indices = {f"{ruta_anidada}/{nombre}.webp": nombre for nombre in nombres}
        else:
            paquete = CONTENEDOR
            laminas = json.loads(DISENOS_TUTORIAL.read_text(encoding="utf-8-sig"))
            alternativa = args.extraer_tutorial_alternativo
            indices = {f"{ANIDADO}/{lamina['nombre']}.webp": lamina["archivo"]
                       for lamina in laminas
                       if "archivo" in lamina and lamina.get("coleccion") == ("tutorial alternativo" if alternativa else None)}
        encontrados = dict(leer_rotulos(args.juego / paquete, clave, indices, paquete))
        if encontrados.keys() != indices.keys():
            raise ValueError("El original no contiene todas las referencias solicitadas.")
        destino.mkdir(parents=True, exist_ok=True)
        for ruta, datos in encontrados.items():
            archivo = destino / f"{indices[ruta]}.webp"
            if archivo.exists():
                if archivo.read_bytes() != datos:
                    raise ValueError(f"La muestra anterior difiere del original: {archivo.name}")
            else:
                with archivo.open("xb") as salida:
                    salida.write(datos)
        print(f"{len(encontrados)} WebP de referencia verificados.")
    else:
        if args.diferencia is None:
            cli.error("Indica el archivo de diferencia de salida.")
        print(json.dumps(generar_rotulos_anidados(args.juego, args.graficos, args.diferencia, clave)))
