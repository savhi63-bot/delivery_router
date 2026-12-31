# -*- coding: utf-8 -*-
"""Пункт 05: проверка корректности на тестовых данных."""

from math import inf

from graph_model import DeliveryGraph
from algorithms import dijkstra, a_star, floyd_warshall, floyd_path
from route_optimizer import multi_point_route, route_metrics, check_constraints, split_into_trips
from visualize import draw_map

DEPOT = "Сергиев Посад"


def build_manual():
    """Данные, заданные вручную — те же, что в CSV и JSON."""
    g = DeliveryGraph("тест вручную")
    for name, x, y, d in [("Сергиев Посад", 0, 0, 0), ("Дмитров", 35, -10, 30),
                          ("Александров", 40, 25, 40), ("Калязин", 95, 5, 25),
                          ("Переславль-Залесский", 105, 40, 55), ("Москва", 5, -70, 60)]:
        g.add_vertex(name, x, y, d)
    roads = [("Сергиев Посад", "Дмитров", 40, 50, 800),
             ("Сергиев Посад", "Александров", 45, 60, 900),
             ("Сергиев Посад", "Москва", 75, 70, 1500),
             ("Дмитров", "Москва", 60, 75, 1200),
             ("Дмитров", "Калязин", 70, 80, 1400),
             ("Александров", "Переславль-Залесский", 70, 85, 1400),
             ("Калязин", "Переславль-Залесский", 45, 55, 900),
             ("Калязин", "Москва", 110, 120, 2200)]
    for s, d, dist, t, c in roads:
        g.add_edge(s, d, dist, t, c)      # двухсторонние дороги
        g.add_edge(d, s, dist, t, c)
    return g


def main():
    ok = lambda cond: "True" if cond else "False"

    # --- данные из трёх источников совпадают ---
    manual = build_manual()
    from_json = DeliveryGraph.from_json("route_points.json")
    from_csv = DeliveryGraph.from_csv("route_points.csv")
    same = (from_json.edges == manual.edges and
            {n: (v.x, v.y, v.demand) for n, v in from_json.vertices.items()} ==
            {n: (v.x, v.y, v.demand) for n, v in manual.vertices.items()} and
            from_csv.edges == manual.edges and
            {n: (v.x, v.y, v.demand) for n, v in from_csv.vertices.items()} ==
            {n: (v.x, v.y, v.demand) for n, v in manual.vertices.items()})
    print(f"CSV, JSON и ручной ввод дают одинаковый граф: {ok(same)}")

    # --- Дейкстра по трём критериям ---
    p, w, exp = dijkstra(manual, DEPOT, "Переславль-Залесский", "dist")
    print(f"Дейкстра по расстоянию: {' -> '.join(p)}, {w:g} км "
          f"(раскрыто вершин: {exp})")
    print(f"  ожидаемый путь через Александров (115 км): "
          f"{ok(p == [DEPOT, 'Александров', 'Переславль-Залесский'] and w == 115)}")
    p2, w2, _ = dijkstra(manual, DEPOT, "Москва", "time")
    print(f"Дейкстра по времени до Москвы: {' -> '.join(p2)}, {w2:g} мин "
          f"(прямая дорога быстрее объезда): {ok(p2 == [DEPOT, 'Москва'] and w2 == 70)}")
    p3, w3, _ = dijkstra(manual, DEPOT, "Калязин", "cost")
    print(f"Дейкстра по стоимости до Калязина: {' -> '.join(p3)}, {w3:g} руб "
          f"(через Дмитров дешевле прямой через Москву): "
          f"{ok(p3 == [DEPOT, 'Дмитров', 'Калязин'] and w3 == 2200)}")
    p4, w4, _ = dijkstra(manual, DEPOT, "Несуществующий", "dist")
    print(f"Дейкстра к несуществующему пункту: {p4}, {ok(p4 is None)}")

    # --- Флойд-Уоршелл совпадает с Дейкстрой на всех парах ---
    dist, nxt = floyd_warshall(manual, "dist")
    agree = True
    for i in manual.vertices:
        for j in manual.vertices:
            pd, wd, _ = dijkstra(manual, i, j, "dist")
            agree &= ((dist[i][j] == inf and pd is None) or
                      (dist[i][j] == wd and floyd_path(nxt, i, j) == pd))
    print(f"Флойд-Уоршелл совпадает с Дейкстрой на всех 36 парах: {ok(bool(agree))}")
    print(f"  СП -> Переславль по Флойду: {dist[DEPOT]['Переславль-Залесский']:g} км, "
          f"путь {' -> '.join(floyd_path(nxt, DEPOT, 'Переславль-Залесский'))}")

    # --- A* даёт тот же результат, но раскрывает меньше вершин ---
    pa, wa, ea = a_star(manual, DEPOT, "Переславль-Залесский", "dist")
    print(f"A* по расстоянию: {' -> '.join(pa)}, {wa:g} км, раскрыто вершин: {ea} "
          f"(у Дейкстры: {exp}) — тот же путь и меньше работы: "
          f"{ok(pa == p and wa == w and ea <= exp)}")
    pa2, wa2, _ = a_star(manual, DEPOT, "Москва", "time")
    print(f"A* по времени до Москвы: {wa2:g} мин — совпадает с Дейкстрой: "
          f"{ok(pa2 == p2 and wa2 == w2)}")

    # --- оптимизация по критериям ---
    m75 = route_metrics(manual, [DEPOT, "Москва"])
    print(f"прямая СП -> Москва: {m75['dist']:.0f} км, {m75['time']:.0f} мин, "
          f"{m75['cost']:.0f} руб")
    pd2, wd2, _ = dijkstra(manual, DEPOT, "Москва", "dist")
    print(f"оптимум по расстоянию тот же: {ok(pd2 == [DEPOT, 'Москва'])}")

    # --- объезд всех пунктов и ограничения ---
    all_points = [n for n, v in manual.vertices.items() if v.demand > 0]
    stops, path, total = multi_point_route(manual, DEPOT, all_points, "dist")
    print(f"объезд всех 5 пунктов (жадный + 2-opt): {' -> '.join(stops)}, {total:g} км")
    load_all = sum(manual.vertices[p].demand for p in all_points)
    print(f"суммарный груз всех пунктов: {load_all:g} кг")
    ok_c, problems, load, m = check_constraints(manual, stops, path, capacity=100)
    print(f"лимит 100 кг для одного рейса: соблюдено? {ok(ok_c)} — {problems[0]}")
    trips = split_into_trips(manual, DEPOT, all_points, capacity=100)
    total_load = 0.0
    for n, t in enumerate(trips, 1):
        total_load += t["load"]
        c_ok, probs, _, _ = check_constraints(manual, t["stops"], t["path"], capacity=100)
        print(f"  рейс {n}: {' -> '.join(t['stops'])}, груз {t['load']:g} кг, "
              f"{t['metrics']['dist']:.0f} км, {t['metrics']['time']:.0f} мин, "
              f"ограничение: {ok(c_ok)}")
    print(f"груз по рейсам распределён полностью: {ok(abs(total_load - load_all) < 1e-9)}")
    ok_t, probs_t, _, mt = check_constraints(manual, trips[0]["stops"], trips[0]["path"],
                                             capacity=inf, time_limit=150)
    print(f"лимит времени 150 мин на рейс 1: {ok(ok_t)} — {probs_t}")

    # --- карта ---
    draw_map(manual, path, "route_map.png", "Объезд всех пунктов")
    print("все проверки выполнены")


if __name__ == "__main__":
    main()
