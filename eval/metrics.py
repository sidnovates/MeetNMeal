"""
Evaluation Metrics Computation (Suite 1, 2, 3)

Provides mathematically rigorous, industry-standard metrics:
- Ranking: Hit@5, MRR, NDCG@10
- Constraint Satisfaction: Budget Violation Rate, Distance Violation Rate
- Extraction: Precision, Recall, Field-Level F1, Schema Valid Rate
- System: p50, p90, p95, p99 Latency
- RAG Grounding: Unsupported Claim Rate (Hallucination Rate)
"""

import math
from typing import List, Dict, Any, Set, Tuple, Optional


# ─────────────────────────────────────────────────────────────
# 🎯 1. Information Retrieval & Ranking Metrics
# ─────────────────────────────────────────────────────────────

def compute_hit_at_k(relevance_scores: List[int], k: int = 5, threshold: int = 2) -> float:
    """
    Hit@K: Returns 1.0 if at least one item in the top K has relevance >= threshold, else 0.0.
    """
    top_k = relevance_scores[:k]
    return 1.0 if any(r >= threshold for r in top_k) else 0.0


def compute_mrr(relevance_scores: List[int], threshold: int = 2) -> float:
    """
    Mean Reciprocal Rank (MRR): 1 / rank of the first item with relevance >= threshold.
    Returns 0.0 if no relevant item is found.
    """
    for rank_idx, rel in enumerate(relevance_scores):
        if rel >= threshold:
            return 1.0 / (rank_idx + 1)
    return 0.0


def compute_dcg_at_k(relevance_scores: List[int], k: int = 10) -> float:
    """
    Discounted Cumulative Gain at K (Standard graded formula with 2^rel - 1).
    """
    top_k = relevance_scores[:k]
    dcg = 0.0
    for idx, rel in enumerate(top_k):
        gain = (2.0 ** rel) - 1.0
        discount = math.log2(idx + 2)  # log2(rank + 1), since idx is 0-indexed (idx=0 -> log2(2) = 1)
        dcg += gain / discount
    return dcg


def compute_ndcg_at_k(relevance_scores: List[int], k: int = 10) -> float:
    """
    Normalized Discounted Cumulative Gain at K (NDCG@K).
    Normalizes DCG by the Ideal DCG (IDCG).
    """
    dcg = compute_dcg_at_k(relevance_scores, k=k)
    ideal_scores = sorted(relevance_scores, reverse=True)
    idcg = compute_dcg_at_k(ideal_scores, k=k)
    if idcg <= 0.0:
        return 0.0
    return dcg / idcg


# ─────────────────────────────────────────────────────────────
# 🛡️ 2. Constraint Satisfaction Metrics
# ─────────────────────────────────────────────────────────────

def compute_constraint_violations(
    results: List[Dict[str, Any]],
    budget_max: Optional[int],
    max_distance_km: float = 10.0,
) -> Tuple[float, float]:
    """
    Calculates:
    - budget_violation_rate: % of top-10 results exceeding budget ceiling (allowing 10% tolerance)
    - distance_violation_rate: % of top-10 results exceeding max travel distance (10km)
    """
    if not results:
        return 0.0, 0.0

    budget_violations = 0
    distance_violations = 0
    total = len(results)

    budget_limit = int(budget_max * 1.1) if budget_max else None

    for r in results:
        # Distance check
        dist = r.get("distance_km")
        if dist is not None and dist > max_distance_km:
            distance_violations += 1

        # Budget check
        cost = r.get("cost") or r.get("approx_cost") or r.get("approx_cost(for two people)")
        if budget_limit and cost and cost > budget_limit:
            budget_violations += 1

    return (budget_violations / total), (distance_violations / total)


# ─────────────────────────────────────────────────────────────
# 📊 3. Extraction Precision, Recall & F1
# ─────────────────────────────────────────────────────────────

def compute_set_prf1(predicted: Set[str], gold: Set[str]) -> Tuple[float, float, float]:
    """Computes Precision, Recall, and F1 between two token sets."""
    if not predicted and not gold:
        return 1.0, 1.0, 1.0
    if not predicted or not gold:
        return 0.0, 0.0, 0.0

    intersection = len(predicted.intersection(gold))
    precision = intersection / len(predicted)
    recall = intersection / len(gold)
    if precision + recall == 0:
        f1 = 0.0
    else:
        f1 = 2 * (precision * recall) / (precision + recall)
    return precision, recall, f1


def compute_scalar_match(predicted: Optional[int], gold: Optional[int], tolerance: float = 0.15) -> float:
    """Returns 1.0 if scalar matches within tolerance, else 0.0."""
    if predicted is None and gold is None:
        return 1.0
    if predicted is None or gold is None:
        return 0.0
    diff = abs(predicted - gold) / gold
    return 1.0 if diff <= tolerance else 0.0


# ─────────────────────────────────────────────────────────────
# ⚡ 4. Latency Percentiles
# ─────────────────────────────────────────────────────────────

def compute_latency_percentiles(latencies_ms: List[float]) -> Dict[str, float]:
    """Calculates p50, p90, p95, and p99 from a list of latencies in ms."""
    if not latencies_ms:
        return {"p50": 0.0, "p90": 0.0, "p95": 0.0, "p99": 0.0, "mean": 0.0}

    sorted_l = sorted(latencies_ms)
    n = len(sorted_l)

    def percentile(p: float) -> float:
        idx = int(math.ceil((p / 100.0) * n)) - 1
        return sorted_l[max(0, min(idx, n - 1))]

    return {
        "p50": percentile(50),
        "p90": percentile(90),
        "p95": percentile(95),
        "p99": percentile(99),
        "mean": sum(sorted_l) / n,
    }
