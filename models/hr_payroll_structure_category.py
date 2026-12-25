# -*- coding: utf-8 -*-
from odoo import models, fields


class HrPayrollStructureCategory(models.Model):
    _name = 'hr.payroll.structure.category'
    _description = 'Salary Rule Category'
    _order = 'parent_id, sequence, id'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True)
    parent_id = fields.Many2one('hr.payroll.structure.category', string='Parent')
    sequence = fields.Integer(default=10)
    note = fields.Text(string='Description')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)

    _sql_constraints = [
        ('code_uniq', 'unique(code, company_id)', 'Category code must be unique per company.'),
    ]
