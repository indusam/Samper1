# sam_etiquetas

Etiquetas de lote (`stock.lot`) de SAMPER, pasadas de Odoo Studio a código.

Se imprimen desde **Números de lote/de serie → Imprimir**, igual que hoy. El
módulo no agrega botones, asistentes ni menús: sólo reportes `qweb-pdf` ligados
a `stock.lot` mediante `binding_model_id`.

- Odoo 18.0 · Enterprise · Odoo.sh
- `depends`: `stock`, `product_expiry`
- Sin modelos Python. Los campos `x_*` de `product.template`, `product.product`
  y `stock.lot` ya existen en la base; las plantillas sólo los leen.

## Estado

**Fase 1 (en paralelo con Studio).** Las etiquetas de este módulo llevan el
sufijo ` (nueva)` en el nombre para distinguirlas de las de Studio durante la
prueba. Las de Studio siguen visibles y sin tocar.

| Familia | Etiquetas | Estado |
|---|---|---|
| cajas | Zebra, Honest Mit, Datamax | hecho |
| producto | Genérica Cuadrada, Ovalada 1, Ovalada 2 | pendiente |
| identificador | Identificador, Identificador Reproceso | pendiente |
| propias | Etiqueta Dos, Frialsa, Honest Mit foodservice | pendiente |

## ⚠️ Logos pendientes

Los dos logos **no se pudieron exportar de la base** (ver
`ref_etiquetas/errores.txt`: los adjuntos 107182 y 111026 no están
disponibles). Las plantillas **reservan el espacio sin etiqueta `<img>`**, para
que no salga una imagen rota.

Cuando lleguen los archivos:

1. Copiarlos a `sam_etiquetas/static/src/img/`.
2. Sustituir el `div` reservado por la `<img>` que se indica en el comentario
   XML que está junto a cada hueco.

| Archivo | Va en | Sitio exacto | Marcador |
|---|---|---|---|
| `tif_samper.png` | Etiqueta para cajas (Zebra), Etiquetas Cajas (Datamax) | pie de la etiqueta, a la derecha del texto "Inspeccionado y aprobado por SAGARPA México TIF 544" | `report/etiqueta_cajas.xml`, comentario `LOGO TIF PENDIENTE` |
| `baner_samper.png` | Etiqueta Dos | banner superior, arriba de "CODIGO:" | `report/etiqueta_dos.xml` (pendiente de escribir) |

Nunca referenciarlos como `/web/image/<id>`: esos IDs fijos son la causa de que
hoy salgan rotos. La ruta correcta es
`/sam_etiquetas/static/src/img/<archivo>`.

Honest Mit para cajas (Zebra) no lleva logo ni leyenda de SAGARPA.

## Correcciones respecto a las etiquetas de Studio

1. **Logos**: se sirven desde `static/src/img/` en vez de `/web/image/<id>`.
2. **Código de barras de caducidad** (las tres de cajas): se genera de
   `expiration_date` y ya no de `x_life_date_text`, que está vacío en los lotes
   recientes.
3. **Fechas en `dd/mm/aaaa`** y en la zona horaria del usuario
   (`context_timestamp`), tanto en el texto como en el código de barras, para
   que digan lo mismo. Antes salían en `mm/dd/aaaa` por el idioma de la base.
4. **Campos vacíos**: un campo sin valor ya no deja el rótulo suelto
   ("Cantidad:", "Peso por caja:", "Caducidad:") ni genera un código de barras
   vacío.
5. **Ingredientes**: se acabaron los márgenes negativos de Studio que hacían
   que los renglones se encabalgaran con el nombre del producto en los
   productos con la lista de ingredientes más larga.

## Organización

```
report/
├── paperformats.xml     un report.paperformat propio por etiqueta
└── etiqueta_cajas.xml   base compartida + las 3 etiquetas de caja
```

Las tres etiquetas de caja son el mismo contenido. Lo único que cambia es el
bloque del emisor, la tercera columna del renglón de cantidades
(`Especie:` / `Presentación:`) y el pie de SAGARPA. Cada etiqueta fija esos
valores en el cuerpo de su `t-call` y la base los imprime, así la base no se
llena de condiciones.

Los formatos de papel son registros propios del módulo, con los mismos valores
que los de Studio, para no compartirlos con otros reportes.

## Maquetación

wkhtmltopdf usa un WebKit antiguo: maquetar con tablas o con las clases de
Bootstrap que ya funcionan en los PDF. Nada de CSS grid ni flex moderno.

Una etiqueta por lote y una página por etiqueta: el `t-foreach` sobre `docs`
con `web.basic_layout` genera un `div.article` por lote, y Odoo lanza
wkhtmltopdf con un cuerpo por artículo. Funciona con varios lotes
seleccionados y sin páginas en blanco.

## Material de referencia

`ref_etiquetas/`, en la raíz del repositorio, **fuera de git**: índice,
plantillas de Studio ya combinadas y los PDF de cómo se imprime hoy.

Se regenera con `exporta_etiquetas.py`, que sí está en el repositorio y por eso
viaja solo a cada build de Odoo.sh: no hay que subirlo al contenedor. Desde el
shell web del build:

```
# etiquetas actuales, las de Studio  ->  ~/ref_etiquetas.tgz
odoo-bin shell < ~/src/user/exporta_etiquetas.py

# etiquetas de este módulo           ->  ~/nuevo_etiquetas.tgz
ETQ_MODO=nuevo odoo-bin shell < ~/src/user/exporta_etiquetas.py
```

El script sólo lee: termina con `rollback`.
