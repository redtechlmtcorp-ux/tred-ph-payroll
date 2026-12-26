# -*- coding: utf-8 -*-
from odoo import api, models


def _hm(hours):
    """Decimal hours -> H:MM, the format used on the hours summary."""
    minutes = int(round((hours or 0.0) * 60))
    return "%d:%02d" % (minutes // 60, minutes % 60)


class HoursSummaryReport(models.AbstractModel):
    _name = 'report.tred_ph_payroll.report_hours_summary'
    _description = 'Hours Summary Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        attendances = self.env['hr.attendance'].browse(docids).filtered(lambda a: a.check_out)
        groups = {}
        for att in attendances:
            emp = att.employee_id
            dept = emp.department_id.name or 'No Department'
            row = groups.setdefault(dept, {}).setdefault(emp.id, {
                'name': emp.name, 'reg': 0.0, 'ot': 0.0, 'appr': 0.0, 'total': 0.0,
            })
            row['reg'] += att.x_reg_hours or 0.0
            row['ot'] += att.x_ot_hours or 0.0
            row['appr'] += att.x_ot_approved_hours or 0.0
            row['total'] += att.worked_hours or 0.0

        keys = ('reg', 'ot', 'appr', 'total')
        rows, grand = [], {k: 0.0 for k in keys}
        for dept in sorted(groups):
            emps = sorted(groups[dept].values(), key=lambda e: e['name'])
            sub = {k: sum(e[k] for e in emps) for k in keys}
            rows.append({'dept': dept, 'emps': emps, 'sub': sub})
            for k in keys:
                grand[k] += sub[k]

        check_ins = attendances.mapped('check_in')
        check_outs = attendances.mapped('check_out')
        return {
            'docs': attendances,
            'rows': rows,
            'grand': grand,
            'hm': _hm,
            'date_from': min(check_ins).strftime('%Y-%m-%d') if check_ins else '',
            'date_to': max(check_outs).strftime('%Y-%m-%d') if check_outs else '',
        }
