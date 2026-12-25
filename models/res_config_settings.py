# -*- coding: utf-8 -*-
from odoo import models, fields


class ResCompany(models.Model):
    _inherit = 'res.company'

    payroll_journal_id = fields.Many2one(
        'account.journal', string='Default Payroll Journal',
        domain="[('type','=','general')]")
    payroll_expense_account_id = fields.Many2one(
        'account.account', string='Salary Expense Account',
        domain="[('deprecated','=',False)]")
    payroll_payable_account_id = fields.Many2one(
        'account.account', string='Salary Payable Account',
        domain="[('deprecated','=',False)]")
    payroll_sss_account_id = fields.Many2one(
        'account.account', string='SSS Payable Account',
        domain="[('deprecated','=',False)]")
    payroll_philhealth_account_id = fields.Many2one(
        'account.account', string='PhilHealth Payable Account',
        domain="[('deprecated','=',False)]")
    payroll_pagibig_account_id = fields.Many2one(
        'account.account', string='Pag-IBIG Payable Account',
        domain="[('deprecated','=',False)]")
    payroll_bir_tax_account_id = fields.Many2one(
        'account.account', string='BIR Withholding Tax Account',
        domain="[('deprecated','=',False)]")


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    payroll_journal_id = fields.Many2one(
        related='company_id.payroll_journal_id', readonly=False)
    payroll_expense_account_id = fields.Many2one(
        related='company_id.payroll_expense_account_id', readonly=False)
    payroll_payable_account_id = fields.Many2one(
        related='company_id.payroll_payable_account_id', readonly=False)
    payroll_sss_account_id = fields.Many2one(
        related='company_id.payroll_sss_account_id', readonly=False)
    payroll_philhealth_account_id = fields.Many2one(
        related='company_id.payroll_philhealth_account_id', readonly=False)
    payroll_pagibig_account_id = fields.Many2one(
        related='company_id.payroll_pagibig_account_id', readonly=False)
    payroll_bir_tax_account_id = fields.Many2one(
        related='company_id.payroll_bir_tax_account_id', readonly=False)
