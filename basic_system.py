"""
Базовый класс системы для lifelong MAPF.
Управляет агентами, задачами и симуляцией.
"""

from typing import List, Tuple, Optional

try:
    from .graph import State, Path, BasicGraph
except ImportError:
    from graph import State, Path, BasicGraph

try:
    from .mapf_solver import MAPFSolver
except ImportError:
    from mapf_solver import MAPFSolver


class BasicSystem:
    """Базовый класс системы для lifelong MAPF."""
    
    def __init__(self, graph: BasicGraph, solver: MAPFSolver):
        """
        Инициализирует систему.
        
        Args:
            graph: Граф карты
            solver: MAPF решатель
        """
        self.graph = graph
        self.solver = solver
        
        # ► Управление желаемым поведением назначения и удерживания целей
        self.hold_endpoints: bool = False # Если True — агент должен оставаться на цели после достижения

        self.use_dummy_paths: bool = False # Если True — позволяет solver возвращать "фиктивные" пути (агент стоит на месте),
        # если реальное решение построить не удалось.

        self.time_limit: int = 60 # Лимит времени для одного вызова solver.run()

        # Параметры логирования/отладки
        self.screen: int = 1  # 0 — ничего; 1 — важное; 2 — полный лог
        self.log: bool = False  # Флаг записи отладочного лога (не используется)

        # Параметры системы
        self.num_of_drives: int = 0  # Количество агентов в симуляции
        self.seed: int = 0  # Сид для генерации случайных задач

        self.simulation_window: int = 5 # Количество шагов симуляции между вызовами solver.


        self.simulation_time: int = 5000
        # Общее время симуляции в тактах.

        # ► Параметры модели движения
        self.consider_rotation: bool = False
        # True → учитывается ориентация робота и повороты
        # False → движение в 4 направления без ориентации

        self.k_robust: int = 0
        # Параметр "k-robust safety" (не используется в текущей реализации)

        # ► Текущее состояние агентов
        self.starts: List[State] = []
        # Текущие стартовые состояния (обновляются каждый цикл)

        self.goal_locations: List[List[Tuple[int, int]]] = [] # Очереди целей для каждого агента [(node, release_time), ...]

        self.timestep: int = 0 # Глобальный временной шаг симуляции

        #Пути и завершённые задачи
        self.paths: List[Path] = [] # Все пути каждого агента (история по времени)

        self.finished_tasks: List[List[Tuple[int, int]]] = [] # Список завершённых задач для каждого агента: (location, finish_time)

        # ► Статистика
        self.num_of_tasks: int = 0 # Общее количество выполненных задач (важная метрика для Lifelong MAPF)

        self.outfile: str = ""  # Папка для сохранения результатов симуляции

        # Служебная папка
        self.new_agents: List[int] = []# Список агентов, которым были назначены новые задачи на текущем шаге
    




    def initialize(self):
        """Инициализирует систему: стартовые позиции и начальные задачи."""
        self.initialize_solvers()
        

        self.starts = [State(-1, 0, -1) for _ in range(self.num_of_drives)]
        self.goal_locations = [[] for _ in range(self.num_of_drives)]
        self.paths = [[] for _ in range(self.num_of_drives)]
        self.finished_tasks = [[] for _ in range(self.num_of_drives)]
        
        self.timestep = 0
        self.num_of_tasks = 0
        
        # Инициализация стартовых позиций и задач
        self.initialize_start_locations()
        self.initialize_goal_locations()
    
    def initialize_solvers(self):
        """Инициализирует решатели (пока пустая функция для совместимости)."""
        pass
    
    def initialize_start_locations(self):
        """
        Инициализирует стартовые позиции агентов.
        Должен быть переопределен в наследниках.
        """
        raise NotImplementedError("Должен быть реализован в наследнике")
    
    def initialize_goal_locations(self):
        """
        Инициализирует начальные цели агентов.
        Должен быть переопределен в наследниках.
        """
        raise NotImplementedError("Должен быть реализован в наследнике")
    
    def update_start_locations(self):
        """Обновляет стартовые позиции на основе текущих позиций агентов."""
        for k in range(self.num_of_drives):
            if self.timestep < len(self.paths[k]):
                current_state = self.paths[k][self.timestep]
                self.starts[k] = State(
                    current_state.location, 
                    0, 
                    current_state.orientation
                )
    
    def update_goal_locations(self):
        """
        Обновляет цели агентов (генерирует новые задачи).
        Должен быть переопределен в наследниках.
        """
        raise NotImplementedError("Должен быть реализован в наследнике")
    
    def update_paths(self, mapf_paths: List[Path], max_timestep: Optional[int] = None):
        """
        Обновляет пути агентов на основе решения MAPF.
        
        Args:
            mapf_paths: Пути от MAPF решателя
            max_timestep: Максимальный временной шаг для обновления
        """
        if max_timestep is None:
            max_timestep = float('inf')
        
        for k in range(self.num_of_drives):
            if k < len(mapf_paths):
                length = min(max_timestep, len(mapf_paths[k]))
                # Обрезаем путь до текущего timestep
                self.paths[k] = self.paths[k][:self.timestep]
                # Добавляем новые пути
                for t in range(length):
                    state = mapf_paths[k][t]
                    new_state = State(state.location, self.timestep + t, state.orientation)
                    self.paths[k].append(new_state)
    
    def move(self) -> List[Tuple[int, int, int]]:
        """
        Перемещает агентов на simulation_window шагов.
        
        Returns:
            Список завершенных задач: [(agent_id, location, timestep), ...]
        """
        start_timestep = self.timestep
        end_timestep = self.timestep + self.simulation_window
        
        finished_tasks = []
        
        # Убеждаемся, что пути достаточно длинные
        for k in range(self.num_of_drives):
            while len(self.paths[k]) <= end_timestep:
                if self.paths[k]:
                    final_state = self.paths[k][-1]
                    next_state = State(
                        final_state.location,
                        len(self.paths[k]),
                        final_state.orientation
                    )
                    self.paths[k].append(next_state)
                else:
                    # Если пути нет, создаем начальное состояние
                    self.paths[k].append(State(-1, len(self.paths[k]), -1))
        
        # Обрабатываем движение и завершение задач
        for t in range(start_timestep, end_timestep + 1):
            for k in range(self.num_of_drives):
                if t < len(self.paths[k]):
                    curr = self.paths[k][t]
                    
                    # Проверяем завершение задачи
                    if (self.goal_locations[k] and 
                        curr.location == self.goal_locations[k][0][0] and
                        curr.timestep >= self.goal_locations[k][0][1]):
                        # Задача завершена
                        finished_tasks.append((k, curr.location, t))
                        self.goal_locations[k].pop(0)  # Удаляем завершенную цель
        
        return finished_tasks
    
    def solve(self):
        """Вызывает MAPF решатель для текущего состояния."""
        self.solver.clear()
        success = self.solver.run(self.starts, self.goal_locations, self.time_limit)
        
        if success:
            self.update_paths(self.solver.solution, self.planning_window)
        else:
            if self.screen > 0:
                print(f"Предупреждение: MAPF решатель не нашел решение на шаге {self.timestep}")
    
    def congested(self) -> bool:
        """
        Проверяет, не застряли ли агенты (более половины не двигаются).
        
        Returns:
            True если система перегружена
        """
        if self.simulation_window <= 1:
            return False
        
        wait_agents = 0
        for path in self.paths:
            if self.timestep < len(path):
                t = 0
                start_loc = path[self.timestep].location
                start_orient = path[self.timestep].orientation
                
                # Проверяем, не стоит ли агент на месте
                while (self.timestep + t < len(path) and 
                       t < self.simulation_window and
                       path[self.timestep + t].location == start_loc and
                       path[self.timestep + t].orientation == start_orient):
                    t += 1
                
                if t == self.simulation_window:
                    wait_agents += 1
        
        return wait_agents > self.num_of_drives / 2
    
    def check_collisions(self, input_paths: List[Path]) -> bool:
        """
        Проверяет пути на коллизии.
        
        Args:
            input_paths: Пути для проверки
        
        Returns:
            True если есть коллизии, False иначе
        """
        for a1 in range(len(input_paths)):
            for a2 in range(a1 + 1, len(input_paths)):
                min_length = min(len(input_paths[a1]), len(input_paths[a2]))
                
                for t in range(min_length):
                    loc1 = input_paths[a1][t].location
                    loc2 = input_paths[a2][t].location
                    
                    # Вершинная коллизия
                    if loc1 == loc2:
                        return True
                    
                    # Реберная коллизия (swap conflict)
                    if t < min_length - 1:
                        if (loc1 == input_paths[a2][t + 1].location and
                            loc2 == input_paths[a1][t + 1].location):
                            return True
        
        return False
    
    def simulate(self, simulation_time: Optional[int] = None):
        """
        Запускает симуляцию lifelong MAPF.
        
        Args:
            simulation_time: Время симуляции (если None, используется self.simulation_time)
        """
        if simulation_time is not None:
            self.simulation_time = simulation_time
        
        if self.screen > 0:
            print(f"*** Симуляция {self.seed} ***")
        
        self.initialize()
        
        for self.timestep in range(0, self.simulation_time, self.simulation_window):
            if self.screen > 0:
                print(f"Временной шаг {self.timestep}")
            
            # Обновляем стартовые позиции
            self.update_start_locations()
            
            # Обновляем цели (генерируем новые задачи)
            self.update_goal_locations()
            
            # Решаем MAPF задачу
            self.solve()
            
            # Перемещаем агентов
            new_finished_tasks = self.move()
            
            if self.screen > 0:
                print(f"Завершено задач: {len(new_finished_tasks)}")
            
            # Обновляем статистику
            for agent_id, location, finish_time in new_finished_tasks:
                self.finished_tasks[agent_id].append((location, finish_time))
                self.num_of_tasks += 1
            
            # Проверяем на перегрузку
            if self.congested():
                if self.screen > 0:
                    print("***** Слишком много пробок *****")
                break
        
        # Финальное обновление позиций
        self.update_start_locations()
        
        if self.screen > 0:
            print("\nГотово!")
            self.print_metrics()
            self.save_results()
    
    def get_makespan(self) -> int:
        """
        Вычисляет makespan - максимальное время завершения всех задач.
        
        Returns:
            Makespan в временных шагах
        """
        if not self.paths:
            return 0
        
        # Находим максимальную длину пути
        max_length = max(len(path) for path in self.paths) if self.paths else 0
        
        # Ищем последний временной шаг, когда все агенты завершили свои задачи
        makespan = 0
        for k in range(self.num_of_drives):
            if k < len(self.finished_tasks) and self.finished_tasks[k]:
                # Время завершения последней задачи агента
                last_task_time = self.finished_tasks[k][-1][1]
                makespan = max(makespan, last_task_time)
        
        return makespan
    
    def get_flowtime(self) -> int:
        """
        Вычисляет flowtime - сумму времен завершения всех задач.
        
        Returns:
            Flowtime в временных шагах
        """
        flowtime = 0
        
        for k in range(self.num_of_drives):
            if k < len(self.finished_tasks):
                for location, finish_time in self.finished_tasks[k]:
                    flowtime += finish_time
        
        return flowtime
    
    def get_solution_cost(self) -> float:
        """
        Вычисляет стоимость решения - сумму длин всех путей.
        
        Returns:
            Стоимость решения
        """
        if hasattr(self.solver, 'solution_cost'):
            return self.solver.solution_cost
        
        # Вычисляем вручную
        total_cost = 0
        for path in self.paths:
            if path:
                for i in range(len(path) - 1):
                    from_loc = path[i].location
                    to_loc = path[i + 1].location
                    weight = self.graph.get_weight(from_loc, to_loc)
                    if weight < float('inf'):
                        total_cost += weight
        
        return total_cost
    
    def print_metrics(self):
        """Выводит метрики бенчмарка."""
        print("\n" + "=" * 50)
        print("МЕТРИКИ БЕНЧМАРКА")
        print("=" * 50)
        print(f"Общее время работы:     {self.solver.runtime:.3f} секунд")
        print(f"Makespan:                {self.get_makespan()} временных шагов")
        print(f"Flowtime:                 {self.get_flowtime()} временных шагов")
        print(f"Стоимость решения:       {self.get_solution_cost():.2f}")
        print(f"Средняя длина пути:      {self.solver.avg_path_length:.2f}")
        print(f"Завершено задач:         {self.num_of_tasks}")
        print(f"Количество агентов:      {self.num_of_drives}")
        print(f"Временной шаг:           {self.timestep}")
        
        # Проверка валидности решения
        if hasattr(self.solver, 'validate_solution'):
            is_valid = self.solver.validate_solution()
            print(f"Решение валидно:         {'Да' if is_valid else 'Нет (есть коллизии)'}")
        
        print("=" * 50)
    
    def save_results(self):
        """Сохраняет результаты симуляции."""
        if not self.outfile:
            return
        
        import os
        os.makedirs(self.outfile, exist_ok=True)
        
        # Сохраняем конфигурацию
        config_file = os.path.join(self.outfile, "config.txt")
        with open(config_file, 'w', encoding='utf-8') as f:
            f.write(f"карта: {self.graph.map_name}\n")
            f.write(f"#агентов: {self.num_of_drives}\n")
            f.write(f"seed: {self.seed}\n")
            f.write(f"решатель: {self.solver.get_name()}\n")
            f.write(f"лимит_времени: {self.time_limit}\n")
            f.write(f"окно_симуляции: {self.simulation_window}\n")
            f.write(f"окно_планирования: {self.planning_window}\n")
            f.write(f"время_симуляции: {self.simulation_time}\n")
            f.write(f"robust: {self.k_robust}\n")
            f.write(f"поворот: {self.consider_rotation}\n")
        
        # Сохраняем задачи
        tasks_file = os.path.join(self.outfile, "tasks.txt")
        with open(tasks_file, 'w', encoding='utf-8') as f:
            f.write(f"{self.num_of_drives}\n")
            for k in range(self.num_of_drives):
                # Завершенные задачи
                for location, finish_time in self.finished_tasks[k]:
                    f.write(f"{location},{finish_time};")
                # Незавершенные задачи
                for goal in self.goal_locations[k]:
                    f.write(f"{goal[0]},-1;")
                f.write("\n")
        
        # Сохраняем пути
        paths_file = os.path.join(self.outfile, "paths.txt")
        with open(paths_file, 'w', encoding='utf-8') as f:
            f.write(f"{self.num_of_drives}\n")
            for k in range(self.num_of_drives):
                for state in self.paths[k]:
                    if state.timestep <= self.timestep:
                        f.write(f"{state.location},{state.timestep},{state.orientation};")
                f.write("\n")
        
        # Сохраняем метрики
        metrics_file = os.path.join(self.outfile, "metrics.txt")
        with open(metrics_file, 'w', encoding='utf-8') as f:
            f.write(f"Общее время работы: {self.solver.runtime:.3f} секунд\n")
            f.write(f"Makespan: {self.get_makespan()} временных шагов\n")
            f.write(f"Flowtime: {self.get_flowtime()} временных шагов\n")
            f.write(f"Стоимость решения: {self.get_solution_cost():.2f}\n")
            f.write(f"Средняя длина пути: {self.solver.avg_path_length:.2f}\n")
            f.write(f"Завершено задач: {self.num_of_tasks}\n")
            f.write(f"Количество агентов: {self.num_of_drives}\n")
            f.write(f"Временной шаг: {self.timestep}\n")

