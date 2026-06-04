# -*- coding: utf-8 -*-
"""1일 단위 시뮬레이션 엔진 — 만료 체크 → 추천 → 차감 → (보충)."""
from __future__ import annotations
import copy
from strategies import pick_alpha_score, pick_random

STRATEGIES = {"alpha": pick_alpha_score, "random": pick_random}


def expire_check(state, sim_date, impact_idx):
    """expire_date < sim_date 인 항목 폐기 집계 후 제거."""
    wasted_today = 0.0
    survivors = []
    for item in state.inventory:
        if item.expire_date < sim_date and item.quantity > 0:
            q = item.quantity
            wasted_today += q
            state.total_wasted += q
            state.wasted_by_category[item.category] = \
                state.wasted_by_category.get(item.category, 0.0) + q
            imp = impact_idx.get(item.ingredient_master_id, {})
            state.wasted_price += imp.get("price", 5.0) * q
            state.wasted_co2 += imp.get("co2", 0.001) * q
            state.wasted_water += imp.get("water", 0.5) * q
        else:
            survivors.append(item)
    state.inventory = survivors
    state.wasted_by_day.append(round(wasted_today, 1))
    return wasted_today


def cook_fifo(state, recipe, fifo=True):
    """차감 로직.
       fifo=True  -> 우리 앱(cooking_service): expire_date 오름차순(임박분 먼저).
       fifo=False -> 무앱 사용자: 신선한(최근) 것부터 꺼내 씀 -> 임박분 방치."""
    for ri in recipe["ingredients"]:
        mid = ri["ingredient_master_id"]
        need = ri["quantity"]
        lots = sorted([it for it in state.inventory if it.ingredient_master_id == mid],
                      key=lambda it: it.expire_date, reverse=not fifo)
        for lot in lots:
            if need <= 0:
                break
            take = min(lot.quantity, need)
            lot.quantity -= take
            need -= take
    state.inventory = [it for it in state.inventory if it.quantity > 0.01]
    state.cooked += 1


def step(state, recipes, sim_date, strategy, impact_idx,
         policy_rng, restock_items=None):
    """하루 처리. restock_items: 이 날 추가될(사전 생성된, 두 전략 공유) 재료 목록."""
    # 1) 만료 폐기
    expire_check(state, sim_date, impact_idx)
    # 2) 추천 (policy_rng는 환경과 분리 — 무작위 전략 내부 추첨용)
    recipe = STRATEGIES[strategy](state, recipes, sim_date, policy_rng)
    # 3) 요리 (앱은 FIFO, 무작위 전략은 신선분 먼저 = FIFO 미적용)
    if recipe:
        cook_fifo(state, recipe, fifo=(strategy == "alpha"))
    # 4) 보충 (사전 생성된 동일 장보기 이벤트 적용 → 공정 비교)
    if restock_items:
        state.inventory.extend(copy.deepcopy(restock_items))
