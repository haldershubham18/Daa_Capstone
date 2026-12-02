"""Plain-ASCII formatters for console output (safe on any Windows / Linux terminal)."""
from __future__ import annotations


def fmt_table(headers, rows) -> str:
    rows = [[str(c) for c in r] for r in rows]
    widths = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    line = "-+-".join("-" * w for w in widths)
    out = [" | ".join(h.ljust(w) for h, w in zip(headers, widths)), line]
    out += [" | ".join(c.ljust(w) for c, w in zip(r, widths)) for r in rows]
    return "\n".join(out)


def _limit(rows, limit):
    if limit and len(rows) > limit:
        return rows[:limit], f"... ({len(rows) - limit} more rows not shown)"
    return rows, ""


def banner(title: str, ch: str = "=") -> str:
    return f"{ch * 78}\n{title}\n{ch * 78}"


def fmt_dataset_summary(ds, limit=25) -> str:
    total_w = sum(p.weight for p in ds.parcels)
    rows, more = _limit([[p.parcel_id, p.destination, p.weight, p.priority, p.deadline_hrs, p.value]
                         for p in ds.parcels], limit)
    out = [f"Dataset          : {ds.name}",
           f"Road graph       : {ds.graph.num_nodes} nodes, {ds.graph.num_edges} edges (depot = {ds.depot})",
           f"Vehicle          : capacity {ds.capacity} kg | speed {ds.speed_kmph:g} km/h | "
           f"{ds.service_minutes:g} min service per stop",
           f"Parcels          : {len(ds.parcels)} (total weight {total_w} kg)", "",
           fmt_table(["ID", "Destination", "Weight kg", "Priority", "Deadline h", "Value"], rows)]
    if more:
        out.append(more)
    return "\n".join(out)


def fmt_sorting(plan, limit=25) -> str:
    pos = {p.parcel_id: i + 1 for i, p in enumerate(plan.sorted_parcels)}
    rows, more = _limit([[i + 1, p.parcel_id, p.destination, p.deadline_hrs, p.priority, p.weight]
                         for i, p in enumerate(plan.sorted_parcels)], limit)
    out = ["Merge sort: earliest deadline first, ties -> higher priority first (stable)", "",
           fmt_table(["Rank", "ID", "Destination", "Deadline h", "Priority", "Weight kg"], rows)]
    if more:
        out.append(more)
    return "\n".join(out)


def fmt_knapsack(plan, limit=25) -> str:
    ks = plan.knapsack
    rows, more = _limit([[p.parcel_id, p.destination, p.weight, p.value, p.deadline_hrs, p.priority]
                         for p in ks.selected], limit)
    out = [f"0/1 knapsack (dynamic programming) - vehicle capacity {ks.capacity} kg",
           f"Best total value : {ks.best_value}",
           f"Weight loaded    : {ks.total_weight} / {ks.capacity} kg",
           f"Parcels loaded   : {len(ks.selected)} of {len(ks.items)}", "",
           fmt_table(["ID", "Destination", "Weight kg", "Value", "Deadline h", "Priority"], rows)]
    if more:
        out.append(more)
    left = [p.parcel_id for p in ks.rejected]
    shown = ", ".join(left[:20]) + (f", ... (+{len(left) - 20})" if len(left) > 20 else "")
    out += ["", f"Left for later trips ({len(left)}): {shown if left else 'none'}"]
    return "\n".join(out)


def fmt_dp_table(plan) -> str:
    ks = plan.knapsack
    cap = ks.capacity
    head = ["item \\ cap"] + [str(c) for c in range(cap + 1)]
    lab_w = 20
    out = ["DP table  dp[i][c] = best value using the first i parcels with c kg free", ""]
    out.append(head[0].ljust(lab_w) + "".join(h.rjust(4) for h in head[1:]))
    out.append("-" * (lab_w + 4 * (cap + 1)))
    for i, row in enumerate(ks.table):
        label = "0 (no parcels)" if i == 0 else f"{i} {ks.items[i-1].parcel_id} w{ks.items[i-1].weight} v{ks.items[i-1].value}"
        out.append(label.ljust(lab_w) + "".join(str(v).rjust(4) for v in row))
    out += ["", f"Answer = dp[{len(ks.items)}][{cap}] = {ks.best_value}"]
    return "\n".join(out)


def fmt_route(plan, limit=25) -> str:
    r = plan.route
    if r is None:
        return "No parcels loaded - no route needed."
    n_cust = len(r.stops) - 1
    out = [f"Stops to visit ({n_cust} customer{'s' if n_cust != 1 else ''} + depot): {', '.join(r.stops)}", ""]
    if len(r.stops) <= 10:
        out.append("Pairwise shortest distances from Dijkstra (km):")
        rows = [[a] + [f"{r.matrix[a][b]:.1f}" for b in r.stops] for a in r.stops]
        out += [fmt_table([""] + list(r.stops), rows), ""]
    out.append("Nearest-neighbour tour : " + " -> ".join(r.tour))
    rows, more = _limit([[i + 1, l.frm, l.to, f"{l.distance:.1f}", " > ".join(l.path)]
                         for i, l in enumerate(r.legs)], limit)
    out += ["", fmt_table(["Leg", "From", "To", "km", "Road path (Dijkstra)"], rows)]
    if more:
        out.append(more)
    out += ["", f"Total route length : {r.total_distance:.1f} km",
            f"Road nodes passed  : {len(r.full_path)} (incl. junctions and the return to depot)"]
    return "\n".join(out)


def fmt_deliveries(plan, limit=25) -> str:
    if not plan.deliveries:
        return ""
    rows, more = _limit([[d.parcel.parcel_id, d.parcel.destination, f"{d.arrival_hrs:.2f}",
                          d.parcel.deadline_hrs, "on time" if d.on_time else "LATE"]
                         for d in plan.deliveries], limit)
    late = sum(1 for d in plan.deliveries if not d.on_time)
    out = [fmt_table(["Parcel", "Stop", "Arrival h", "Deadline h", "Status"], rows)]
    if more:
        out.append(more)
    out += ["", f"Trip finishes back at depot at {plan.finish_hrs:.2f} h | late parcels: {late}"]
    return "\n".join(out)


def fmt_timings(plan) -> str:
    t = plan.timings
    rows = [["Merge sort (parcels)", f"{t['sort_ms']:.3f}"],
            ["Knapsack DP", f"{t['knapsack_ms']:.3f}"],
            ["Dijkstra distance matrix", f"{t['matrix_ms']:.3f}"],
            ["Nearest-neighbour tour", f"{t['tsp_ms']:.3f}"],
            ["TOTAL", f"{t['total_ms']:.3f}"]]
    return fmt_table(["Step", "Time (ms)"], rows)


def fmt_trip(plan, limit=25) -> str:
    parts = [banner(f"TRIP {plan.trip_no}  (departs at {plan.start_hrs:.2f} h)", "-"),
             "[Phase 2] Prioritisation", fmt_sorting(plan, limit), "",
             "[Phase 2] Box filling", fmt_knapsack(plan, limit), "",
             "[Phase 3] Route", fmt_route(plan, limit), "",
             "[Phase 3] Delivery schedule", fmt_deliveries(plan, limit), "",
             "[Phase 4] Step timings", fmt_timings(plan)]
    return "\n".join(parts)


def fmt_trip_summary(plans, leftover) -> str:
    rows = []
    for p in plans:
        late = sum(1 for d in p.deliveries if not d.on_time)
        rows.append([p.trip_no, len(p.knapsack.selected), p.knapsack.total_weight,
                     p.knapsack.best_value, len(p.route.stops) - 1,
                     f"{p.route.total_distance:.1f}", f"{p.start_hrs:.2f}", f"{p.finish_hrs:.2f}", late])
    rows.append(["ALL", sum(len(p.knapsack.selected) for p in plans),
                 sum(p.knapsack.total_weight for p in plans), sum(p.knapsack.best_value for p in plans),
                 "", f"{sum(p.route.total_distance for p in plans):.1f}", "", "",
                 sum(1 for p in plans for d in p.deliveries if not d.on_time)])
    out = [fmt_table(["Trip", "Parcels", "Kg", "Value", "Stops", "Route km", "Depart h", "Return h", "Late"], rows)]
    out.append(f"Undeliverable parcels (heavier than the vehicle): {len(leftover)}")
    return "\n".join(out)
