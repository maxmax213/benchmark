"""
Парсер карт для сценария сортировочного центра (.grid формат).
"""

import os
from typing import List, Dict

# Гибкий импорт для работы как модуля и как пакета
try:
    from .graph import BasicGraph, WEIGHT_MAX
except ImportError:
    from graph import BasicGraph, WEIGHT_MAX


class SortingGraph(BasicGraph):
    """Граф для сценария сортировочного центра (.grid формат)."""
    
    def __init__(self):
        super().__init__()
        self.inducts: Dict[str, int] = {}  # station_id -> местоположение
        self.ejects: Dict[str, List[int]] = {}  # station_id -> список местоположений
    
    def load_map(self, filename: str) -> bool:
        """Загружает карту из файла .grid."""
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
                # [0]=ВОСТОК, [1]=СЕВЕР, [2]=ЗАПАД, [3]=ЮГ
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
                    if node_type == "Induct":
                        self.inducts[station] = node_id
                    elif node_type == "Eject":
                        if station not in self.ejects:
                            self.ejects[station] = []
                        self.ejects[station].append(node_id)
                    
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
                      f"{len(self.inducts)} станциями загрузки и "
                      f"{len(self.ejects)} станциями выгрузки.")
                return True
                
        except Exception as e:
            print(f"Ошибка при загрузке карты {filename}: {e}")
            return False

