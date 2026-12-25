# -*- coding: utf-8 -*-
from odoo import models, fields


class PhSssBracket(models.Model):
    _name = 'ph.sss.bracket'
    _description = 'SSS Contribution Bracket'
    _order = 'msc_min'

    name = fields.Char(required=True)
    msc_min = fields.Float(string='MSC Minimum', required=True,
                           help='Lower bound of monthly salary credit range.')
    msc_max = fields.Float(string='MSC Maximum', required=True)
    msc = fields.Float(string='Monthly Salary Credit', required=True)
    ee_share = fields.Float(string='Employee Share', required=True)
    er_share = fields.Float(string='Employer Share', required=True)
    ec_share = fields.Float(string='EC Share', help='Employees Compensation (employer).')
    wisp_ee = fields.Float(string='WISP Employee')
    wisp_er = fields.Float(string='WISP Employer')
    total = fields.Float(string='Total Contribution')
    effective_date = fields.Date()
    active = fields.Boolean(default=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
