"""Cruza las tablas de referencia con los recursos incluidos en el parche principal."""

import argparse
import json
from pathlib import Path
import pickle
import re
import subprocess
from collections import defaultdict
from contextlib import ExitStack
from tempfile import TemporaryDirectory

CIERRE = re.compile(r"(?:\[(?:lr|r|p|rf|nolr)(?: [^\]]*)?\] *)+$")
COSMETICO = re.compile(r"\[(line) len=\d+\]|\[(font) italic=(?:true|false)\]")


def sin_cierre(texto):
    return CIERRE.sub('', texto.strip(' ')).rstrip(' ')


def texto_comparable(texto):
    """Ignora únicamente la presentación que puede variar entre ranuras."""
    sin_presentacion = COSMETICO.sub(' ', sin_cierre(texto))
    comillas = str.maketrans({'“': '"', '”': '"', '’': "'"})
    return ' '.join(sin_presentacion.translate(comillas).split())


def ajustar_presentacion(texto, destino):
    origen = list(COSMETICO.finditer(texto))
    meta = list(COSMETICO.finditer(destino))
    if not meta:
        def quitar(marca):
            izquierda = texto[marca.start() - 1:marca.start()]
            derecha = texto[marca.end():marca.end() + 1]
            return ' ' if marca.group(1) and izquierda.isalnum() and derecha.isalnum() else ''
        return COSMETICO.sub(quitar, texto)
    familias = lambda marcas: [m.group() if m.group(2) else 'line' for m in marcas]
    if familias(origen) != familias(meta):
        return None
    reemplazos = iter(m.group() for m in meta)
    return COSMETICO.sub(lambda _: next(reemplazos), texto)


def indexar(tabla):
    return {(r["id"], r["columna"]): r["original"] for r in tabla.exportar()}


def memoria_editorial(fuentes):
    variantes = defaultdict(set)
    for lote in (fuentes / 'Guion').rglob('*.json'):
        contenido = json.loads(lote.read_text(encoding='utf-8-sig'))
        for fila in contenido['entradas']:
            base = sin_cierre(fila['original'])
            if fila['traduccion'] and len(base.split()) >= 7:
                variantes[base].add(sin_cierre(fila['traduccion']))
    return {frase: next(iter(traducciones)) for frase, traducciones in variantes.items()
            if len(traducciones) == 1}


def cotejar(padre, recursos, candidatos, rutas_principales, compilacion, clave, codec, temporal):
    from auditar_instalador import VistaDiferencia
    from paquetes_fate import extraer_entrada, leer_indice
    from tablas_fate import COMANDO, Tabla, validar_campo
    memoria = memoria_editorial(padre / 'Código fuente/Traducción')

    def descodificar(datos, ruta):
        entrada = temporal / Path(ruta).name
        entrada.write_bytes(datos)
        salida = entrada.with_suffix('.epk_dec')
        salida.unlink(missing_ok=True)
        subprocess.run([str(codec), 'dec', entrada.name], cwd=temporal, check=True, capture_output=True)
        return Tabla(salida.read_bytes())

    juego = padre / 'Recursos en crudo/Juego original/Lance'
    with ExitStack() as abiertos:
        paquetes = {}
        for ruta in candidatos:
            nombre = rutas_principales.get(ruta, 'obb/pack00m.bin')
            if nombre not in paquetes:
                ubicacion = juego / nombre
                base = abiertos.enter_context(ubicacion.open('rb'))
                longitud = ubicacion.stat().st_size
                _, _, indice_base = leer_indice(base, longitud, clave)
                diferencia = (compilacion / (ubicacion.name + '.delta')).read_bytes()
                parcheado = VistaDiferencia(base, longitud, diferencia)
                _, _, indice_parcheado = leer_indice(parcheado, parcheado.longitud, clave)
                paquetes[nombre] = base, indice_base, parcheado, indice_parcheado
            base, indice_base, parcheado, indice_parcheado = paquetes[nombre]
            ruta_en = ruta.replace('/locale/ck/', '/locale/us/')
            destino = descodificar(recursos[ruta], ruta)
            restaurada_en = indexar(descodificar(recursos[ruta_en], ruta_en)) if ruta_en in recursos else {}
            original_en = indexar(descodificar(extraer_entrada(base, indice_base[ruta_en], clave), ruta_en)) if ruta_en in indice_base else {}
            traducida = indexar(descodificar(extraer_entrada(parcheado, indice_parcheado[ruta], clave), ruta)) if ruta in rutas_principales else {}
            filas = []
            for campo in destino.exportar():
                id_columna = campo['id'], campo['columna']
                fuente = restaurada_en.get(id_columna, campo['original'])
                original = original_en.get(id_columna)
                texto_fuente = sin_cierre(fuente)
                traduccion = None
                procedencia = None
                if original is not None and texto_comparable(original) == texto_comparable(fuente):
                    revisada = traducida.get(id_columna)
                    if revisada is not None:
                        traduccion = ajustar_presentacion(sin_cierre(revisada), sin_cierre(campo['original']))
                        procedencia = 'identificador' if sin_cierre(original) == texto_fuente else 'identificador y presentación'
                if traduccion is None and not ruta.endswith('/statictext.epk'):
                    traduccion = memoria.get(texto_fuente)
                    procedencia = 'frase completa de un lote revisado'
                if traduccion is not None:
                    destino_original = campo['original']
                    cuerpo = sin_cierre(destino_original)
                    sangria = destino_original[:len(destino_original) - len(destino_original.lstrip(' '))]
                    cierre = destino_original[len(sangria) + len(cuerpo):]
                    traduccion = sangria + sin_cierre(traduccion) + cierre
                    try:
                        validar_campo(campo['original'], traduccion, (ruta, *id_columna))
                    except ValueError:
                        traduccion = None
                if traduccion is None:
                    ingles_visible = COMANDO.sub('', fuente).strip()
                    original_visible = COMANDO.sub('', campo['original']).strip()
                    if (re.fullmatch(r'"?\.{3,9}"?', ingles_visible)
                            and original_visible in {'“”', '“……”', '……'}
                            and ingles_visible.startswith('"') == ingles_visible.endswith('"')):
                        partes = re.split(f'({COMANDO.pattern})', campo['original'])
                        comillas = str.maketrans({'“': '«', '”': '»'})
                        traduccion = ''.join(parte if i % 2 else parte.translate(comillas)
                                             for i, parte in enumerate(partes))
                        validar_campo(campo['original'], traduccion, (ruta, *id_columna))
                        procedencia = 'pausa sin texto verbal'
                filas.append({**campo, 'fuente_inglesa': fuente, 'traduccion': traduccion,
                              'procedencia': procedencia if traduccion is not None else None})
            yield ruta, filas, len(restaurada_en)


def auditar(padre, banco, codec, compilacion):
    guiones = pickle.loads((banco / 'Guiones y manifiesto de referencia.pkl').read_bytes())
    menus = pickle.loads((banco / 'Menús de referencia.pkl').read_bytes())
    recursos = {**guiones['files'], **guiones['ck_en'], **menus['files'], **menus['ck_en']}
    candidatos = sorted(ruta for ruta in recursos if '/locale/ck/epk/' in ruta)
    clave = (banco / 'keys/decryptKey.bin').read_bytes()
    informe = json.loads((compilacion / 'Auditoría de localización ck.json').read_text(encoding='utf-8-sig'))
    indice = {v['ruta']: v['contenedor'] for v in informe['incorporados']}
    coincidencias = set(recursos) & indice.keys()
    campos = {}
    textos = {}
    with TemporaryDirectory(prefix='cotejo-epk-', dir=banco) as zona:
        for ruta, filas, cantidad_en in cotejar(padre, recursos, candidatos, indice, compilacion, clave, codec, Path(zona)):
            textos[ruta] = filas
            campos[ruta] = {'campos': len(filas), 'campos_en': cantidad_en, 'solapada': ruta in coincidencias,
                            'traducciones_reutilizables': sum(fila['traduccion'] is not None for fila in filas),
                            'frases_reutilizadas': sum(fila['procedencia'] == 'frase completa de un lote revisado' for fila in filas)}
    resultado = {'rutas_solapadas': sorted(coincidencias), 'tablas': campos,
                 'recursos_de_guion': len(guiones['files']), 'recursos_de_menús': len(menus['files']),
                 'recursos_gráficos_solicitados': len(guiones['images'])}
    (banco / 'Cobertura textual y solapamientos.json').write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (banco / 'Candidatos editoriales de la restauración.json').write_text(
        json.dumps(textos, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Tablas', len(candidatos), 'campos', sum(r['campos'] for r in campos.values()),
          'rutas solapadas', len(coincidencias), 'sin variante inglesa', sum(not r['campos_en'] for r in campos.values()))
    print('Traducciones reutilizables:', sum(r['traducciones_reutilizables'] for r in campos.values()))
    print('Entre las rutas compartidas hay', sum('statictext' in x for x in coincidencias), 'tablas statictext.')

if __name__ == '__main__':
    proyecto = Path(__file__).resolve().parents[1]
    cli = argparse.ArgumentParser(description=__doc__)
    for nombre in ('banco', 'codec', 'compilacion'):
        cli.add_argument(nombre, type=Path)
    args = cli.parse_args()
    auditar(proyecto, args.banco.resolve(strict=True), args.codec.resolve(strict=True),
            args.compilacion.resolve(strict=True))
