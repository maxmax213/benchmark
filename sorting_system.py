"""
Система для сценария сортировочного центра.
"""

import random

try:
    from .basic_system import BasicSystem
except ImportError:
    from basic_system import BasicSystem

try:
    from .sorting_graph import SortingGraph
except ImportError:
    from sorting_graph import SortingGraph

try:
    from .mapf_solver import MAPFSolver
except ImportError:
    from mapf_solver import MAPFSolver

try:
    from .graph import State
except ImportError:
    from graph import State


class SortingSystem(BasicSystem):
    """Система для сценария сортировочного центра."""
    
    def __init__(self, graph: SortingGraph, solver: MAPFSolver):
        """
        Инициализирует систему сортировочного центра.
        
        Args:
            graph: Граф сортировочного центра
            solver: MAPF решатель
        """
        super().__init__(graph, solver)
        self.graph: SortingGraph = graph  # Типизация для доступа к inducts и ejects
        self.drives_in_induct_stations = {}  # Счетчик агентов в станциях загрузки
        self.c = 8  # Константа для балансировки нагрузки
    
    def initialize_start_locations(self):
        """Инициализирует стартовые позиции агентов (случайные не-препятствия)."""
        used = set()
        
        for k in range(self.num_of_drives):
            # Выбираем случайную позицию, которая не является препятствием
            attempts = 0
            while attempts < 1000:  # Защита от бесконечного цикла
                loc = random.randint(0, self.graph.size() - 1)
                if (self.graph.types[loc] != "Obstacle" and loc not in used):
                    orientation = -1
                    if self.consider_rotation:
                        orientation = random.randint(0, 3)
                    
                    self.starts[k] = State(loc, 0, orientation)
                    self.paths[k] = [self.starts[k]]
                    self.finished_tasks[k] = [(loc, 0)]
                    used.add(loc)
                    break
                attempts += 1
    
    def initialize_goal_locations(self):
        """Инициализирует начальные цели агентов (чередование induct/eject)."""
        if self.hold_endpoints or self.use_dummy_paths:
            return
        
        for k in range(self.num_of_drives):
            if k % 2 == 0:
                # К станции загрузки
                goal = self.assign_induct_station(self.starts[k].location)
                if goal not in self.drives_in_induct_stations:
                    self.drives_in_induct_stations[goal] = 0
                self.drives_in_induct_stations[goal] += 1
            else:
                # К станции выгрузки
                goal = self.assign_eject_station()
            
            self.goal_locations[k].append((goal, 0))
    
    def assign_induct_station(self, curr: int) -> int:
        """
        Назначает станцию загрузки на основе расстояния и нагрузки.
        
        Args:
            curr: Текущее местоположение агента
        
        Returns:
            ID станции загрузки
        """
        if not self.graph.inducts:
            return curr
        
        assigned_loc = list(self.graph.inducts.values())[0]
        min_cost = float('inf')
        
        for station_id, location in self.graph.inducts.items():
            # Используем манхэттенское расстояние (в реальности можно использовать heuristics)
            distance = self.graph.get_manhattan_distance(location, curr)
            load = self.drives_in_induct_stations.get(location, 0)
            cost = distance + self.c * load
            
            if cost < min_cost:
                min_cost = cost
                assigned_loc = location
        
        return assigned_loc
    
    def assign_eject_station(self) -> int:
        """
        Назначает случайную станцию выгрузки.
        
        Returns:
            ID станции выгрузки
        """
        if not self.graph.ejects:
            return 0
        
        # Выбираем случайную станцию выгрузки
        station_id = random.choice(list(self.graph.ejects.keys()))
        locations = self.graph.ejects[station_id]
        return random.choice(locations)
    
    def update_goal_locations(self):
        """Обновляет цели агентов: чередование между induct и eject станциями."""
        for k in range(self.num_of_drives):
            curr = self.paths[k][self.timestep].location if self.timestep < len(self.paths[k]) else -1
            
            # Определяем последнюю цель
            if self.goal_locations[k]:
                goal = self.goal_locations[k][-1]
            else:
                goal = (curr, 0)
            
            # Оцениваем минимальное время до цели
            min_timesteps = self.graph.get_manhattan_distance(goal[0], curr)
            min_timesteps = max(min_timesteps, goal[1])
            
            # Если агент может завершить задачу в следующем окне планирования, назначаем новую
            while min_timesteps <= self.simulation_window:
                # Назначаем новую задачу в зависимости от типа текущей цели
                goal_type = self.graph.types[goal[0]]
                
                if goal_type == "Induct":
                    # От станции загрузки идем к станции выгрузки
                    next_goal = self.assign_eject_station()
                    if goal[0] in self.drives_in_induct_stations:
                        self.drives_in_induct_stations[goal[0]] = max(0, self.drives_in_induct_stations[goal[0]] - 1)
                elif goal_type == "Eject":
                    # От станции выгрузки идем к станции загрузки
                    next_goal = self.assign_induct_station(curr)
                    if next_goal not in self.drives_in_induct_stations:
                        self.drives_in_induct_stations[next_goal] = 0
                    self.drives_in_induct_stations[next_goal] += 1
                else:
                    # Если тип неизвестен, просто выбираем случайную станцию
                    if self.graph.inducts:
                        next_goal = self.assign_induct_station(curr)
                    elif self.graph.ejects:
                        next_goal = self.assign_eject_station()
                    else:
                        break
                
                self.goal_locations[k].append((next_goal, 0))
                min_timesteps += self.graph.get_manhattan_distance(next_goal, goal[0])
                min_timesteps = max(min_timesteps, goal[1])
                goal = (next_goal, 0)

