"""
Система для сценария KIVA скла.
"""

import random

try:
    from .basic_system import BasicSystem
except ImportError:
    from basic_system import BasicSystem

try:
    from .kiva_graph import KivaGraph
except ImportError:
    from kiva_graph import KivaGraph

try:
    from .mapf_solver import MAPFSolver
except ImportError:
    from mapf_solver import MAPFSolver

try:
    from .graph import State
except ImportError:
    from graph import State


class KivaSystem(BasicSystem):
    """Система для сценария KIVA скла."""
    
    def __init__(self, graph: KivaGraph, solver: MAPFSolver):
        """
        Инициализирует систему KIVA.
        
        Args:
            graph: Граф KIVA
            solver: MAPF решатель
        """
        super().__init__(graph, solver)
        self.graph: KivaGraph = graph  # Типизация для доступа к endpoints и agent_home_locations
    
    def initialize_start_locations(self):
        """Инициализирует стартовые позиции агентов из домашних местоположений."""
        for k in range(self.num_of_drives):
            if k < len(self.graph.agent_home_locations):
                orientation = -1
                if self.consider_rotation:
                    orientation = random.randint(0, 3)
                
                home_loc = self.graph.agent_home_locations[k]
                self.starts[k] = State(home_loc, 0, orientation)
                self.paths[k] = [self.starts[k]]
                self.finished_tasks[k] = [(home_loc, 0)]
            else:
                # Если агентов больше чем домашних местоположений, используем случайные
                if self.graph.endpoints:
                    loc = random.choice(self.graph.endpoints)
                    orientation = -1
                    if self.consider_rotation:
                        orientation = random.randint(0, 3)
                    self.starts[k] = State(loc, 0, orientation)
                    self.paths[k] = [self.starts[k]]
                    self.finished_tasks[k] = [(loc, 0)]
    
    def initialize_goal_locations(self):
        """Инициализирует начальные цели агентов (случайные endpoints)."""
        if self.hold_endpoints or self.use_dummy_paths:
            return
        
        for k in range(self.num_of_drives):
            if self.graph.endpoints:
                goal = random.choice(self.graph.endpoints)
                self.goal_locations[k].append((goal, 0))
    
    def update_goal_locations(self):
        """Обновляет цели агентов: генерирует новые задачи к endpoints."""
        self.new_agents.clear()
        
        if self.hold_endpoints:
            # Сложная логика с удержанием точек (пока упрощена)
            for k in range(self.num_of_drives):
                curr = self.paths[k][self.timestep].location if self.timestep < len(self.paths[k]) else -1
                
                if not self.goal_locations[k]:
                    # Назначаем новую цель
                    if self.graph.endpoints:
                        next_goal = random.choice(self.graph.endpoints)
                        while next_goal == curr:
                            next_goal = random.choice(self.graph.endpoints)
                        self.goal_locations[k].append((next_goal, 0))
        else:
            # Простая логика: назначаем новые задачи если агент близок к завершению текущей
            for k in range(self.num_of_drives):
                curr = self.paths[k][self.timestep].location if self.timestep < len(self.paths[k]) else -1
                
                # Определяем последнюю цель
                if self.goal_locations[k]:
                    goal = self.goal_locations[k][-1]
                else:
                    goal = (curr, 0)
                
                # Оцениваем минимальное время до цели
                min_timesteps = self.graph.get_manhattan_distance(goal[0], curr)
                
                # Если агент может завершить задачу в следующем окне планирования, назначаем новую
                while min_timesteps <= self.simulation_window:
                    # Назначаем новую задачу
                    if self.graph.endpoints:
                        next_goal = random.choice(self.graph.endpoints)
                        while next_goal == goal[0]:
                            next_goal = random.choice(self.graph.endpoints)
                        
                        self.goal_locations[k].append((next_goal, 0))
                        min_timesteps += self.graph.get_manhattan_distance(next_goal, goal[0])
                        goal = (next_goal, 0)
                    else:
                        break

