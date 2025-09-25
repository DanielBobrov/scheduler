#!/usr/bin/env python3

import argparse
import sys
import pathlib
from dzn_export import convert_tables
from solve import calculate_best_solution
from beauty_export import export_schedule_xlsx
from checker import check_schedule
from pprint import pprint

PROGRAM_NAME = "ScheduleCreator3000"
DESCRIPTION="""
This program can
1) Create schedule based on
    - What work needs to be done (Operations table)
    - Who can do this work (Workers table)
2) Check existing schedule for Russian work standards
"""
DZN_FILE = 'generated.dzn'
MODEL = './v3.mzn'


def main() -> None:
    parser = argparse.ArgumentParser(
        prog=PROGRAM_NAME, 
        description=DESCRIPTION, 
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument('month', type=int)
    parser.add_argument('year', type=int)
    parser.add_argument('schedule',
                        type=pathlib.Path,
                        help="path to xlsx for schedule resulting/checking")

    parser.add_argument('--check-only', help="don't generate schedule",
                        action="store_true")

    parser.add_argument('--prev-month-table', 
                        help="path to xlsx with schedule for previous month")

    parser.add_argument('--operations-table', 
                        help="path to xlsx with operations")
    parser.add_argument('--workers-table',
                        help="path to xlsx with workers")
    parser.add_argument('--assign-table',
                        help="path to xlsx with personal assignments for workers")

    args = parser.parse_args()

    assert(args.month)  # User must provide month
    assert(args.year)   # User must provide year

    if args.check_only:
        check_schedule(
            schedule_xlsx=args.schedule, 
            month=args.month, 
            year=args.year
        )
        sys.exit(0)
        return

    assert(args.operations_table)   # No operations data provided
    assert(args.workers_table)      # No workers data provided

    skills, events, workers, mwm = convert_tables(
            operations_table=args.operations_table, 
            workers_table=args.workers_table,
            resulting_file=DZN_FILE,
            prev_month_table=args.prev_month_table,
            assigned_table=args.assign_table,
            year=args.year,
            month=args.month
            #repeats=3, silent=True
            )
    data = calculate_best_solution(
            model_path=MODEL,
            #silent=True
          )

    if isinstance(data, str):
        print(f"Result status is {data}")
        sys.exit(0)
        return

    data['skills'] = skills
    data["operations"] = events
    data["workers"] = workers
    data['mwm'] = mwm

    export_schedule_xlsx(
            data=data,
            year=args.year, 
            month=args.month, 
            output_file=args.schedule,
            #silent=True
            )

    check_schedule(schedule_xlsx=args.schedule, month=args.month, year=args.year)

if __name__ == "__main__":
    main()
