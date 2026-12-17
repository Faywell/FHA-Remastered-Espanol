"""Recupera los ocho deltas depositados en el instalador español publicado."""

import argparse
from pathlib import Path

import pefile


NOMBRES = (
    "pack00m.bin", "smashboot.dat", "boot.dat", "pack10d.bin",
    "pack00d.bin", "mge00.bin", "mge01.bin", "pack11d.bin",
)


def principal():
    proyecto = Path(__file__).resolve().parent.parent
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("instalador", type=Path)
    cli.add_argument("salida", type=Path)
    args = cli.parse_args()
    salida = args.salida.resolve()
    if not salida.is_relative_to(proyecto / "Temporales") or salida.exists():
        cli.error("Usa una carpeta nueva dentro de Temporales del proyecto.")

    with pefile.PE(str(args.instalador), fast_load=True) as exe:
        exe.parse_data_directories([pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_RESOURCE"]])
        if not hasattr(exe, "DIRECTORY_ENTRY_RESOURCE"):
            cli.error("El ejecutable no contiene recursos de instalación.")
        recursos = next((r for r in exe.DIRECTORY_ENTRY_RESOURCE.entries if r.id == 10), None)
        if recursos is None or {r.id for r in recursos.directory.entries} != set(range(101, 109)):
            cli.error("El ejecutable no contiene los ocho recursos de la edición española.")
        datos = {}
        for recurso in recursos.directory.entries:
            nombre = NOMBRES[recurso.id - 101]
            bloque = recurso.directory.entries[0].data.struct
            contenido = exe.get_data(bloque.OffsetToData, bloque.Size)
            if len(contenido) != bloque.Size:
                cli.error(f"El recurso {nombre} está truncado.")
            datos[nombre] = contenido

    salida.mkdir(parents=True)
    for nombre, contenido in datos.items():
        (salida / (nombre + ".delta")).write_bytes(contenido)


if __name__ == "__main__":
    principal()
