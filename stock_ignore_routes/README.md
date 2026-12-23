# Stock - Ignorar Rutas Automáticas

`stock_ignore_routes` · versión `18.0.1.0.0` · licencia LGPL-3 · depende de `stock`

Permite que un **traslado concreto** ignore las rutas automáticas configuradas en los
productos, de modo que sólo se ejecute el movimiento que se capturó en el albarán, sin
que Odoo genere movimientos ni albaranes encadenados.

## Problema que resuelve

Cuando un producto tiene una ruta configurada (MTO / *Bajo pedido*, almacén de 2 o 3
pasos, *Fabricar*, una ruta personalizada), Odoo encadena movimientos automáticamente al
confirmar un traslado:

- **Pull rules** (reglas de extracción): el movimiento se marca como `make_to_order` y se
  crea un movimiento previo que lo abastezca (otro traslado, una orden de fabricación, una
  solicitud de compra).
- **Push rules** (reglas de empuje): al llegar la mercancía a una ubicación, se crea
  automáticamente el movimiento siguiente hacia otra ubicación.

En traslados manuales puntuales ese encadenamiento estorba: se quiere mover la mercancía
de A a B y nada más. Este módulo da ese escape por traslado.

## Uso

1. Abrir el traslado (`stock.picking`) **en estado borrador**.
2. Marcar la casilla **Ignorar rutas automáticas**, visible en el formulario justo después
   de *Documento origen*.
3. Confirmar el traslado con normalidad.

El traslado se confirmará sin generar movimientos secundarios en ninguno de los dos
sentidos.

## Cómo funciona

Todo está en [`models/stock_picking.py`](models/stock_picking.py), que define las dos
clases:

### `stock.picking`

Campo nuevo:

| Campo | Tipo | Default | Etiqueta |
|---|---|---|---|
| `x_ignorar_rutas` | Boolean | `False` | Ignorar rutas automáticas |

Se sobreescribe `action_confirm()`: para los traslados con el campo marcado, antes de
llamar a `super()` se limpian los movimientos en borrador y con ello las *pull rules*:

```python
picking.move_ids.filtered(lambda m: m.state == 'draft').write({
    'procure_method': 'make_to_stock',   # no pedir abastecimiento
    'route_ids': [(5, 0, 0)],            # quitar rutas del movimiento
    'rule_id': False,                    # desvincular de la regla que lo originó
})
```

### `stock.move`

Se sobreescribe `_push_apply()` para excluir los movimientos cuyo albarán tenga el campo
marcado, aplicando las *push rules* sólo al resto:

```python
moves_to_push = self.filtered(lambda m: not m.picking_id.x_ignorar_rutas)
```

### Vista

[`views/stock_picking_type_views.xml`](views/stock_picking_type_views.xml) hereda
`stock.view_picking_form` y coloca el campo después de `origin`.

## Consideraciones y limitaciones

- **Marcar el campo antes de confirmar.** Sólo se limpian los movimientos en estado
  `draft`. Activarlo en un traslado ya confirmado no deshace los movimientos encadenados
  que Odoo ya creó; habría que cancelarlos a mano.
- **Fuerza `make_to_stock`.** El movimiento jalará existencias de la ubicación origen
  aunque el producto esté configurado como *Bajo pedido*. Si el origen no tiene
  existencias, el módulo `stock_no_negative` bloqueará la validación (comportamiento
  esperado, pero conviene tenerlo presente).
- **Ámbito: el traslado individual.** El archivo de vistas se sigue llamando
  `stock_picking_type_views.xml`, resto de un diseño inicial: el módulo **no** añade ningún
  campo en `stock.picking.type`. Si en el futuro se quisiera un default por tipo de
  operación, habría que agregar el campo ahí y un `default` calculado en `stock.picking`.
- **Sin efecto sobre órdenes de fabricación.** El módulo actúa sobre traslados; no altera
  el encadenamiento que genera `mrp`.

## Instalación

```bash
odoo-bin -c /ruta/al/config.conf -d base_de_datos -i stock_ignore_routes
# tras cambios en el código
odoo-bin -c /ruta/al/config.conf -d base_de_datos -u stock_ignore_routes
```

## Autor

Samper — Industrias Alimenticias SAM SA de CV · https://www.samper.mx
