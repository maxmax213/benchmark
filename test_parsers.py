"""
Тестовый скрипт для парсеров карт.
"""

import os
import sys

# Добавляем текущую директорию в путь для импорта
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# Импортируем модули
from kiva_graph import KivaGraph
from sorting_graph import SortingGraph

def test_kiva_map():
    """Тестирует загрузку KIVA .map файла."""
    print("=" * 50)
    print("Тестирование парсера KIVA карты")
    print("=" * 50)
    
    graph = KivaGraph()
    map_file = os.path.join("maps", "kiva.map")
    
    if not os.path.exists(map_file):
        print(f"Файл карты не найден: {map_file}")
        return False
    
    success = graph.load_map(map_file)
    
    if success:
        print(f"\nЗагружена карта: {graph.map_name}")
        print(f"Размер: {graph.rows}x{graph.cols}")
        print(f"Точки доставки: {len(graph.endpoints)}")
        print(f"Домашние местоположения: {len(graph.agent_home_locations)}")
        print(f"\nПервые 5 точек доставки: {graph.endpoints[:5]}")
        print(f"Первые 5 домашних местоположений: {graph.agent_home_locations[:5]}")
        
        # Тестируем некоторые операции с графом
        if graph.endpoints:
            test_loc = graph.endpoints[0]
            neighbors = graph.get_neighbors(test_loc)
            print(f"\nСоседи точки доставки {test_loc}: {neighbors}")
        
        return True
    else:
        print("Не удалось загрузить карту")
        return False


def test_sorting_map():
    """Тестирует загрузку SORTING .grid файла."""
    print("\n" + "=" * 50)
    print("Тестирование парсера SORTING карты")
    print("=" * 50)
    
    graph = SortingGraph()
    map_file = os.path.join("maps", "sorting_map.grid")
    
    if not os.path.exists(map_file):
        print(f"Файл карты не найден: {map_file}")
        return False
    
    success = graph.load_map(map_file)
    
    if success:
        print(f"\nЗагружена карта: {graph.map_name}")
        print(f"Размер: {graph.rows}x{graph.cols}")
        print(f"Станции загрузки: {len(graph.inducts)}")
        print(f"Станции выгрузки: {len(graph.ejects)}")
        
        # Показываем некоторые станции загрузки и выгрузки
        if graph.inducts:
            first_induct = list(graph.inducts.items())[0]
            print(f"\nПервая станция загрузки: {first_induct[0]} -> местоположение {first_induct[1]}")
        
        if graph.ejects:
            first_eject = list(graph.ejects.items())[0]
            print(f"Первая станция выгрузки: {first_eject[0]} -> местоположения {first_eject[1][:5]}...")
        
        # Тестируем некоторые операции с графом
        if graph.inducts:
            test_loc = list(graph.inducts.values())[0]
            neighbors = graph.get_neighbors(test_loc)
            print(f"\nСоседи станции загрузки {test_loc}: {neighbors[:5]}...")
        
        return True
    else:
        print("Не удалось загрузить карту")
        return False


if __name__ == "__main__":
    print("Тестирование парсеров карт для lifelong MAPF бенчмарка\n")
    
    test_kiva_map()
    test_sorting_map()
    
    print("\n" + "=" * 50)
    print("Тестирование завершено!")
    print("=" * 50)
