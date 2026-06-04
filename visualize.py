# -*- coding: utf-8 -*-
"""matplotlib 시각화 — 차트 4종. show()는 팝업, save()는 PNG 저장."""
from __future__ import annotations
from pathlib import Path
import matplotlib
import matplotlib.pyplot as plt
try:
    import koreanize_matplotlib  # noqa: F401  한글 폰트 자동 설정
except Exception:
    pass

HERE = Path(__file__).parent
ALGO, RAND, GRID = "#10b981", "#ef4444", "#e5e7eb"


def _style(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _fig_total(R):
    fig, ax = plt.subplots(figsize=(6, 5))
    r = R["waste_g"]["random"]["mean"]; a = R["waste_g"]["algorithm"]["mean"]
    bars = ax.bar(["무작위 소비", "α-스코어 추천"], [r, a], color=[RAND, ALGO], width=0.55)
    for b, v in zip(bars, [r, a]):
        ax.text(b.get_x()+b.get_width()/2, v, f"{v:,.0f} g", ha="center", va="bottom",
                fontsize=13, fontweight="bold")
    ax.set_ylabel("1인 평균 폐기량 (g / 30일)")
    ax.set_title(f"식재료 폐기량 {R['headline']['reduction_pct']}% 절감", fontsize=15, fontweight="bold")
    ax.set_ylim(0, r*1.2); _style(ax); fig.tight_layout()
    return fig


def _fig_daily(R):
    fig, ax = plt.subplots(figsize=(8, 5))
    days = list(range(1, R["config"]["sim_days"]+1))
    ax.plot(days, R["daily_cumulative_g"]["random"], color=RAND, lw=2.5, label="무작위 소비")
    ax.plot(days, R["daily_cumulative_g"]["algorithm"], color=ALGO, lw=2.5, label="α-스코어")
    ax.fill_between(days, R["daily_cumulative_g"]["algorithm"], R["daily_cumulative_g"]["random"],
                    color=ALGO, alpha=0.10)
    ax.set_xlabel("경과 일수"); ax.set_ylabel("1인 누적 폐기량 (g)")
    ax.set_title("30일 누적 폐기량 추이", fontsize=15, fontweight="bold")
    ax.legend(frameon=False); _style(ax); fig.tight_layout()
    return fig


def _fig_category(R):
    fig, ax = plt.subplots(figsize=(8, 5))
    cats = sorted(R["by_category"]["random"], key=lambda c: -R["by_category"]["random"][c])
    import numpy as np
    x = np.arange(len(cats)); w = 0.38
    rv = [R["by_category"]["random"][c] for c in cats]
    av = [R["by_category"]["algorithm"].get(c, 0) for c in cats]
    ax.bar(x-w/2, rv, w, color=RAND, label="무작위")
    ax.bar(x+w/2, av, w, color=ALGO, label="α-스코어")
    ax.set_xticks(x); ax.set_xticklabels(cats, rotation=20, ha="right", fontsize=9)
    ax.set_ylabel("1인 평균 폐기량 (g)")
    ax.set_title("카테고리별 폐기량 비교", fontsize=15, fontweight="bold")
    ax.legend(frameon=False); _style(ax); fig.tight_layout()
    return fig


def _fig_dist(R):
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(R["distribution_g"]["random"], bins=28, color=RAND, alpha=0.55, label="무작위")
    ax.hist(R["distribution_g"]["algorithm"], bins=28, color=ALGO, alpha=0.65, label="α-스코어")
    ax.set_xlabel("30일 폐기량 (g)"); ax.set_ylabel("사용자 수")
    ax.set_title(f"1,000명 분포 — {R['headline']['users_improved_pct']}% 감소", fontsize=15, fontweight="bold")
    ax.legend(frameon=False); _style(ax); fig.tight_layout()
    return fig


def save(R, outdir=HERE):
    outdir = Path(outdir)
    _fig_total(R).savefig(outdir/"chart1_total.png", dpi=150)
    _fig_daily(R).savefig(outdir/"chart2_daily.png", dpi=150)
    _fig_category(R).savefig(outdir/"chart3_category.png", dpi=150)
    _fig_dist(R).savefig(outdir/"chart4_distribution.png", dpi=150)
    plt.close("all")
    print("차트 4종 저장: chart1_total, chart2_daily, chart3_category, chart4_distribution .png")


def show(R):
    _fig_total(R); _fig_daily(R); _fig_category(R); _fig_dist(R)
    plt.show()


if __name__ == "__main__":
    import json
    R = json.loads((HERE/"results.json").read_text(encoding="utf-8"))
    save(R)
