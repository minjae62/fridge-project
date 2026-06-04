# -*- coding: utf-8 -*-
"""가상 사용자 인벤토리 생성."""
from __future__ import annotations
import random
from datetime import date, timedelta
from models import VirtualInventoryItem, UserState

INIT_LOTS = (20, 35)      # 초기 냉장고 lot 수 (중복 재료 허용)
RESTOCK_ITEMS = (6, 12)   # 주간 장보기 1회당 추가 품목 수


def _mk_item(ing, reg, exp, rng):
    return VirtualInventoryItem(
        ingredient_master_id=ing["id"],
        name=ing["name"],
        category=ing["category"],
        bit_id=ing["bit_id"],
        risk_factor=float(ing["risk_factor"]),
        quantity=round(rng.uniform(50, 500), 1),
        registered_date=reg,
        expire_date=exp,
    )


def generate_user(user_id: int, ingredient_master: list, today: date,
                  rng: random.Random) -> UserState:
    """초기 20~35개 lot. 같은 재료가 여러 lot으로 들어올 수 있음(중복 허용).
       약 25%는 임박 상태로 시작."""
    k = rng.randint(*INIT_LOTS)
    selected = rng.choices(ingredient_master, k=k)   # 중복 허용 (full fridge)
    items = []
    for i, ing in enumerate(selected):
        shelf = ing.get("default_shelf_days") or 7
        if i < max(1, int(k * 0.25)):
            registered = today - timedelta(days=max(0, shelf - rng.randint(0, 3)))
        else:
            registered = today - timedelta(days=rng.randint(0, max(1, shelf // 2)))
        expire = registered + timedelta(days=shelf + rng.randint(-2, 2))
        if expire < today:
            expire = today + timedelta(days=rng.randint(0, 2))
        items.append(_mk_item(ing, registered, expire, rng))
    return UserState(user_id=user_id, inventory=items)


def build_restock_plan(ingredient_master: list, today: date, sim_days: int,
                       restock_every: int, rng: random.Random) -> dict:
    """주간 장보기 이벤트 사전 생성 (두 전략 공유 -> 공정 비교).
       반환: {day_offset: [VirtualInventoryItem, ...]}"""
    plan = {}
    for day_offset in range(1, sim_days):
        if day_offset % restock_every == 0:
            sim_date = today + timedelta(days=day_offset)
            items = []
            for ing in rng.choices(ingredient_master, k=rng.randint(*RESTOCK_ITEMS)):
                shelf = ing.get("default_shelf_days") or 7
                expire = sim_date + timedelta(days=shelf + rng.randint(-2, 2))
                items.append(_mk_item(ing, sim_date, expire, rng))
            plan[day_offset] = items
    return plan
