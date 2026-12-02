"""Charts and images.  matplotlib is imported lazily so the planner itself runs without it."""
from __future__ import annotations


def _plt():
    import matplotlib
    matplotlib.use("Agg")          # headless backend: write files only, never open a window
    import matplotlib.pyplot as plt
    return plt


# ---------------------------------------------------------------- route map
def plot_route_map(ds, plan, path, title=None):
    plt = _plt()
    g = ds.graph
    if not g.coords:
        raise ValueError("this dataset has no coordinates - cannot draw a map")
    fig, ax = plt.subplots(figsize=(9.5, 7.5), dpi=150)
    small = g.num_nodes <= 15

    drawn = set()
    for u, nbrs in g.adj.items():
        for v, w in nbrs:
            key = tuple(sorted((u, v)))
            if key in drawn:
                continue
            drawn.add(key)
            (x1, y1), (x2, y2) = g.coords[u], g.coords[v]
            ax.plot([x1, x2], [y1, y2], color="#c8c8c8", lw=1.2, zorder=1)
            if small:
                ax.text((x1 + x2) / 2, (y1 + y2) / 2, f"{w:g}", fontsize=6.5, color="#888888",
                        ha="center", va="center", zorder=6,
                        bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="#dddddd", alpha=0.95))

    cmap = plt.get_cmap("tab10")
    for i, leg in enumerate(plan.route.legs):
        xs = [g.coords[n][0] for n in leg.path]
        ys = [g.coords[n][1] for n in leg.path]
        ax.plot(xs, ys, color=cmap(i % 10), lw=3.2, alpha=0.9, zorder=3, solid_capstyle="round")
        if len(xs) >= 2:                      # arrow on the last segment of every leg
            ax.annotate("", xy=(xs[-1], ys[-1]), xytext=(xs[-2], ys[-2]),
                        arrowprops=dict(arrowstyle="-|>", color=cmap(i % 10), lw=2), zorder=4)

    selected_dest = {p.destination for p in plan.knapsack.selected}
    has_parcels = {p.destination for p in ds.parcels}
    for node, (x, y) in g.coords.items():
        if node == ds.depot:
            ax.scatter(x, y, s=230, marker="s", color="#d62728", zorder=5, edgecolor="black")
        elif node in selected_dest:
            ax.scatter(x, y, s=130, color="#2ca02c", zorder=5, edgecolor="black")
        elif node in has_parcels:
            ax.scatter(x, y, s=90, color="#8da0cb", zorder=5, edgecolor="black")
        else:
            ax.scatter(x, y, s=35, marker="D", color="#e5e5e5", zorder=5, edgecolor="#888888")
        if small or node in selected_dest or node == ds.depot:
            ax.text(x, y - (0.45 if small else 1.4), node, fontsize=8 if small else 6, ha="center",
                    va="top", zorder=6, fontweight="bold" if node == ds.depot else "normal")
    for order, node in enumerate(plan.route.tour[1:-1], 1):
        x, y = g.coords[node]
        ax.text(x, y, str(order), fontsize=7 if small else 5.5, color="white", ha="center", va="center",
                fontweight="bold", zorder=7)

    ax.margins(0.1)
    ax.set_aspect("equal")
    ax.set_xlabel("x (km)")
    ax.set_ylabel("y (km)")
    ax.set_title(title or f"Trip {plan.trip_no} route on {ds.name}  -  "
                 f"{plan.route.total_distance:.1f} km, {len(plan.route.tour) - 2} stops (numbers = visiting order)")
    from matplotlib.lines import Line2D
    ax.legend(handles=[
        Line2D([0], [0], marker="s", color="w", markerfacecolor="#d62728", markeredgecolor="black", markersize=10, label="Depot"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#2ca02c", markeredgecolor="black", markersize=9, label="Stop on this trip"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#8da0cb", markeredgecolor="black", markersize=8, label="Parcel waits for later trip"),
        Line2D([0], [0], marker="D", color="w", markerfacecolor="#e5e5e5", markeredgecolor="#888888", markersize=6, label="Road junction / no parcel"),
    ], loc="best", fontsize=7.5, framealpha=0.9)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------- benchmark charts
def plot_sorting(res, path):
    plt = _plt()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.6), dpi=150)
    sizes = res["sizes"]
    styles = {"insertion": ("Insertion sort  O(n^2)", "tab:red", "o"),
              "merge": ("Merge sort  O(n log n)  [used]", "tab:green", "s"),
              "quick": ("Quick sort  O(n log n) avg", "tab:blue", "^"),
              "timsort": ("Python sorted() (Timsort, reference)", "tab:gray", "x")}
    for k, (label, c, m) in styles.items():
        if k != "timsort":
            a1.plot(sizes, res[k], marker=m, color=c, label=label)
        a2.plot(sizes, res[k], marker=m, color=c, label=label)
    a1.set_title("Sorting parcels - runtime vs number of parcels")
    a2.set_title("Same data, log-log axes")
    a2.set_xscale("log"); a2.set_yscale("log")
    for a in (a1, a2):
        a.set_xlabel("number of parcels (n)"); a.set_ylabel("time (ms)"); a.grid(alpha=0.3)
    a1.legend(fontsize=8); a2.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_knapsack(res, path):
    plt = _plt()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.4), dpi=150)
    a1.plot(res["n_sizes"], res["vs_n"], marker="o", color="tab:purple")
    a1.set_title(f"Knapsack DP vs parcels n  (capacity fixed at {res['fixed_W']} kg)")
    a1.set_xlabel("number of parcels (n)")
    a2.plot(res["W_sizes"], res["vs_W"], marker="o", color="tab:orange")
    a2.set_title(f"Knapsack DP vs capacity W  ({res['fixed_n']} parcels)")
    a2.set_xlabel("vehicle capacity W (kg)")
    for a in (a1, a2):
        a.set_ylabel("time (ms)"); a.grid(alpha=0.3)
    fig.suptitle("Dynamic programming cost grows linearly in n and in W  ->  O(n*W)", fontsize=10)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_graph(res, path):
    plt = _plt()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.4), dpi=150)
    a1.plot(res["V_sizes"], res["single_dijkstra"], marker="o", color="tab:blue")
    a1.set_title("One Dijkstra run vs road-graph size")
    a1.set_xlabel("nodes V (edges ~ 2V)")
    a2.plot(res["k_sizes"], res["matrix"], marker="o", color="tab:blue", label="Dijkstra distance matrix  O(k (V+E) log V)")
    a2.plot(res["k_sizes"], res["nn"], marker="s", color="tab:red", label="Nearest-neighbour tour  O(k^2)")
    a2.set_title(f"Route planning vs number of stops k  (graph fixed at V={res['fixed_V']})")
    a2.set_xlabel("delivery stops (k)")
    a2.legend(fontsize=8)
    for a in (a1, a2):
        a.set_ylabel("time (ms)"); a.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def plot_pipeline(rows, path):
    """rows: list of dicts {name, parcels, nodes, sort_ms, knapsack_ms, matrix_ms, tsp_ms}."""
    plt = _plt()
    import numpy as np
    steps = [("sort_ms", "Merge sort", "tab:green"), ("knapsack_ms", "Knapsack DP", "tab:purple"),
             ("matrix_ms", "Dijkstra matrix", "tab:blue"), ("tsp_ms", "Nearest neighbour", "tab:red")]
    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=150)
    x = np.arange(len(rows))
    w = 0.2
    for i, (k, label, c) in enumerate(steps):
        vals = [r[k] for r in rows]
        bars = ax.bar(x + (i - 1.5) * w, vals, w, label=label, color=c)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v * 1.15, f"{v:.2f}", ha="center", fontsize=6.5)
    ax.set_yscale("log")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{r['name']}\n{r['parcels']} parcels, {r['nodes']} nodes" for r in rows])
    ax.set_ylabel("time per trip (ms, log scale)")
    ax.set_title("Where does the time go?  Cost of each major step on small / medium / large data")
    ax.grid(axis="y", alpha=0.3); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


# ---------------------------------------------------------------- terminal-style image
def render_terminal_image(text, path, title="mini-courier-planner  -  terminal", fontsize=8):
    """Draw real program output as a dark terminal window PNG (used for report screenshots)."""
    plt = _plt()
    lines = text.rstrip("\n").split("\n")
    char_w = fontsize * 0.602 / 72           # DejaVu Sans Mono advance width in inches
    line_h = fontsize * 1.2 * 1.18 / 72       # matplotlib line height with linespacing 1.18
    w_in = max(6.0, max(len(l) for l in lines) * char_w + 0.7)
    bar = 0.34
    h_in = len(lines) * line_h + bar + 0.5
    fig = plt.figure(figsize=(w_in, h_in), dpi=150, facecolor="#1e1e1e")
    fig.add_artist(plt.Rectangle((0, 1 - bar / h_in), 1, bar / h_in, transform=fig.transFigure,
                                 facecolor="#323232", edgecolor="none"))
    for i, c in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
        fig.text(0.012 + i * 0.018 * (8 / w_in) * 1.6, 1 - bar / 2 / h_in, "\u25cf", color=c,
                 fontsize=9, va="center", ha="left")
    fig.text(0.5, 1 - bar / 2 / h_in, title, color="#bbbbbb", fontsize=8, ha="center", va="center")
    fig.text(0.35 / w_in, 1 - (bar + 0.15) / h_in, "\n".join(lines), family="DejaVu Sans Mono",
             fontsize=fontsize, color="#d4d4d4", va="top", ha="left", linespacing=1.18)
    fig.savefig(path, facecolor=fig.get_facecolor())
    plt.close(fig)
