"""
В этом файле код для преобразования входных данных в dzn
"""

import datetime as dt
import pandas as pd
from calendar import monthrange
import dataclasses

@dataclasses.dataclass
class Worker:
    name: str
    salary: int
    skills: list[int]
    working_time: str | None
    break_time: str | None
    schedule_type: int

    @property
    def daily_working_time(self) -> int | None:
        """
        Returns None only if one of time fields is None.
        """
        if self.working_time is None or self.break_time is None:
            return None

        ss, sf = self.working_time.split('-')
        ssh, ssm = map(int, ss.split(':'))
        sfh, sfm = map(int, sf.split(':'))

        time = sfh + sfm // 60 - (ssh + ssm // 60)

        ss, sf = self.break_time.split('-')
        ssh, ssm = map(int, ss.split(':'))
        sfh, sfm = map(int, sf.split(':'))

        time -= sfh + sfm // 60 - (ssh + ssm // 60)

        return int(time)

@dataclasses.dataclass 
class Event:
    name: str
    start: int
    end: int
    req: list[int]


EVENTS_START_COL = 'Дата начала'
EVENTS_END_COL = 'Дата окончания'
EVENTS_NAME_COL = 'Мероприятие'

EVENTS_COL_TRIGGER = EVENTS_NAME_COL

NEEDS_DATE_COL = 'Дата'

WORKERS_NAME_COL = 'ID сотрудника'
WORKERS_SALARY_COL = 'Зарплата'
WORKERS_WORKING_TIME_COL = 'Время начала и окончания работы'
WORKERS_BREAK_TIME_COL = 'Время перерыва для отдыха и питания'
WORKERS_SCHEDULE_COL = 'Тип расписания'
WORKERS_SCHEDULE_DEFAULT = 'Свободное'
WORKERS_SCHEDULE_TYPE = {
    'Свободное': 3,
    '5/2': 2,
    '2/2': 1
}

NECESSARITY_ROW = 'Исключительность'

def better_column_names(col_name: str) -> str:
    col_name = str(col_name)
    col_name = col_name.replace('\n', ' ')
    col_name = col_name.replace('  ', ' ')
    return col_name

def parse_prev_month(month_table: str, workers: list[Worker], postfix_days: int, year: int, month: int):
    if month_table is None:
        return {}, {}

    days_in_month = monthrange(year, month)[1]
    month_df = pd.read_excel(month_table).rename(columns=better_column_names)
    month_df.fillna(0.0, inplace=True)
    
    must_work = {}
    must_day_off = {}

    for w_ind, worker in enumerate(workers):
        worker_row_ind = month_df.index[month_df[WORKERS_NAME_COL].astype(str) == worker.name].tolist()

        if not worker_row_ind:
            continue

        worker_row_ind = worker_row_ind[0]

        for _day in range(postfix_days):
            day = days_in_month - postfix_days + _day + 1

            #print(month_df.at[worker_row_ind, str(day)])
            if month_df.at[worker_row_ind, str(day)]:
                # must work month_df.at[worker_row_ind, str(day)] hours
                must_work[w_ind] = must_work.get(w_ind, []) + [(_day + 1, month_df.at[worker_row_ind, str(day)])]
            else:
                must_day_off[w_ind] = must_day_off.get(w_ind, []) + [_day + 1]

    return must_work, must_day_off

def parse_musts(month_table: str, workers: list[Worker], days_shift: int, year: int, month: int):
    if month_table is None:
        return {}, {}

    days_in_month = monthrange(year, month)[1]
    month_df = pd.read_excel(month_table).rename(columns=better_column_names)
    
    must_work = {}
    must_day_off = {}

    for w_ind, worker in enumerate(workers):
        worker_row_ind = month_df.index[month_df[WORKERS_NAME_COL].astype(str) == worker.name].tolist()

        if not worker_row_ind:
            continue

        worker_row_ind = worker_row_ind[0]

        for day in range(1, days_in_month + 1):
            #print(month_df.at[worker_row_ind, str(day)])
            if month_df.at[worker_row_ind, str(day)] == 0:
                must_day_off[w_ind] = must_day_off.get(w_ind, []) + [day + days_shift]
            elif month_df.at[worker_row_ind, str(day)] > 0:
                # must work $month_df.at[worker_row_ind, str(day)]$ hours
                must_work[w_ind] = must_work.get(w_ind, []) + [(day + days_shift, month_df.at[worker_row_ind, str(day)])]

    return must_work, must_day_off

def parse_events(events_df: pd.DataFrame, skills: list[str], repeats: int, day_shift: int = 0) -> list[Event]:
    events = []
    for j in events_df.to_dict('records'):
        j_start = (dt.datetime.strptime(j[EVENTS_START_COL], '%d.%m.%Y') if isinstance(j[EVENTS_START_COL], str) else j[EVENTS_START_COL]).day + day_shift
        j_end = (dt.datetime.strptime(j[EVENTS_END_COL], '%d.%m.%Y') if isinstance(j[EVENTS_END_COL], str) else j[EVENTS_END_COL]).day + day_shift

        events.append(Event(
            name=j[EVENTS_NAME_COL],
            start=j_start,
            end=j_end,
            req=[j.get(skill, 0) for skill in skills]
            ))

    for repeat in range(1, repeats):  
        for i in range(len(events)):
            e = events[i]
            e.name = f"{e.name} (Копия {repeat})"
            e.start += 14 * repeat
            e.end += 14 * repeat
            events.append(e)

    return events

def parse_workers(workers_df: pd.DataFrame, skills: list[str]) -> list[Worker]:
    workers = []
    for j in workers_df.to_dict('records'):
        workers.append(Worker(
            name=str(j[WORKERS_NAME_COL]),
            salary=int(j[WORKERS_SALARY_COL]),
            skills=[j.get(skill, 0) for skill in skills],
            working_time=j[WORKERS_WORKING_TIME_COL],
            break_time=j[WORKERS_BREAK_TIME_COL],
            schedule_type=WORKERS_SCHEDULE_TYPE[j.get(WORKERS_SCHEDULE_COL, WORKERS_SCHEDULE_DEFAULT)]
            ),)

    return workers

def parse_needs(needs_df: pd.DataFrame, skills: list[str], repeats: int = 1, day_shift: int = 0) -> list[Event]:
    events = []
    for i, j in enumerate(needs_df.to_dict('records'), 1):
        j_start = (dt.datetime.strptime(j[NEEDS_DATE_COL], '%d.%m.%Y') if isinstance(j[NEEDS_DATE_COL], str) else j[NEEDS_DATE_COL]).day + day_shift
        j_end = j_start

        events.append(Event(
            name=f'День {i}',
            start=j_start,
            end=j_end,
            req=[j.get(skill, 0) for skill in skills]
            ))

    return events

def handle_necessary_skills(events: list[Event], skill_necessary: list[int]) -> list[Event]:
    result = []
    skills_count = len(skill_necessary)

    for i in range(skills_count):
        if not skill_necessary[i]:
            continue
        for event in events:
            if event.req[i]:
                event1 = dataclasses.replace(event)
                event1.req = [0] * skills_count
                event1.req[i] = event.req[i]
                event.req[i] = 0

                result.append(event1)
    
    for event in events:
        result.append(event)

    return result

def convert_tables(operations_table: str, workers_table: str,
                   prev_month_table: str, assigned_table: str,
                   resulting_file: str, year: int, month: int,
                   mhl: int = 100, num_holidays: int = 10,
                   repeats: None | int = None, silent: bool = False) -> tuple[list[str], list[Event], list[Worker], list]:
    """Convert tables for zinc
    
    INFO: repeats arguments is for DEBUG ONLY

    Function returns three lists that will be useful in exporting
    """
    first_day_week_number = dt.datetime(year, month, 1).weekday()
    days_in_month = monthrange(year, month)[1]

    prev_year = year
    prev_month = month - 1
    
    if not month:
        year -= 1
        month = 12
    
    if repeats is None:
        repeats = 1

    # Parse tables for current month
    tasks_df = pd.read_excel(operations_table).rename(better_column_names, axis='columns').dropna()

    # Extract skills names
    skills = list(tasks_df.columns)
    for pos_col in [EVENTS_START_COL, EVENTS_END_COL, EVENTS_NAME_COL, NEEDS_DATE_COL]:
        try: skills.remove(pos_col)
        except: pass

    # Parse workers info
    workers_df = pd.read_excel(workers_table)

    # Skills are moved and nulled
    skills_rename = {}
    for i, j in enumerate(workers_df.iloc[0]):
        if isinstance(j, str):
            skills_rename[workers_df.columns[i]] = j

    workers_df.rename(columns=skills_rename, inplace=True)
    workers_df.rename(better_column_names, axis='columns', inplace=True)

    # Also try to find row which describes skills necessarity
    skills_necessarity = None
    necesarity_row_ind = workers_df.index[workers_df[WORKERS_NAME_COL] == NECESSARITY_ROW].tolist()
    if necesarity_row_ind:
        necesarity = workers_df.iloc[necesarity_row_ind[0]]
        skills_necessarity = [necesarity[skill] for skill in skills]

    workers_df.dropna(inplace=True)

    # Convert events to dataclasses
    if EVENTS_COL_TRIGGER in tasks_df.columns:
        events = parse_events(
            events_df=tasks_df,
            skills=skills, 
            repeats=repeats,
            day_shift=first_day_week_number,
        )
    else:
        events = parse_needs(
            needs_df=tasks_df,
            skills=skills,
            repeats=repeats,
            day_shift=first_day_week_number,
        )

    # Convert workers to dataclasses
    workers = parse_workers(
        workers_df=workers_df,
        skills=skills,
    )

    # If some of our skills require person to disable his over skills, 
    # then we should split events which contain these skills into multiple events
    if skills_necessarity is not None:
        events = handle_necessary_skills(events=events, skill_necessary=skills_necessarity)

    # Parse previouse month schedule for our workers
    prev_month_musts_work, prev_month_musts_off = parse_prev_month(
        month_table=prev_month_table, 
        workers=workers,
        postfix_days=first_day_week_number,
        year=prev_year,
        month=prev_month
    )
    
    # Parse table for current month that defines if some of workers 
    # MUST work at this day or take this day off
    cur_month_musts_work, cur_month_musts_off = parse_musts(
        month_table=assigned_table,
        workers=workers,
        days_shift=first_day_week_number,
        year=year,
        month=month,
    )

    must_work, must_day_off = {}, {}

    for worker_idx in range(len(workers)):
        must_work[worker_idx] = prev_month_musts_work.get(worker_idx, []) + cur_month_musts_work.get(worker_idx, [])
        must_day_off[worker_idx] = prev_month_musts_off.get(worker_idx, []) + cur_month_musts_off.get(worker_idx, [])
    
    # Convertion from dicts to final zinc formats
    op_count = len(events)  # Total number of operations
    n = days_in_month + first_day_week_number

    op_start_list = [e.start for e in events]
    op_end_list = [e.end for e in events]

    op_skills_matrix = [e.req for e in events]

    skills_count = len(skills)
    workers_count = len(workers)
    salary = [w.salary for w in workers]
    worker_skills_matrix = [w.skills for w in workers]

    must_work_matrix = [[0 for _ in range(workers_count)] for _ in range(n)]
    work_hours_matrix = [[w.daily_working_time for _ in range(n)] for w in workers]
    for worker_idx, days in must_work.items():
        for day, hours in days:
            must_work_matrix[day-1][worker_idx] = 1
            work_hours_matrix[worker_idx][day-1] = int(hours)
    
    must_day_off_matrix = [[0 for _ in range(workers_count)] for _ in range(n)]
    for worker_idx, days in must_day_off.items():
        for day in days:
            if 1 <= day <= n:
                must_day_off_matrix[day-1][worker_idx] = 1

    mean_whpd = [str(w.daily_working_time) for w in workers]

    lines = []
    lines.append(f"time = {n};")
    lines.append("")
    lines.append(f"num_holydays = {num_holidays};")
    lines.append("")
    lines.append(f"mhl = {mhl};")
    lines.append("")
    schedule_type_str = ", ".join(str(w.schedule_type) for w in workers)
    lines.append(f"schedule_type = [{schedule_type_str}];")
    lines.append("")
    lines.append(f"op_count = {op_count};")
    lines.append(f"skills_count = {skills_count};")
    lines.append(f"workers_count = {workers_count};")
    lines.append("")
    salary_str = ", ".join(str(x) for x in salary)
    lines.append(f"salary = [{salary_str}];")
    mean_whpd_str = ", ".join(str(x) for x in mean_whpd)
    lines.append(f"mean_whpd = [{mean_whpd_str}];")
    lines.append("")
    lines.append("worker_skills = array2d(1..workers_count, 1..skills_count, [")
    for row in worker_skills_matrix:
        lines.append("   " + ", ".join(str(x) for x in row) + ",")
    lines[-1] = lines[-1].rstrip(",")
    lines.append("]);")
    lines.append("")
    op_start_str = ", ".join(str(x) for x in op_start_list)
    lines.append(f"op_start = [{op_start_str}];")
    op_end_str = ", ".join(str(x) for x in op_end_list)
    lines.append(f"op_end =   [{op_end_str}];")
    lines.append("")
    lines.append("op_skills = array2d(1..op_count, 1..skills_count, [")
    for row in op_skills_matrix:
        lines.append("    " + ", ".join(str(x) for x in row) + ",")
    lines[-1] = lines[-1].rstrip(",")
    lines.append("]);")

    lines.append("")
    lines.append("must_work = array2d(1..time, 1..workers_count, [")
    for row in must_work_matrix:
        lines.append("    " + ", ".join(str(x) for x in row) + ",")
    lines[-1] = lines[-1].rstrip(",")
    lines.append("]);")
    
    lines.append("")
    lines.append("must_day_off = array2d(1..time, 1..workers_count, [")
    for row in must_day_off_matrix:
        lines.append("    " + ", ".join(str(x) for x in row) + ",")
    lines[-1] = lines[-1].rstrip(",")
    lines.append("]);")

    lines.append("")
    lines.append("work_hours_in_day = array2d(1..workers_count, 1..time, [")
    for row in work_hours_matrix:
        lines.append("    " + ", ".join(str(x) for x in row) + ",")
    lines[-1] = lines[-1].rstrip(",")
    lines.append("]);")

    content = "\n".join(lines)

    with open(resulting_file, "w") as f:
        f.write(content)

    if not silent: 
        print("DZN-файл generated.dzn успешно создан.")

    return skills, events, workers, work_hours_matrix
