"""
Retrieval & Ranking Evaluation with Paired Bootstrap Testing & Hard Vibe Slice

1. Evaluates:
   - 40 Standard Group Scenarios (budget, cuisines, dishes)
   - 15 Hard Vibe / Abstract Scenarios (zero explicit dish tokens, tests semantic embeddings)
2. Compares Pipeline A (TF-IDF Baseline) vs Pipeline C (Modern Hybrid Engine).
3. Computes:
   - NDCG@10, Hit@5, MRR, Budget Violations, Distance Violations for both slices separately.
   - Paired Differences: Delta_i = NDCG_i(Hybrid) - NDCG_i(Baseline)
   - Counts: Wins, Ties, Losses (threshold = 0.01)
   - Paired Bootstrap Confidence Interval (10,000 resamples at 95% confidence).
"""

import os
import sys
import time
import math
import random
from typing import List, Dict, Any, Tuple
import pandas as pd

# Add paths
EVAL_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(EVAL_DIR)
BACKEND_DIR = os.path.join(PROJECT_DIR, "backend")
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from lifecycle import load_assets
from src import shared
from src.recommendor import recommend_group_baseline_tfidf, recommend_group_hybrid
from eval.scenarios_40 import SCENARIOS
from eval.scenarios_vibe_slice import VIBE_HARD_SCENARIOS
from eval.metrics import (
    compute_hit_at_k,
    compute_mrr,
    compute_ndcg_at_k,
    compute_constraint_violations,
    compute_latency_percentiles,
)
from eval.run_retrieval_eval import grade_restaurant_relevance


def run_scenarios_batch(scenarios_list: List[Dict[str, Any]], slice_name: str) -> Dict[str, Any]:
    """Runs a list of scenarios through both Pipeline A and Pipeline C."""
    print(f"\nEvaluating {len(scenarios_list)} scenarios for [{slice_name}]...")
    
    hit5_base, hit5_hyb = [], []
    mrr_base, mrr_hyb = [], []
    ndcg_base, ndcg_hyb = [], []
    b_viol_base, b_viol_hyb = [], []
    d_viol_base, d_viol_hyb = [], []
    deltas_ndcg = []

    wins = 0
    ties = 0
    losses = 0

    total = len(scenarios_list)

    for idx, sc in enumerate(scenarios_list, 1):
        users = sc["users"]
        hard = sc["hard_constraints"]
        b_max = hard.get("budget_max")
        d_max = hard.get("max_distance_km", 10.0)

        # Baseline TF-IDF
        try:
            df_base = recommend_group_baseline_tfidf(
                df_full=shared.zomato_unique,
                coord_dict=shared.coord_dict,
                users_list=users,
                top_k=10,
            )
            rows_base = df_base.to_dict(orient="records") if not df_base.empty else []
        except Exception:
            rows_base = []

        # Hybrid Ranker
        try:
            df_hyb = recommend_group_hybrid(
                users_list=users,
                top_k=10,
                max_distance_km=d_max,
            )
            rows_hyb = df_hyb.to_dict(orient="records") if not df_hyb.empty else []
        except Exception:
            rows_hyb = []

        # Grade Relevances
        rels_base = [grade_restaurant_relevance(r, sc) for r in rows_base]
        rels_hyb = [grade_restaurant_relevance(r, sc) for r in rows_hyb]

        h5_b = compute_hit_at_k(rels_base, k=5, threshold=2)
        h5_h = compute_hit_at_k(rels_hyb, k=5, threshold=2)
        m_b = compute_mrr(rels_base, threshold=2)
        m_h = compute_mrr(rels_hyb, threshold=2)
        n_b = compute_ndcg_at_k(rels_base, k=10)
        n_h = compute_ndcg_at_k(rels_hyb, k=10)

        bv_b, dv_b = compute_constraint_violations(rows_base, b_max, d_max)
        bv_h, dv_h = compute_constraint_violations(rows_hyb, b_max, d_max)

        hit5_base.append(h5_b)
        hit5_hyb.append(h5_h)
        mrr_base.append(m_b)
        mrr_hyb.append(m_h)
        ndcg_base.append(n_b)
        ndcg_hyb.append(n_h)

        b_viol_base.append(bv_b)
        b_viol_hyb.append(bv_h)
        d_viol_base.append(dv_b)
        d_viol_hyb.append(dv_h)

        delta = n_h - n_b
        deltas_ndcg.append(delta)

        if delta > 0.01:
            wins += 1
        elif delta < -0.01:
            losses += 1
        else:
            ties += 1

        if idx % 5 == 0 or idx == total:
            print(f"  Processed {idx}/{total}...")

    # Paired Bootstrap Confidence Interval (10,000 resamples)
    bootstrap_means = []
    random.seed(42)
    B = 10000
    N = len(deltas_ndcg)

    for _ in range(B):
        sample = [random.choice(deltas_ndcg) for _ in range(N)]
        bootstrap_means.append(sum(sample) / N)

    bootstrap_means.sort()
    ci_lower = bootstrap_means[int(0.025 * B)]
    ci_upper = bootstrap_means[int(0.975 * B)]
    p_value = sum(1 for m in bootstrap_means if m <= 0.0) / B

    mean_ndcg_base = sum(ndcg_base) / total
    mean_ndcg_hyb = sum(ndcg_hyb) / total
    ndcg_lift_pct = ((mean_ndcg_hyb - mean_ndcg_base) / mean_ndcg_base) * 100 if mean_ndcg_base else 0.0

    return {
        "slice_name": slice_name,
        "count": total,
        "ndcg_baseline": mean_ndcg_base,
        "ndcg_hybrid": mean_ndcg_hyb,
        "ndcg_lift_pct": ndcg_lift_pct,
        "hit5_baseline": sum(hit5_base) / total,
        "hit5_hybrid": sum(hit5_hyb) / total,
        "mrr_baseline": sum(mrr_base) / total,
        "mrr_hybrid": sum(mrr_hyb) / total,
        "b_viol_base": sum(b_viol_base) / total,
        "b_viol_hyb": sum(b_viol_hyb) / total,
        "d_viol_base": sum(d_viol_base) / total,
        "d_viol_hyb": sum(d_viol_hyb) / total,
        "wins": wins,
        "ties": ties,
        "losses": losses,
        "ci_95": (ci_lower, ci_upper),
        "p_value": p_value,
        "deltas": deltas_ndcg,
    }


def main():
    print("=" * 80)
    print("🔬 RIGOROUS RETRIEVAL BENCHMARK: PAIRED BOOTSTRAP & HARD VIBE SLICE")
    print("=" * 80)

    print("Loading assets...")
    load_assets()

    # 1. Run Standard 40 Scenarios
    res_standard = run_scenarios_batch(SCENARIOS, "Standard 40 Scenarios (Cuisine/Dish/Budget)")

    # 2. Run Hard 15 Vibe Slice Scenarios
    res_vibe = run_scenarios_batch(VIBE_HARD_SCENARIOS, "Hard Vibe Slice (15 Abstract Mood/Atmosphere Scenarios)")

    # Output Presentation
    print("\n" + "=" * 80)
    print("📊 BENCHMARK COMPARISON TABLE ACROSS SLICES")
    print("=" * 80)
    print(f"{'Slice / Dataset':<32} | {'TF-IDF Base':<12} | {'Hybrid':<12} | {'Lift %':<10} | {'Wins/Ties/Losses':<16}")
    print("-" * 88)
    std_lift_str = f"+{res_standard['ndcg_lift_pct']:.1f}%"
    vibe_lift_str = f"+{res_vibe['ndcg_lift_pct']:.1f}%"
    std_wtl_str = f"{res_standard['wins']}W / {res_standard['ties']}T / {res_standard['losses']}L"
    vibe_wtl_str = f"{res_vibe['wins']}W / {res_vibe['ties']}T / {res_vibe['losses']}L"

    print(f"{'Standard Scenarios (40)':<32} | {res_standard['ndcg_baseline']:<12.4f} | {res_standard['ndcg_hybrid']:<12.4f} | {std_lift_str:<10} | {std_wtl_str:<16}")
    print(f"{'Hard Vibe Slice (15)':<32} | {res_vibe['ndcg_baseline']:<12.4f} | {res_vibe['ndcg_hybrid']:<12.4f} | {vibe_lift_str:<10} | {vibe_wtl_str:<16}")
    print("=" * 80)

    print("\n" + "=" * 80)
    print("📈 STATISTICAL RIGOR: PAIRED BOOTSTRAP CONFIDENCE INTERVALS (B = 10,000)")
    print("=" * 80)
    print(f"Standard Scenarios (40):")
    print(f"  NDCG Lift Delta:          +{res_standard['ndcg_hybrid'] - res_standard['ndcg_baseline']:.4f}")
    print(f"  95% Bootstrap CI:         [{res_standard['ci_95'][0]:.4f}, {res_standard['ci_95'][1]:.4f}]")
    print(f"  Win / Tie / Loss Ratio:   {res_standard['wins']} Wins, {res_standard['ties']} Ties, {res_standard['losses']} Losses")
    print(f"  Statistical p-value:      p = {res_standard['p_value']:.4f}")
    print()
    print(f"Hard Vibe Slice (15 Scenarios - 'Where Embeddings Matter'):")
    print(f"  NDCG Lift Delta:          +{res_vibe['ndcg_hybrid'] - res_vibe['ndcg_baseline']:.4f} (+{res_vibe['ndcg_lift_pct']:.1f}% relative lift)")
    print(f"  95% Bootstrap CI:         [{res_vibe['ci_95'][0]:.4f}, {res_vibe['ci_95'][1]:.4f}]")
    print(f"  Win / Tie / Loss Ratio:   {res_vibe['wins']} Wins, {res_vibe['ties']} Ties, {res_vibe['losses']} Losses")
    print(f"  Distance Violations:      TF-IDF = {res_vibe['d_viol_base']*100:.1f}% vs Hybrid = {res_vibe['d_viol_hyb']*100:.1f}%")
    print(f"  Hit@5:                    TF-IDF = {res_vibe['hit5_baseline']*100:.1f}% vs Hybrid = {res_vibe['hit5_hybrid']*100:.1f}%")
    print("=" * 80)

    return res_standard, res_vibe


if __name__ == "__main__":
    main()
