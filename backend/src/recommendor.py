"""
MeetNMeal Recommendation Engine (Day 3: Hybrid Ranking)

Provides two recommendation pipelines:
1. Hybrid Ranking (Default):
   - FastEmbed (BAAI/bge-small-en-v1.5) ONNX semantic vector similarity.
   - Group consensus on cuisines, vibes, budget, and centroid geolocation.
   - Single SQL candidate retrieval in PostgreSQL with HNSW vector index.
   - Multi-criteria weighted scoring configured via config.HYBRID_WEIGHTS.
2. TF-IDF Baseline (Behind flag `use_tfidf_baseline=True`):
   - Legacy scikit-learn TF-IDF matrix cosine similarity on dish tokens.
   - Used for A/B testing, evaluation, and benchmark comparisons.
"""

from typing import List, Dict, Any, Optional
import pandas as pd
from collections import Counter

from src.group_aggregation import (
    aggregate_group_cuisines,
    aggregate_group_rest_types,
    aggregate_group_dishes,
    aggregate_group_budget,
    aggregate_group_location,
)
from src.distanceCal import find_closest_branch
from src.scoring import (
    calculate_cuisine_score,
    calculate_rest_type_score,
    calculate_semantic_score,
    calculate_rating_score,
    calculate_cost_score,
    compute_distance_score,
    calculate_hybrid_score,
    # Legacy functions for baseline
    apply_weighted_cuisine_scoring,
    apply_weighted_rest_type_scoring,
    apply_weighted_dish_score,
    apply_rating_score,
    apply_cost_score,
    apply_final_score,
)
from src.config import (
    HYBRID_WEIGHTS,
    TFIDF_BASELINE_WEIGHTS,
    USE_TFIDF_BASELINE,
    CANDIDATE_POOL_SIZE,
    DEFAULT_TOP_K,
    MAX_DISTANCE_KM,
)
from src.retrieval import retrieve_candidates
from src.dietary_evaluator import (
    filter_hard_constraints,
    evaluate_dietary_evidence,
    fetch_restaurant_dishes_batch,
)
from src import shared


# ─────────────────────────────────────────────────────────────
# 🌟 1. Hybrid Ranking Pipeline (Primary Day 3 Engine)
# ─────────────────────────────────────────────────────────────

def build_group_semantic_query(
    dish_counter: Optional[Counter],
    cuisine_counter: Optional[Counter],
    rest_counter: Optional[Counter],
    dietary_list: Optional[List[str]] = None,
    raw_texts: Optional[List[str]] = None,
) -> str:
    """
    Synthesizes a descriptive query prompt from group preferences for semantic search.
    """
    parts = []

    # Free-text cravings prioritized directly for vector retrieval
    if raw_texts:
        for rt in raw_texts:
            if rt and rt.strip() and rt.strip() not in parts:
                parts.append(rt.strip())

    # Dietary constraints (prioritized in craving description)
    if dietary_list:
        clean_dietary = [d.replace("_", " ") for d in dietary_list if d]
        if clean_dietary:
            parts.append("dietary: " + ", ".join(clean_dietary))

    # Dish cravings (weighted by frequency)
    if dish_counter:
        dishes = []
        for dish, count in dish_counter.most_common(6):
            clean = dish.replace("_", " ")
            if not any(clean.lower() in p.lower() for p in parts):
                dishes.extend([clean] * min(count, 3))
        if dishes:
            parts.append(", ".join(dishes))

    # Cuisines
    if cuisine_counter:
        top_cuisines = [c.replace("_", " ") for c, _ in cuisine_counter.most_common(4)]
        if top_cuisines:
            parts.append("cuisines: " + ", ".join(top_cuisines))

    # Restaurant types / vibes
    if rest_counter:
        top_vibes = [t.replace("_", " ") for t, _ in rest_counter.most_common(3)]
        if top_vibes:
            parts.append("vibe: " + ", ".join(top_vibes))

    query_str = ". ".join(parts).strip()
    return query_str if query_str else "delicious dining restaurant"


def recommend_group_hybrid(
    users_list: List[Dict[str, Any]],
    top_k: int = DEFAULT_TOP_K,
    candidate_pool_size: int = CANDIDATE_POOL_SIZE,
    max_distance_km: float = MAX_DISTANCE_KM,
    weights: Optional[Dict[str, float]] = None,
) -> pd.DataFrame:
    """
    Executes the Hybrid Ranking recommendation algorithm.

    1. Aggregates group preferences (cuisines, vibes, budget, centroid coordinates).
    2. Builds a contextual semantic craving query.
    3. Retrieves candidates via single SQL query (distance cap + budget filter + vector similarity).
    4. Filters out hard constraints (avoid list).
    5. Evaluates dietary evidence over reviews, names, and dishes (Day 4).
    6. Computes multi-attribute hybrid scores (semantic + cuisine + vibe + rating + cost + distance).
    7. Returns top-K candidates as a DataFrame formatted for API responses.
    """
    # Step 1: Group Consensus Aggregation
    cuisine_counter = aggregate_group_cuisines(users_list)
    rest_counter = aggregate_group_rest_types(users_list)
    dish_counter = aggregate_group_dishes(users_list)
    group_budget = aggregate_group_budget(users_list)
    group_lat, group_lng = aggregate_group_location(users_list)

    # Day 4: Extract group dietary, avoid constraints, and natural text cravings
    group_dietary: List[str] = []
    group_avoid: List[str] = []
    group_raw_texts: List[str] = []
    for u in users_list:
        if isinstance(u, dict):
            raw_t = u.get("raw_text")
            if raw_t and raw_t.strip():
                group_raw_texts.append(raw_t.strip())
            for d in (u.get("dietary") or []):
                if d and d not in group_dietary:
                    group_dietary.append(d)
            for a in (u.get("avoid_list") or []):
                if a and a not in group_avoid:
                    group_avoid.append(a)

    active_weights = weights or HYBRID_WEIGHTS

    # Step 2: Formulate Semantic Query
    semantic_query = build_group_semantic_query(dish_counter, cuisine_counter, rest_counter, group_dietary, group_raw_texts)

    # Step 3: Candidate Retrieval (Single SQL Query)
    # Allow a flexible budget ceiling (e.g., median budget + 40% headroom) so good near-budget options aren't excluded
    soft_budget_cap = int(group_budget * 1.4) if group_budget else None

    candidates = retrieve_candidates(
        query_text=semantic_query,
        user_lat=group_lat,
        user_lng=group_lng,
        max_budget=soft_budget_cap,
        max_distance_km=max_distance_km,
        top_n=candidate_pool_size,
    )

    if not candidates:
        # Fallback: broaden distance if no candidates found in tight radius
        candidates = retrieve_candidates(
            query_text=semantic_query,
            user_lat=group_lat,
            user_lng=group_lng,
            max_budget=None,
            max_distance_km=max_distance_km * 1.5,
            top_n=candidate_pool_size,
        )

    if not candidates:
        return pd.DataFrame()

    # Apply Hard Constraint Filtering (Avoid List + Dietary Constraints)
    candidates = filter_hard_constraints(candidates, group_avoid, group_dietary)

    # Batch retrieve dishes for dietary evidence evaluation
    candidate_rids = [c["restaurant_id"] for c in candidates if "restaurant_id" in c]
    dishes_by_rid = fetch_restaurant_dishes_batch(candidate_rids)

    # Step 4: Multi-Criteria Hybrid Scoring
    max_cuisine_count = sum(cuisine_counter.values()) if cuisine_counter else 1
    max_rest_count = sum(rest_counter.values()) if rest_counter else 1

    scored_rows = []
    for cand in candidates:
        # 1. Component scores
        c_score = calculate_cuisine_score(cand["cuisines"], cuisine_counter, max_cuisine_count)
        rt_score = calculate_rest_type_score(cand["rest_type"], rest_counter, max_rest_count)
        sem_score = calculate_semantic_score(cand["similarity_distance"])
        rat_score = calculate_rating_score(cand["mean_rating"])
        cost_score = calculate_cost_score(cand["approx_cost"], group_budget)
        dist_score = compute_distance_score(cand["distance_km"])

        component_scores = {
            "semantic": sem_score,
            "cuisine": c_score,
            "rest_type": rt_score,
            "distance": dist_score,
            "rating": rat_score,
            "cost": cost_score,
        }

        final_score, breakdown = calculate_hybrid_score(component_scores, active_weights)

        # Dietary Evidence Evaluation
        cand_dishes = dishes_by_rid.get(cand["restaurant_id"], [])
        dietary_evidence = evaluate_dietary_evidence(
            restaurant_id=cand["restaurant_id"],
            restaurant_name=cand["restaurant_name"],
            cuisines=cand["cuisines"],
            rest_type=cand["rest_type"],
            dishes=cand_dishes,
            chunk_text=cand.get("chunk_text", ""),
            dietary_needs=group_dietary,
        )

        # Generate human-readable explanation
        top_factors = []
        if dietary_evidence and "High Veg Evidence" in dietary_evidence:
            top_factors.append("matches group vegetarian diet")
        if sem_score >= 0.65:
            top_factors.append("matches your craving")
        if c_score >= 0.5:
            top_factors.append("popular group cuisine")
        if cand["distance_km"] <= 3.0:
            top_factors.append(f"close by ({cand['distance_km']} km)")
        if rat_score >= 0.8:
            top_factors.append(f"top-rated ({cand['mean_rating']}★)")

        explanation = f"Recommended because it {' and '.join(top_factors)}." if top_factors else "Well-rounded match for the group."

        scored_rows.append({
            "restaurant_id": cand["restaurant_id"],
            "name": cand["restaurant_name"],
            "rate": cand["mean_rating"],
            "cuisines": cand["cuisines"],
            "rest_type": cand["rest_type"],
            "approx_cost(for two people)": cand["approx_cost"],
            "cost": cand["approx_cost"],
            "location": cand["location_name"],
            "distance_km": cand["distance_km"],
            "distance_score": dist_score,
            "semantic_score": sem_score,
            "cuisine_score": c_score,
            "rest_type_score": rt_score,
            "rating_score": rat_score,
            "cost_score": cost_score,
            "final_score_adjusted": final_score,
            "final_score": final_score,
            "score_breakdown": breakdown,
            "explanation": explanation,
            "dietary_evidence": dietary_evidence,
            "branch_id": cand["branch_id"],
            "online_order": cand["online_order"],
            "book_table": cand["book_table"],
        })

    # Step 5: Rank and Return Top-K
    results_df = pd.DataFrame(scored_rows)
    results_df = results_df.sort_values("final_score_adjusted", ascending=False).reset_index(drop=True)
    return results_df.head(top_k)


# ─────────────────────────────────────────────────────────────
# 🏛️ 2. Legacy TF-IDF Baseline Pipeline (Evaluation Baseline)
# ─────────────────────────────────────────────────────────────

def get_final_recommendations_with_distance_baseline(
    top30_df: pd.DataFrame,
    user_lat: float,
    user_lng: float,
    coord_dict: Dict,
    top_k: int = 10,
    weights: Optional[Dict[str, float]] = None,
) -> pd.DataFrame:
    """Legacy branch matching loop over Pandas DataFrame."""
    w = weights or TFIDF_BASELINE_WEIGHTS
    final_rows = []

    for _, row in top30_df.iterrows():
        rest_name = row["name"]
        best_branch, best_distance = find_closest_branch(
            rest_name, user_lat, user_lng, coord_dict
        )

        if best_distance > 10.0 or best_branch is None:
            continue

        dist_score = compute_distance_score(best_distance)

        final_score_adjusted = (
            w.get("cuisine", 0.35) * row.get("cuisine_score", 0.0) +
            w.get("rest_type", 0.20) * row.get("rest_type_score", 0.0) +
            w.get("dish", 0.25) * row.get("dish_score", 0.0) +
            w.get("rating", 0.10) * row.get("rating_score", 0.0) +
            w.get("cost", 0.10) * row.get("cost_score", 0.0) +
            w.get("distance", 0.30) * dist_score
        )

        best_branch = best_branch.copy()
        best_branch["distance_km"] = best_distance
        best_branch["distance_score"] = dist_score
        best_branch["final_score_adjusted"] = final_score_adjusted
        best_branch["final_score"] = final_score_adjusted

        final_rows.append(best_branch)

    if not final_rows:
        return pd.DataFrame()

    final_df = pd.DataFrame(final_rows)
    final_df = final_df.sort_values("final_score_adjusted", ascending=False).reset_index(drop=True)
    return final_df.head(top_k)


def recommend_group_baseline_tfidf(
    df_full: pd.DataFrame,
    coord_dict: Dict,
    users_list: List[Dict[str, Any]],
    top_k: int = 10,
) -> pd.DataFrame:
    """Legacy TF-IDF baseline pipeline."""
    cuisine_counter = aggregate_group_cuisines(users_list)
    rest_counter = aggregate_group_rest_types(users_list)
    dish_counter = aggregate_group_dishes(users_list)
    group_budget = aggregate_group_budget(users_list)
    group_lat, group_lng = aggregate_group_location(users_list)

    df = df_full.copy()
    df = apply_weighted_cuisine_scoring(df, cuisine_counter)
    df = apply_weighted_rest_type_scoring(df, rest_counter)
    df = apply_rating_score(df)
    df = apply_cost_score(df, group_budget)
    df = apply_weighted_dish_score(df, dish_counter, shared.vectorizer, shared.tfidf_matrix)

    df = apply_final_score(df, TFIDF_BASELINE_WEIGHTS)
    top30 = df.sort_values("final_score", ascending=False).head(30)

    return get_final_recommendations_with_distance_baseline(
        top30_df=top30,
        user_lat=group_lat,
        user_lng=group_lng,
        coord_dict=coord_dict,
        top_k=top_k,
    )


# ─────────────────────────────────────────────────────────────
# 🔀 3. Main Unified Entry Point (recommend_group)
# ─────────────────────────────────────────────────────────────

def recommend_group(
    df_full: Optional[pd.DataFrame] = None,
    coord_dict: Optional[Dict] = None,
    users_list: Optional[List[Dict[str, Any]]] = None,
    top_k: int = DEFAULT_TOP_K,
    use_tfidf_baseline: Optional[bool] = None,
    **kwargs,
) -> pd.DataFrame:
    """
    Main recommendation router.

    - Default: Executes high-accuracy Hybrid Ranking (Day 3).
    - If `use_tfidf_baseline=True` or env `USE_TFIDF_BASELINE=true`:
      Runs the legacy TF-IDF pipeline for evaluation comparison.
    """
    # Gracefully handle positional users_list if passed as first argument
    if users_list is None:
        if isinstance(df_full, list):
            users_list = df_full
            df_full = None
        else:
            raise ValueError("users_list must be provided as a list of user preference dictionaries.")

    is_baseline = use_tfidf_baseline if use_tfidf_baseline is not None else USE_TFIDF_BASELINE

    if is_baseline:
        # Run legacy TF-IDF baseline
        target_df = df_full if df_full is not None else shared.zomato_unique
        target_coords = coord_dict if coord_dict is not None else shared.coord_dict
        return recommend_group_baseline_tfidf(
            df_full=target_df,
            coord_dict=target_coords,
            users_list=users_list,
            top_k=top_k,
        )
    else:
        # Run modern Hybrid Ranking
        return recommend_group_hybrid(
            users_list=users_list,
            top_k=top_k,
            candidate_pool_size=CANDIDATE_POOL_SIZE,
            max_distance_km=MAX_DISTANCE_KM,
            weights=HYBRID_WEIGHTS,
        )
