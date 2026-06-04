# -*- coding: utf-8 -*-
"""집계 지표 계산."""
from __future__ import annotations
import statistics


def _summ(xs):
    return dict(
        total=round(sum(xs), 1),
        mean=round(statistics.mean(xs), 2),
        median=round(statistics.median(xs), 2),
        stdev=round(statistics.pstdev(xs), 2),
    )


def aggregate(states_alpha, states_random, sim_days):
    a_w = [s.total_wasted for s in states_alpha]
    r_w = [s.total_wasted for s in states_random]
    a_mean, r_mean = statistics.mean(a_w), statistics.mean(r_w)
    reduction = round((r_mean - a_mean) / r_mean * 100, 1) if r_mean else 0

    # 일별 평균 (1000명 평균) — 누적
    a_daily = [0.0] * sim_days
    r_daily = [0.0] * sim_days
    for s in states_alpha:
        c = 0.0
        for d in range(sim_days):
            c += s.wasted_by_day[d] if d < len(s.wasted_by_day) else 0
            a_daily[d] += c
    for s in states_random:
        c = 0.0
        for d in range(sim_days):
            c += s.wasted_by_day[d] if d < len(s.wasted_by_day) else 0
            r_daily[d] += c
    n = len(states_alpha)
    a_daily = [round(x / n, 1) for x in a_daily]
    r_daily = [round(x / n, 1) for x in r_daily]

    # 카테고리별
    cats = set()
    for s in states_alpha + states_random:
        cats.update(s.wasted_by_category)
    cat_a, cat_r = {}, {}
    for c in cats:
        cat_a[c] = round(sum(s.wasted_by_category.get(c, 0) for s in states_alpha) / n, 1)
        cat_r[c] = round(sum(s.wasted_by_category.get(c, 0) for s in states_random) / n, 1)

    saved = [r - a for a, r in zip(a_w, r_w)]
    improved = sum(1 for x in saved if x > 1e-9)

    def imp(attr_a, attr_r):
        va = statistics.mean([getattr(s, attr_a) for s in states_alpha])
        vr = statistics.mean([getattr(s, attr_r) for s in states_random])
        return dict(algorithm=round(va, 1), random=round(vr, 1),
                    reduction_pct=round((vr - va) / vr * 100, 1) if vr else 0)

    return {
        "config": {"n_users": n, "sim_days": sim_days},
        "headline": {
            "reduction_pct": reduction,
            "algo_mean_g": round(a_mean, 1),
            "rand_mean_g": round(r_mean, 1),
            "users_improved": improved,
            "users_improved_pct": round(improved / n * 100, 1),
        },
        "waste_g": {"algorithm": _summ(a_w), "random": _summ(r_w)},
        "cooked": {"algorithm": _summ([s.cooked for s in states_alpha]),
                   "random": _summ([s.cooked for s in states_random])},
        "price": imp("wasted_price", "wasted_price"),
        "co2": imp("wasted_co2", "wasted_co2"),
        "water": imp("wasted_water", "wasted_water"),
        "daily_cumulative_g": {"algorithm": a_daily, "random": r_daily},
        "by_category": {"algorithm": cat_a, "random": cat_r},
        "distribution_g": {"algorithm": a_w, "random": r_w},
    }
