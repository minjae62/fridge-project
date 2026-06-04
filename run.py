# -*- coding: utf-8 -*-
"""
메인 실행 — 1,000명 × 30일 시뮬레이션.

  python run.py            # 시뮬레이션 + 콘솔 결과 + results.json 저장
  python run.py --show     # 끝나고 matplotlib 차트 팝업
"""
from __future__ import annotations
import sys
import json
import copy
import random
import statistics
import math
from datetime import date, timedelta
from pathlib import Path

from models import UserState, load_fixtures, impact_index
from data_gen import generate_user, build_restock_plan
from engine import step
from metrics import aggregate

HERE = Path(__file__).parent
SIM_DAYS = 30
N_USERS = 1000
SEED = 42
RESTOCK_EVERY = 7
TODAY = date(2026, 6, 4)

try:
    from tqdm import tqdm
except ImportError:
    def tqdm(x, **k):  # tqdm 없으면 그대로 진행
        return x


def run():
    random.seed(SEED)
    ingredient_master, recipes = load_fixtures()
    impact_idx = impact_index(ingredient_master)

    states_alpha, states_random = [], []
    demo_trace = None

    for uid in tqdm(range(N_USERS), desc="Simulating 1000 users x 30 days", ncols=70):
        env_rng = random.Random(SEED * 100003 + uid)   # 사용자별 환경 시드
        base = generate_user(uid, ingredient_master, TODAY, env_rng)
        plan = build_restock_plan(ingredient_master, TODAY, SIM_DAYS, RESTOCK_EVERY, env_rng)

        state_a = copy.deepcopy(base)
        state_b = copy.deepcopy(base)
        # 정책 rng는 두 전략 동일 시드 → 환경과 분리, 공정 비교
        prng_a = random.Random(uid + 1)
        prng_b = random.Random(uid + 1)

        trace = [] if (uid == 0) else None
        for d in range(SIM_DAYS):
            sim_date = TODAY + timedelta(days=d)
            ritems = plan.get(d)
            step(state_a, recipes, sim_date, "alpha", impact_idx, prng_a, ritems)
            step(state_b, recipes, sim_date, "random", impact_idx, prng_b, ritems)
            if trace is not None:
                trace.append({"day": d,
                              "inv": _snap(state_a.inventory, sim_date)})
        states_alpha.append(state_a)
        states_random.append(state_b)

    results = aggregate(states_alpha, states_random, SIM_DAYS)
    results["config"].update(seed=SEED, restock_every=RESTOCK_EVERY,
                             n_recipes=len(recipes), n_ingredients=len(ingredient_master))

    # 듀얼스크린 데모용 — α전략 대표 사용자의 조리 trace 재생성
    results["demo_trace"] = _build_demo_trace(ingredient_master, recipes, impact_idx)

    (HERE / "results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    _print_report(results)
    if "--show" in sys.argv:
        import visualize
        visualize.show(results)
    return results


def _snap(inv, sim_date):
    agg = {}
    for it in inv:
        if it.quantity <= 0:
            continue
        d = (it.expire_date - sim_date).days
        a = agg.setdefault(it.name, {"q": 0.0, "days": 99, "cat": it.category})
        a["q"] += it.quantity
        a["days"] = min(a["days"], d)
    return [{"name": k, "q": round(v["q"], 0), "days_left": v["days"], "cat": v["cat"]}
            for k, v in sorted(agg.items(), key=lambda x: x[1]["days"])]


def _build_demo_trace(ingredient_master, recipes, impact_idx):
    """단일 사용자(데모용)를 α전략으로 돌리며 요리 단계별 인벤토리 스냅샷 기록."""
    from strategies import pick_alpha_score
    from engine import cook_fifo, expire_check
    env_rng = random.Random(777)
    base = generate_user(99999, ingredient_master, TODAY, env_rng)
    plan = build_restock_plan(ingredient_master, TODAY, SIM_DAYS, RESTOCK_EVERY, env_rng)
    state = copy.deepcopy(base)
    prng = random.Random(1)
    initial = _snap(state.inventory, TODAY)
    steps = []
    for d in range(SIM_DAYS):
        sim_date = TODAY + timedelta(days=d)
        expire_check(state, sim_date, impact_idx)
        r = pick_alpha_score(state, recipes, sim_date, prng)
        if r:
            ings = [ri["name"] for ri in r["ingredients"]]
            cook_fifo(state, r)
            steps.append({"day": d, "recipe": r["name"], "ingredients": ings,
                          "inv": _snap(state.inventory, sim_date)})
        if plan.get(d):
            state.inventory.extend(copy.deepcopy(plan[d]))
        if len(steps) >= 12:
            break
    return {"initial": initial, "steps": steps,
            "recipe_ingredients": {r["name"]: [ri["name"] for ri in r["ingredients"]] for r in recipes}}


def _print_report(R):
    H = R["headline"]
    print("\n=== 시뮬레이션 결과 (30일, 1,000명) ===")
    print(f"α-스코어 전략 총 폐기량: {R['waste_g']['algorithm']['mean']:>8,.0f} g/인")
    print(f"무작위    전략 총 폐기량: {R['waste_g']['random']['mean']:>8,.0f} g/인")
    print(f"폐기량 절감률: {H['reduction_pct']}%")
    print(f"폐기 감소 사용자: {H['users_improved']}/{R['config']['n_users']} ({H['users_improved_pct']}%)")
    print(f"조리 횟수: α {R['cooked']['algorithm']['mean']} vs 무작위 {R['cooked']['random']['mean']}")
    print(f"절약 금액(추정): {R['price']['reduction_pct']}% / CO2 {R['co2']['reduction_pct']}% / 물 {R['water']['reduction_pct']}%")
    print("-> results.json 저장 완료\n")


if __name__ == "__main__":
    run()
