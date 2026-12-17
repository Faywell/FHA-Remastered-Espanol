"""Audita los recursos y el texto que reconstruye el instalador sin iniciar el juego."""

import argparse
from bisect import bisect_right
from collections import Counter, defaultdict
import ctypes as c
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import subprocess
from tempfile import TemporaryDirectory

from construir_localizacion import lotes_por_tabla
from diferencia_fpd import CABECERA, FIRMA, OPERACION
from paquetes_fate import extraer_entrada, leer_indice
from rotulos_santuario import CATALOGOS, leer_rotulos_indexados
from tablas_fate import Tabla


RECURSOS = {
    101: "obb/pack00m.bin", 102: "smashboot.dat", 103: "boot.dat", 104: "obb/pack10d.bin",
    105: "obb/pack00d.bin", 106: "obb/mge00.bin", 107: "obb/mge01.bin", 108: "obb/pack11d.bin",
}


def leer_recursos(exe):
    api = c.WinDLL("kernel32", use_last_error=True)
    for nombre, tipos, retorno in (
        ("LoadLibraryExW", (w.LPCWSTR, w.HANDLE, w.DWORD), w.HMODULE),
        ("FindResourceW", (w.HMODULE, c.c_void_p, c.c_void_p), w.HRSRC),
        ("LoadResource", (w.HMODULE, w.HRSRC), w.HGLOBAL),
        ("LockResource", (w.HGLOBAL,), c.c_void_p),
        ("SizeofResource", (w.HMODULE, w.HRSRC), w.DWORD),
        ("FreeLibrary", (w.HMODULE,), w.BOOL),
    ):
        funcion = getattr(api, nombre)
        funcion.argtypes = tipos
        funcion.restype = retorno
    modulo = api.LoadLibraryExW(str(exe.resolve()), None, 2)  # LOAD_LIBRARY_AS_DATAFILE
    if not modulo:
        raise c.WinError(c.get_last_error())
    try:
        if not api.FindResourceW(modulo, 100, 14):
            raise ValueError("El instalador no contiene el grupo de iconos esperado.")
        for numero, ruta in RECURSOS.items():
            recurso = api.FindResourceW(modulo, numero, 10)
            if recurso:
                bloque = api.LoadResource(modulo, recurso)
                direccion = api.LockResource(bloque)
                tamano = api.SizeofResource(modulo, recurso)
                if not direccion or not tamano:
                    raise ValueError(f"El recurso incrustado no se pudo leer: {ruta}")
                yield ruta, c.string_at(direccion, tamano)
    finally:
        api.FreeLibrary(modulo)


class VistaDiferencia:
    def __init__(self, original, longitud_original, diferencia):
        self.original = original
        self.diferencia = diferencia
        self.posicion = 0
        self.inicios = []
        self.tramos = []
        firma, previa, self.longitud, _, _ = CABECERA.unpack_from(diferencia)
        if firma != FIRMA or previa != longitud_original or not self.longitud:
            raise ValueError("El encabezado de la diferencia no corresponde al original.")
        cursor = CABECERA.size
        final = 0
        while cursor < len(diferencia):
            tipo, desde, cantidad = OPERACION.unpack_from(diferencia, cursor)
            cursor += OPERACION.size
            if not cantidad or tipo not in (0, 1) or final + cantidad > self.longitud:
                raise ValueError("Tramo de diferencia inválido.")
            if (tipo == 0 and desde + cantidad > previa) or (tipo == 1 and cursor + cantidad > len(diferencia)):
                raise ValueError("Tramo de diferencia truncado.")
            self.inicios.append(final)
            self.tramos.append((tipo, desde if tipo == 0 else cursor, cantidad))
            if tipo == 1:
                cursor += cantidad
            final += cantidad
        if final != self.longitud:
            raise ValueError("La diferencia no reconstruye el tamaño esperado.")

    def seek(self, posicion):
        if not 0 <= posicion <= self.longitud:
            raise ValueError("Lectura fuera del archivo reconstruido.")
        self.posicion = posicion

    def read(self, cantidad):
        restante = min(cantidad, self.longitud - self.posicion)
        resultado = bytearray()
        while restante:
            indice = bisect_right(self.inicios, self.posicion) - 1
            tipo, inicio, longitud = self.tramos[indice]
            desplazamiento = self.posicion - self.inicios[indice]
            paso = min(restante, longitud - desplazamiento)
            origen = inicio + desplazamiento
            if tipo == 0:
                self.original.seek(origen)
                bloque = self.original.read(paso)
                if len(bloque) != paso:
                    raise ValueError("El archivo original se truncó durante la auditoría.")
            else:
                bloque = self.diferencia[origen:origen + paso]
            resultado.extend(bloque)
            self.posicion += paso
            restante -= paso
        return bytes(resultado)


def auditar(exe, paquetes, original, fuentes, codec, clave, zona):
    manifiesto = json.loads((paquetes / "Traducciones incorporadas.json").read_text("utf-8-sig"))
    graficos = defaultdict(dict)
    totales = {}
    for fila in manifiesto:
        contenedor, ruta = fila["contenedor"], fila["ruta"]
        if "sha256_reemplazo" in fila:
            graficos[contenedor][ruta] = fila["sha256_reemplazo"]
        elif fila["campos"]:
            totales[contenedor, ruta] = fila["campos"]

    lotes = defaultdict(dict)
    for (contenedor, ruta), grupo in lotes_por_tabla(fuentes).items():
        cambios = [cambio for lote in grupo for cambio in lote["entradas"] if cambio["traduccion"] is not None]
        if cambios:
            if len(cambios) != totales.pop((contenedor, ruta.as_posix()), 0):
                raise ValueError(f"El manifiesto no concuerda con la tabla {ruta}.")
            lotes[contenedor][ruta] = cambios
    if totales:
        raise ValueError("El manifiesto contiene tablas sin cotejo editorial.")

    comprobados = Counter()
    revisados = set()
    for contenedor, delta in leer_recursos(exe):
        nombre = PurePosixPath(contenedor).name
        if delta != (paquetes / f"{nombre}.delta").read_bytes():
            raise ValueError(f"El recurso del EXE no coincide con la diferencia compilada: {nombre}")
        ruta = original / contenedor
        with ruta.open("rb") as archivo:
            copia = VistaDiferencia(archivo, ruta.stat().st_size, delta)
            _, _, indice = leer_indice(copia, copia.longitud, clave)
            activos = graficos[contenedor]
            if contenedor in CATALOGOS:
                ruta_anidada = CATALOGOS[contenedor][1]
                anidados_esperados = {r: h for r, h in activos.items() if r.startswith(ruta_anidada + "/")}
                anidados = {r: sha256(datos).hexdigest() for r, datos in
                            leer_rotulos_indexados(copia, indice, clave, anidados_esperados, contenedor)}
                if anidados != anidados_esperados:
                    raise ValueError("Los recursos anidados no concuerdan con el manifiesto.")
            else:
                anidados = {}
            for r, huella in activos.items():
                if r not in anidados and sha256(extraer_entrada(copia, indice[r], clave)).hexdigest() != huella:
                    raise ValueError(f"Recurso del EXE distinto del manifiesto: {r}")
            comprobados["recursos"] += len(activos)
            for r, cambios in lotes[contenedor].items():
                # El códec también usa el nombre original de la tabla al descifrarla.
                localizado = zona / r.name
                decodificado = localizado.with_suffix(".epk_dec")
                localizado.write_bytes(extraer_entrada(copia, indice[r.as_posix()], clave))
                subprocess.run([str(codec), "dec", localizado.name], cwd=zona, capture_output=True, check=True)
                tabla = Tabla(decodificado.read_bytes())
                localizado.unlink()
                decodificado.unlink()
                for campo in cambios:
                    fila = tabla.filas[campo["linea"]][0]
                    if fila[tabla.columnas.index(campo["columna"])] != campo["traduccion"]:
                        raise ValueError(f"Texto del EXE distinto del lote: {r}, línea {campo['linea']}.")
                comprobados["campos"] += len(cambios)
                comprobados["tablas"] += 1
        revisados.add(contenedor)

    if revisados != (graficos.keys() | lotes.keys()):
        raise ValueError("El conjunto de paquetes incrustados no coincide con el manifiesto.")
    return {**comprobados, "icono": True, "contenedores": sorted(revisados), "sha256_exe": sha256(exe.read_bytes()).hexdigest()}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for argumento in ("exe", "paquetes", "original", "fuentes", "codec", "clave", "salida"):
        cli.add_argument(argumento, type=Path)
    args = cli.parse_args()
    with TemporaryDirectory(prefix="auditar-exe-", dir=args.salida.resolve().parent) as trabajo:
        resultado = auditar(args.exe, args.paquetes, args.original, args.fuentes, args.codec.resolve(),
                            args.clave.read_bytes(), Path(trabajo))
    texto = json.dumps(resultado, ensure_ascii=False, indent=2) + "\n"
    args.salida.write_text(texto, encoding="utf-8")
    print(texto, end="")
