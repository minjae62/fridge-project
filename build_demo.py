# -*- coding: utf-8 -*-
"""results.json + 충분한 조리 단계를 가진 데모 사용자 trace -> scenario3_demo.html 생성."""
import json, copy, random
from datetime import timedelta
from pathlib import Path
from models import load_fixtures, impact_index
from data_gen import generate_user, build_restock_plan
from strategies import pick_alpha_score
from engine import cook_fifo, expire_check
import run as runmod

HERE = Path(__file__).parent
R = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
ingredient_master, recipes = load_fixtures()
impact_idx = impact_index(ingredient_master)
TODAY = runmod.TODAY

def snap(inv, sim_date):
    agg = {}
    for it in inv:
        if it.quantity <= 0: continue
        d = (it.expire_date - sim_date).days
        a = agg.setdefault(it.name, {"q":0.0,"days":99})
        a["q"] += it.quantity; a["days"] = min(a["days"], d)
    return [{"name":k,"q":round(v["q"]),"days_left":v["days"]} for k,v in sorted(agg.items(), key=lambda x:x[1]["days"])]

def trace_for(seed):
    env = random.Random(seed)
    base = generate_user(99000+seed, ingredient_master, TODAY, env)
    plan = build_restock_plan(ingredient_master, TODAY, 30, 7, env)
    st = copy.deepcopy(base); prng = random.Random(1)
    initial = snap(st.inventory, TODAY); steps=[]
    for d in range(30):
        sd = TODAY + timedelta(days=d)
        expire_check(st, sd, impact_idx)
        r = pick_alpha_score(st, recipes, sd, prng)
        if r:
            ings=[ri["name"] for ri in r["ingredients"]]
            cook_fifo(st, r)
            steps.append({"day":d,"recipe":r["name"],"ingredients":ings,"inv":snap(st.inventory, sd)})
        if plan.get(d): st.inventory.extend(copy.deepcopy(plan[d]))
        if len(steps)>=10: break
    return initial, steps

best=None
for s in range(0,400):
    init,steps=trace_for(s)
    if best is None or len(steps)>len(best[1]):
        best=(init,steps,s)
    if len(steps)>=8: break
initial,steps,used_seed = best

EMOJI={"돼지고기":"🥩","닭고기":"🍗","소고기":"🥩","우유":"🥛","버터":"🧈","달걀":"🥚","두부":"⬜",
"양파":"🧅","감자":"🥔","당근":"🥕","대파":"🌿","콩나물":"🌱","토마토":"🍅","상추":"🥬","쌀":"🍚","김치":"🥢"}
recipe_ing={r["name"]:[ri["name"] for ri in r["ingredients"]] for r in recipes}

payload={"R":R,"initial":initial,"steps":steps,"emoji":EMOJI,"recipeIng":recipe_ing}
DATA=json.dumps(payload, ensure_ascii=False)

TPL = HERE.joinpath("demo_template.html").read_text(encoding="utf-8")
html = TPL.replace("/*__DATA__*/null", DATA)
(HERE/"scenario3_demo.html").write_text(html, encoding="utf-8")
print(f"demo seed={used_seed} steps={len(steps)}  -> scenario3_demo.html ({len(html)} bytes)")
