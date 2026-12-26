# -*- coding: utf-8 -*-
from odoo import api, models


class PayslipReport(models.AbstractModel):
    _name = 'report.tred_ph_payroll.report_payslip'
    _description = 'Payslip Report (4 per page)'

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['hr.payslip'].browse(docids)
        pages = []
        for i in range(0, len(docs), 4):
            chunk = list(docs[i:i + 4])
            pages.append(chunk + [None] * (4 - len(chunk)))
        return {
            'doc_ids': docids,
            'doc_model': 'hr.payslip',
            'docs': docs,
            'pages': pages,
        }
