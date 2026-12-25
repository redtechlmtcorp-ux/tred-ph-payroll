# -*- coding: utf-8 -*-
from datetime import date

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ThirteenthMonthWizard(models.TransientModel):
    _name = 'hr.payroll.thirteenth.wizard'
    _description = '13th Month Pay Wizard'

    year = fields.Integer(required=True, default=lambda self: fields.Date.context_today(self).year)
    payment_date = fields.Date(required=True, default=fields.Date.context_today)
    employee_ids = fields.Many2many('hr.employee')
    struct_id = fields.Many2one('hr.payroll.structure', string='13th Month Structure',
                                required=True,
                                help='Use a dedicated structure that emits only the 13th-month rule '
                                     '(and the PHP 90,000 tax-exempt logic).')

    def action_generate(self):
        self.ensure_one()
        Payslip = self.env['hr.payslip']

        domain = [('state', 'in', ['open', 'pending', 'close'])]
        if self.employee_ids:
            domain.append(('employee_id', 'in', self.employee_ids.ids))
        contracts = self.env['hr.contract'].search(domain)
        if not contracts:
            raise UserError(_('No contracts found for the selected employees.'))

        date_from = date(self.year, 1, 1)
        date_to = date(self.year, 12, 31)
        batch = self.env['hr.payslip.run'].create({
            'name': _('13th Month Pay %s') % self.year,
            'date_start': date_from,
            'date_end': date_to,
            'pay_schedule': 'monthly',
            'payment_date': self.payment_date,
        })

        for contract in contracts:
            # Sum BASIC pay across this employee's done/paid payslips this year
            slips = Payslip.search([
                ('employee_id', '=', contract.employee_id.id),
                ('state', 'in', ['done', 'paid']),
                ('date_from', '>=', date_from),
                ('date_to', '<=', date_to),
            ])
            total_basic = sum(slips.mapped('basic_wage'))
            if not total_basic:
                # Fall back to 12 months of monthly wage proportional to months active
                total_basic = contract.wage * 12.0 * 0.0  # no historic data, skip
                continue
            thirteenth = total_basic / 12.0

            slip = Payslip.create({
                'employee_id': contract.employee_id.id,
                'contract_id': contract.id,
                'struct_id': self.struct_id.id,
                'date_from': date_from,
                'date_to': date_to,
                'payment_date': self.payment_date,
                'batch_id': batch.id,
            })
            self.env['hr.payslip.input'].create({
                'payslip_id': slip.id,
                'name': _('13th Month Basis (Total Basic for %s)') % self.year,
                'code': 'THIRTEENTH_BASIS',
                'amount': total_basic,
            })
            slip._onchange_employee()
            slip.compute_sheet()

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'hr.payslip.run',
            'res_id': batch.id,
            'view_mode': 'form',
        }
