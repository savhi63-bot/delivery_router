# -*- coding: utf-8 -*-
"""Пункт 02: алгоритмы поиска маршрутов.

Дейкстра — кратчайший путь между двумя узлами (очередь с приоритетом).
Флойд-Уоршелл — кратчайшие пути между всеми парами узлов (матрица + next).
A* — оптимизированный поиск с эвристикой по координатам пунктов.
"""

import heapq
from math import inf

from graph_model import CRITERIA


def _reconstruct(prev, start, goal):
    path = [goal]
    while path[-1] != start:
        path.append(prev[path[-1]])
    path.reverse()
    return path


def dijkstra(graph, start, goal, criterion="dist"):
    """Возвращает (путь, вес, число раскрытых вершин) или (None, inf, n)."""
    if start not in graph.vertices or goal not in graph.vertices:
        return None, inf, 0
    best = {start: 0.0}
    prev = {}
    pq = [(0.0, start)]
    expanded = 0
    while pq:
        d, u = heapq.heappop(pq)
        if d > best.get(u, inf):
            continue                       # устаревшая запись в очереди
        if u == goal:
            return _reconstruct(prev, start, goal), d, expanded
        expanded += 1
        for v in graph.neighbors(u):
            nd = d + graph.weight(u, v, criterion)
            if nd < best.get(v, inf):
                best[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))
    return None, inf, expanded


def heuristic_fn(graph, criterion):
    """Допустимая эвристика: никогда не перебарщивает нижнюю границу.

    dist — прямое расстояние по координатам;
    time — то же расстояние, делённое на максимальную скорость рёбер;
    cost — то же расстояние, умноженное на минимальную цену за км.
    """
    vs = list(graph.vertices.values())
    if not vs:
        return lambda a, b: 0.0
    max_speed = max((e["dist"] / e["time"] for e in graph.edges.values()
                     if e["time"] > 0), default=1.0)
    min_ratio = min((e["cost"] / e["dist"] for e in graph.edges.values()
                     if e["dist"] > 0), default=1.0)

    def h(a, b):
        direct = graph.vertices[a].distance_to(graph.vertices[b])
        if criterion == "dist":
            return direct
        if criterion == "time":
            return direct / max_speed
        return direct * min_ratio
    return h


def a_star(graph, start, goal, criterion="dist"):
    """A* — Дейкстра, которой помогает эвристика по координатам."""
    if start not in graph.vertices or goal not in graph.vertices:
        return None, inf, 0
    h = heuristic_fn(graph, criterion)
    best = {start: 0.0}
    prev = {}
    pq = [(h(start, goal), start)]
    expanded = 0
    while pq:
        f, u = heapq.heappop(pq)
        g = best.get(u, inf)
        if f - h(u, goal) > g + 1e-9:
            continue                       # устаревшая запись
        if u == goal:
            return _reconstruct(prev, start, goal), g, expanded
        expanded += 1
        for v in graph.neighbors(u):
            ng = g + graph.weight(u, v, criterion)
            if ng < best.get(v, inf):
                best[v] = ng
                prev[v] = u
                heapq.heappush(pq, (ng + h(v, goal), v))
    return None, inf, expanded


def floyd_warshall(graph, criterion="dist"):
    """Кратчайшие пути между всеми парами: матрица расстояний и матрица next
    для восстановления маршрутов. Тройной цикл: промежуточная вершина k —
    внешняя, потому что таблица должна быть досчитана через k-1 вершин."""
    names = sorted(graph.vertices)
    dist = {i: {j: (0.0 if i == j else inf) for j in names} for i in names}
    nxt = {i: {j: None for j in names} for i in names}
    for (s, d), w in graph.edges.items():
        if w[criterion] < dist[s][d]:
            dist[s][d] = w[criterion]
            nxt[s][d] = d
    for k in names:
        for i in names:
            dik = dist[i][k]
            if dik == inf:
                continue
            for j in names:
                alt = dik + dist[k][j]
                if alt < dist[i][j]:
                    dist[i][j] = alt
                    nxt[i][j] = nxt[i][k]
    return dist, nxt


def floyd_path(nxt, i, j):
    """Восстановление маршрута по матрице next."""
    if i == j:
        return [i]
    if nxt[i][j] is None:
        return None
    path = [i]
    while i != j:
        i = nxt[i][j]
        path.append(i)
    return path
