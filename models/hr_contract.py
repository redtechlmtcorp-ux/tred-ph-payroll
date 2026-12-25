# -*- coding: utf-8 -*-
from odoo import models, fields, api


class HrContract(models.Model):
    _inherit = 'hr.contract'

    # --- Pay schedule ---
    pay_schedule = fields.Selection(
        [('monthly', 'Monthly'),
         ('semi_monthly', 'Semi-Monthly (15th & End)'),
         ('bi_weekly', 'Bi-Weekly'),
         ('weekly', 'Weekly'),
         ('daily', 'Daily')],
        string='Pay Schedule', default='semi_monthly', required=True,
    )

    wage_type = fields.Selection(
        [('monthly', 'Fixed Monthly'),
         ('daily', 'Daily Rate'),
         ('hourly', 'Hourly Rate')],
        string='Wage Type', default='monthly', required=True,
    )

    # --- Wage rates (the framework field `wage` stays as the headline monthly rate) ---
    daily_wage = fields.Monetary(string='Daily Wage', currency_field='currency_id')
    hourly_wage = fields.Monetary(string='Hourly Wage', currency_field='currency_id')

    working_days_per_month = fields.Float(
        string='Working Days / Month', default=22.0,
        help='Used to derive daily rate from monthly wage (typical: 22 or 26).',
    )
    working_hours_per_day = fields.Float(
        string='Working Hours / Day', default=8.0,
    )

    # --- Structure ---
    struct_id = fields.Many2one(
        'hr.payroll.structure', string='Salary Structure',
        help='Default structure used when generating a payslip for this contract.',
    )

    # --- Allowances (non-taxable / de minimis up to BIR limits) ---
    cola = fields.Monetary(string='COLA', currency_field='currency_id',
                           help='Cost of Living Allowance (taxable unless qualified).')
    transport_allowance = fields.Monetary(string='Transportation Allowance',
                                          currency_field='currency_id')
    meal_allowance = fields.Monetary(string='Meal Allowance',
                                     currency_field='currency_id')
    rice_subsidy = fields.Monetary(string='Rice Subsidy',
                                   currency_field='currency_id',
                                   help='De minimis up to PHP 2,000/month (BIR RR 11-2018).')
    clothing_allowance = fields.Monetary(string='Clothing Allowance',
                                         currency_field='currency_id',
                                         help='De minimis up to PHP 6,000/year.')

    # --- Accounting integration ---
    salary_journal_id = fields.Many2one(
        'account.journal', string='Salary Journal',
        domain="[('type','=','general')]",
        help='Journal used to post payslip entries. Falls back to company default.',
    )

    @api.onchange('wage', 'working_days_per_month', 'working_hours_per_day', 'wage_type')
    def _onchange_wage(self):
        for rec in self:
            if rec.wage_type == 'monthly' and rec.wage and rec.working_days_per_month:
                rec.daily_wage = rec.wage / rec.working_days_per_month
                if rec.working_hours_per_day:
                    rec.hourly_wage = rec.daily_wage / rec.working_hours_per_day
