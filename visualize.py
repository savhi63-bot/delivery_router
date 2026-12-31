# -*- coding: utf-8 -*-
"""Пункт 04: визуализация сети и маршрутов (matplotlib)."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from route_optimizer import route_metrics


def draw_map(graph, route=None, filename="route_map.png", title="Карта доставки"):
    """Рисует пункты, дороги и (если задан) оптимальный маршрут красным."""
    fig, ax = plt.subplots(figsize=(9, 6.5), layout="constrained")
    for (s, d), w in graph.edges.items():
        v1, v2 = graph.vertices[s], graph.vertices[d]
        ax.annotate("", xy=(v2.x, v2.y), xytext=(v1.x, v1.y),
                    arrowprops=dict(arrowstyle="->", color="#bbbbbb", lw=1))
        ax.text((v1.x + v2.x) / 2, (v1.y + v2.y) / 2 + 2.5,
                f"{w['dist']:.0f} км", fontsize=7, color="#777777",
                ha="center", va="center")
    for name, v in graph.vertices.items():
        is_depot = v.demand == 0
        ax.scatter(v.x, v.y, s=180 if is_depot else 90,
                   marker="*" if is_depot else "o",
                   color="#d62728" if is_depot else "#1f77b4",
                   zorder=3, edgecolors="white")
        ax.annotate(f"{name}\n{v.demand:g} кг", (v.x, v.y),
                    textcoords="offset points", xytext=(8, -12), fontsize=9)
    if route and len(route) > 1:
        for a, b in zip(route, route[1:]):
            v1, v2 = graph.vertices[a], graph.vertices[b]
            ax.annotate("", xy=(v2.x, v2.y), xytext=(v1.x, v1.y),
                        arrowprops=dict(arrowstyle="-|>", color="#d62728",
                                        lw=2.5, zorder=2))
        m = route_metrics(graph, route)
        label = (f"Маршрут: {' -> '.join(route)}\n"
                 f"{m['dist']:.0f} км, {m['time']:.0f} мин, {m['cost']:.0f} руб")
        ax.set_title(f"{title}\n{label}", fontsize=10)
    else:
        ax.set_title(title, fontsize=11)
    ax.set_xlabel("x, км")
    ax.set_ylabel("y, км")
    ax.set_aspect("equal")
    ax.grid(alpha=0.25)
    fig.savefig(filename, dpi=150)
    plt.close(fig)
    print(f"карта сохранена в файл {filename}")
