"""
Scoring and Multi-Criteria Weighting Module for MeetNMeal (Day 3)
Supports both the new Hybrid Ranking engine and the legacy TF-IDF evaluation baseline.
"""

from typing import Dict, List, Optional, Tuple, Any
from collections import Counter
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from src.config import HYBRID_WEIGHTS, TFIDF_BASELINE_WEIGHTS


# ─────────────────────────────────────────────────────────────
# 🎯 Fine-Grained Component Scorers (Used by Hybrid Ranking)
# ─────────────────────────────────────────────────────────────

def calculate_cuisine_score(rest_cuisines: List[str], cuisine_counter: Optional[Counter], max_freq: int = 1) -> float:
    """
    Computes normalized cuisine overlap score based on group member preferences.
    """
    if not cuisine_counter or not rest_cuisines:
        return 0.0
    matched = sum(cuisine_counter.get(c.lower().strip(), 0) for c in rest_cuisines)
    denom = max(max_freq, 1)
    return min(1.0, matched / denom)


def calculate_rest_type_score(rest_types: List[str], rest_counter: Optional[Counter], max_freq: int = 1) -> float:
    """
    Computes normalized restaurant type / vibe score based on group preferences.
    """
    if not rest_counter or not rest_types:
        return 0.0
    matched = sum(rest_counter.get(t.lower().strip(), 0) for t in rest_types)
    denom = max(max_freq, 1)
    return min(1.0, matched / denom)


def calculate_semantic_score(similarity_distance: float) -> float:
    """
    Converts cosine distance into a bounded [0, 1] similarity score.
    Cosine distance d ranges from 0 (identical) to 2 (opposite).
    Cosine similarity = 1 - distance.
    """
    sim = 1.0 - float(similarity_distance)
    return max(0.0, min(1.0, sim))


def calculate_rating_score(rating: Optional[float]) -> float:
    """Normalizes 5-star rating scale to [0, 1]."""
    if rating is None or pd.isna(rating):
        return 0.5  # Neutral default for unrated spots
    return max(0.0, min(1.0, float(rating) / 5.0))


def calculate_cost_score(cost: Optional[float], user_budget: Optional[float]) -> float:
    """
    Computes proximity score between restaurant cost and group median budget.
    Score = 1 / (|cost - budget| + 1).
    """
    if user_budget is None or cost is None or pd.isna(cost) or pd.isna(user_budget):
        return 0.5  # Neutral default if budget not provided
    cost_diff = abs(float(cost) - float(user_budget))
    # Normalized scaling so small differences don't drop to 0 too fast
    return 1.0 / (1.0 + (cost_diff / 100.0))


def compute_distance_score(distance_km: float) -> float:
    """
    Computes proximity score using Haversine distance.
    Score = 1 / (distance_km + 1).
    """
    d = max(0.0, float(distance_km))
    return 1.0 / (d + 1.0)


def calculate_hybrid_score(
    scores: Dict[str, float],
    weights: Optional[Dict[str, float]] = None,
) -> Tuple[float, Dict[str, float]]:
    """
    Computes weighted final hybrid score and normalized score breakdown.

    Args:
        scores: Dict with keys 'semantic', 'cuisine', 'rest_type', 'distance', 'rating', 'cost'.
        weights: Dict with component weights (defaults to config.HYBRID_WEIGHTS).

    Returns:
        (final_score, breakdown_dict)
    """
    w = weights or HYBRID_WEIGHTS
    final = 0.0
    breakdown = {}

    for key, weight in w.items():
        val = scores.get(key, 0.0)
        final += weight * val
        breakdown[key] = round(val, 4)

    return round(final, 4), breakdown


# ─────────────────────────────────────────────────────────────
# 🏛️ Legacy DataFrame Scorers (Preserved for TF-IDF Baseline Eval)
# ─────────────────────────────────────────────────────────────

def apply_weighted_cuisine_scoring(df: pd.DataFrame, cuisine_counter: Optional[Counter]) -> pd.DataFrame:
    if not cuisine_counter:
        df["cuisine_score"] = 0.0
        return df

    df["cuisine_score"] = df["cuisines"].apply(
        lambda rest_cui: sum(cuisine_counter.get(c, 0) for c in rest_cui) if isinstance(rest_cui, list) else 0.0
    )
    max_score = df["cuisine_score"].max()
    if max_score > 0:
        df["cuisine_score"] = df["cuisine_score"] / max_score
    return df


def apply_weighted_rest_type_scoring(df: pd.DataFrame, rest_counter: Optional[Counter]) -> pd.DataFrame:
    if not rest_counter:
        df["rest_type_score"] = 0.0
        return df

    df["rest_type_score"] = df["rest_type"].apply(
        lambda rt: sum(rest_counter.get(t, 0) for t in rt) if isinstance(rt, list) else 0.0
    )
    max_score = df["rest_type_score"].max()
    if max_score > 0:
        df["rest_type_score"] = df["rest_type_score"] / max_score
    return df


def apply_weighted_dish_score(df: pd.DataFrame, dish_counter: Optional[Counter], vectorizer, tfidf_matrix) -> pd.DataFrame:
    if not dish_counter or vectorizer is None or tfidf_matrix is None:
        df["dish_score"] = 0.0
        return df

    query_words = []
    for dish, freq in dish_counter.items():
        query_words.extend([dish] * freq)

    query_str = " ".join(query_words)
    user_vec = vectorizer.transform([query_str])
    sim_scores = cosine_similarity(user_vec, tfidf_matrix).flatten()
    df["dish_score"] = sim_scores
    return df


def apply_rating_score(df: pd.DataFrame) -> pd.DataFrame:
    rating_col = "MeanRating" if "MeanRating" in df.columns else "rate"
    if rating_col in df.columns:
        df.loc[:, "rating_score"] = df[rating_col].fillna(2.5) / 5.0
    else:
        df.loc[:, "rating_score"] = 0.5
    return df


def apply_cost_score(df: pd.DataFrame, user_budget: Optional[float]) -> pd.DataFrame:
    cost_col = "approx_cost(for two people)" if "approx_cost(for two people)" in df.columns else "cost"
    if user_budget is None or cost_col not in df.columns:
        df["cost_score"] = 0.5
        return df

    df.loc[:, "cost_diff"] = abs(df[cost_col].fillna(user_budget) - user_budget)
    df.loc[:, "cost_score"] = 1.0 / ((df["cost_diff"] / 100.0) + 1.0)
    return df


def apply_final_score(df: pd.DataFrame, weights: Optional[Dict[str, float]] = None) -> pd.DataFrame:
    w = weights or TFIDF_BASELINE_WEIGHTS
    df["final_score"] = (
        w.get("cuisine", 0.35) * df.get("cuisine_score", 0.0) +
        w.get("rest_type", 0.20) * df.get("rest_type_score", 0.0) +
        w.get("dish", 0.25) * df.get("dish_score", 0.0) +
        w.get("rating", 0.10) * df.get("rating_score", 0.0) +
        w.get("cost", 0.10) * df.get("cost_score", 0.0)
    )
    return df
