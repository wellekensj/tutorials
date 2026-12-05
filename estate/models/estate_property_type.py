from odoo import api, fields, models


class EstatePropertyType(models.Model):
    _name = "estate.property.type"
    _description = "Estate Property Type"
    _order = "sequence, name"

    name = fields.Char(string="Property Type", required=True)
    _check_unique_name = models.UniqueIndex('(name)', 'Name of a property type should be unique')
    property_ids = fields.One2many('estate.property', 'property_type_id')
    sequence = fields.Integer('Sequence', default=1)
    offer_ids = fields.One2many("estate.property.offer", "property_type_id")
    offer_count = fields.Integer(string="Offer count", compute="_compute_total_offers_for_property_type")

    @api.depends("offer_ids")
    def _compute_total_offers_for_property_type(self):
        for record in self:
            record.offer_count = len(record.offer_ids.mapped(lambda offer: offer.property_type_id.name == record.name))
