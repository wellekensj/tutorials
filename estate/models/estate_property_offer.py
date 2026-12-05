from odoo import api, fields, models
from odoo.exceptions import UserError


class EstatePropertyOffer(models.Model):
    _name = 'estate.property.offer'
    _description = 'Estate Property Offer'
    _order = "price desc"

    price = fields.Float()
    status = fields.Selection([('accepted', "Accepted"), ("refused", "Refused")], copy=False)
    partner_id = fields.Many2one("res.partner", required=True)
    property_id = fields.Many2one("estate.property", required=True)
    validity = fields.Integer(string="Validity (days)", default=7)
    date_deadline = fields.Date(string="Deadline", compute="_compute_date_deadline", inverse="_inverse_date_deadline")
    property_type_id = fields.Many2one(related="property_id.property_type_id", store=True)

    _check_offer_price_strictly_positive = models.Constraint('CHECK(price > 0)', 'Price of an offer must be strictly positive')

    @api.depends("create_date", "validity")
    def _compute_date_deadline(self):
        for record in self:
            start = record.create_date.date() if record.create_date else fields.Date.today()
            record.date_deadline = fields.Date.add(start, days=record.validity)

    def _inverse_date_deadline(self):
        for record in self:
            if not record.date_deadline:
                continue
            start = record.create_date.date() if record.create_date else fields.Date.today()
            record.validity = (record.date_deadline - start).days

    def action_accept_offer(self):
        for record in self:
            if record.property_id.state != "offer_accepted":
                record.property_id.selling_price = record.price
                record.property_id.buyer = record.partner_id
                record.property_id.state = "offer_accepted"
                record.status = "accepted"
            else:
                error_msg = "An offer for this property has already been accepted"
                raise UserError(error_msg)

    def action_reject_offer(self):
        for record in self:
            if record.status == "accepted":
                error_msg = "This offer cannot be rejected because it has already been accepted"
                raise UserError(error_msg)
            record.status = "refused"

    @api.model_create_multi
    def create(self, vals_list):
        for val in vals_list:
            if 'property_id' in val:
                property = self.env['estate.property'].browse(val['property_id'])
                property.state = 'offer_received'
                if any(offer.price > val['price'] for offer in property.offer_ids):
                    error_msg = "An offer with a higher price already exists"
                    raise UserError(error_msg)
        return super().create(vals_list)
