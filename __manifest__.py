# -*- coding: utf-8 -*-
{
    'name': 'TRED Philippine Payroll',
    'version': '16.0.24.0.0',
    'category': 'Human Resources/Payroll',
    'summary': 'Philippine payroll system for Odoo CE 16 with HR, Attendance, Time Off, Timesheets and Accounting integration.',
    'description': """
TRED Philippine Payroll
=======================
A complete, self-contained payroll engine for the Philippines on Odoo CE 16.

Features:
* Salary structures and rule engine (no dependency on Enterprise hr_payroll)
* Statutory contributions: SSS, PhilHealth, Pag-IBIG (HDMF)
* BIR withholding tax (TRAIN Law table, all periods)
* 13th-month pay computation with PHP 90,000 tax-exempt cap
* Multi pay-schedule support: monthly, semi-monthly, bi-weekly, weekly, daily
* Integrated with hr (employees, contracts), hr_attendance, hr_holidays (leaves),
  hr_timesheet, and account (auto journal entries on confirm)
* Payslip batches (payroll runs)
* QWeb payslip PDF report
* Philippine government IDs on employee records
* De minimis / non-taxable allowance handling
* Overtime, night-shift differential, holiday pay multipliers
""",
    'author': 'Techno Reliable Electronic Distribution OPC (RedTechno)',
    'website': 'https://redtechnocorp.com',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'hr',
        'hr_contract',
        'hr_holidays',
        'hr_attendance',
        'hr_timesheet',
        'account',
        'resource',
    ],
    'data': [
        # security
        'security/payroll_security.xml',
        'security/ir.model.access.csv',
        # data: decimal precisions (must load before anything that uses digits='Payroll')
        'data/decimal_precision_data.xml',
        # data: statutory tables
        'data/ph_sss_data.xml',
        'data/ph_philhealth_data.xml',
        'data/ph_pagibig_data.xml',
        'data/ph_bir_tax_data.xml',
        # data: payroll structures and rules
        'data/payroll_category_data.xml',
        'data/payroll_structure_data.xml',
        'data/salary_rules_data.xml',
        # views
        'views/hr_employee_views.xml',
        'views/hr_contract_views.xml',
        'views/hr_salary_rule_views.xml',
        'views/hr_payroll_structure_views.xml',
        'views/hr_payslip_views.xml',
        'views/hr_payslip_run_views.xml',
        'views/ph_statutory_views.xml',
        'views/res_config_settings_views.xml',
        # wizards (must load before menus.xml since menu items reference these actions)
        'wizard/payslip_batch_wizard_views.xml',
        'wizard/thirteenth_month_wizard_views.xml',
        # menus (must load AFTER all view actions are defined)
        'views/menus.xml',
        # reports
        'report/payslip_report.xml',
        'report/payslip_template.xml',
        'report/masterlist_report.xml',
        'report/payroll_summary_report.xml',
        'report/hours_summary_template.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
