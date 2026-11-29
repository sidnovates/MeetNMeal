"""
Configuration for MeetNMeal Recommendation and Ranking Engine (Day 3)
Defines scoring weights, distance caps, candidate pool sizes, and evaluation flags.
"""

import os

# ─────────────────────────────────────────────────────────────
# ⚖️ Hybrid Ranking Weights (Day 3)
# ─────────────────────────────────────────────────────────────
# Weights must sum to 1.0 (or normalized during scoring)
HYBRID_WEIGHTS = {
    "semantic": float(os.getenv("WEIGHT_SEMANTIC", 0.30)),    # Vector embedding similarity (BGE-small-en-v1.5)
    "cuisine": float(os.getenv("WEIGHT_CUISINE", 0.25)),      # Group cuisine frequency match
    "rest_type": float(os.getenv("WEIGHT_REST_TYPE", 0.15)),  # Group restaurant vibe/type match
    "distance": float(os.getenv("WEIGHT_DISTANCE", 0.15)),    # Haversine distance proximity score
    "rating": float(os.getenv("WEIGHT_RATING", 0.10)),        # Historic rating (rating / 5)
    "cost": float(os.getenv("WEIGHT_COST", 0.05)),            # Budget proximity score
}

# ─────────────────────────────────────────────────────────────
# 📊 Baseline TF-IDF Weights (Legacy Baseline for Evaluation)
# ─────────────────────────────────────────────────────────────
TFIDF_BASELINE_WEIGHTS = {
    "cuisine": 0.35,
    "rest_type": 0.20,
    "dish": 0.25,        # Scikit-learn TF-IDF on dish descriptions
    "rating": 0.10,
    "cost": 0.10,
    "distance": 0.30,
}

# ─────────────────────────────────────────────────────────────
# ⚙️ Retrieval & Candidate Generation Parameters
# ─────────────────────────────────────────────────────────────
# Toggle to run legacy TF-IDF baseline path for evaluation vs new hybrid path
USE_TFIDF_BASELINE = os.getenv("USE_TFIDF_BASELINE", "false").lower() in ("true", "1", "yes")

# Number of candidates retrieved from database prior to fine-grained re-ranking
CANDIDATE_POOL_SIZE = int(os.getenv("CANDIDATE_POOL_SIZE", 50))

# Default number of final recommendations to return
DEFAULT_TOP_K = int(os.getenv("DEFAULT_TOP_K", 10))

# Maximum acceptable distance in kilometers from the group centroid
MAX_DISTANCE_KM = float(os.getenv("MAX_DISTANCE_KM", 10.0))

# FastEmbed ONNX Model identifier and local storage directory (inside virtual environment)
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "BAAI/bge-small-en-v1.5")
FASTEMBED_CACHE_DIR = os.getenv(
    "FASTEMBED_CACHE_PATH",
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "venv", "models"))
)
