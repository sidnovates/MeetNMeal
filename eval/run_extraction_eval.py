"""
Extraction Quality & Latency Benchmark Suite (Suite 2)

Evaluates Gemini structured preference extraction across 60 gold-standard queries:
- Schema Validity Rate (%)
- Field-Level Precision, Recall, and F1 (Cuisines, Vibes, Dietary, Budget, Avoid List, Location)
- Macro F1 & Overall Extraction F1
- Latency Percentiles (p50, p90, p95, p99, Mean)
"""

import os
import sys
import time
from typing import List, Dict, Any, Set
import json

# Add paths
EVAL_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(EVAL_DIR)
BACKEND_DIR = os.path.join(PROJECT_DIR, "backend")
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from src.preference_extractor import parse_user_free_text, StructuredGroupPreferences
from eval.gold_extraction_60 import EXTRACTION_GOLD_CASES
from eval.metrics import compute_set_prf1, compute_scalar_match, compute_latency_percentiles


def normalize_tokens(tokens: List[str]) -> Set[str]:
    """Cleans and lowercases tokens for set comparison."""
    cleaned = set()
    for t in tokens:
        c = str(t).lower().strip().replace(" ", "_").replace("-", "_")
        if c:
            cleaned.add(c)
    return cleaned


def run_extraction_benchmark() -> Dict[str, Any]:
    """Evaluates the 60 gold extraction cases against Gemini."""
    print("=" * 70)
    print("🚀 SUITE 2: EXTRACTION QUALITY & LATENCY EVALUATION (60 GOLD CASES)")
    print("=" * 70)

    schema_valid_count = 0
    total_cases = len(EXTRACTION_GOLD_CASES)

    latencies_ms = []

    f1_cuisines = []
    f1_vibes = []
    f1_dietary = []
    f1_avoid = []
    match_budget = []
    match_location = []

    p_cuisines, r_cuisines = [], []
    p_vibes, r_vibes = [], []
    p_dietary, r_dietary = [], []
    p_avoid, r_avoid = [], []

    for idx, case in enumerate(EXTRACTION_GOLD_CASES, 1):
        raw_text = case["input"]
        gold = case["gold"]

        t0 = time.time()
        try:
            pred: StructuredGroupPreferences = parse_user_free_text(raw_text)
            lat = (time.time() - t0) * 1000.0
            schema_valid = True
            schema_valid_count += 1
        except Exception as e:
            lat = (time.time() - t0) * 1000.0
            pred = StructuredGroupPreferences()
            schema_valid = False
            print(f"Error on case {idx}: {e}")

        latencies_ms.append(lat)

        # 1. Cuisines F1
        p_c, r_c, f1_c = compute_set_prf1(normalize_tokens(pred.cuisines), normalize_tokens(gold.get("cuisines", [])))
        p_cuisines.append(p_c)
        r_cuisines.append(r_c)
        f1_cuisines.append(f1_c)

        # 2. Vibe Terms F1
        p_v, r_v, f1_v = compute_set_prf1(normalize_tokens(pred.rest_type), normalize_tokens(gold.get("vibe_terms", [])))
        p_vibes.append(p_v)
        r_vibes.append(r_v)
        f1_vibes.append(f1_v)

        # 3. Dietary F1
        p_d, r_d, f1_d = compute_set_prf1(normalize_tokens(pred.dietary), normalize_tokens(gold.get("dietary", [])))
        p_dietary.append(p_d)
        r_dietary.append(r_d)
        f1_dietary.append(f1_d)

        # 4. Avoid List F1
        p_a, r_a, f1_a = compute_set_prf1(normalize_tokens(pred.avoid_list), normalize_tokens(gold.get("avoid_list", [])))
        p_avoid.append(p_a)
        r_avoid.append(r_a)
        f1_avoid.append(f1_a)

        # 5. Budget Match
        b_match = compute_scalar_match(pred.budget_max, gold.get("budget_max"), tolerance=0.15)
        match_budget.append(b_match)

        # 6. Location Match
        pred_loc = str(pred.location).lower().strip() if pred.location else None
        gold_loc = str(gold.get("location")).lower().strip() if gold.get("location") else None
        loc_match = 1.0 if pred_loc == gold_loc or (pred_loc and gold_loc and (pred_loc in gold_loc or gold_loc in pred_loc)) else (1.0 if not pred_loc and not gold_loc else 0.0)
        match_location.append(loc_match)

        if idx % 10 == 0 or idx == total_cases:
            print(f"Evaluated {idx}/{total_cases} queries... (Current Latency: {lat:.1f}ms)", flush=True)

    # Aggregate Metrics
    schema_valid_rate = (schema_valid_count / total_cases) * 100.0
    latency_stats = compute_latency_percentiles(latencies_ms)

    avg_f1_c = sum(f1_cuisines) / total_cases
    avg_f1_v = sum(f1_vibes) / total_cases
    avg_f1_d = sum(f1_dietary) / total_cases
    avg_f1_a = sum(f1_avoid) / total_cases
    avg_acc_b = sum(match_budget) / total_cases
    avg_acc_l = sum(match_location) / total_cases

    overall_f1 = (avg_f1_c + avg_f1_v + avg_f1_d + avg_f1_a + avg_acc_b + avg_acc_l) / 6.0

    print("\n" + "=" * 70)
    print("📊 SUITE 2 RESULTS SUMMARY (60 GOLD CASES)")
    print("=" * 70)
    print(f"Schema Validity Rate:        {schema_valid_rate:.1f}% ({schema_valid_count}/{total_cases})")
    print(f"Overall Macro F1 Score:      {overall_f1:.4f}")
    print("-" * 70)
    print(f"{'Field Category':<25} | {'Precision':<12} | {'Recall':<12} | {'F1 / Accuracy':<15}")
    print("-" * 70)
    print(f"{'Cuisines':<25} | {sum(p_cuisines)/total_cases:<12.4f} | {sum(r_cuisines)/total_cases:<12.4f} | {avg_f1_c:<15.4f}")
    print(f"{'Restaurant Vibe':<25} | {sum(p_vibes)/total_cases:<12.4f} | {sum(r_vibes)/total_cases:<12.4f} | {avg_f1_v:<15.4f}")
    print(f"{'Dietary Restrictions':<25} | {sum(p_dietary)/total_cases:<12.4f} | {sum(r_dietary)/total_cases:<12.4f} | {avg_f1_d:<15.4f}")
    print(f"{'Avoid List (Dealbreakers)':<25} | {sum(p_avoid)/total_cases:<12.4f} | {sum(r_avoid)/total_cases:<12.4f} | {avg_f1_a:<15.4f}")
    print(f"{'Budget Max (Ceiling)':<25} | {'-':<12} | {'-':<12} | {avg_acc_b:<15.4f}")
    print(f"{'Location (Neighborhood)':<25} | {'-':<12} | {'-':<12} | {avg_acc_l:<15.4f}")
    print("-" * 70)
    print("Latency Distribution:")
    print(f"  Mean Latency: {latency_stats['mean']:.1f}ms")
    print(f"  p50 (Median): {latency_stats['p50']:.1f}ms")
    print(f"  p90:          {latency_stats['p90']:.1f}ms")
    print(f"  p95:          {latency_stats['p95']:.1f}ms")
    print(f"  p99:          {latency_stats['p99']:.1f}ms")
    print("=" * 70)

    return {
        "schema_valid_rate": schema_valid_rate,
        "overall_f1": overall_f1,
        "field_f1": {
            "cuisines": avg_f1_c,
            "vibe": avg_f1_v,
            "dietary": avg_f1_d,
            "avoid": avg_f1_a,
            "budget": avg_acc_b,
            "location": avg_acc_l,
        },
        "latency": latency_stats,
    }


if __name__ == "__main__":
    run_extraction_benchmark()
