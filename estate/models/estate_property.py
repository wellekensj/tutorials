from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, float_is_zero


class EstateProperty(models.Model):
    _name = 'estate.property'
    _description = 'Estate Property'
    _order = "id desc"

    name = fields.Char(required=True)
    description = fields.Text()
    postcode = fields.Char()
    date_availability = fields.Date(copy=False, default=lambda _: fields.Date.add(fields.Date.today(), months=3))
    expected_price = fields.Float(required=True)
    selling_price = fields.Float(readonly=True, copy=False)
    bedrooms = fields.Integer(default=2)
    living_area = fields.Integer(string="Living Area (sqm)")
    facades = fields.Integer()
    garage = fields.Boolean()
    garden = fields.Boolean()
    garden_area = fields.Integer(string="Garden Area (sqm)")
    garden_orientation = fields.Selection([
        ('north', 'North'),
        ('south', 'South'),
        ('east', 'East'),
        ('west', 'West'),
    ])
    active = fields.Boolean(default=False)
    state = fields.Selection([
        ('new', 'New'),
        ('offer_received', 'Offer Received'),
        ('offer_accepted', 'Offer Accepted'),
        ('sold', 'Sold'),
        ('canceled', 'Canceled'),
    ], required=True, default='new', copy=False)
    property_type_id = fields.Many2one("estate.property.type")
    salesman = fields.Many2one("res.users", default=lambda self: self.env.user)
    buyer = fields.Many2one("res.partner", copy=False)
    tag_ids = fields.Many2many("estate.property.tag")
    offer_ids = fields.One2many("estate.property.offer", "property_id")
    total_area = fields.Float(string="Total Area (sqm)", compute="_compute_total_area")
    best_price = fields.Float(string="Best Offer", compute="_compute_best_price")

    _check_expected_price_strictly_positive = models.Constraint('CHECK(expected_price >= 0)', 'Expected price of a property must be strictly positive')
    _check_selling_price_strictly_positive = models.Constraint('CHECK(selling_price >= 0)', 'Selling price of a property must be strictly positive')

    @api.depends("living_area", "garden_area")
    def _compute_total_area(self):
        for record in self:
            record.total_area = record.living_area + record.garden_area

    @api.depends("offer_ids.price")
    def _compute_best_price(self):
        for record in self:
            record.best_price = max(record.offer_ids.mapped('price'), default=0)

    @api.onchange("garden")
    def _onchange_garden(self):
        if self.garden:
            self.garden_area = 10
            self.garden_orientation = 'north'
        else:
            self.garden_area = 0
            self.garden_orientation = False

    def action_cancel_property(self):
        for record in self:
            if record.state == 'sold':
                error_msg = "A sold property cannot be canceled anymore."
                raise UserError(error_msg)
            if record.state == 'canceled':
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Property already canceled',
                        'message': 'This property has already been canceled.',
                        'type': 'warning',  # 'success', 'warning', 'danger', 'info'
                        'sticky': False,    # True keeps it visible until dismissed
                    },
                }

            record.state = 'canceled'
        return True

    def action_sold_property(self):
        for record in self:
            if record.state == 'canceled':
                error_msg = "A canceled property cannot be sold."
                raise UserError(error_msg)

            if record.state == 'sold':
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Property already sold',
                        'message': 'This property has already been sold.',
                        'type': 'warning',  # 'success', 'warning', 'danger', 'info'
                        'sticky': False,    # True keeps it visible until dismissed
                    },
                }

            record.state = 'sold'
        return True

    @api.constrains('expected_price', 'selling_price')
    def _check_selling_price_not_lower_then_90_percent_of_expected_price(self):
        for record in self:
            compare = float_compare(record.selling_price, record.expected_price * 0.9, precision_digits=2)
            if compare < 0 and not float_is_zero(record.selling_price, precision_digits=2):
                error_msg = 'The selling price cannot be lower than 90% of the expected price'
                raise ValidationError(error_msg)

    @api.ondelete(at_uninstall=False)
    def _unlink_if_state_is_in_new_or_canceled(self):
        for record in self:
            if record.state not in ('new', 'canceled'):
                error_msg = "Property cannot be deleted when it's state is not new or canceled"
                raise UserError(error_msg)
