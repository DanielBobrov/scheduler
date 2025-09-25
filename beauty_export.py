"""
В этом файле код, который экспортирует данные из модели в xlsx формат
"""

import datetime as dt
from typing import LiteralString
from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles.colors import Color
from openpyxl.styles import PatternFill, Side, Border, DEFAULT_FONT, Font, Alignment
from calendar import monthrange

def export_schedule_xlsx(data: dict, year: int, month: int,
                         output_file: str,
                         days_in_month: int | None = None,
                         silent: bool = False) -> None:
    days_offset = dt.datetime(year, month, 1).weekday()
    workers_amount = (len(data['op_worker'][0]) if data['op_worker'] else 0)
    operations_amount = len(data['op_worker'])

    schedule = [[] for _ in range(workers_amount)]
    first_day_week_day = dt.datetime(year=year, month=month, day=1).weekday()

    for op in range(operations_amount):
        for worker in range(workers_amount):
            if data['op_worker'][op][worker]:
                if data['operations'][op].start > days_offset:
                    schedule[worker].append((data['operations'][op].start - days_offset, data['operations'][op].end - days_offset))

    if days_in_month is None:
        days_in_month = monthrange(year, month)[1]

    wb = Workbook()
    ws = wb.active

    assert ws is not None  # Needed for checker, honestly not possible

    top_cells = {
        'A': 'ID сотрудника',
        'B': 'Время начала и окончания работы',
        'C': 'Время перерыва для отдыха и питания',
        'D': 'Сумма'
    }

    for number, cell in enumerate(top_cells.items(), 1):
        cell_letter, cell_text = cell
        ws[cell_letter+'1'] = cell_text
        ws[cell_letter+'1'].font = Font(bold=True)
        ws[cell_letter+'1'].alignment = Alignment(horizontal='center', vertical='center', wrapText=True)

        ws.column_dimensions[cell_letter].width = 98/5 

    for day in range(days_in_month):
        if (first_day_week_day + day) % 7 in [5, 6]:
            ws.cell(row=1, column=len(top_cells)+day + 1).fill = PatternFill(patternType='solid', fgColor=Color('FFC0C0C0'))
        
        ws.column_dimensions[get_column_letter(len(top_cells)+day + 1)].width = 20/5 
        ws.cell(row=1, column=len(top_cells)+day + 1).value = str(day + 1)
        ws.cell(row=1, column=len(top_cells)+day + 1).font = Font(bold=True)
        ws.cell(row=1, column=len(top_cells)+day + 1).alignment = Alignment(horizontal='center', vertical='center', wrapText=True)
        
    thin = Side(border_style="medium", color="000000")
    for row in ws.iter_rows(min_row=1, max_col=days_in_month + len(top_cells), max_row=1+workers_amount):
        for cell in row:
            cell.border = Border(left=thin, right=thin, bottom=thin, top=thin)

    for worker in range(workers_amount):
        number = worker + 2
        total_hours = 0
        ws[f'A{number}'] = data['workers'][worker].name
        ws[f'A{number}'].alignment = Alignment(vertical='center', wrapText=True)
        ws[f'B{number}'] = data['workers'][worker].working_time
        ws[f'B{number}'].alignment = Alignment(horizontal='center', vertical='center')
        ws[f'C{number}'] = data['workers'][worker].break_time
        ws[f'C{number}'].alignment = Alignment(horizontal='center', vertical='center')

        for s in schedule[worker]:
            for day in range(s[0], s[1] + 1):
                hours = data['mwm'][worker][day+days_offset - 1]
                total_hours += hours * (1 + data['day_off'][worker][day + days_offset - 1])
                ws.cell(row=worker + 2, column=len(top_cells) + day).value = str(hours)
                ws.cell(row=worker + 2, column=len(top_cells) + day).alignment = Alignment(horizontal='center', vertical='center')
        
        ws[f'D{number}'] = total_hours * data['workers'][worker].salary

        for day_numb, day_off in enumerate(data['day_off'][worker],1):
            if day_off and day_numb > days_offset:
                ws.cell(row=worker+2, column=len(top_cells) + day_numb - days_offset).fill = PatternFill(patternType='solid', fgColor=Color('FFC0C0C0'))

    if not silent: 
        print('Всего: ', data["total_salary"], 'руб.')

    DEFAULT_FONT.name = "Arial"
    DEFAULT_FONT.size = 9
    wb.save(output_file)

    if not silent: 
        print(f'Done exporting to {output_file}')
