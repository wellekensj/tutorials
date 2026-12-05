from odoo import models
from odoo.fields import One2many


class SalePersonProperties(models.Model):
    _inherit = 'res.users'
    property_ids = One2many("estate.property", "salesman", domain=['|', ('state', '=', 'new'), ('state', '=', 'offer_received')])
