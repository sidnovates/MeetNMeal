"""
Retrieval & Ranking Evaluation Suite (Pipeline A vs. Pipeline C)

Compares:
- Pipeline A: Legacy TF-IDF Baseline (dish token TF-IDF matrix + iterative Python branch loop)
- Pipeline C: Modern Hybrid Engine (FastEmbed bge-small ONNX + single PostgreSQL SQL query + multi-attribute scoring)

Calculates across 40 group conflict scenarios:
- Hit@5
- MRR
- NDCG@10
- Budget Violation Rate (%)
- Distance Violation Rate (%)
- Latency (p50, p95, mean)
"""

import os
import sys
import time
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
from eval.metrics import (
    compute_hit_at_k,
    compute_mrr,
    compute_ndcg_at_k,
    compute_constraint_violations,
    compute_latency_percentiles,
)


def grade_restaurant_relevance(
    candidate: Dict[str, Any],
    scenario: Dict[str, Any],
) -> int:
    """
    Objective relevance grader (0 to 3 scale) based on scenario constraints:
    0 = Irrelevant or violates hard constraints (budget, distance, avoid list, dietary).
    1 = Partial / marginal match (within constraints but generic or distant).
    2 = Good match (matches primary group cuisines, within distance, rated >= 3.5).
    3 = Ideal match (matches specific cravings/vibes, highly rated >= 4.0, close proximity).
    """
    hard = scenario["hard_constraints"]
    budget_max = hard.get("budget_max")
    max_dist = hard.get("max_distance_km", 10.0)
    avoid_list = [a.lower().strip() for a in hard.get("avoid", []) if a]
    dietary_list = [d.lower().strip() for d in hard.get("dietary", []) if d]

    cost = candidate.get("cost") or candidate.get("approx_cost") or candidate.get("approx_cost(for two people)") or 0
    dist = candidate.get("distance_km")
    cuisines = [c.lower() for c in (candidate.get("cuisines") if isinstance(candidate.get("cuisines"), list) else str(candidate.get("cuisines", "")).split(","))]
    cuisines = [c.strip().replace(" ", "_") for c in cuisines if c.strip()]
    rest_type = [r.lower() for r in (candidate.get("rest_type") if isinstance(candidate.get("rest_type"), list) else str(candidate.get("rest_type", "")).split(","))]
    name = str(candidate.get("name") or candidate.get("restaurant_name", "")).lower()
    rate = float(candidate.get("rate") or candidate.get("mean_rating") or 0.0)

    # 1. Hard Constraint Check: Distance
    if dist is not None and dist > (max_dist + 0.5):
        return 0

    # 2. Hard Constraint Check: Budget (10% ceiling headroom)
    if budget_max and cost > (budget_max * 1.15):
        return 0

    # 3. Hard Constraint Check: Avoid List
    for avoid in avoid_list:
        if avoid in ["alcohol", "pub", "bar"]:
            if any(pt in rest_type for pt in ["pub", "bar", "club", "microbrewery", "drinks_only"]):
                return 0
        if "seafood" in avoid and "seafood" in cuisines:
            return 0
        if "meat" in avoid and any(kw in name for kw in ["meat", "bbq", "chicken", "steak"]):
            return 0

    # 4. Hard Constraint Check: Dietary
    if "vegetarian" in dietary_list or "jain" in dietary_list:
        if any(kw in name for kw in ["meat", "chicken", "fish", "bbq", "steak", "mutton"]):
            return 0

    # Target scenario cuisines & vibes from users
    desired_cuisines = set()
    desired_vibes = set()
    for u in scenario["users"]:
        for c in u.get("cuisines", []):
            if c:
                desired_cuisines.add(c.lower().strip().replace(" ", "_"))
        for v in u.get("rest_type", []):
            if v:
                desired_vibes.add(v.lower().strip().replace(" ", "_"))

    cuisine_match = any(c in desired_cuisines for c in cuisines) if desired_cuisines else False
    vibe_match = any(v in desired_vibes for v in rest_type) if desired_vibes else False

    # Match condition
    if desired_cuisines and desired_vibes:
        intent_match = cuisine_match and vibe_match
        partial_match = cuisine_match or vibe_match
    elif desired_cuisines:
        intent_match = cuisine_match
        partial_match = cuisine_match
    elif desired_vibes:
        intent_match = vibe_match
        partial_match = vibe_match
    else:
        intent_match = True
        partial_match = True

    # If it fails both target cuisine and target vibe, it is irrelevant
    if not partial_match:
        return 0

    if intent_match and rate >= 3.8 and (dist is None or dist <= 4.0):
        return 3

    if (intent_match and rate >= 3.3) or (partial_match and rate >= 3.8):
        return 2

    return 1


def run_retrieval_benchmark() -> Dict[str, Any]:
    """Runs the 40 scenarios through Pipeline A and Pipeline C."""
    print("=" * 70)
    print("🚀 SUITE 1: RETRIEVAL & RANKING EVALUATION (40 SCENARIOS)")
    print("=" * 70)

    print("Loading database and ML assets...")
    load_assets()

    results_baseline = []
    results_hybrid = []

    latencies_baseline = []
    latencies_hybrid = []

    hit5_base, hit5_hyb = [], []
    mrr_base, mrr_hyb = [], []
    ndcg10_base, ndcg10_hyb = [], []
    b_viol_base, b_viol_hyb = [], []
    d_viol_base, d_viol_hyb = [], []

    total_scenarios = len(SCENARIOS)

    for idx, sc in enumerate(SCENARIOS, 1):
        users = sc["users"]
        budget_max = sc["hard_constraints"].get("budget_max")
        max_dist = sc["hard_constraints"].get("max_distance_km", 10.0)

        # ── 1. Pipeline A: Legacy TF-IDF Baseline ──
        t0 = time.time()
        try:
            df_base = recommend_group_baseline_tfidf(
                df_full=shared.zomato_unique,
                coord_dict=shared.coord_dict,
                users_list=users,
                top_k=10,
            )
            lat_base = (time.time() - t0) * 1000.0
            rows_base = df_base.to_dict(orient="records") if not df_base.empty else []
        except Exception as e:
            lat_base = (time.time() - t0) * 1000.0
            rows_base = []

        latencies_baseline.append(lat_base)

        # ── 2. Pipeline C: Modern Hybrid Engine ──
        t1 = time.time()
        try:
            df_hyb = recommend_group_hybrid(
                users_list=users,
                top_k=10,
                max_distance_km=max_dist,
            )
            lat_hyb = (time.time() - t1) * 1000.0
            rows_hyb = df_hyb.to_dict(orient="records") if not df_hyb.empty else []
        except Exception as e:
            lat_hyb = (time.time() - t1) * 1000.0
            rows_hyb = []

        latencies_hybrid.append(lat_hyb)

        # ── 3. Grade Relevances ──
        rels_base = [grade_restaurant_relevance(r, sc) for r in rows_base]
        rels_hyb = [grade_restaurant_relevance(r, sc) for r in rows_hyb]

        # Calculate metrics for this scenario
        hit5_base.append(compute_hit_at_k(rels_base, k=5, threshold=2))
        hit5_hyb.append(compute_hit_at_k(rels_hyb, k=5, threshold=2))

        mrr_base.append(compute_mrr(rels_base, threshold=2))
        mrr_hyb.append(compute_mrr(rels_hyb, threshold=2))

        ndcg10_base.append(compute_ndcg_at_k(rels_base, k=10))
        ndcg10_hyb.append(compute_ndcg_at_k(rels_hyb, k=10))

        bv_base, dv_base = compute_constraint_violations(rows_base, budget_max, max_dist)
        bv_hyb, dv_hyb = compute_constraint_violations(rows_hyb, budget_max, max_dist)

        b_viol_base.append(bv_base)
        d_viol_base.append(dv_base)
        b_viol_hyb.append(bv_hyb)
        d_viol_hyb.append(dv_hyb)

        if idx % 10 == 0 or idx == total_scenarios:
            print(f"Evaluated {idx}/{total_scenarios} scenarios...")

    # Aggregate summaries
    summary = {
        "baseline": {
            "hit@5": sum(hit5_base) / total_scenarios,
            "mrr": sum(mrr_base) / total_scenarios,
            "ndcg@10": sum(ndcg10_base) / total_scenarios,
            "budget_violation_rate": sum(b_viol_base) / total_scenarios,
            "distance_violation_rate": sum(d_viol_base) / total_scenarios,
            "latency": compute_latency_percentiles(latencies_baseline),
        },
        "hybrid": {
            "hit@5": sum(hit5_hyb) / total_scenarios,
            "mrr": sum(mrr_hyb) / total_scenarios,
            "ndcg@10": sum(ndcg10_hyb) / total_scenarios,
            "budget_violation_rate": sum(b_viol_hyb) / total_scenarios,
            "distance_violation_rate": sum(d_viol_hyb) / total_scenarios,
            "latency": compute_latency_percentiles(latencies_hybrid),
        }
    }

    print("\n" + "=" * 70)
    print("📊 SUITE 1 RESULTS SUMMARY (40 SCENARIOS)")
    print("=" * 70)
    print(f"{'Metric':<28} | {'Pipeline A (TF-IDF)':<20} | {'Pipeline C (Hybrid)':<20} | {'Delta / Lift':<15}")
    print("-" * 90)

    h5_lift = ((summary['hybrid']['hit@5'] - summary['baseline']['hit@5']) / summary['baseline']['hit@5']) * 100 if summary['baseline']['hit@5'] else 0
    mrr_lift = ((summary['hybrid']['mrr'] - summary['baseline']['mrr']) / summary['baseline']['mrr']) * 100 if summary['baseline']['mrr'] else 0
    ndcg_lift = ((summary['hybrid']['ndcg@10'] - summary['baseline']['ndcg@10']) / summary['baseline']['ndcg@10']) * 100 if summary['baseline']['ndcg@10'] else 0

    bv_diff = (summary['hybrid']['budget_violation_rate'] - summary['baseline']['budget_violation_rate']) * 100
    dv_diff = (summary['hybrid']['distance_violation_rate'] - summary['baseline']['distance_violation_rate']) * 100
    p50_diff = summary['hybrid']['latency']['p50'] - summary['baseline']['latency']['p50']
    p95_diff = summary['hybrid']['latency']['p95'] - summary['baseline']['latency']['p95']

    print(f"{'NDCG@10 (Gold Standard)':<28} | {summary['baseline']['ndcg@10']:<20.4f} | {summary['hybrid']['ndcg@10']:<20.4f} | {f'+{ndcg_lift:.1f}%':<15}")
    print(f"{'Hit@5':<28} | {summary['baseline']['hit@5'] * 100:<19.1f}% | {summary['hybrid']['hit@5'] * 100:<19.1f}% | {f'+{h5_lift:.1f}%':<15}")
    print(f"{'MRR (Mean Reciprocal Rank)':<28} | {summary['baseline']['mrr']:<20.4f} | {summary['hybrid']['mrr']:<20.4f} | {f'+{mrr_lift:.1f}%':<15}")
    print(f"{'Budget Violation Rate':<28} | {summary['baseline']['budget_violation_rate'] * 100:<19.1f}% | {summary['hybrid']['budget_violation_rate'] * 100:<19.1f}% | {f'{bv_diff:.1f}%':<15}")
    print(f"{'Distance Violation Rate':<28} | {summary['baseline']['distance_violation_rate'] * 100:<19.1f}% | {summary['hybrid']['distance_violation_rate'] * 100:<19.1f}% | {f'{dv_diff:.1f}%':<15}")
    print(f"{'p50 Latency (ms)':<28} | {summary['baseline']['latency']['p50']:<20.1f} | {summary['hybrid']['latency']['p50']:<20.1f} | {f'{p50_diff:.1f}ms':<15}")
    print(f"{'p95 Latency (ms)':<28} | {summary['baseline']['latency']['p95']:<20.1f} | {summary['hybrid']['latency']['p95']:<20.1f} | {f'{p95_diff:.1f}ms':<15}")
    print("=" * 70)

    return summary


if __name__ == "__main__":
    run_retrieval_benchmark()
