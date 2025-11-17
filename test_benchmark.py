"""
Тестовый скрипт для бенчмарка lifelong MAPF.
"""

import os
import sys



# Добавляем текущую директорию в путь для импорта
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

# Гибкий импорт для работы как модуля и как скрипта
try:
    from .kiva_graph import KivaGraph
    from .sorting_graph import SortingGraph
    from .mapf_solver import MAPFSolver
    from .kiva_system import KivaSystem
    from .sorting_system import SortingSystem
except ImportError:
    from kiva_graph import KivaGraph
    from sorting_graph import SortingGraph
    from mapf_solver import MAPFSolver
    from kiva_system import KivaSystem
    from sorting_system import SortingSystem


def test_kiva_benchmark():
    """Тестирует бенчмарк для KIVA сценария."""
    print("=" * 50)
    print("Тестирование бенчмарка KIVA")
    print("=" * 50)
    
    # Загружаем карту
    graph = KivaGraph()
    map_file = os.path.join("maps", "kiva.map")
    
    if not os.path.exists(map_file):
        print(f"Файл карты не найден: {map_file}")
        return False
    
    if not graph.load_map(map_file):
        print("Не удалось загрузить карту")
        return False
    
    # Создаем решатель (заглушка)
    solver = MAPFSolver(graph)
    
    # Создаем систему
    system = KivaSystem(graph, solver)
    
    # Настраиваем параметры
    system.num_of_drives = min(10, len(graph.agent_home_locations))  # Используем до 10 агентов
    system.seed = 0
    system.simulation_window = 5
    system.planning_window = 10
    system.simulation_time = 50  # Короткая симуляция для теста
    system.time_limit = 10
    system.screen = 1
    system.outfile = "results/kiva_test"
    
    # Запускаем симуляцию
    system.simulate()
    
    print(f"\nСтатистика:")
    print(f"  Завершено задач: {system.num_of_tasks}")
    print(f"  Временной шаг: {system.timestep}")
    
    return True


def test_sorting_benchmark():
    """Тестирует бенчмарк для SORTING сценария."""
    print("\n" + "=" * 50)
    print("Тестирование бенчмарка SORTING")
    print("=" * 50)
    
    # Загружаем карту
    graph = SortingGraph()
    map_file = os.path.join("maps", "sorting_map.grid")
    
    if not os.path.exists(map_file):
        print(f"Файл карты не найден: {map_file}")
        return False
    
    if not graph.load_map(map_file):
        print("Не удалось загрузить карту")
        return False
    
    # Создаем решатель (заглушка)
    solver = MAPFSolver(graph)
    
    # Создаем систему
    system = SortingSystem(graph, solver)
    
    # Настраиваем параметры
    system.num_of_drives = 10
    system.seed = 0
    system.simulation_window = 5
    system.planning_window = 10
    system.simulation_time = 50  # Короткая симуляция для теста
    system.time_limit = 10
    system.screen = 1
    system.outfile = "results/sorting_test"
    
    # Запускаем симуляцию
    system.simulate()
    
    print(f"\nСтатистика:")
    print(f"  Завершено задач: {system.num_of_tasks}")
    print(f"  Временной шаг: {system.timestep}")
    
    return True


if __name__ == "__main__":
    print("Тестирование бенчмарка lifelong MAPF\n")
    
    test_kiva_benchmark()
    test_sorting_benchmark()
    
    print("\n" + "=" * 50)
    print("Тестирование завершено!")
    print("=" * 50)

