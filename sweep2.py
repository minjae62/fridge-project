# 재고량/보충량 늘렸을 때 절감률 (중복 lot 허용)
import copy, random, statistics
from datetime import timedelta, date
import models, data_gen, engine, strategies
from models import load_fixtures, impact_index
im, rec = load_fixtures(); idx = impact_index(im)
TODAY=date(2026,6,4); SIM=30; N=500

def mk_item(ing, today, reg, exp, rng):
    return models.VirtualInventoryItem(ing["id"],ing["name"],ing["category"],ing["bit_id"],
        float(ing["risk_factor"]),round(rng.uniform(50,500),1),reg,exp)

def run(init_lo, init_hi, restock_lo, restock_hi):
    def gen(uid, master, today, rng):
        k=rng.randint(init_lo,init_hi); sel=rng.choices(master,k=k); items=[]
        for i,ing in enumerate(sel):
            shelf=ing.get("default_shelf_days") or 7
            if i<max(1,int(k*0.25)): reg=today-timedelta(days=max(0,shelf-rng.randint(0,3)))
            else: reg=today-timedelta(days=rng.randint(0,max(1,shelf//2)))
            exp=reg+timedelta(days=shelf+rng.randint(-2,2))
            if exp<today: exp=today+timedelta(days=rng.randint(0,2))
            items.append(mk_item(ing,today,reg,exp,rng))
        return models.UserState(uid,items)
    def plan_fn(master,today,sim,every,rng):
        plan={}
        for d in range(1,sim):
            if d%every==0:
                sd=today+timedelta(days=d); items=[]
                for ing in rng.choices(master,k=rng.randint(restock_lo,restock_hi)):
                    shelf=ing.get("default_shelf_days") or 7
                    exp=sd+timedelta(days=shelf+rng.randint(-2,2))
                    items.append(mk_item(ing,today,sd,exp,rng))
                plan[d]=items
        return plan
    random.seed(42); a=[]; r=[]
    for uid in range(N):
        env=random.Random(42*100003+uid)
        base=gen(uid,im,TODAY,env); plan=plan_fn(im,TODAY,SIM,7,env)
        sa=copy.deepcopy(base); sb=copy.deepcopy(base)
        pa=random.Random(uid+1); pb=random.Random(uid+1)
        for d in range(SIM):
            sd=TODAY+timedelta(days=d); ri=plan.get(d)
            engine.step(sa,rec,sd,"alpha",idx,pa,ri); engine.step(sb,rec,sd,"random",idx,pb,ri)
        a.append(sa.total_wasted); r.append(sb.total_wasted)
    am,rm=statistics.mean(a),statistics.mean(r)
    return round((rm-am)/rm*100,1), round(am), round(rm)

print("초기lot  주간보충  -> 절감률 (α g / 무작위 g, 1인)")
for (lo,hi) in [(10,20),(20,35),(30,50)]:
    for (rl,rh) in [(4,8),(6,12)]:
        pct,a,r=run(lo,hi,rl,rh)
        print(f" {lo}-{hi:<5} {rl}-{rh:<5} -> {pct:>5}%  ({a}g / {r}g)")
