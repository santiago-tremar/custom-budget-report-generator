import pandas as pd


def excel_styler(dataframe, save_path, summary_dataframe=None, *, report_period):
    from openpyxl import load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    if 'Cuenta' not in dataframe.columns:
        raise ValueError("The dataframe must contain a 'Cuenta' column.")

    try:
        report_month, report_year = report_period.rsplit(maxsplit=1)
    except ValueError as error:
        raise ValueError("The report period must contain a month and year.") from error

    money_columns = [
        'PRESUPUESTO ANUAL',
        'PRESUPUESTO MENSUAL',
        'EJERCIDO EN EL MES',
        'VARIACION',
        'EJER ACUM AL PERIODO',
        'POR EJERCER',
    ]
    with pd.ExcelWriter(save_path, engine='openpyxl') as writer:
        dataframe.to_excel(writer, sheet_name='Presupuesto anual', index=False)
        if summary_dataframe is not None:
            summary_dataframe.to_excel(writer, sheet_name='Resumen Ejecutivo', index=False)

    workbook = load_workbook(save_path)
    worksheet_dataframes = [dataframe]
    if summary_dataframe is not None:
        worksheet_dataframes.append(summary_dataframe)

    header_font = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
    header_fill = PatternFill(fill_type='solid', fgColor='1F4E78')
    regular_font = Font(name='Calibri', size=11)
    title_font = Font(name='Calibri', size=13, bold=True, color='000000')
    italic_title_font = Font(
        name='Calibri',
        size=13,
        bold=True,
        italic=True,
        color='000000',
    )
    title_fill = PatternFill(fill_type='solid', fgColor='B7B0A1')
    highlighted_font = Font(
        name='Calibri',
        size=13,
        bold=True,
        italic=True,
        color='000000',
    )
    highlighted_fill = PatternFill(fill_type='solid', fgColor='FFFF00')
    grand_total_fill = PatternFill(fill_type='solid', fgColor='F4B183')
    centered = Alignment(horizontal='center')

    for worksheet, worksheet_dataframe in zip(workbook.worksheets, worksheet_dataframes):
        column_count = worksheet.max_column
        worksheet.insert_rows(1, 3)
        titles = (
            'COLONOS LOMAS DEL VALLE PRIMERA SECCION AC',
            f'COMPARATIVO DEL PRESUPUESTO {report_year}',
            f'AL MES DE {report_month.upper()}',
        )
        for row, title in enumerate(titles, start=1):
            worksheet.merge_cells(
                start_row=row,
                start_column=1,
                end_row=row,
                end_column=column_count,
            )
            for column in range(1, column_count + 1):
                cell = worksheet.cell(row=row, column=column)
                cell.fill = title_fill
                cell.alignment = centered
            worksheet.cell(row=row, column=1).value = title
            worksheet.cell(row=row, column=1).font = (
                italic_title_font if row == 1 else title_font
            )

        worksheet.freeze_panes = 'A5'
        header_row = 4
        column_positions = {
            cell.value: cell.column
            for cell in worksheet[header_row]
        }
        for cell in worksheet[header_row]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = centered

        for column in money_columns:
            if column in column_positions:
                column_index = column_positions[column]
                for row in range(5, worksheet.max_row + 1):
                    worksheet.cell(row=row, column=column_index).number_format = '$#,##0.00'

        for column in ('% EJERCIDO', '% VARIACION'):
            if column in column_positions:
                column_index = column_positions[column]
                for row in range(5, worksheet.max_row + 1):
                    worksheet.cell(row=row, column=column_index).number_format = '0.0%'

        key_column = 'Cuenta' if 'Cuenta' in column_positions else 'CONCEPTO DEL GASTO'
        key_column_index = column_positions.get(key_column)
        for row in range(5, worksheet.max_row + 1):
            key_value = (
                worksheet.cell(row=row, column=key_column_index).value
                if key_column_index is not None
                else None
            )
            key = '' if key_value is None else str(key_value).strip()
            if key_column == 'Cuenta':
                highlight_row = not key or key.endswith('000-000')
            else:
                highlight_row = key in ('SUBTOTAL OPERATIVO', 'GRAN TOTAL')

            for column in range(1, worksheet.max_column + 1):
                cell = worksheet.cell(row=row, column=column)
                cell.font = highlighted_font if highlight_row else regular_font
                if highlight_row:
                    cell.fill = highlighted_fill

        if 'Cuenta' in column_positions:
            account_codes = worksheet_dataframe['Cuenta'].fillna('').astype(str).str.strip()
            detail_rows = worksheet_dataframe.loc[
                account_codes.ne('') & ~account_codes.str.endswith('000-000')
            ]
        else:
            concepts = (
                worksheet_dataframe['CONCEPTO DEL GASTO']
                .fillna('')
                .astype(str)
                .str.strip()
            )
            detail_rows = worksheet_dataframe.loc[
                concepts.str.upper().ne('SUBTOTAL OPERATIVO')
            ]

        numeric_columns = [
            column
            for column in worksheet_dataframe.select_dtypes(include='number').columns
            if not column.startswith('%')
        ]
        grand_totals = detail_rows[numeric_columns].sum()
        totals_row = worksheet.max_row + 1
        for column_name, column_index in column_positions.items():
            if column_name in grand_totals:
                cell = worksheet.cell(
                    row=totals_row,
                    column=column_index,
                    value=grand_totals[column_name],
                )
                if column_name in money_columns:
                    cell.number_format = '$#,##0.00'
                elif column_name in ('% EJERCIDO', '% VARIACION'):
                    cell.number_format = '0.0%'

        label_column = column_positions.get('CONCEPTO DEL GASTO', 1)
        worksheet.cell(row=totals_row, column=label_column, value='GRAN TOTAL')
        for percentage_column in ('% EJERCIDO', '% VARIACION'):
            if percentage_column in column_positions:
                percentage_cell = worksheet.cell(
                    row=totals_row,
                    column=column_positions[percentage_column],
                )
                percentage_cell.number_format = '0.0%'
                budget = grand_totals.get('PRESUPUESTO ANUAL')
                exercised = grand_totals.get('EJER ACUM AL PERIODO')
                if pd.notna(budget) and budget != 0:
                    percentage_cell.value = exercised / budget
        for column in range(1, worksheet.max_column + 1):
            cell = worksheet.cell(row=totals_row, column=column)
            cell.font = highlighted_font
            cell.fill = (
                grand_total_fill
                if worksheet.title == 'Presupuesto anual'
                else highlighted_fill
            )

        for column_cells in worksheet.iter_cols(
            min_row=header_row,
            max_row=worksheet.max_row,
        ):
            column_letter = column_cells[0].column_letter
            max_length = max(
                (
                    len(str(cell.value))
                    for cell in column_cells
                    if cell.value is not None
                ),
                default=0,
            )
            worksheet.column_dimensions[column_letter].width = max_length + 2

    workbook.save(save_path)
