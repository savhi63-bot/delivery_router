# -*- coding: utf-8 -*-
"""Пункт 04: консольный интерфейс приложения «Оптимальная доставка».

Запуск: python main.py
Данные по умолчанию загружаются из route_points.json (или CSV — пункт 1).
"""

from graph_model import DeliveryGraph, CRITERIA, CRITERIA_NAMES
from algorithms import dijkstra, a_star, floyd_warshall, floyd_path
from route_optimizer import (find_route, multi_point_route, route_metrics,
                             check_constraints, split_into_trips)
from visualize import draw_map

DEPOT = "Сергиев Посад"


def show(graph):
    print(graph)


def load_graph():
    try:
        return DeliveryGraph.from_json("route_points.json")
    except FileNotFoundError:
        try:
            return DeliveryGraph.from_csv("route_points.csv")
        except FileNotFoundError:
            print("файлы данных не найдены — создан пустой граф")
            return DeliveryGraph("новый")


def route_between(graph):
    src = input("откуда: ").strip() or DEPOT
    dst = input("куда: ").strip()
    print("критерий: 1 — расстояние, 2 — время, 3 — стоимость")
    criterion = {"1": "dist", "2": "time", "3": "cost"}.get(input().strip(), "dist")
    print("алгоритм: 1 — Дейкстра, 2 — Флойд-Уоршелл, 3 — A*")
    algorithm = {"1": "dijkstra", "2": "floyd", "3": "astar"}.get(input().strip(), "dijkstra")
    path, weight = find_route(graph, src, dst, criterion, algorithm)
    if not path:
        print("маршрут не найден")
        return
    m = route_metrics(graph, path)
    print(f"маршрут: {' -> '.join(path)}")
    print(f"итог по критерию «{CRITERIA_NAMES[criterion]}»: {weight:g}")
    print(f"полные показатели: {m['dist']:.0f} км, {m['time']:.0f} мин, {m['cost']:.0f} руб")

    # сравнение всех алгоритмов и критериев — «доступные маршруты»
    print("\nсравнение алгоритмов:")
    for algo in ("dijkstra", "floyd", "astar"):
        p2, w2 = find_route(graph, src, dst, criterion, algo)
        p2s = " -> ".join(p2) if p2 else "нет"
        print(f"  {algo:<9}: {p2s}  ({w2:g} {CRITERIA_NAMES[criterion]})")
    draw_map(graph, path, "route_map.png", f"Маршрут {src} -> {dst}")


def multi_point(graph):
    raw = input("пункты доставки через запятую: ").strip()
    points = [p.strip() for p in raw.split(",") if p.strip() in graph.vertices]
    capacity = float(input("грузоподъёмность машины, кг: ") or "inf")
    time_limit = float(input("лимит времени рейса, мин: ") or "inf")
    print("критерий: 1 — расстояние, 2 — время, 3 — стоимость")
    criterion = {"1": "dist", "2": "time", "3": "cost"}.get(input().strip(), "dist")
    trips = split_into_trips(graph, DEPOT, points, capacity, criterion)
    for n, t in enumerate(trips, 1):
        ok, problems, load, m = check_constraints(graph, t["stops"], t["path"], capacity, time_limit)
        print(f"рейс {n}: {' -> '.join(t['path'])}")
        print(f"  груз {load:g} кг, {m['dist']:.0f} км, {m['time']:.0f} мин, "
              f"{m['cost']:.0f} руб, ограничения: {'соблюдены' if ok else '; '.join(problems)}")
        draw_map(graph, t["path"], f"route_map_{n}.png", f"Рейс {n}")


def edit_graph(graph):
    print("1 — добавить пункт, 2 — удалить пункт, 3 — добавить ребро, 4 — удалить ребро")
    choice = input().strip()
    try:
        if choice == "1":
            name = input("имя пункта: ").strip()
            x, y = float(input("координата x: ")), float(input("координата y: "))
            demand = float(input("груз, кг (0 для склада): ") or 0)
            print("добавлен" if graph.add_vertex(name, x, y, demand) else "уже есть")
        elif choice == "2":
            print("удалён" if graph.remove_vertex(input("имя пункта: ").strip())
                  else "не найден")
        elif choice == "3":
            s, d = input("откуда: ").strip(), input("куда: ").strip()
            dist, t, c = (float(input("расстояние, км: ")), float(input("время, мин: ")),
                          float(input("стоимость, руб: ")))
            print("добавлено" if graph.add_edge(s, d, dist, t, c) else "ребро уже есть")
        elif choice == "4":
            print("удалено" if graph.remove_edge(input("откуда: ").strip(),
                                                 input("куда: ").strip()) else "не найдено")
    except (ValueError, KeyError) as e:
        print(f"ошибка ввода: {e}")


MENU = """
=== Оптимальная доставка ===
1 — загрузить данные из CSV
2 — загрузить данные из JSON
3 — добавить/удалить пункт или ребро
4 — показать граф
5 — маршрут между двумя пунктами (Дейкстра / Флойд / A*)
6 — объезд нескольких пунктов с ограничениями
7 — карта сети и маршрутов (route_map.png)
0 — выход
"""


def main():
    graph = load_graph()
    while True:
        print(MENU)
        choice = input("выберите пункт меню: ").strip()
        if choice == "1":
            graph = DeliveryGraph.from_csv(input("имя CSV-файла: ").strip())
            show(graph)
        elif choice == "2":
            graph = DeliveryGraph.from_json(input("имя JSON-файла: ").strip())
            show(graph)
        elif choice == "3":
            edit_graph(graph)
            show(graph)
        elif choice == "4":
            show(graph)
        elif choice == "5":
            route_between(graph)
        elif choice == "6":
            multi_point(graph)
        elif choice == "7":
            draw_map(graph, title=f"Сеть доставки: {graph.title}")
        elif choice == "0":
            print("до встречи!")
            break
        else:
            print("нет такого пункта меню")


if __name__ == "__main__":
    main()
