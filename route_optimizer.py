# -*- coding: utf-8 -*-
"""Пункты 03 и 05: оптимизация маршрутов и ограничения.

find_route        — маршрут между двумя пунктами (Дейкстра, Флойд, A*).
multi_point_route — объезд нескольких пунктов от склада: жадный
                    «ближайший сосед» + улучшение 2-opt.
Проверка ограничений: грузоподъёмность машины и лимит времени.
"""

from math import inf

from algorithms import dijkstra, a_star, floyd_warshall, floyd_path
from graph_model import CRITERIA, CRITERIA_NAMES


def route_metrics(graph, path):
    """Суммарные показатели пути по всем трём критериям сразу."""
    m = {"dist": 0.0, "time": 0.0, "cost": 0.0}
    for a, b in zip(path, path[1:]):
        w = graph.edges[(a, b)]
        for c in CRITERIA:
            m[c] += w[c]
    return m


def find_route(graph, src, dst, criterion="dist", algorithm="dijkstra"):
    """Маршрут между двумя пунктами выбранным алгоритмом."""
    if algorithm == "floyd":
        dist, nxt = floyd_warshall(graph, criterion)
        path = floyd_path(nxt, src, dst)
        return path, (dist[dst] if path else inf)
    if algorithm == "astar":
        return a_star(graph, src, dst, criterion)
    return dijkstra(graph, src, dst, criterion)


def multi_point_route(graph, depot, points, criterion="dist"):
    """Жадный «ближайший сосед» + 2-opt. Порядок остановок наращивается
    по кратчайшим перемычкам, затем пары соседних заходов меняются местами,
    пока общая длина сокращается."""
    dist, nxt = floyd_warshall(graph, criterion)
    left = list(points)
    stops = [depot]
    while left:
        here = stops[-1]
        nxt_stop = min(left, key=lambda p: dist[here][p])
        stops.append(nxt_stop)
        left.remove(nxt_stop)

    def total(order):
        return sum(dist[a][b] for a, b in zip(order, order[1:]))

    improved = True
    while improved:
        improved = False
        for i in range(1, len(stops) - 1):
            for j in range(i + 1, len(stops)):
                candidate = stops[:i] + stops[i:j + 1][::-1] + stops[j + 1:]
                if total(candidate) < total(stops) - 1e-9:
                    stops = candidate
                    improved = True
    path = [depot]
    for stop in stops[1:]:
        leg = floyd_path(nxt, path[-1], stop)
        path.extend(leg[1:])
    return stops, path, total(stops)


def check_constraints(graph, stops, path=None, capacity=inf, time_limit=inf):
    """Ограничения рейса. Груз считаем по остановкам доставки: транзитные
    пункты, через которые путь лишь проезжает, в машину не добавляются."""
    if path is None:
        path = stops
    load = sum(graph.vertices[p].demand for p in stops[1:])
    m = route_metrics(graph, path)
    problems = []
    if load > capacity:
        problems.append(f"груз {load:g} кг превышает грузоподъёмность {capacity:g} кг")
    if m["time"] > time_limit:
        problems.append(f"в пути {m['time']:g} мин дольше лимита {time_limit:g} мин")
    return (not problems), problems, load, m


def split_into_trips(graph, depot, points, capacity, criterion="dist"):
    """Разбиение заказов на рейсы, если все сразу в машину не входят:
    жадно набираем ближайшие пункты, пока хватает грузоподъёмности,
    затем каждый рейс оптимизируем 2-opt."""
    remaining = sorted(points, key=lambda p: -graph.vertices[p].demand)
    trips = []
    while remaining:
        trip, load = [depot], 0.0
        rest = []
        for p in remaining:
            if load + graph.vertices[p].demand <= capacity + 1e-9:
                trip.append(p)
                load += graph.vertices[p].demand
            else:
                rest.append(p)
        stops, path, total = multi_point_route(graph, depot, trip[1:], criterion)
        trips.append({"stops": stops, "path": path, "total": total,
                      "load": load, "metrics": route_metrics(graph, path)})
        if not rest:
            break
        remaining = rest
    return trips
