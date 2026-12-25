# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError
from odoo.tools.safe_eval import safe_eval


class HrSalaryRule(models.Model):
    _name = 'hr.salary.rule'
    _description = 'Salary Rule'
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True,
                       help='Short identifier used to reference this rule in other rule expressions.')
    sequence = fields.Integer(default=5,
                              help='Order in which rules are evaluated. Lower runs first.')
    active = fields.Boolean(default=True)
    appears_on_payslip = fields.Boolean(default=True, string='Show on Payslip')

    struct_id = fields.Many2one('hr.payroll.structure', string='Structure',
                                ondelete='cascade', required=True)
    category_id = fields.Many2one('hr.payroll.structure.category',
                                  string='Category', required=True)
    company_id = fields.Many2one('res.company', related='struct_id.company_id', store=True)

    # Condition selectors
    condition_select = fields.Selection(
        [('none', 'Always True'),
         ('range', 'Range'),
         ('python', 'Python Expression')],
        string='Condition Type', default='none', required=True,
    )
    condition_range = fields.Char(string='Range Based on',
                                  default='contract.wage',
                                  help='Expression yielding a number to compare against the range.')
    condition_range_min = fields.Float(string='Minimum Range')
    condition_range_max = fields.Float(string='Maximum Range')
    condition_python = fields.Text(
        string='Python Condition',
        default="result = True",
        help='Set `result = True/False`. Available: payslip, employee, contract, '
             'rules, categories, worked_days, inputs, payroll, env.',
    )

    # Amount computation
    amount_select = fields.Selection(
        [('fix', 'Fixed Amount'),
         ('percentage', 'Percentage (Base + % + Quantity)'),
         ('code', 'Python Code')],
        string='Amount Type', default='fix', required=True,
    )
    amount_fix = fields.Float(string='Fixed Amount', digits='Payroll')
    amount_percentage = fields.Float(string='Percentage (%)', digits='Payroll Rate')
    amount_percentage_base = fields.Char(string='Percentage Base',
                                         default='contract.wage')
    quantity = fields.Char(default='1.0',
                           help='Python expression yielding a quantity multiplier.')
    amount_python_compute = fields.Text(
        string='Python Code',
        default="result = contract.wage * 0.0",
        help='Set `result = <number>`. Optional: `result_qty`, `result_rate`. '
             'Available: payslip, employee, contract, rules, categories, '
             'worked_days, inputs, payroll, env.',
    )

    note = fields.Text(string='Description')

    def _satisfy_condition(self, localdict):
        """Return True if rule should be computed for the payslip."""
        self.ensure_one()
        if self.condition_select == 'none':
            return True
        if self.condition_select == 'range':
            try:
                value = safe_eval(self.condition_range or '0.0', localdict)
            except Exception as e:
                raise UserError(_('Wrong range condition on rule %s: %s') % (self.name, e))
            return self.condition_range_min <= float(value) <= self.condition_range_max
        # python
        try:
            safe_eval(self.condition_python, localdict, mode='exec', nocopy=True)
            return bool(localdict.get('result', False))
        except Exception as e:
            raise UserError(_('Wrong python condition on rule %s: %s') % (self.name, e))

    def _compute_rule(self, localdict):
        """Return (amount, qty, rate). amount is the line subtotal."""
        self.ensure_one()
        if self.amount_select == 'fix':
            try:
                qty = float(safe_eval(self.quantity or '1.0', localdict))
            except Exception as e:
                raise UserError(_('Wrong quantity on rule %s: %s') % (self.name, e))
            return self.amount_fix * qty, qty, 100.0
        if self.amount_select == 'percentage':
            try:
                base = float(safe_eval(self.amount_percentage_base or '0.0', localdict))
                qty = float(safe_eval(self.quantity or '1.0', localdict))
            except Exception as e:
                raise UserError(_('Wrong percentage on rule %s: %s') % (self.name, e))
            return base * self.amount_percentage / 100.0 * qty, qty, self.amount_percentage
        # python
        try:
            safe_eval(self.amount_python_compute, localdict, mode='exec', nocopy=True)
            return (float(localdict.get('result', 0.0)),
                    float(localdict.get('result_qty', 1.0)),
                    float(localdict.get('result_rate', 100.0)))
        except Exception as e:
            raise UserError(_('Wrong python amount on rule %s: %s') % (self.name, e))

    _sql_constraints = [
        ('code_struct_uniq', 'unique(code, struct_id)',
         'Rule code must be unique within a structure.'),
    ]
