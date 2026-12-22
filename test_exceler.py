import pandas as pd
from openpyxl import load_workbook

from exceler import excel_styler


def test_excel_styler_writes_and_formats_both_sheets(tmp_path):
    results = pd.DataFrame({
        'Cuenta': ['001-001', ''],
        'CONCEPTO DEL GASTO': ['OPERACION', 'TOTAL'],
        'PRESUPUESTO ANUAL': [100, 100],
        'EJER ACUM AL PERIODO': [25, 25],
        '% EJERCIDO': [0.25, None],
    })
    summary = pd.DataFrame({
        'CONCEPTO DEL GASTO': ['OPERACION', 'SUBTOTAL OPERATIVO'],
        'PRESUPUESTO ANUAL': [100, 100],
        'EJER ACUM AL PERIODO': [25, 25],
        '% VARIACION': [0.25, None],
    })
    save_path = tmp_path / 'reporte.xlsx'

    excel_styler(results, save_path, summary, report_period='abril 2026')

    workbook = load_workbook(save_path)
    assert workbook.sheetnames == ['Presupuesto anual', 'Resumen Ejecutivo']
    budget_sheet = workbook['Presupuesto anual']
    summary_sheet = workbook['Resumen Ejecutivo']
    assert budget_sheet.freeze_panes == 'A5'
    assert summary_sheet.freeze_panes == 'A5'
    for worksheet, last_column in (
        (budget_sheet, 'E'),
        (summary_sheet, 'D'),
    ):
        merged_ranges = {str(merged) for merged in worksheet.merged_cells.ranges}
        assert {
            f'A1:{last_column}1',
            f'A2:{last_column}2',
            f'A3:{last_column}3',
        } <= merged_ranges
        assert worksheet['A1'].fill.fgColor.rgb.endswith('B7B0A1')
        for column in range(1, worksheet.max_column + 1):
            column_letter = worksheet.cell(row=4, column=column).column_letter
            max_length = max(
                len(str(worksheet.cell(row=row, column=column).value))
                for row in range(4, worksheet.max_row + 1)
                if worksheet.cell(row=row, column=column).value is not None
            )
            assert worksheet.column_dimensions[column_letter].width >= max_length + 2
    assert budget_sheet['A1'].value == 'COLONOS LOMAS DEL VALLE PRIMERA SECCION AC'
    assert budget_sheet['A1'].font.italic
    assert budget_sheet['A1'].alignment.horizontal == 'center'
    assert budget_sheet['A2'].value == 'COMPARATIVO DEL PRESUPUESTO 2026'
    assert budget_sheet['A3'].value == 'AL MES DE ABRIL'
    assert summary_sheet['A3'].value == 'AL MES DE ABRIL'
    assert budget_sheet['C5'].number_format == '$#,##0.00'
    assert summary_sheet['D5'].number_format == '0.0%'
    assert summary_sheet['A6'].fill.fgColor.rgb.endswith('FFFF00')
    assert budget_sheet['B7'].value == 'GRAN TOTAL'
    assert budget_sheet['C7'].value == 100
    assert budget_sheet['D7'].value == 25
    assert budget_sheet['E7'].value == 0.25
    assert budget_sheet['C7'].number_format == '$#,##0.00'
    assert budget_sheet['E7'].number_format == '0.0%'
    assert budget_sheet['A7'].fill.fgColor.rgb.endswith('F4B183')
    assert summary_sheet['A7'].value == 'GRAN TOTAL'
    assert summary_sheet['B7'].value == 100
    assert summary_sheet['C7'].value == 25
    assert summary_sheet['D7'].value == 0.25
