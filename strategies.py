# -*- coding: utf-8 -*-
"""
두 가지 소비 전략.

α-스코어 전략은 백엔드 recipe_service 의 로직을 그대로 옮긴 것이다.
실제 백엔드 레포가 같은 환경에 있으면 아래 import 한 줄로 교체해 코드 중복을 없앤다:

    from app.services.recipe_service import _calc_score, _filter_by_bitset

여기서는 백엔드 부재 시에도 단독 실행되도록 동일 수식을 재현해 둔다.
"""
from __future__ import annotations
import random
from datetime import date


# ============================================================
# 비트셋 — recipe_service._filter_by_bitset 대응
#   사용자가 가진 재료 비트 OR. 레시피 recipe_bit 가 부분집합이면 조리 가능.
# ============================================================
def build_bitset(inventory) -> int:
    bits = 0
    for item in inventory:
        if item.quantity > 0:
            bits |= (1 << item.bit_id)
    return bits


def is_cookable(user_bitset: int, recipe_bit: int) -> bool:
    return (user_bitset & recipe_bit) == recipe_bit


# ============================================================
# α-스코어 — recipe_service._calc_score 대응
#   score = Σ  risk_factor * quantity / (days_left^2 + 1)
#   임박(days_left 작음)·위험(risk 큼)·다량(quantity 큼) 재료를 쓰는 레시피일수록 높음.
# ============================================================
def _calc_score(recipe: dict, inventory, sim_date: date) -> float:
    total = 0.0
    for ri in recipe["ingredients"]:
        mid = ri["ingredient_master_id"]
        for item in inventory:
            if item.ingredient_master_id == mid and item.quantity > 0:
                days_left = max(1, (item.expire_date - sim_date).days)
                total += item.risk_factor * item.quantity / (days_left ** 2 + 1)
    return total


def pick_alpha_score(state, recipes, sim_date: date, rng: random.Random):
    """전략 A: 비트셋으로 조리가능 필터 → α-스코어 최대 레시피 추천."""
    user_bitset = build_bitset(state.inventory)
    cookable = [r for r in recipes if is_cookable(user_bitset, r["recipe_bit"])]
    if not cookable:
        return None
    return max(cookable, key=lambda r: _calc_score(r, state.inventory, sim_date))


def pick_random(state, recipes, sim_date: date, rng: random.Random):
    """전략 B: 순수 무작위 소비.
       유통기한·임박도·risk를 일절 보지 않고, 만들 수 있는 레시피 중 균등 무작위로 선택.
       (α-스코어와의 차이를 '레시피 선택 + FIFO 차감'으로만 한정한 깨끗한 대조군)"""
    user_bitset = build_bitset(state.inventory)
    cookable = [r for r in recipes if is_cookable(user_bitset, r["recipe_bit"])]
    if not cookable:
        return None
    return rng.choice(cookable)
