# -*- coding: utf-8 -*-
from odoo import models, fields


class HrPayrollStructure(models.Model):
    _name = 'hr.payroll.structure'
    _description = 'Salary Structure'
    _order = 'name'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, required=True)
    parent_id = fields.Many2one('hr.payroll.structure', string='Parent',
                                help='Inherit rules from a parent structure.')
    rule_ids = fields.One2many('hr.salary.rule', 'struct_id', string='Salary Rules')
    note = fields.Text(string='Description')
    active = fields.Boolean(default=True)

    def get_all_rules(self):
        """Return all rules for this structure including inherited ones."""
        self.ensure_one()
        rules = self.env['hr.salary.rule']
        struct = self
        seen = set()
        while struct and struct.id not in seen:
            seen.add(struct.id)
            rules |= struct.rule_ids.filtered(lambda r: r.active)
            struct = struct.parent_id
        return rules.sorted(key=lambda r: (r.sequence, r.id))

    _sql_constraints = [
        ('code_company_uniq', 'unique(code, company_id)',
         'Structure code must be unique per company.'),
    ]
