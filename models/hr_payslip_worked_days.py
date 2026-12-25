# -*- coding: utf-8 -*-
from odoo import models, fields


class HrPayslipWorkedDays(models.Model):
    _name = 'hr.payslip.worked_days'
    _description = 'Payslip Worked Days'
    _order = 'payslip_id, sequence'

    name = fields.Char(string='Description', required=True)
    code = fields.Char(required=True, help='Reference code used by salary rules.')
    sequence = fields.Integer(default=10)
    payslip_id = fields.Many2one('hr.payslip', required=True, ondelete='cascade')
    contract_id = fields.Many2one('hr.contract', related='payslip_id.contract_id', store=True)
    number_of_days = fields.Float(string='Number of Days', digits=(12, 2))
    number_of_hours = fields.Float(string='Number of Hours', digits=(12, 2))
    amount = fields.Float(digits='Payroll', help='Optional override amount for this work line.')
    work_entry_type = fields.Selection(
        [('attendance', 'Attended Work'),
         ('overtime', 'Overtime'),
         ('night_diff', 'Night Shift Differential'),
         ('regular_holiday', 'Regular Holiday'),
         ('special_holiday', 'Special Non-Working Holiday'),
         ('rest_day', 'Rest Day Work'),
         ('paid_leave', 'Paid Leave'),
         ('unpaid_leave', 'Unpaid Leave'),
         ('absence', 'Absence'),
         ('timesheet', 'Timesheet Hours')],
        default='attendance',
    )
