# -*- coding: utf-8 -*-
from odoo import models, fields, api


class HrPayslipLine(models.Model):
    _name = 'hr.payslip.line'
    _description = 'Payslip Line'
    _order = 'payslip_id, sequence, id'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True)
    sequence = fields.Integer(default=5)
    payslip_id = fields.Many2one('hr.payslip', required=True, ondelete='cascade', index=True)
    salary_rule_id = fields.Many2one('hr.salary.rule', string='Rule', required=True)
    category_id = fields.Many2one('hr.payroll.structure.category', string='Category',
                                  related='salary_rule_id.category_id', store=True)
    employee_id = fields.Many2one('hr.employee', related='payslip_id.employee_id', store=True)
    contract_id = fields.Many2one('hr.contract', related='payslip_id.contract_id', store=True)
    company_id = fields.Many2one('res.company', related='payslip_id.company_id', store=True)
    currency_id = fields.Many2one('res.currency', related='payslip_id.currency_id', store=True)

    quantity = fields.Float(default=1.0, digits='Payroll')
    rate = fields.Float(string='Rate (%)', digits='Payroll Rate', default=100.0)
    amount = fields.Float(digits='Payroll')
    total = fields.Float(compute='_compute_total', store=True, digits='Payroll')
    appears_on_payslip = fields.Boolean(related='salary_rule_id.appears_on_payslip', store=True)

    @api.depends('quantity', 'rate', 'amount')
    def _compute_total(self):
        for line in self:
            line.total = float(line.quantity) * float(line.amount) * float(line.rate or 100.0) / 100.0
