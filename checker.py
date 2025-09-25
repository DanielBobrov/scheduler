"""
В этом файле код, который проверяет готовое расписание на ТК РФ
"""

import datetime as dt
import pandas as pd
from openpyxl import load_workbook
from calendar import monthrange


def better_column_names(col_name: str) -> str:
    col_name = str(col_name)
    col_name = col_name.replace('\n', ' ')
    col_name = col_name.replace('  ', ' ')
    return col_name

def time_conv(s: str):
    ss, sf = s.split('-')
    ssh, ssm = map(int, ss.split(':'))
    sfh, sfm = map(int, sf.split(':'))

    is_night_shift = (22 < ssh or ssh < 6) or (22 < sfh or sfh < 6)

    if sfh < ssh:
        sfh += 24

    return [(sfh - ssh) + (sfm - ssm) / 60, is_night_shift]

def update_week_data(week_data: dict, day: int, row: pd.Series):
    if week_data['week_day'] == 0:
        week_data['week_is_full'] = True
    week_data['week_day'] = (week_data['week_day'] + 1) % 7

    if int(row[f'{day}']):
        week_data['hours_work'] = week_data['hours_work'] + row[f'{day}']

        if not row[f'{day} выходной']:
            week_data['hours_planned_work'] += row['Часов в день']
            h, m = map(int, row['Время начала и окончания работы'].split('-')[0].split(':'))
            week_data['hours_rest'] += h + m / 60

    if row[f'{day} выходной'] or not int(row[f'{day}']):
        week_data['hours_rest'] += 24
        pass

    week_data['rest_series'].append(
        week_data['hours_rest']
            # + (0 if day < 7 else (
            #     24 if row[f'День {day - 6} выходной'] and not row[f'День {day}'] else \
            #         (lambda x: int(x[0]) + (int(x[1]) / 60))(
            #             row['Время начала и окончания  работы'].split('-')[0].split(':')
            #             )
            # ))
            )
    
    if not row[f'{day} выходной'] and int(row[f'{day}']):
        h, m = map(int, row['Время начала и окончания работы'].split('-')[1].split(':'))
        week_data['hours_rest'] = 24 - h - m/60
    
    if day >= 7:
        week_data['hours_work'] -= row[f'{day - 6}']
        if not row[f'{day - 6} выходной']:
            week_data['hours_planned_work'] -= row['Часов в день']
    if day >= 8:
        week_data['rest_series'].pop(0)

    return week_data

def check(year: int, month: int, days_in_month: int, 
          final_data: pd.DataFrame, debug=False):
    first_day_week_number = dt.datetime(year, month, 1).weekday() - 1

    for _, rw in final_data.iterrows():
        week_data = {'hours_rest': 0, 'rest_series': [], 'hours_work': 0, 'hours_planned_work': 0,
                     'week_day': first_day_week_number, 'week_is_full': (first_day_week_number == -1)}
        # Дневной отдых
        assert 0.5 <= rw['Перерыв в часах'] <= 2

        prev_day_work_hours = 0

        daily_rest_hours = rw['Перерыв в часах']
        daily_work_hours = rw['Часов в день'] - daily_rest_hours

        for day in range(1, days_in_month + 1):
            if debug:
                print("DAY", day)
                print(dict(rw))
                print(week_data)
            day_work_hours = int(rw[f'{day}'])

            # Дневное
            ## Сверхурочные
            assert (prev_day_work_hours + day_work_hours 
                    - 2 * daily_work_hours - 2 * daily_rest_hours <= 4)
            # Еще нужно и каждый год проверять до 120

            # Рабочее время и отдых
            ###assert (prev_day_work_hours +  if day_is_working else True)
            week_data = update_week_data(week_data, day, rw)
            prev_day_work_hours = day_work_hours

            if debug:
                print("CH", week_data)

            if week_data['week_day'] == 6 and week_data['week_is_full']:
                # Недельное
                ## Сверхурочные
                assert week_data['hours_work'] - week_data['hours_planned_work'] <= 16

                # Рабочии часы
                assert week_data['hours_planned_work'] <= 48

                ## Отдых
                assert max(week_data['rest_series']) >= 42

def check_schedule(schedule_xlsx: str, month: int, year: int):
    data = pd.read_excel(schedule_xlsx)
    data.rename(columns=better_column_names)
    data.drop(columns=['С графиком работы (сменности) ознакомлен: Подпись, дата'], inplace=True, errors='ignore')
    data.fillna(0.0, inplace=True)

    cols = list(data.columns)

    days_in_month = monthrange(year, month)[1]

    workbook = load_workbook(schedule_xlsx)

    worksheet = workbook.active

    def col_increase(col: str, index: int | None = None):
        if index is None:
            index = len(col) - 1

        if index == -1:
            return 'A' + col

        if col[index] == 'Z':
            col = col[:index] + 'A' + col[index+1:]
            col = col_increase(col, index - 1)
        else:
            col = col[:index] + chr(ord(col[index]) + 1) + col[index+1:]

        return col

    all_holiday = []
    for row in range(2, 2 + len(data)):
        col = chr(ord('A') + len(cols) - days_in_month)

        row_holiday = []
        for _ in range(len(cols)):
            cell = worksheet[f'{col}{row}']

            row_holiday.append(cell.fill.start_color.rgb != '00000000')

            col = col_increase(col)
        all_holiday.append(row_holiday)

    holidays_df = pd.DataFrame(all_holiday, columns=[f'{day + 1} выходной' for day in range(len(cols))])

    work_time_data = pd.DataFrame(map(
        time_conv, 
        data['Время начала и окончания работы']), 
        columns=['Часов в день', 'Ночная смена'])

    break_time_data = pd.DataFrame(map(
        lambda x: time_conv(x)[0], 
        data['Время перерыва для отдыха и питания']), 
        columns=['Перерыв в часах'])

    final_data = pd.concat([data, holidays_df, work_time_data, break_time_data], axis=1)

    print("Checking")
    check(2024, 7, days_in_month, final_data, debug=False)
