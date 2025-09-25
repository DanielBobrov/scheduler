"""
В этом файле просто вызывается солвер
"""

import time
from minizinc import Instance, Model, Solver
from minizinc.result import Status


def calculate_best_solution(model_path: str,
                            silent: bool = False) -> dict | str:
    highs_solver = Solver.lookup("highs")

    model = Model(model_path)
    instance = Instance(highs_solver, model)

    # Find and print all possible solutions
    # result = instance.solve(all_solutions=True)
    # for i in range(len(result)):
    #     print(result[i, "q"])

    if not silent: 
        print('Start solving')

    start_time = time.time()
    solution = instance.solve()

    if not silent:
        print('Took', round(time.time() - start_time, 2), 'secs')

    # exit()
    # for i in solution["op_going"]:
        # print(i)
    # print("-"*100)
    # for i in solution["op_worker"]:
        # print(i)

    if solution.status not in [Status.OPTIMAL_SOLUTION]:
        return solution.status.name

    return {"op_worker":solution["op_worker"], "day_off": solution["day_off"], 'total_salary': solution['total_salary']}

