# -*- coding: utf-8 -*-
"""공통 데이터 구조 + fixtures 로더."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
import json

FIX = Path(__file__).parent / "fixtures"


@dataclass
class VirtualInventoryItem:
    ingredient_master_id: int
    name: str
    category: str
    bit_id: int
    risk_factor: float          # 0.1 / 1 / 2 / 3 (ingredient_master 실제값)
    quantity: float             # g 기준 (단위 통일)
    registered_date: date
    expire_date: date


@dataclass
class UserState:
    user_id: int
    inventory: list             # list[VirtualInventoryItem]
    total_wasted: float = 0.0           # 누적 폐기량(g)
    wasted_by_day: list = field(default_factory=list)   # 일별 폐기량(g)
    wasted_by_category: dict = field(default_factory=dict)
    wasted_price: float = 0.0
    wasted_co2: float = 0.0
    wasted_water: float = 0.0
    cooked: int = 0


def load_fixtures():
    """ingredient_master.json, recipes.json 로드."""
    im = json.loads((FIX / "ingredient_master.json").read_text(encoding="utf-8"))
    recipes = json.loads((FIX / "recipes.json").read_text(encoding="utf-8"))
    return im, recipes


# 임팩트 환산용 인덱스 (per_g)
def impact_index(ingredient_master):
    idx = {}
    for ing in ingredient_master:
        idx[ing["id"]] = {
            "price": ing.get("price_per_g", 5.0),
            "co2": ing.get("co2_per_g", 0.001),
            "water": ing.get("water_per_g", 0.5),
            "category": ing["category"],
        }
    return idx
