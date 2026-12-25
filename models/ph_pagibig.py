# -*- coding: utf-8 -*-
from odoo import models, fields


class PhPagibigConfig(models.Model):
    _name = 'ph.pagibig.config'
    _description = 'Pag-IBIG (HDMF) Contribution Configuration'
    _order = 'id desc'

    name = fields.Char(required=True)
    rate_ee_low = fields.Float(string='Employee Rate Low Bracket (%)', default=1.0,
                               help='Rate applied when monthly fund salary is at or below the low threshold.')
    rate_ee_high = fields.Float(string='Employee Rate High Bracket (%)', default=2.0)
    rate_er = fields.Float(string='Employer Rate (%)', default=2.0)
    low_threshold = fields.Float(string='Low Bracket Threshold',
                                 default=1500.0,
                                 help='Salaries at or below this amount use the low EE rate.')
    mfs_ceiling = fields.Float(string='Monthly Fund Salary Ceiling',
                               default=10000.0,
                               help='Cap on the base for computing contributions.')
    max_ee = fields.Float(string='Max Employee Contribution', default=200.0)
    max_er = fields.Float(string='Max Employer Contribution', default=200.0)
    effective_date = fields.Date()
    note = fields.Text()
    active = fields.Boolean(default=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
