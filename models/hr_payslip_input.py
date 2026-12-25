# -*- coding: utf-8 -*-
from odoo import models, fields


class HrPayslipInput(models.Model):
    _name = 'hr.payslip.input'
    _description = 'Payslip Other Input'
    _order = 'payslip_id, sequence'

    name = fields.Char(string='Description', required=True)
    code = fields.Char(required=True, help='Reference code used by salary rules.')
    sequence = fields.Integer(default=10)
    payslip_id = fields.Many2one('hr.payslip', string='Payslip',
                                 required=True, ondelete='cascade')
    input_type_id = fields.Many2one('hr.payslip.input.type', string='Type')
    amount = fields.Float(digits='Payroll')
    contract_id = fields.Many2one('hr.contract', string='Contract',
                                  related='payslip_id.contract_id', store=True)
