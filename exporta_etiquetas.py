# -*- coding: utf-8 -*-
# Exporta las etiquetas de stock.lot para usarlas como referencia. Solo lee.
#
#   Etiquetas actuales:   odoo-bin shell < ~/exporta_etiquetas.py
#   Etiquetas del modulo: ETQ_MODO=nuevo odoo-bin shell < ~/exporta_etiquetas.py
#
# Resultado: ~/ref_etiquetas.tgz  o  ~/nuevo_etiquetas.tgz
import base64
import json
import os
import shutil
import tarfile
import traceback

from lxml import etree

MODO = os.environ.get('ETQ_MODO', 'ref')
SALIDA = os.path.expanduser('~/%s_etiquetas' % MODO)

# id del reporte actual -> (nombre corto, familia de lotes de prueba)
ACTUALES = {
    843: ('cajas_zebra', 'sam'),
    986: ('cajas_honest_mit', 'hm'),
    1153: ('cajas_datamax', 'sam'),
    677: ('generica_cuadrada', 'sam'),
    678: ('generica_ovalada_1', 'sam'),
    908: ('generica_ovalada_2', 'sam'),
    897: ('identificador', 'sam'),
    898: ('identificador_reproceso', 'sam'),
    681: ('etiqueta_dos', 'sam'),
    637: ('frialsa', 'sam'),
    879: ('honest_mit_foodservice', 'hm'),
}
LOGOS = {
    107182: 'tif_samper.png',
    111026: 'baner_samper.png',
}
CAMPOS_PAPEL = [
    'name', 'format', 'page_width', 'page_height', 'orientation',
    'margin_top', 'margin_bottom', 'margin_left', 'margin_right',
    'header_line', 'header_spacing', 'dpi', 'disable_shrinking',
]

Reporte = env['ir.actions.report']
Vista = env['ir.ui.view']
Lote = env['stock.lot']
errores = []

shutil.rmtree(SALIDA, ignore_errors=True)
os.makedirs(SALIDA)


def guarda(nombre, contenido):
    datos = contenido if isinstance(contenido, bytes) else contenido.encode('utf-8')
    with open(os.path.join(SALIDA, nombre), 'wb') as f:
        f.write(datos)


def vistas_de(clave, vistas=None):
    """Arquitectura final (con las herencias de Studio aplicadas), por t-call."""
    vistas = {} if vistas is None else vistas
    if clave in vistas or clave.startswith('web.'):
        return vistas
    vista = Vista.search([('key', '=', clave)], limit=1)
    if not vista:
        errores.append('Vista no encontrada: %s' % clave)
        return vistas
    arch = vista.get_combined_arch()
    vistas[clave] = arch
    for nodo in etree.fromstring(arch).iter():
        if isinstance(nodo.tag, str) and nodo.get('t-call'):
            vistas_de(nodo.get('t-call'), vistas)
    return vistas


def lotes_de_prueba():
    sam = Lote.browse(24555).exists()
    hm = Lote.browse(12773).exists()
    # Producto con los ingredientes mas largos: prueba de desborde
    productos = env['product.product'].search([('x_ingredientes5', '!=', False)])
    largo = Lote
    for prod in productos.sorted(
        lambda p: -sum(len(p['x_ingredientes%s' % n] or '') for n in range(1, 6))
    ):
        largo = Lote.search(
            [('product_id', '=', prod.id), ('expiration_date', '!=', False)],
            order='id desc', limit=1)
        if largo:
            break
    return {'sam': [('normal', sam), ('largo', largo)], 'hm': [('normal', hm)]}


lotes = lotes_de_prueba()
if MODO == 'nuevo':
    datos = env['ir.model.data'].search([
        ('module', '=', 'sam_etiquetas'), ('model', '=', 'ir.actions.report')])
    trabajos = []
    for d in datos:
        corto = d.name.replace('action_report_', '')
        trabajos.append((d.res_id, corto, 'hm' if 'honest' in corto else 'sam'))
else:
    trabajos = [(rid, corto, fam) for rid, (corto, fam) in ACTUALES.items()]

indice = {'lotes': {}, 'etiquetas': {}}
for fam, lista in lotes.items():
    for etiqueta, lote in lista:
        indice['lotes']['%s_%s' % (fam, etiqueta)] = (
            {'id': lote.id, 'lote': lote.name, 'producto': lote.product_id.display_name}
            if lote else None)

for rid, corto, fam in trabajos:
    rep = Reporte.browse(rid).exists()
    if not rep:
        errores.append('Reporte no encontrado: %s (%s)' % (rid, corto))
        continue
    papel = rep.paperformat_id
    indice['etiquetas'][corto] = {
        'id': rep.id,
        'nombre': rep.name,
        'report_name': rep.report_name,
        'papel': {c: papel[c] for c in CAMPOS_PAPEL} if papel else None,
    }
    try:
        for n, (clave, arch) in enumerate(vistas_de(rep.report_name).items(), 1):
            guarda('%s__vista%d.xml' % (corto, n), '<!-- %s -->\n%s' % (
                clave.replace('--', '- -'), arch))
    except Exception:
        errores.append('%s: vistas\n%s' % (corto, traceback.format_exc()))
    for etiqueta, lote in lotes[fam]:
        if not lote:
            errores.append('%s: sin lote de prueba "%s"' % (corto, etiqueta))
            continue
        try:
            pdf = Reporte._render_qweb_pdf(rep.id, res_ids=lote.ids)[0]
            guarda('%s__%s.pdf' % (corto, etiqueta), pdf)
        except Exception:
            errores.append('%s: PDF %s\n%s' % (corto, etiqueta, traceback.format_exc()))

if MODO != 'nuevo':
    for aid, nombre in LOGOS.items():
        adjunto = env['ir.attachment'].sudo().browse(aid).exists()
        if adjunto and adjunto.datas:
            guarda(nombre, base64.b64decode(adjunto.datas))
        else:
            errores.append('Logo no disponible en esta base: %s (adjunto %s)' % (nombre, aid))

guarda('indice.json', json.dumps(indice, indent=2, ensure_ascii=False, default=str))
guarda('errores.txt', '\n'.join(errores) or 'Sin errores')
env.cr.rollback()

with tarfile.open(SALIDA + '.tgz', 'w:gz') as tar:
    tar.add(SALIDA, arcname=os.path.basename(SALIDA))

print('Listo: %s.tgz (%d archivos)' % (SALIDA, len(os.listdir(SALIDA))))
print('\n'.join(errores) or 'Sin errores')
