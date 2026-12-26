# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError


class HrPayslipRun(models.Model):
    _name = 'hr.payslip.run'
    _description = 'Payroll Batch'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_start desc'

    name = fields.Char(required=True, copy=False, tracking=True)
    date_start = fields.Date(string='Date From', required=True,
                             default=fields.Date.context_today)
    date_end = fields.Date(string='Date To', required=True,
                           default=fields.Date.context_today)
    payment_date = fields.Date(default=fields.Date.context_today)
    pay_schedule = fields.Selection(
        [('monthly', 'Monthly'),
         ('semi_monthly', 'Semi-Monthly'),
         ('bi_weekly', 'Bi-Weekly'),
         ('weekly', 'Weekly'),
         ('daily', 'Daily')],
        default='semi_monthly', required=True,
    )
    state = fields.Selection(
        [('draft', 'Draft'),
         ('verify', 'Computed'),
         ('done', 'Closed'),
         ('cancel', 'Cancelled')],
        default='draft', tracking=True,
    )
    slip_ids = fields.One2many('hr.payslip', 'batch_id', string='Payslips')
    slip_count = fields.Integer(compute='_compute_counts')
    total_net = fields.Monetary(compute='_compute_counts', currency_field='currency_id')
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)

    def action_print_payslips(self):
        self.ensure_one()
        if not self.slip_ids:
            raise UserError(_('This batch has no payslips to print.'))
        return self.env.ref('tred_ph_payroll.action_report_payslip').report_action(self.slip_ids)

    @api.depends('slip_ids', 'slip_ids.net_wage')
    def _compute_counts(self):
        for run in self:
            run.slip_count = len(run.slip_ids)
            run.total_net = sum(run.slip_ids.mapped('net_wage'))

    def action_compute_all(self):
        for run in self:
            run.slip_ids.compute_sheet()
            run.state = 'verify'

    def action_close(self):
        for run in self:
            slips = run.slip_ids.filtered(lambda s: s.state in ('draft', 'verify'))
            slips.action_payslip_done()
            run.state = 'done'

    def action_cancel(self):
        for run in self:
            run.slip_ids.action_payslip_cancel()
            run.state = 'cancel'

    def action_draft(self):
        for run in self:
            run.state = 'draft'
