# -*- coding: utf-8 -*-
import logging
from collections import defaultdict
from datetime import date, datetime, timedelta
from dateutil.relativedelta import relativedelta

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools.safe_eval import safe_eval

_logger = logging.getLogger(__name__)


class BrowsableObject(object):
    """Wrapper that allows `obj.code` lookup inside rule expressions."""

    def __init__(self, employee_id, vals_dict, env):
        self.employee_id = employee_id
        self.dict = vals_dict
        self.env = env

    def __getattr__(self, attr):
        return self.dict.__getitem__(attr) if attr in self.dict else 0.0


class RuleBrowsable(BrowsableObject):
    """rules.<CODE> -> the rule line (amount, qty, rate)."""

    def __getattr__(self, code):
        line = self.dict.get(code)
        if line is None:
            class _Empty(object):
                amount = 0.0
                quantity = 0.0
                rate = 0.0
                total = 0.0
            return _Empty()
        return line


class CategoryBrowsable(BrowsableObject):
    """categories.<CODE> -> running subtotal for that category."""

    def __getattr__(self, code):
        return self.dict.get(code, 0.0)


class WorkedDaysBrowsable(BrowsableObject):
    """worked_days.<CODE> -> worked-days line."""

    def __getattr__(self, code):
        line = self.dict.get(code)
        if line is None:
            class _Empty(object):
                number_of_days = 0.0
                number_of_hours = 0.0
                amount = 0.0
            return _Empty()
        return line


class InputsBrowsable(BrowsableObject):
    """inputs.<CODE> -> manual input line."""

    def __getattr__(self, code):
        line = self.dict.get(code)
        if line is None:
            class _Empty(object):
                amount = 0.0
            return _Empty()
        return line


class HrPayslip(models.Model):
    _name = 'hr.payslip'
    _description = 'Payslip'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_from desc, id desc'

    name = fields.Char(string='Reference', readonly=True, copy=False)
    number = fields.Char(string='Payslip Number', readonly=True, copy=False, tracking=True)
    employee_id = fields.Many2one('hr.employee', required=True, tracking=True)
    contract_id = fields.Many2one('hr.contract', string='Contract', required=True, tracking=True)
    struct_id = fields.Many2one('hr.payroll.structure', string='Salary Structure', required=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, required=True)
    currency_id = fields.Many2one('res.currency', related='company_id.currency_id', store=True)

    date_from = fields.Date(required=True, default=lambda self: fields.Date.context_today(self).replace(day=1))
    date_to = fields.Date(required=True,
                          default=lambda self: (fields.Date.context_today(self) + relativedelta(day=15)))
    payment_date = fields.Date(string='Payment Date',
                               default=fields.Date.context_today)
    pay_schedule = fields.Selection(
        related='contract_id.pay_schedule', store=True, readonly=False,
    )

    state = fields.Selection(
        [('draft', 'Draft'),
         ('verify', 'Waiting'),
         ('done', 'Done'),
         ('paid', 'Paid'),
         ('cancel', 'Cancelled')],
        string='Status', default='draft', tracking=True, copy=False,
    )

    worked_days_line_ids = fields.One2many('hr.payslip.worked_days', 'payslip_id',
                                           string='Worked Days', copy=True)
    input_line_ids = fields.One2many('hr.payslip.input', 'payslip_id',
                                     string='Other Inputs', copy=True)
    line_ids = fields.One2many('hr.payslip.line', 'payslip_id',
                               string='Salary Lines', readonly=True, copy=False)

    batch_id = fields.Many2one('hr.payslip.run', string='Payroll Batch', copy=False)
    move_id = fields.Many2one('account.move', string='Journal Entry', copy=False, readonly=True)
    note = fields.Text(string='Internal Note')

    # Computed totals (for kanban / list)
    basic_wage = fields.Monetary(compute='_compute_amounts', store=True,
                                 currency_field='currency_id')
    gross_wage = fields.Monetary(compute='_compute_amounts', store=True,
                                 currency_field='currency_id')
    net_wage = fields.Monetary(compute='_compute_amounts', store=True,
                               currency_field='currency_id')
    total_deductions = fields.Monetary(compute='_compute_amounts', store=True,
                                       currency_field='currency_id')

    @api.depends('line_ids', 'line_ids.total', 'line_ids.code')
    def _compute_amounts(self):
        for slip in self:
            basic = sum(slip.line_ids.filtered(lambda l: l.code == 'BASIC').mapped('total'))
            gross = sum(slip.line_ids.filtered(lambda l: l.code == 'GROSS').mapped('total'))
            net = sum(slip.line_ids.filtered(lambda l: l.code == 'NET').mapped('total'))
            deductions = sum(
                line.total for line in slip.line_ids
                if line.category_id and line.category_id.code in ('DED', 'STAT', 'TAX')
            )
            slip.basic_wage = basic
            slip.gross_wage = gross
            slip.net_wage = net
            slip.total_deductions = abs(deductions)

    # ---------------------------------------------------------------------
    # Onchange / defaults
    # ---------------------------------------------------------------------
    @api.onchange('employee_id', 'date_from', 'date_to')
    def _onchange_employee(self):
        if not self.employee_id:
            return
        # pick the running contract overlapping with date_from
        contract = self.env['hr.contract'].search([
            ('employee_id', '=', self.employee_id.id),
            ('state', 'in', ['open', 'pending']),
            ('date_start', '<=', self.date_from or fields.Date.today()),
            '|', ('date_end', '=', False),
                 ('date_end', '>=', self.date_from or fields.Date.today()),
        ], limit=1, order='date_start desc')
        if contract:
            self.contract_id = contract.id
            if contract.struct_id:
                self.struct_id = contract.struct_id.id
            self.pay_schedule = contract.pay_schedule
        if self.employee_id and self.date_from and self.date_to:
            self.name = _('Payslip %s - %s to %s') % (
                self.employee_id.name, self.date_from, self.date_to,
            )

    @api.onchange('contract_id')
    def _onchange_contract(self):
        if self.contract_id and self.contract_id.struct_id:
            self.struct_id = self.contract_id.struct_id.id

    # ---------------------------------------------------------------------
    # Worked-day collection: attendance, leaves, timesheets
    # ---------------------------------------------------------------------
    def _collect_worked_days(self):
        """Build the default worked-days lines from attendance, leaves, timesheets."""
        self.ensure_one()
        WD = self.env['hr.payslip.worked_days']
        # clear existing lines
        self.worked_days_line_ids.unlink()

        contract = self.contract_id
        date_from = self.date_from
        date_to = self.date_to

        worked = []

        # 1. Attendance hours (hr.attendance)
        att_domain = [
            ('employee_id', '=', self.employee_id.id),
            ('check_in', '>=', datetime.combine(date_from, datetime.min.time())),
            ('check_in', '<=', datetime.combine(date_to, datetime.max.time())),
        ]
        attendances = self.env['hr.attendance'].search(att_domain)
        # Regular hours follow the 8-hour rule (8 AM-5 PM, lunch 12-1), capped at 8/day.
        att_hours = sum(attendances.mapped('x_reg_hours') or [0.0])
        # Overtime counts only when approved by the Head of Technical.
        ot_approved_hours = sum(attendances.mapped('x_ot_approved_hours') or [0.0])
        att_days = att_hours / (contract.working_hours_per_day or 8.0) if att_hours else 0.0

        # 2. Approved leaves overlapping the period
        leaves = self.env['hr.leave'].search([
            ('employee_id', '=', self.employee_id.id),
            ('state', '=', 'validate'),
            ('request_date_from', '<=', date_to),
            ('request_date_to', '>=', date_from),
        ])
        paid_leave_days = 0.0
        unpaid_leave_days = 0.0
        for leave in leaves:
            lf = max(leave.request_date_from, date_from)
            lt = min(leave.request_date_to, date_to)
            if lt < lf:
                continue
            days = (lt - lf).days + 1
            if leave.holiday_status_id.unpaid:
                unpaid_leave_days += days
            else:
                paid_leave_days += days

        # 3. Timesheet hours (account.analytic.line via hr_timesheet)
        ts_lines = self.env['account.analytic.line'].search([
            ('employee_id', '=', self.employee_id.id),
            ('date', '>=', date_from),
            ('date', '<=', date_to),
            ('project_id', '!=', False),
        ])
        ts_hours = sum(ts_lines.mapped('unit_amount') or [0.0])

        # If no attendance was tracked, fall back to scheduled working days
        # Use the work calendar only when there is no attendance at all for the period.
        if not attendances:
            cal = contract.resource_calendar_id or self.employee_id.resource_calendar_id
            if cal:
                try:
                    data = cal.get_work_hours_count(
                        datetime.combine(date_from, datetime.min.time()),
                        datetime.combine(date_to, datetime.max.time()),
                        compute_leaves=False,
                    )
                    att_hours = data or 0.0
                    att_days = att_hours / (contract.working_hours_per_day or 8.0)
                except Exception:
                    # safe fallback: count weekdays
                    d = date_from
                    while d <= date_to:
                        if d.weekday() < 5:
                            att_days += 1
                        d += timedelta(days=1)
                    att_hours = att_days * (contract.working_hours_per_day or 8.0)

        worked.append({
            'payslip_id': self.id,
            'name': _('Regular Worked Days'),
            'code': 'WORK100',
            'number_of_days': att_days,
            'number_of_hours': att_hours,
            'work_entry_type': 'attendance',
            'sequence': 10,
        })
        if ot_approved_hours:
            worked.append({
                'payslip_id': self.id,
                'name': _('Approved Overtime'),
                'code': 'OT_APPROVED',
                'number_of_days': ot_approved_hours / (contract.working_hours_per_day or 8.0),
                'number_of_hours': ot_approved_hours,
                'work_entry_type': 'attendance',
                'sequence': 15,
            })
        if paid_leave_days:
            worked.append({
                'payslip_id': self.id,
                'name': _('Paid Leave'),
                'code': 'LEAVE_PAID',
                'number_of_days': paid_leave_days,
                'number_of_hours': paid_leave_days * (contract.working_hours_per_day or 8.0),
                'work_entry_type': 'paid_leave',
                'sequence': 20,
            })
        if unpaid_leave_days:
            worked.append({
                'payslip_id': self.id,
                'name': _('Unpaid Leave'),
                'code': 'LEAVE_UNPAID',
                'number_of_days': unpaid_leave_days,
                'number_of_hours': unpaid_leave_days * (contract.working_hours_per_day or 8.0),
                'work_entry_type': 'unpaid_leave',
                'sequence': 30,
            })
        if ts_hours:
            worked.append({
                'payslip_id': self.id,
                'name': _('Timesheet Hours'),
                'code': 'TS',
                'number_of_days': ts_hours / (contract.working_hours_per_day or 8.0),
                'number_of_hours': ts_hours,
                'work_entry_type': 'timesheet',
                'sequence': 40,
            })

        for vals in worked:
            WD.create(vals)

    # ---------------------------------------------------------------------
    # Compute sheet
    # ---------------------------------------------------------------------
    def _period_factor(self):
        """Return the fraction of a month this payslip covers (used for proration)."""
        self.ensure_one()
        sched = self.pay_schedule or 'monthly'
        return {
            'monthly': 1.0,
            'semi_monthly': 0.5,
            'bi_weekly': 14.0 / 30.0,
            'weekly': 7.0 / 30.0,
            'daily': 1.0 / 30.0,
        }.get(sched, 1.0)

    def _get_baselocaldict(self):
        """Build the localdict (variables) used when evaluating salary rules."""
        self.ensure_one()
        worked_dict = {wd.code: wd for wd in self.worked_days_line_ids}
        inputs_dict = {inp.code: inp for inp in self.input_line_ids}

        # PH statutory helper that rules can call
        payroll_helper = PhPayrollHelper(self)

        localdict = {
            'payslip': self,
            'employee': self.employee_id,
            'contract': self.contract_id,
            'worked_days': WorkedDaysBrowsable(self.employee_id.id, worked_dict, self.env),
            'inputs': InputsBrowsable(self.employee_id.id, inputs_dict, self.env),
            'rules': RuleBrowsable(self.employee_id.id, {}, self.env),
            'categories': CategoryBrowsable(self.employee_id.id, defaultdict(float), self.env),
            'payroll': payroll_helper,
            'env': self.env,
            # convenience
            'result': 0.0,
            'result_qty': 1.0,
            'result_rate': 100.0,
        }
        return localdict

    def compute_sheet(self):
        for slip in self:
            if slip.state not in ('draft', 'verify'):
                raise UserError(_('Only draft or waiting payslips can be recomputed.'))
            if not slip.contract_id:
                raise UserError(_('Employee %s has no active contract for the period.') % slip.employee_id.name)
            if not slip.struct_id:
                raise UserError(_('No salary structure on payslip for %s.') % slip.employee_id.name)

            if not slip.worked_days_line_ids:
                slip._collect_worked_days()

            # clear previous lines
            slip.line_ids.unlink()

            rules = slip.struct_id.get_all_rules()
            localdict = slip._get_baselocaldict()
            result_dict = {}      # code -> hr.payslip.line vals
            category_totals = localdict['categories'].dict
            rule_map = localdict['rules'].dict

            for rule in rules:
                if not rule._satisfy_condition(localdict):
                    continue
                amount, qty, rate = rule._compute_rule(localdict)
                # update browsable mappings
                # create a lightweight object exposing .amount/.quantity/.rate/.total
                line_vals = {
                    'name': rule.name,
                    'code': rule.code,
                    'sequence': rule.sequence,
                    'salary_rule_id': rule.id,
                    'payslip_id': slip.id,
                    'amount': amount,
                    'quantity': qty,
                    'rate': rate,
                }
                class _Line(object):
                    pass
                obj = _Line()
                obj.amount = amount
                obj.quantity = qty
                obj.rate = rate
                obj.total = amount * qty * rate / 100.0
                rule_map[rule.code] = obj
                cat_code = rule.category_id.code
                category_totals[cat_code] = category_totals.get(cat_code, 0.0) + obj.total
                result_dict[rule.code] = line_vals

            # create lines
            self.env['hr.payslip.line'].create(list(result_dict.values()))

            if not slip.name:
                slip.name = _('Payslip %s - %s to %s') % (
                    slip.employee_id.name, slip.date_from, slip.date_to,
                )
        return True

    # ---------------------------------------------------------------------
    # Workflow
    # ---------------------------------------------------------------------
    def action_compute(self):
        self.compute_sheet()
        for slip in self:
            slip.state = 'verify'
        return True

    def _check_payroll_manager(self):
        if not self.env.user.has_group('tred_ph_payroll.group_payroll_manager'):
            raise UserError(_('Only a Payroll Manager can approve or mark payslips paid.'))

    def action_payslip_done(self):
        self._check_payroll_manager()
        for slip in self:
            if slip.state != 'verify':
                slip.compute_sheet()
            if not slip.number:
                slip.number = self.env['ir.sequence'].next_by_code('hr.payslip') or '/'
            slip._create_account_move()
            slip.state = 'done'
        return True

    def action_payslip_paid(self):
        self._check_payroll_manager()
        for slip in self:
            if slip.state != 'done':
                raise UserError(_('Only done payslips can be marked paid.'))
            slip.state = 'paid'

    def action_delete_payslip(self):
        self._check_payroll_manager()
        for slip in self:
            if slip.state not in ('draft', 'cancel'):
                raise UserError(_('Only draft or cancelled payslips can be deleted.'))
        self.unlink()
        return {'type': 'ir.actions.act_window_close'}

    def action_payslip_cancel(self):
        for slip in self:
            if slip.move_id and slip.move_id.state == 'posted':
                slip.move_id.button_draft()
                slip.move_id.button_cancel()
            slip.state = 'cancel'

    def action_payslip_draft(self):
        for slip in self:
            slip.state = 'draft'

    def action_view_move(self):
        self.ensure_one()
        if not self.move_id:
            return False
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'account.move',
            'res_id': self.move_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    # ---------------------------------------------------------------------
    # Accounting integration
    # ---------------------------------------------------------------------
    def _get_default_salary_account(self, kind):
        """Map category/kind to default account. Override per company if needed."""
        self.ensure_one()
        company = self.company_id
        # Pull from company settings if configured (see res.config.settings)
        mapping = {
            'expense': company.payroll_expense_account_id,
            'payable': company.payroll_payable_account_id,
            'sss': company.payroll_sss_account_id,
            'philhealth': company.payroll_philhealth_account_id,
            'pagibig': company.payroll_pagibig_account_id,
            'bir': company.payroll_bir_tax_account_id,
        }
        return mapping.get(kind)

    def _create_account_move(self):
        self.ensure_one()
        if self.move_id:
            return self.move_id

        journal = self.contract_id.salary_journal_id or self.company_id.payroll_journal_id
        if not journal:
            # silently skip if no journal configured; managers can still review the payslip
            return False

        expense_acc = self._get_default_salary_account('expense')
        payable_acc = self._get_default_salary_account('payable')
        if not expense_acc or not payable_acc:
            raise UserError(_('Configure payroll accounts in Settings > Payroll before posting.'))

        lines = []
        for pl in self.line_ids.filtered(lambda l: l.total):
            code = pl.code
            cat = pl.category_id.code if pl.category_id else ''
            amount = pl.total
            if cat == 'BASIC' or cat == 'ALW':
                # debit expense
                lines.append((0, 0, {
                    'name': pl.name, 'account_id': expense_acc.id,
                    'debit': amount, 'credit': 0.0,
                    'partner_id': self.employee_id.address_home_id.id or False,
                }))
            elif cat == 'STAT':
                stat_account = None
                if 'SSS' in code:
                    stat_account = self._get_default_salary_account('sss')
                elif 'PH' in code:
                    stat_account = self._get_default_salary_account('philhealth')
                elif 'PAGIBIG' in code or 'HDMF' in code:
                    stat_account = self._get_default_salary_account('pagibig')
                stat_account = stat_account or payable_acc
                # employee share is a credit (deduction from payable to liability)
                lines.append((0, 0, {
                    'name': pl.name, 'account_id': stat_account.id,
                    'debit': 0.0, 'credit': abs(amount),
                }))
            elif cat == 'TAX':
                tax_acc = self._get_default_salary_account('bir') or payable_acc
                lines.append((0, 0, {
                    'name': pl.name, 'account_id': tax_acc.id,
                    'debit': 0.0, 'credit': abs(amount),
                }))
            elif cat == 'DED':
                lines.append((0, 0, {
                    'name': pl.name, 'account_id': payable_acc.id,
                    'debit': 0.0, 'credit': abs(amount),
                }))
            # GROSS / NET are subtotal markers - skip from JE

        # Net pay -> credit payable to employee
        net = self.net_wage
        if net:
            lines.append((0, 0, {
                'name': _('Net Pay - %s') % self.employee_id.name,
                'account_id': payable_acc.id,
                'debit': 0.0,
                'credit': net,
                'partner_id': self.employee_id.address_home_id.id or False,
            }))

        move = self.env['account.move'].create({
            'journal_id': journal.id,
            'date': self.payment_date or fields.Date.context_today(self),
            'ref': self.number or self.name,
            'move_type': 'entry',
            'line_ids': lines,
        })
        self.move_id = move.id
        return move

    # ---------------------------------------------------------------------
    # Constraints
    # ---------------------------------------------------------------------
    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for slip in self:
            if slip.date_to < slip.date_from:
                raise ValidationError(_('Date To must be on or after Date From.'))

    def unlink(self):
        for slip in self:
            if slip.state in ('done', 'paid'):
                raise UserError(_('Cannot delete a posted or paid payslip. Cancel it first.'))
        return super().unlink()


# =====================================================================
# Philippine statutory helper exposed to salary rules as `payroll`
# =====================================================================
class PhPayrollHelper(object):
    """Wrapper passed into the rule localdict as `payroll`.

    Usage from a python-type salary rule, for example:
        result = payroll.compute_sss(categories.GROSS)
        result = payroll.compute_philhealth(categories.GROSS)
        result = payroll.compute_pagibig(categories.GROSS)
        result = payroll.compute_bir_wht(categories.GROSS - categories.STAT, payslip.pay_schedule)
    """

    def __init__(self, payslip):
        self.payslip = payslip
        self.env = payslip.env

    # ----- SSS -----
    def compute_sss(self, monthly_basis):
        bracket = self.env['ph.sss.bracket'].search([
            ('msc_min', '<=', monthly_basis),
            ('msc_max', '>=', monthly_basis),
            ('active', '=', True),
        ], limit=1)
        if not bracket:
            # take highest bracket if salary exceeds table
            bracket = self.env['ph.sss.bracket'].search(
                [('active', '=', True)], order='msc_max desc', limit=1)
        if not bracket:
            return 0.0, 0.0
        return bracket.ee_share, bracket.er_share  # returns tuple (employee, employer)

    def sss_ee(self, monthly_basis):
        ee, er = self.compute_sss(monthly_basis)
        return ee

    def sss_er(self, monthly_basis):
        ee, er = self.compute_sss(monthly_basis)
        return er

    # ----- PhilHealth -----
    def compute_philhealth(self, monthly_basis, year=None):
        cfg = self.env['ph.philhealth.config'].search([
            ('active', '=', True),
        ], order='year desc', limit=1)
        if not cfg:
            return 0.0, 0.0
        base = max(cfg.floor, min(monthly_basis, cfg.ceiling))
        total = base * cfg.rate / 100.0
        ee = total / 2.0
        return ee, ee  # 50/50 split

    def philhealth_ee(self, monthly_basis):
        ee, er = self.compute_philhealth(monthly_basis)
        return ee

    # ----- Pag-IBIG (HDMF) -----
    def compute_pagibig(self, monthly_basis):
        cfg = self.env['ph.pagibig.config'].search([
            ('active', '=', True),
        ], order='id desc', limit=1)
        if not cfg:
            return 0.0, 0.0
        base = min(monthly_basis, cfg.mfs_ceiling)
        if base <= cfg.low_threshold:
            ee = base * cfg.rate_ee_low / 100.0
            er = base * cfg.rate_er / 100.0
        else:
            ee = base * cfg.rate_ee_high / 100.0
            er = base * cfg.rate_er / 100.0
        ee = min(ee, cfg.max_ee)
        er = min(er, cfg.max_er)
        return ee, er

    def pagibig_ee(self, monthly_basis):
        ee, er = self.compute_pagibig(monthly_basis)
        return ee

    # ----- BIR withholding tax (TRAIN Law) -----
    def compute_bir_wht(self, taxable_income, pay_schedule='monthly'):
        if self.payslip.employee_id.ph_tax_exempt:
            return 0.0
        bracket = self.env['ph.bir.tax.bracket'].search([
            ('period', '=', pay_schedule),
            ('min_taxable', '<=', taxable_income),
            '|', ('max_taxable', '>=', taxable_income),
                 ('max_taxable', '=', 0.0),
            ('active', '=', True),
        ], order='min_taxable desc', limit=1)
        if not bracket:
            return 0.0
        excess = taxable_income - bracket.excess_over
        if excess < 0:
            excess = 0
        return bracket.base_tax + (excess * bracket.rate / 100.0)
