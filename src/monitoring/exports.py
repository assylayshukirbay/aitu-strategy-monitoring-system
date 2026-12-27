"""Build CSV and XLSX from exactly the rows shown on the reports page."""

import csv
from django.http import HttpResponse
from .navigation import tr


def safe(value):
    value = str(value)
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def download(rows, year, excel):
    headers = tr(
        [
            "Code",
            "KPI",
            "Department",
            "Year",
            "Target",
            "Approved actual",
            "Status",
            "Initial source",
        ],
        [
            "Код",
            "Показатель",
            "Подразделение",
            "Год",
            "План",
            "Утверждённый факт",
            "Статус",
            "Исходный план",
        ],
    )
    if excel:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter

        book = Workbook()
        sheet = book.active
        sheet.title = f"Demo {year}"
        sheet.append(headers)
        for i, width in enumerate([18, 52, 30, 12, 23, 24, 24, 24], 1):
            sheet.column_dimensions[get_column_letter(i)].width = width
        for cell in sheet[1]:
            cell.font = Font(color="FFFFFF", bold=True)
            cell.fill = PatternFill("solid", fgColor="123B61")
        sheet.freeze_panes = "A2"
        res = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    else:
        res = HttpResponse(content_type="text/csv; charset=utf-8")
        res.write("\ufeff")
        writer = csv.writer(res)
        writer.writerow(headers)
    for a in rows:
        fields = [
            safe(a.kpi.code),
            safe(a.kpi),
            safe(a.kpi.department),
            year,
            a.plan,
            a.fact,
            a.label,
            safe(a.kpi.source),
        ]
        if not excel:
            writer.writerow(fields)
            continue
        if a.kpi.kind != "stage":
            fields[4:6] = [a.target, a.actual]
        sheet.append(fields)
        for cell in sheet[sheet.max_row]:
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            if (
                a.kpi.kind == "percent"
                and cell.column in (5, 6)
                and cell.value is not None
            ):
                cell.value = cell.value / 100
                cell.number_format = "0.00%"
        sheet.row_dimensions[sheet.max_row].height = 32
    if excel:
        sheet.auto_filter.ref = sheet.dimensions
        book.save(res)
    extension = "xlsx" if excel else "csv"
    res["Content-Disposition"] = f'attachment; filename="demo-{year}.{extension}"'
    return res
