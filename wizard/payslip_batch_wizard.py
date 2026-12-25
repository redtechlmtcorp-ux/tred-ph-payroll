# -*- coding: utf-8 -*-
from datetime import date
from dateutil.relativedelta import relativedelta

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class HrPayslipBatchWizard(models.TransientModel):
    _name = 'hr.payslip.batch.wizard'
    _description = 'Generate Payslip Batch'

    name = fields.Char(required=True, default=lambda self: _('Payroll Batch'))
    date_start = fields.Date(required=True, default=fields.Date.context_today)
    date_end = fields.Date(required=True,
                           default=lambda self: fields.Date.context_today(self) + relativedelta(days=14))
    payment_date = fields.Date(default=fields.Date.context_today)
    pay_schedule = fields.Selection(
        [('monthly', 'Monthly'),
         ('semi_monthly', 'Semi-Monthly'),
         ('bi_weekly', 'Bi-Weekly'),
         ('weekly', 'Weekly'),
         ('daily', 'Daily')],
        default='semi_monthly', required=True,
    )
    employee_ids = fields.Many2many(
        'hr.employee', string='Employees',
        help='Leave empty to pick every employee with an active contract matching the schedule.',
    )
    struct_id = fields.Many2one('hr.payroll.structure', string='Salary Structure',
                                help='Default structure if the contract does not have one.')
    auto_compute = fields.Boolean(default=True, string='Compute Immediately')

    def action_generate(self):
        self.ensure_one()
        Payslip = self.env['hr.payslip']
        Contract = self.env['hr.contract']

        # Pick contracts
        domain = [('state', 'in', ['open', 'pending']),
                  ('pay_schedule', '=', self.pay_schedule),
                  ('date_start', '<=', self.date_end),
                  '|', ('date_end', '=', False), ('date_end', '>=', self.date_start)]
        if self.employee_ids:
            domain.append(('employee_id', 'in', self.employee_ids.ids))
        contracts = Contract.search(domain)
        if not contracts:
            raise UserError(_('No active contracts match the selected schedule and period.'))

        batch = self.env['hr.payslip.run'].create({
            'name': self.name,
            'date_start': self.date_start,
            'date_end': self.date_end,
            'payment_date': self.payment_date,
            'pay_schedule': self.pay_schedule,
        })

        for contract in contracts:
            struct = contract.struct_id or self.struct_id
            if not struct:
                continue
            slip = Payslip.create({
                'employee_id': contract.employee_id.id,
                'contract_id': contract.id,
                'struct_id': struct.id,
                'date_from': self.date_start,
                'date_to': self.date_end,
                'payment_date': self.payment_date,
                'batch_id': batch.id,
            })
            slip._onchange_employee()  # ensure name/struct set
        if self.auto_compute:
            batch.slip_ids.compute_sheet()
            batch.state = 'verify'

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'hr.payslip.run',
            'res_id': batch.id,
            'view_mode': 'form',
            'target': 'current',
        }
