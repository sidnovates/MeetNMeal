"""
Forwarding module to backend/config.py
"""
import os
import sys
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from config import (
    HYBRID_WEIGHTS,
    TFIDF_BASELINE_WEIGHTS,
    USE_TFIDF_BASELINE,
    CANDIDATE_POOL_SIZE,
    DEFAULT_TOP_K,
    MAX_DISTANCE_KM,
    EMBEDDING_MODEL_NAME,
)

__all__ = [
    "HYBRID_WEIGHTS",
    "TFIDF_BASELINE_WEIGHTS",
    "USE_TFIDF_BASELINE",
    "CANDIDATE_POOL_SIZE",
    "DEFAULT_TOP_K",
    "MAX_DISTANCE_KM",
    "EMBEDDING_MODEL_NAME",
]
