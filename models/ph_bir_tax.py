# -*- coding: utf-8 -*-
from odoo import models, fields


class PhBirTaxBracket(models.Model):
    _name = 'ph.bir.tax.bracket'
    _description = 'BIR Withholding Tax Bracket (TRAIN Law)'
    _order = 'period, min_taxable'

    name = fields.Char(required=True)
    period = fields.Selection(
        [('daily', 'Daily'),
         ('weekly', 'Weekly'),
         ('bi_weekly', 'Bi-Weekly'),
         ('semi_monthly', 'Semi-Monthly'),
         ('monthly', 'Monthly'),
         ('annual', 'Annual')],
        required=True,
    )
    min_taxable = fields.Float(string='Minimum Taxable', required=True)
    max_taxable = fields.Float(string='Maximum Taxable',
                               help='Use 0 to indicate no upper bound (highest bracket).')
    base_tax = fields.Float(string='Base Tax', required=True,
                            help='Tax amount when taxable income equals "Excess Over" threshold.')
    rate = fields.Float(string='Rate on Excess (%)', required=True)
    excess_over = fields.Float(string='Excess Over', required=True,
                               help='Threshold for the marginal rate.')
    effective_date = fields.Date()
    active = fields.Boolean(default=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
