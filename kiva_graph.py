"""
Парсер карт для сценария KIVA скла (.map формат).
"""

import os
import random
from typing import List

# Гибкий импорт для работы как модуля и как пакета
try:
    from .graph import BasicGraph, WEIGHT_MAX
except ImportError:
    from graph import BasicGraph, WEIGHT_MAX


class KivaGraph(BasicGraph):
    """Граф для сценария скла KIVA (.map формат)."""
    
    def __init__(self):
        super().__init__()
        self.endpoints: List[int] = []  # Точки доставки
        self.agent_home_locations: List[int] = []  # Стартовые позиции роботов
    
    def load_map(self, filename: str) -> bool:
        """Загружает карту из файла. Поддерживает форматы .map и .grid."""
        _, ext = os.path.splitext(filename)
        
        if ext == ".map":
            return self._load_unweighted_map(filename)
        elif ext == ".grid":
            return self._load_weighted_map(filename)
        else:
            print(f"Имя файла карты должно заканчиваться на .grid или .map.")
            return False
    
    def _load_unweighted_map(self, filename: str) -> bool:
        """Загружает невзвешенный формат .map (KIVA)."""
        try:
            with open(filename, 'r') as f:
                # Получаем имя карты
                self.map_name = os.path.splitext(os.path.basename(filename))[0]
                
                # Читаем размеры: строки, столбцы
                line = f.readline().strip()
                parts = line.split(',')
                self.rows = int(parts[0])
                self.cols = int(parts[1])
                
                # Инициализируем смещения для направлений
                # [0]=ВОСТОК, [1]=СЕВЕР, [2]=ЗАПАД, [3]=ЮГ
                self.move = [1, -self.cols, -1, self.cols]
                
                # Читаем метаданные (не используются при построении графа)
                num_endpoints = int(f.readline().strip())
                agent_num = int(f.readline().strip())
                maxtime = int(f.readline().strip())
                
                # Инициализируем массивы
                self.types = [""] * (self.rows * self.cols)
                self.weights = [[WEIGHT_MAX] * 5 for _ in range(self.rows * self.cols)]
                
                # Читаем сетку карты
                for i in range(self.rows):
                    line = f.readline().strip()
                    for j in range(self.cols):
                        node_id = self.cols * i + j
                        char = line[j]
                        
                        if char == '@':  # препятствие
                            self.types[node_id] = "Obstacle"
                        elif char == 'e':  # точка доставки
                            self.types[node_id] = "Endpoint"
                            self.weights[node_id][4] = 1.0  # ОЖИДАНИЕ
                            self.endpoints.append(node_id)
                        elif char == 'r':  # место отдыха робота/дом
                            self.types[node_id] = "Home"
                            self.weights[node_id][4] = 1.0  # ОЖИДАНИЕ
                            self.agent_home_locations.append(node_id)
                        else:  # проходимая клетка
                            self.types[node_id] = "Travel"
                            self.weights[node_id][4] = 1.0  # ОЖИДАНИЕ
                
                # Перемешиваем домашние местоположения (как в C++ коде)
                random.shuffle(self.agent_home_locations)
                
                # Вычисляем веса рёбер для 4 направлений
                for i in range(self.size()):
                    if self.types[i] == "Obstacle":
                        continue
                    
                    for dir_idx in range(4):
                        neighbor = i + self.move[dir_idx]
                        if (0 <= neighbor < self.size() and 
                            self.get_manhattan_distance(i, neighbor) <= 1 and
                            self.types[neighbor] != "Obstacle"):
                            self.weights[i][dir_idx] = 1.0
                        else:
                            self.weights[i][dir_idx] = WEIGHT_MAX
                
                print(f"Размер карты: {self.rows}x{self.cols} с "
                      f"{len(self.endpoints)} точками доставки и "
                      f"{len(self.agent_home_locations)} домашними станциями.")
                return True
                
        except Exception as e:
            print(f"Ошибка при загрузке карты {filename}: {e}")
            return False
    
    def _load_weighted_map(self, filename: str) -> bool:
        """Загружает взвешенный формат .grid."""
        try:
            with open(filename, 'r') as f:
                # Получаем имя карты
                self.map_name = os.path.splitext(os.path.basename(filename))[0]
                
                # Пропускаем "Grid size (x, y)"
                f.readline()
                
                # Читаем размеры
                line = f.readline().strip()
                parts = line.split(',')
                self.rows = int(parts[0])
                self.cols = int(parts[1])
                
                # Инициализируем смещения для направлений
                self.move = [1, -self.cols, -1, self.cols]
                
                # Пропускаем строку заголовка
                f.readline()
                
                # Инициализируем массивы
                self.types = [""] * (self.rows * self.cols)
                self.weights = [[WEIGHT_MAX] * 5 for _ in range(self.rows * self.cols)]
                
                # Читаем данные узлов
                for i in range(self.rows * self.cols):
                    line = f.readline().strip()
                    parts = line.split(',')
                    
                    node_id = int(parts[0])
                    node_type = parts[1]
                    station = parts[2]
                    
                    self.types[node_id] = node_type
                    
                    # Сохраняем специальные местоположения
                    if node_type == "Home":
                        self.agent_home_locations.append(node_id)
                    elif node_type == "Endpoint":
                        self.endpoints.append(node_id)
                    
                    # Читаем веса: weight_to_NORTH, weight_to_WEST, weight_to_SOUTH, weight_to_EAST, weight_for_WAIT
                    # Примечание: C++ использует порядок [0]=ВОСТОК, [1]=СЕВЕР, [2]=ЗАПАД, [3]=ЮГ, [4]=ОЖИДАНИЕ
                    # Но файл имеет: СЕВЕР, ЗАПАД, ЮГ, ВОСТОК, ОЖИДАНИЕ
                    # Поэтому мы маппим: файл[0]=СЕВЕР->move[1], файл[1]=ЗАПАД->move[2], 
                    #                     файл[2]=ЮГ->move[3], файл[3]=ВОСТОК->move[0]
                    weights_from_file = [parts[5], parts[6], parts[7], parts[8], parts[9]]
                    
                    # Маппим порядок файла на наш внутренний порядок
                    self.weights[node_id][1] = WEIGHT_MAX if weights_from_file[0] == "inf" else float(weights_from_file[0])  # СЕВЕР
                    self.weights[node_id][2] = WEIGHT_MAX if weights_from_file[1] == "inf" else float(weights_from_file[1])  # ЗАПАД
                    self.weights[node_id][3] = WEIGHT_MAX if weights_from_file[2] == "inf" else float(weights_from_file[2])  # ЮГ
                    self.weights[node_id][0] = WEIGHT_MAX if weights_from_file[3] == "inf" else float(weights_from_file[3])  # ВОСТОК
                    self.weights[node_id][4] = WEIGHT_MAX if weights_from_file[4] == "inf" else float(weights_from_file[4])  # ОЖИДАНИЕ
                
                print(f"Размер карты: {self.rows}x{self.cols} с "
                      f"{len(self.endpoints)} точками доставки и "
                      f"{len(self.agent_home_locations)} домашними станциями.")
                return True
                
        except Exception as e:
            print(f"Ошибка при загрузке карты {filename}: {e}")
            return False

