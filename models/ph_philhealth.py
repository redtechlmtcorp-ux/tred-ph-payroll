# -*- coding: utf-8 -*-
from odoo import models, fields


class PhPhilhealthConfig(models.Model):
    _name = 'ph.philhealth.config'
    _description = 'PhilHealth Premium Configuration'
    _order = 'year desc'

    name = fields.Char(required=True)
    year = fields.Integer(required=True, help='Effective year of this premium schedule.')
    rate = fields.Float(string='Premium Rate (%)', required=True,
                        help='Total premium rate (employee + employer share combined).')
    floor = fields.Float(string='Salary Floor', required=True)
    ceiling = fields.Float(string='Salary Ceiling', required=True)
    note = fields.Text()
    active = fields.Boolean(default=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
