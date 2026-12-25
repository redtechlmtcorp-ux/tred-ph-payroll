# -*- coding: utf-8 -*-
from odoo import models, fields


class HrPayslipInputType(models.Model):
    _name = 'hr.payslip.input.type'
    _description = 'Payslip Input Type'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True,
                       help='Code referenced from salary rules via inputs.<code>.amount.')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)

    _sql_constraints = [
        ('code_uniq', 'unique(code, company_id)',
         'Input code must be unique per company.'),
    ]
