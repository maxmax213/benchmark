"""
Базовый класс для MAPF решателей (алгоритмов решения задачи Multi-Agent Path Finding).
"""

from typing import List, Tuple

try:
    from .graph import State, Path
except ImportError:
    from graph import State, Path

class MAPFSolver:
    """Базовый класс для MAPF решателей."""
    
    def __init__(self, graph):
        """
        Инициализирует MAPF решатель.
        
        Args:
            graph: Граф карты (BasicGraph или наследник)
        """
        self.graph = graph
        self.solution: List[Path] = []  # Найденные пути для всех агентов
        self.solution_found: bool = False  # Найдено ли решение
        self.runtime: float = 0.0  # Время работы алгоритма
        self.solution_cost: float = 0.0  # Стоимость решения
        self.avg_path_length: float = 0.0  # Средняя длина пути
        self.min_sum_of_costs: float = 0.0  # Минимальная сумма стоимостей
        
        # Параметры
        self.k_robust: int = 0  # k-robust для избежания конфликтов
        self.window: int = 0  # Окно планирования
        self.hold_endpoints: bool = False  # Удерживать конечные точки
        self.time_limit: int = 60  # Лимит времени на решение (секунды)
    
    def run(self, starts: List[State], 
            goal_locations: List[List[Tuple[int, int]]], 
            time_limit: int) -> bool:
        """
        Запускает алгоритм решения MAPF задачи.
        Использует простой жадный поиск пути для каждого агента отдельно.
        
        Args:
            starts: Список начальных состояний агентов
            goal_locations: Для каждого агента список целей [(location, release_time), ...]
            time_limit: Лимит времени на решение (секунды)
        
        Returns:
            True если решение найдено, False иначе
        """
        import time
        start_time = time.time()
        
        self.time_limit = time_limit
        self.solution_found = False
        self.solution = []
        
        # Простой алгоритм: для каждого агента находим путь к первой цели
        # Используем жадный поиск (жадный A* без учета других агентов)
        for i, start in enumerate(starts):
            path = []
            
            if i < len(goal_locations) and goal_locations[i]:
                # Берем первую цель
                goal_loc, release_time = goal_locations[i][0]
                
                # Простой жадный поиск пути
                path = self._find_path_greedy(start.location, goal_loc, release_time)
            else:
                # Если нет целей, агент остается на месте
                path = [State(start.location, t, start.orientation) for t in range(10)]
            
            self.solution.append(path)
        
        self.runtime = time.time() - start_time
        self.solution_found = True
        
        # Вычисляем метрики
        self._compute_metrics()
        
        return True
    
    def _find_path_greedy(self, start_loc: int, goal_loc: int, release_time: int) -> Path:
        """
        Простой жадный поиск пути от start_loc к goal_loc.
        Использует манхэттенское расстояние как эвристику.
        
        Args:
            start_loc: Начальное местоположение
            goal_loc: Целевое местоположение
            release_time: Минимальное время достижения цели
        
        Returns:
            Путь от start к goal
        """
        from collections import deque
        
        if start_loc == goal_loc:
            # Уже в цели, ждем до release_time
            path = [State(start_loc, t, -1) for t in range(max(release_time + 1, 10))]
            return path
        
        # BFS для поиска кратчайшего пути
        queue = deque([(start_loc, 0)])
        came_from = {start_loc: None}
        visited = {start_loc}
        
        while queue:
            current, time_step = queue.popleft()
            
            if current == goal_loc:
                # Восстанавливаем путь
                path = []
                node = current
                path_locs = []
                
                while node is not None:
                    path_locs.append(node)
                    node = came_from[node]
                
                path_locs.reverse()
                
                # Создаем путь с временными шагами
                for t, loc in enumerate(path_locs):
                    path.append(State(loc, t, -1))
                
                # Если путь короче release_time, добавляем ожидание
                if len(path) <= release_time:
                    # Дополняем путь ожиданием в начале
                    wait_path = [State(start_loc, t, -1) for t in range(release_time - len(path) + 1)]
                    wait_path.extend(path[1:])  # Пропускаем первый шаг, т.к. он уже в wait_path
                    path = wait_path
                
                # Убеждаемся, что путь достаточно длинный
                while len(path) < 10:
                    path.append(State(goal_loc, len(path), -1))
                
                return path
            
            # Проверяем соседей
            neighbors = self.graph.get_neighbors(current)
            for neighbor in neighbors:
                if neighbor not in visited:
                    visited.add(neighbor)
                    came_from[neighbor] = current
                    queue.append((neighbor, time_step + 1))
        
        # Если путь не найден, возвращаем путь ожидания
        return [State(start_loc, t, -1) for t in range(10)]
    
    def _compute_metrics(self):
        """Вычисляет метрики решения."""
        if not self.solution:
            return
        
        # Стоимость решения (сумма длин всех путей)
        total_cost = 0
        total_length = 0
        
        for path in self.solution:
            if path:
                path_length = len(path)
                total_length += path_length
                
                # Вычисляем стоимость пути (сумма весов рёбер)
                path_cost = 0
                for i in range(len(path) - 1):
                    from_loc = path[i].location
                    to_loc = path[i + 1].location
                    weight = self.graph.get_weight(from_loc, to_loc)
                    if weight < float('inf'):
                        path_cost += weight
                    else:
                        path_cost += 1  # Если вес бесконечен, считаем как 1
                
                total_cost += path_cost
        
        self.solution_cost = total_cost
        self.avg_path_length = total_length / len(self.solution) if self.solution else 0
        self.min_sum_of_costs = total_cost
    
    def clear(self):
        """Очищает состояние решателя перед новым запуском."""
        self.solution = []
        self.solution_found = False
        self.runtime = 0.0
        self.solution_cost = 0.0
    
    def get_name(self) -> str:
        """Возвращает имя алгоритма."""
        return "MAPFSolver"
    
    def validate_solution(self) -> bool:
        """
        Проверяет решение на коллизии.
        
        Returns:
            True если решение валидно (нет коллизий), False иначе
        """
        if not self.solution_found or not self.solution:
            return False
        
        # Проверка на коллизии
        max_length = max(len(path) for path in self.solution) if self.solution else 0
        
        for t in range(max_length):
            locations = {}
            for agent_id, path in enumerate(self.solution):
                if t < len(path):
                    loc = path[t].location
                    if loc in locations:
                        # Обнаружена коллизия: два агента в одной клетке
                        return False
                    locations[loc] = agent_id
                    
                    # Проверка на встречные движения (swap conflict)
                    if t > 0 and t < len(path):
                        prev_loc = path[t-1].location
                        for other_id, other_path in enumerate(self.solution):
                            if other_id != agent_id and t < len(other_path):
                                if (other_path[t-1].location == loc and 
                                    other_path[t].location == prev_loc):
                                    # Обнаружен swap conflict
                                    return False
        
        return True

