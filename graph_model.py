# -*- coding: utf-8 -*-
"""Пункты 01-02: сбор данных и моделирование графа доставки.

Пункт доставки — вершина с координатами (км) и потребностью в грузе (кг).
Дорога — ориентированное ребро с тремя весами: расстояние (км),
время в пути (мин) и стоимость (руб). Данные задаются вручную или
загружаются из файлов CSV и JSON.
"""

import csv
import json
import os

CRITERIA = ("dist", "time", "cost")
CRITERIA_NAMES = {"dist": "расстояние, км",
                  "time": "время, мин",
                  "cost": "стоимость, руб"}


class Vertex:
    """Пункт доставки: имя, координаты на карте, потребность в грузе."""

    def __init__(self, name, x=0.0, y=0.0, demand=0.0):
        self.name = name
        self.x = float(x)
        self.y = float(y)
        self.demand = float(demand)

    def distance_to(self, other):
        """Евклидово расстояние по координатам — эвристика для A*."""
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5

    def __repr__(self):
        return f"{self.name} ({self.x:g}; {self.y:g}), груз {self.demand:g} кг"


class DeliveryGraph:
    """Взвешенный ориентированный граф пунктов доставки."""

    def __init__(self, title=""):
        self.title = title
        self.vertices = {}   # имя -> Vertex
        self.edges = {}      # (откуда, куда) -> {dist, time, cost}

    # ---------- построение ----------

    def add_vertex(self, name, x=0.0, y=0.0, demand=0.0):
        if name in self.vertices:
            return False
        self.vertices[name] = Vertex(name, x, y, demand)
        return True

    def remove_vertex(self, name):
        """Удаляет вершину и все её рёбра."""
        if name not in self.vertices:
            return False
        del self.vertices[name]
        self.edges = {e: w for e, w in self.edges.items() if name not in e}
        return True

    def add_edge(self, src, dst, dist, time_min, cost):
        for name in (src, dst):
            if name not in self.vertices:
                raise KeyError(f"вершина {name!r} не задана — сначала add_vertex")
        key = (src, dst)
        if key in self.edges:
            return False
        self.edges[key] = {"dist": float(dist),
                           "time": float(time_min),
                           "cost": float(cost)}
        return True

    def remove_edge(self, src, dst):
        return self.edges.pop((src, dst), None) is not None

    def neighbors(self, name):
        """Пункты, куда ведут рёбра из name."""
        return [dst for (s, dst) in self.edges if s == name]

    def weight(self, src, dst, criterion="dist"):
        return self.edges[(src, dst)][criterion]

    # ---------- ввод из файлов ----------

    @classmethod
    def from_csv(cls, path):
        """Формат CSV с разделителем ';':
        строки point;имя;x;y;груз  и  edge;откуда;куда;км;мин;руб."""
        g = cls(os.path.splitext(os.path.basename(path))[0])
        with open(path, encoding="utf-8-sig") as f:
            for row in csv.reader(f, delimiter=";"):
                if not row or row[0].strip().startswith("#"):
                    continue
                kind = row[0].strip().lower()
                if kind == "point":
                    g.add_vertex(row[1].strip(), row[2], row[3], row[4] or 0)
                elif kind == "edge":
                    g.add_edge(row[5].strip(), row[6].strip(), row[7], row[8], row[9])
        return g

    @classmethod
    def from_json(cls, path):
        g = cls(os.path.splitext(os.path.basename(path))[0])
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for p in data.get("points", []):
            g.add_vertex(p["name"], p.get("x", 0), p.get("y", 0), p.get("demand", 0))
        for e in data.get("edges", []):
            g.add_edge(e["src"], e["dst"], e["dist"], e["time"], e["cost"])
        return g

    def to_json(self, path):
        data = {
            "points": [{"name": v.name, "x": v.x, "y": v.y, "demand": v.demand}
                       for v in self.vertices.values()],
            "edges": [{"src": s, "dst": d, **w} for (s, d), w in self.edges.items()],
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ---------- печать ----------

    def __str__(self):
        width = max(len(n) for n in self.vertices) if self.vertices else 1
        lines = []
        for (s, d), w in sorted(self.edges.items()):
            lines.append(f"  {s:<{width}} -> {d:<{width}}  "
                         f"{w['dist']:>6.0f} км  {w['time']:>5.0f} мин  "
                         f"{w['cost']:>6.0f} руб")
        return (f"DeliveryGraph({self.title}): вершин {len(self.vertices)}, "
                f"рёбер {len(self.edges)}\n" + "\n".join(lines)) if lines else \
               f"DeliveryGraph({self.title}): вершин {len(self.vertices)}, рёбер нет"
