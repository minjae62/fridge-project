# 모델 가정별 절감률 민감도 분석 (어떤 레버가 효과 있는지)
import copy, random, statistics
from datetime import timedelta
import models, data_gen, engine, strategies
from models import load_fixtures, impact_index

im, rec = load_fixtures(); idx = impact_index(im)
from datetime import date
TODAY = date(2026,6,4); SIM=30; N=500; RESTOCK=7

def run(skip_prob, imminent_ratio, restock_every):
    # 패치
    orig_pick = strategies.pick_random
    def pick_random(state, recipes, sim_date, rng):
        ub = strategies.build_bitset(state.inventory)
        cook=[r for r in recipes if strategies.is_cookable(ub,r["recipe_bit"])]
        if not cook: return None
        crav=rng.choice(recipes)
        if any(r["id"]==crav["id"] for r in cook): return crav
        if rng.random()<skip_prob: return None
        return rng.choice(cook)
    strategies.pick_random=pick_random; engine.STRATEGIES["random"]=pick_random
    def gen(uid, master, today, rng):
        k=min(rng.randint(10,20),len(master)); sel=rng.sample(master,k=k); items=[]
        for i,ing in enumerate(sel):
            shelf=ing.get("default_shelf_days") or 7
            if i < max(1,int(k*imminent_ratio)):
                reg=today-timedelta(days=max(0,shelf-rng.randint(0,3)))
            else:
                reg=today-timedelta(days=rng.randint(0,max(1,shelf//2)))
            exp=reg+timedelta(days=shelf+rng.randint(-2,2))
            if exp<today: exp=today+timedelta(days=rng.randint(0,2))
            items.append(models.VirtualInventoryItem(ing["id"],ing["name"],ing["category"],ing["bit_id"],float(ing["risk_factor"]),round(rng.uniform(50,500),1),reg,exp))
        return models.UserState(uid,items)
    random.seed(42); a=[]; r=[]
    for uid in range(N):
        env=random.Random(42*100003+uid)
        base=gen(uid,im,TODAY,env)
        plan=data_gen.build_restock_plan(im,TODAY,SIM,restock_every,env)
        sa=copy.deepcopy(base); sb=copy.deepcopy(base)
        pa=random.Random(uid+1); pb=random.Random(uid+1)
        for d in range(SIM):
            sd=TODAY+timedelta(days=d); ri=plan.get(d)
            engine.step(sa,rec,sd,"alpha",idx,pa,ri); engine.step(sb,rec,sd,"random",idx,pb,ri)
        a.append(sa.total_wasted); r.append(sb.total_wasted)
    strategies.pick_random=orig_pick; engine.STRATEGIES["random"]=orig_pick
    am,rm=statistics.mean(a),statistics.mean(r)
    return round((rm-am)/rm*100,1), round(rm-am)

print("skip  임박%  보충주기  ->  절감률  (절감 g/인)")
for skip in [0.5, 0.8, 1.0]:
    for imm in [0.25, 0.4]:
        for rs in [7]:
            pct,g=run(skip,imm,rs)
            print(f" {skip:<4} {int(imm*100):<5} {rs:<8} -> {pct:>5}%   ({g}g)")
