# -*- coding: utf-8 -*-
from odoo import models, fields, api


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    # Philippine government IDs
    ph_tin = fields.Char(string='TIN', groups='hr.group_hr_user',
                         help='BIR Tax Identification Number (format XXX-XXX-XXX-XXX)')
    ph_sss_no = fields.Char(string='SSS Number', groups='hr.group_hr_user')
    ph_philhealth_no = fields.Char(string='PhilHealth Number', groups='hr.group_hr_user')
    ph_pagibig_no = fields.Char(string='Pag-IBIG MID Number', groups='hr.group_hr_user')

    # Statutory exemptions / overrides
    ph_sss_voluntary = fields.Boolean(
        string='Voluntary SSS',
        help='Mark if the employee opts in to voluntary additional SSS contributions.',
    )
    ph_tax_exempt = fields.Boolean(
        string='Tax Exempt',
        help='Minimum-wage earners and qualified persons may be exempt from withholding tax.',
    )

    # Bank info for payouts (optional - reuses base partner banks)
    payroll_bank_account_id = fields.Many2one(
        'res.partner.bank', string='Payroll Bank Account',
        domain="[('partner_id','=',address_home_id)]",
        groups='hr.group_hr_user',
    )
