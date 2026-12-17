"""Compila los lotes editoriales contra las tablas originales de Fate REMASTERED."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import subprocess
from tempfile import TemporaryDirectory

from diferencia_fpd import generar
from paquetes_fate import extraer_entrada, leer_indice, reconstruir
from rotulos_calendario import verificar_calendario
from rotulos_interfaz import verificar_interfaz
from rotulos_minijuegos import verificar_minijuegos
from rotulos_santuario import CATALOGOS, generar_rotulos_anidados
from tablas_fate import Tabla


CONTENEDORES = {"obb/pack00m.bin", "smashboot.dat"}
RUTA_AVISO = "root/data/bootlogo/attention_us.png"
SHA_AVISO_ORIGINAL = "f58f049fd8481a43bdece0df5c83c41932c0e8feebaf3c499882743d8a3446f3"
RUTA_ENTRADA = "root/data/fuzz/release/root/resident/gui/layers/entrance_h.gutb"
SHA_ENTRADA_ORIGINAL = "d9ecf9ab39107a67591cf8a031e7a9db3f6d737bc004cfa78d450b5cdd561f99"


def lotes_por_tabla(fuentes):
    lotes = defaultdict(list)
    for ruta in sorted(fuentes.rglob("*.json")):
        lote = json.loads(ruta.read_text(encoding="utf-8-sig"))
        contenedor = lote.get("contenedor", "obb/pack00m.bin")
        nombre = PurePosixPath(lote["ruta_interna"])
        if contenedor not in CONTENEDORES or nombre.is_absolute() or ".." in nombre.parts or nombre.suffix != ".epk":
            raise ValueError(f"Ruta de destino no válida en el lote {ruta.name}.")
        lotes[(contenedor, nombre)].append(lote)
    return lotes


def compilar_tabla(grupo, tabla, codigo, trabajo, nombre):
    if any(lote["sha256_origen"] != tabla.huella for lote in grupo):
        raise ValueError(f"Hay lotes de {nombre} para otra versión del juego.")
    cambios = [entrada for lote in grupo for entrada in lote["entradas"] if entrada["traduccion"] is not None]
    if not cambios:
        return None
    datos = tabla.aplicar(cambios, tabla.huella)
    claro = trabajo / nombre.with_suffix(".epk_dec").name
    claro.write_bytes(datos)
    subprocess.run([str(codigo), "enc", claro.name], cwd=trabajo, check=True, capture_output=True)
    cifrado = claro.with_suffix(".epk_enc")
    comprobacion = claro.with_suffix(".epk")
    comprobacion.write_bytes(cifrado.read_bytes())
    subprocess.run([str(codigo), "dec", comprobacion.name], cwd=trabajo, check=True, capture_output=True)
    if claro.read_bytes() != datos:
        raise ValueError(f"El EPK reconstruido no reproduce la tabla editada: {nombre}.")
    return cifrado, len(cambios)


def preparar_aviso(juego, aviso, trabajo, clave):
    contenedor = juego / "boot.dat"
    with contenedor.open("rb") as archivo:
        _, _, indice = leer_indice(archivo, contenedor.stat().st_size, clave)
        original = extraer_entrada(archivo, indice[RUTA_AVISO], clave)
    if sha256(original).hexdigest() != SHA_AVISO_ORIGINAL:
        raise ValueError("El aviso inglés no corresponde al original cotejado.")
    datos = aviso.read_bytes()
    if len(datos) <= 29 or datos[:29] != original[:29]:
        raise ValueError("El aviso español debe conservar el tamaño y formato PNG del original.")
    localizado = trabajo / "attention_us.png"
    localizado.write_bytes(datos)
    return localizado, sha256(datos).hexdigest()


def preparar_rotulo_de_tiempo(juego, trabajo, clave):
    paquete = juego / "obb/pack00m.bin"
    with paquete.open("rb") as archivo:
        _, _, indice = leer_indice(archivo, paquete.stat().st_size, clave)
        datos = extraer_entrada(archivo, indice[RUTA_ENTRADA], clave)
    if sha256(datos).hexdigest() != SHA_ENTRADA_ORIGINAL or datos.count(b"\0PLAYTIME\0") != 1:
        raise ValueError("La etiqueta de tiempo no corresponde a la capa de Entrada verificada.")
    # El campo conserva sus ocho bytes y los desplazamientos de la tabla de cadenas.
    nuevo = datos.replace(b"\0PLAYTIME\0", b"\0TIEMPO  \0")
    localizado = trabajo / "entrance_h.gutb"
    localizado.write_bytes(nuevo)
    return localizado, sha256(nuevo).hexdigest()


def construir(fuentes, extraidos, juego, salida, codigo, clave, aviso=None, calendario=None, interfaz=None,
              minijuegos=None):
    agrupados = lotes_por_tabla(fuentes)
    if not agrupados:
        raise ValueError("La carpeta de traducción no contiene lotes aplicables.")
    if salida.exists():
        raise FileExistsError(f"La carpeta de esta compilación ya existe: {salida}.")
    inventario = []
    with TemporaryDirectory(prefix="compilar-fate-", dir=salida.parent) as directorio:
        trabajo = Path(directorio).resolve()
        if trabajo.parent != salida.parent.resolve() or not trabajo.name.startswith("compilar-fate-"):
            raise ValueError("La carpeta temporal está fuera de la ubicación de salida.")
        entrega = trabajo / "entrega"
        entrega.mkdir()
        reemplazos = defaultdict(dict)
        for indice, ((contenedor, nombre), grupo) in enumerate(agrupados.items()):
            origen = extraidos / contenedor / (nombre.as_posix() + ".dat")
            tabla = Tabla(origen.read_bytes())
            zona = trabajo / str(indice)
            zona.mkdir()
            resultado = compilar_tabla(grupo, tabla, codigo, zona, nombre)
            if resultado is not None:
                cifrado, cantidad = resultado
                reemplazos[contenedor][nombre.as_posix()] = cifrado
                inventario.append({"contenedor": contenedor, "ruta": nombre.as_posix(), "campos": cantidad})
        if not reemplazos:
            raise ValueError("Los lotes no contienen traducciones.")
        if aviso is not None:
            localizado, huella = preparar_aviso(juego, aviso, trabajo, clave)
            reemplazos["boot.dat"][RUTA_AVISO] = localizado
            inventario.append({"contenedor": "boot.dat", "ruta": RUTA_AVISO, "campos": 0,
                               "sha256_reemplazo": huella})
        if calendario is not None:
            for registro in verificar_calendario(juego, calendario, clave):
                ruta = registro["ruta"]
                reemplazos[registro["contenedor"]][ruta] = calendario / PurePosixPath(ruta).name
                inventario.append(registro)
        for graficos, nombre, verificar in (
            (interfaz, "Rótulos de interfaz.json", verificar_interfaz),
            (minijuegos, "Rótulos de minijuegos.json", verificar_minijuegos),
        ):
            if graficos is None:
                continue
            definiciones = json.loads(Path(__file__).with_name(nombre).read_text(encoding="utf-8-sig"))
            for registro, imagen in verificar(juego, definiciones, graficos, clave):
                reemplazos[registro["contenedor"]][registro["ruta"]] = imagen
                inventario.append(registro)
        if interfaz is not None:
            localizado, huella = preparar_rotulo_de_tiempo(juego, trabajo, clave)
            reemplazos["obb/pack00m.bin"][RUTA_ENTRADA] = localizado
            inventario.append({"contenedor": "obb/pack00m.bin", "ruta": RUTA_ENTRADA, "campos": 0,
                               "sha256_reemplazo": huella})
        for contenedor, archivos in reemplazos.items():
            base = juego / contenedor
            recompilado = trabajo / base.name
            reconstruir(base, recompilado, clave, archivos)
            generar(base, recompilado, entrega / (base.name + ".delta"), clave)
        if interfaz is not None:
            for contenedor in CATALOGOS:
                diferencia = entrega / (PurePosixPath(contenedor).name + ".delta")
                inventario.extend(generar_rotulos_anidados(juego, interfaz, diferencia, clave, contenedor))
        with (entrega / "Traducciones incorporadas.json").open("x", encoding="utf-8") as destino:
            json.dump(inventario, destino, ensure_ascii=False, indent=2)
        entrega.rename(salida)
    return inventario


def principal():
    cli = argparse.ArgumentParser(description=__doc__)
    for nombre in ("lotes", "extraidos", "juego", "salida", "herramienta", "clave"):
        cli.add_argument("--" + nombre, type=Path, required=True)
    cli.add_argument("--aviso-inicio", type=Path, help="PNG localizado del aviso de arranque.")
    cli.add_argument("--calendario", type=Path, help="Carpeta con los WebP del calendario localizado.")
    cli.add_argument("--interfaz-grafica", type=Path, help="Carpeta con los WebP de la interfaz localizada.")
    cli.add_argument("--minijuegos-graficos", type=Path, help="Carpeta con los PNG localizados de los minijuegos.")
    args = cli.parse_args()
    registros = construir(args.lotes.resolve(), args.extraidos.resolve(), args.juego.resolve(), args.salida.resolve(),
                          args.herramienta.resolve(), args.clave.read_bytes(), args.aviso_inicio,
                          args.calendario, args.interfaz_grafica, args.minijuegos_graficos)
    print(sum(registro["campos"] for registro in registros), "campos compilados.")


if __name__ == "__main__":
    principal()
