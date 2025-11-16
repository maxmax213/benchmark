"""
Базовый класс графа и структуры данных для lifelong MAPF бенчмарка.
"""

import sys
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

# Константы
WEIGHT_MAX = sys.maxsize // 2

# Направления: 0=ВОСТОК, 1=СЕВЕР, 2=ЗАПАД, 3=ЮГ, 4=ОЖИДАНИЕ
DIRECTIONS = {
    0: 1,   # ВОСТОК: +1
    1: -1,  # СЕВЕР: -cols (будет установлено на основе cols)
    2: -1,  # ЗАПАД: -1
    3: 1,   # ЮГ: +cols (будет установлено на основе cols)
}


@dataclass
class State:
    """Представляет состояние агента: местоположение, временной шаг, ориентация."""
    location: int
    timestep: int = -1
    orientation: int = -1
    
    def __hash__(self):
        return hash((self.location, self.timestep, self.orientation))
    
    def __eq__(self, other):
        if not isinstance(other, State):
            return False
        return (self.location == other.location and 
                self.timestep == other.timestep and 
                self.orientation == other.orientation)
    
    def wait(self):
        """Возвращает состояние после ожидания одного временного шага."""
        return State(self.location, self.timestep + 1, self.orientation)


# Путь - это список состояний
Path = List[State]


class BasicGraph:
    """Базовый класс для представления графа карты."""
    
    def __init__(self):
        self.rows: int = 0  # Количество строк
        self.cols: int = 0  # Количество столбцов
        self.map_name: str = ""  # Имя карты
        self.types: List[str] = []  # Тип каждого узла
        self.weights: List[List[float]] = []  # Веса рёбер: weights[узел][направление]
        self.move: List[int] = [0, 0, 0, 0]  # Смещения для направлений
        self.consider_rotation: bool = False  # Учитывать ли повороты
        
    def size(self) -> int:
        """Возвращает общее количество узлов."""
        return self.rows * self.cols
    
    def get_manhattan_distance(self, loc1: int, loc2: int) -> int:
        """Вычисляет манхэттенское расстояние между двумя местоположениями."""
        row1, col1 = loc1 // self.cols, loc1 % self.cols
        row2, col2 = loc2 // self.cols, loc2 % self.cols
        return abs(row1 - row2) + abs(col1 - col2)
    
    def get_direction(self, from_loc: int, to_loc: int) -> int:
        """Получает направление от from_loc к to_loc. Возвращает -1 если не смежные."""
        diff = to_loc - from_loc
        for dir_idx, move_offset in enumerate(self.move):
            if move_offset == diff:
                return dir_idx
        if from_loc == to_loc:
            return 4  # ОЖИДАНИЕ
        return -1
    
    def get_neighbors(self, location: int) -> List[int]:
        """Получает список соседних местоположений (4 направления)."""
        neighbors = []
        if location < 0:
            return neighbors
        
        for dir_idx in range(4):
            neighbor_loc = location + self.move[dir_idx]
            if (0 <= neighbor_loc < self.size() and 
                self.weights[location][dir_idx] < WEIGHT_MAX - 1):
                neighbors.append(neighbor_loc)
        return neighbors
    
    def valid_move(self, loc: int, direction: int) -> bool:
        """Проверяет, является ли движение в заданном направлении допустимым."""
        return self.weights[loc][direction] < WEIGHT_MAX - 1
    
    def get_weight(self, from_loc: int, to_loc: int) -> float:
        """Получает вес ребра от from_loc к to_loc."""
        if from_loc == to_loc:
            return self.weights[from_loc][4]  # ОЖИДАНИЕ
        direction = self.get_direction(from_loc, to_loc)
        if direction >= 0:
            return self.weights[from_loc][direction]
        return WEIGHT_MAX
