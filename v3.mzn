include "generated.dzn";

% количество дней планирования
int: time;

int: op_count;
int: skills_count;
int: workers_count;


% смещение начала цикла для каждого работника
array[1..workers_count] of var 0..7: shift;

% нужные для операции навыки
array[1..op_count, 1..skills_count] of int: op_skills;
% начало операции
array[1..op_count] of 1..time: op_start::add_to_output;
% конец операции
array[1..op_count] of 1..time: op_end::add_to_output;
% длительность операций
array[1..op_count] of var int: op_len;
% идет ли операция в каждый момент времени
array[0..time, 1..op_count] of var 0..1: op_going;

% навыки работника
array[1..workers_count, 1..skills_count] of 0..1: worker_skills;
% какой работник выполняет операцию
array[1..op_count, 1..workers_count] of var 0..1: op_worker::add_to_output;
% список зарплат для каждого работника
array[1..workers_count] of int: salary;
% определяем расписание выходных для каждого рабочего (1 - выходной, 0 - рабочий)
array[1..workers_count, 1..time] of var 0..1: day_off::add_to_output;
% данные о днях, когда работник должен работать (1 - должен работать, 0 - может не работать)
array[1..time, 1..workers_count] of 0..1: must_work;
% данные о днях, когда работник должен иметь выходной (1 - должен отдыхать, 0 - может работать)
array[1..time, 1..workers_count] of 0..1: must_day_off;
% стандартное количество рабочих часов в день
array[1..workers_count] of int: mean_whpd;
% сколько работник работает в каждый день
array[1..workers_count, 1..time] of int: work_hours_in_day;
% сколько отпускных дней было
int: num_holydays;
% тип расписания: 0 = без шаблона, 1 = шаблон 2/2, 2 = шаблон 5/2
array[1..workers_count] of 1..3: schedule_type;


% идет ли операция
constraint forall(o in 1..op_count) (
%     forall(t in op_start[o]..op_end[o]) (op_going[t,o] = 1)
    forall(t in 1..time) (op_going[t, o] = bool2int(op_start[o] <= t /\ t <= op_end[o]))
);

% операцию точно кто-то выполняет
constraint forall(o in 1..op_count) (
    sum(w in 1..workers_count) (op_worker[o,w]) >= 1
);

% в каждый день работник выполняет не более одной операции
constraint forall(t in 1..time, w in 1..workers_count) (
    sum(o in 1..op_count) (op_going[t, o] * op_worker[o, w]) <= 1
);

% % работник может выполнять операцию только при наличии нужных навыков
constraint forall(o in 1..op_count, w in 1..workers_count) (
    op_worker[o, w] <= max(0, 1 - sum(s in 1..skills_count) (op_skills[o, s] * (1 - worker_skills[w, s])))
);

% набираем компетенции на задачу
constraint forall(o in 1..op_count, s in 1..skills_count) (
    sum(w in 1..workers_count) (op_worker[o, w] * worker_skills[w, s]) >= op_skills[o, s]
);

% работает ли работник в этот день
array[1..workers_count, 1..time] of var 0..1: works;

% Определяем, работает ли работник в день t
constraint forall(w in 1..workers_count, t in 1..time) (
    works[w,t] = bool2int(sum(o in 1..op_count)(op_going[t,o] * op_worker[o,w]) > 0)
);

% Работник должен работать в определенные дни (по must_work)
constraint forall(w in 1..workers_count, t in 1..time) (
    works[w,t] >= must_work[t,w]
);

% Работник должен иметь выходной в определенные дни (по must_day_off)
constraint forall(w in 1..workers_count, t in 1..time) (
    works[w,t] <= 1 - must_day_off[t,w]
);

% Ограничения для шаблона 2/2 с учетом индивидуального смещения
% constraint forall(w in 1..workers_count, t in 1..time where 
%                  schedule_type = 1 /\ 
%                  must_day_off[t,w] = 0 /\ 
%                  ((t + shift[w]) mod 4 = 1 \/ (t + shift[w]) mod 4 = 2)) (
%     works[w,t] = 1
% );

constraint forall(w in 1..workers_count, t in 1..time where 
                 schedule_type[w] = 1 /\ 
                 must_work[t,w] = 0 /\ 
                 ((t + shift[w]) mod 4 = 3 \/ (t + shift[w]) mod 4 = 0)) (
    works[w,t] = 0
);

% Ограничения для шаблона 5/2 с учетом индивидуального смещения
% constraint forall(w in 1..workers_count, t in 1..time where 
%                  schedule_type = 2 /\ 
%                  must_day_off[t,w] = 0 /\ 
%                  ((t + shift[w]) mod 7 >= 1 /\ (t + shift[w]) mod 7 <= 5)) (
%     works[w,t] = 1
% );

constraint forall(w in 1..workers_count, t in 1..time where 
                 schedule_type[w] = 2 /\ 
                 must_work[t,w] = 0 /\ 
                 ((t + shift[w]) mod 7 = 6 \/ (t + shift[w]) mod 7 = 0)) (
    works[w,t] = 0
);

% Если не работает, то даем выходной
constraint forall(w in 1..workers_count, t in 1..time) (
    day_off[w,t] >= (1 - works[w,t])
);

% в каждой календарной неделе должно быть два выходных подряд
constraint forall(w in 1..workers_count, t in 1..time-6 where t mod 7 = 1) (
    sum(i in t..t+5) (day_off[w,i] * day_off[w,i+1]) > 0
);

% работает ли в выходной
array[1..workers_count, 1..time] of var 0..1: works_day_off;

% линеаризация ограничения works_day_off = works[w,t] * day_off[w,t]
constraint forall(w in 1..workers_count, t in 1..time) (
    works_day_off[w,t] <= works[w,t] /\
    works_day_off[w,t] <= day_off[w,t] /\
    works_day_off[w,t] >= works[w,t] + day_off[w,t] - 1
);

array[1..workers_count] of var int: month_hours;
int: mhl;
constraint forall(w in 1..workers_count) (
    month_hours[w] = sum(t in 1..time) (work_hours_in_day[w, t] * works[w, t]) /\
    month_hours[w] <= 176 + mhl - num_holydays*mean_whpd[w] /\
    176 - mhl - num_holydays*mean_whpd[w] <= month_hours[w]
);

% считаем зарплату
var int: total_salary::add_to_output;
constraint total_salary = sum(w in 1..workers_count, t in 1..time) (
    work_hours_in_day[w, t] * salary[w] * (works[w,t] + works_day_off[w,t])
);

% Удалить
% constraint works[2,1] = 0;
% constraint works[2,2] = 0;
% constraint works[2,3] = 1;
% constraint works[2,4] = 1;
% constraint works[2,5] = 1;
% constraint works[2,6] = 1;
% constraint works[2,7] = 1;
% constraint day_off[2,1] = 1;
% constraint day_off[2,2] = 1;
% constraint day_off[2,3] = 0;
% constraint day_off[2,4] = 0;
% constraint day_off[2,5] = 0;
% constraint day_off[2,6] = 0;
% constraint day_off[2,7] = 0;


solve minimize total_salary;

% вывод результатов
output [
    "Work schedule table (Rows: Days, Columns: Workers):\n",
    "Day\t|" ++ concat([ "\tW" ++ show(w) | w in 1..workers_count ]) ++ "\t|dayoff" ++ concat([ "\tW" ++ show(w) | w in 1..workers_count ]) ++ "\n",
    concat([
        show(t) ++ "\t|" ++ 
        concat([ 
            if fix(sum(o in 1..op_count)(op_going[t,o] * op_worker[o,w])) >= 1 then
                "\t" ++ concat([ "Op" ++ show(o) | o in 1..op_count where fix(op_going[t,o] * op_worker[o,w]) = 1 ])
            else
                "\t-"
            endif
            | w in 1..workers_count
        ]) ++ "\t|\t" ++ 
        concat([
            if fix(day_off[w,t] == 1) then "Yes" else "No" endif ++ "\t" 
            | w in 1..workers_count
        ])
         ++ "\n"
        | t in 1..time
    ])
];

% output [
%     "\n\nSkill\t|Need" ++ concat([ "\tOp" ++ show(o) | o in 1..op_count ]) ++ "\t|Have" ++ concat([ "\tOp" ++ show(o) | o in 1..op_count ]) ++ "\n",
%     concat([
%         show(s) ++ "\t|" ++ 
%         concat([
%             "\t" ++ show(op_skills[o, s]) 
%             | o in 1..op_count
%         ]) ++ "\t|" ++
%         concat([
%             "\t" ++ show(sum(w in 1..workers_count) (op_worker[o, w] * worker_skills[w, s]))
%             | o in 1..op_count
%         ])
%          ++ "\n"
%         | s in 1..skills_count
%     ])
% ];

output [    "Total salary cost: " ++ show(total_salary)];