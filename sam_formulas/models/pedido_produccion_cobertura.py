# -*- coding: utf-8 -*-
"""
Cobertura de pedidos a producción por orden de fabricación.

Una orden de fabricación puede cubrir varias líneas de pedido a producción
(Cálculo de mínimos y máximos), y una línea de pedido puede necesitar varias
órdenes. Este modelo intermedio registra ese reparto con su cantidad, que es
el dato que permite saber cuánto de cada pedido queda realmente cubierto.

Sustituye al many2one 'x_ped_produccion_id', que sólo admitía un pedido por
orden y no guardaba cantidades.

Autor: VBueno
Fecha: 2026-12-09
Versión: Odoo 18.0
"""

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class PedidoProduccionCobertura(models.Model):
    _name = 'pedido.produccion.cobertura'
    _description = 'Cobertura de pedido a producción'
    _rec_name = 'pedido_linea_id'

    production_id = fields.Many2one(
        comodel_name='mrp.production',
        string='Orden de fabricación',
        required=True,
        ondelete='cascade',
        index=True,
    )
    pedido_linea_id = fields.Many2one(
        comodel_name='x_calculo_de_minimos_y_line_b519a',
        string='Línea de pedido a producción',
        required=True,
        ondelete='cascade',
        index=True,
    )
    cantidad = fields.Float(
        string='Cantidad asignada',
        digits=(12, 4),
        required=True,
        help='Cantidad de esta orden de fabricación que se destina a esa '
             'línea de pedido a producción.',
    )

    _sql_constraints = [
        (
            'cobertura_unica',
            'UNIQUE(production_id, pedido_linea_id)',
            'Esa línea de pedido a producción ya está asignada a esta orden '
            'de fabricación. Ajuste la cantidad en lugar de añadirla otra vez.',
        ),
    ]

    @api.constrains('cantidad')
    def _check_cantidad(self):
        for cobertura in self:
            if cobertura.cantidad <= 0:
                raise ValidationError(_(
                    'La cantidad asignada al pedido a producción debe ser '
                    'mayor que cero.'
                ))
