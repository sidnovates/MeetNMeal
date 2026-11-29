"""
MeetNMeal Candidate Generation & Semantic Retrieval Engine (Day 2)

Performs single-query candidate retrieval:
- FastEmbed with BAAI/bge-small-en-v1.5 (ONNX runtime, 384 dimensions, zero PyTorch dependency, zero per-query API cost).
- A single PostgreSQL SQL query that:
    1. Computes Haversine distance from group centroid to all localities.
    2. Enforces distance cap (max_distance_km) in SQL.
    3. Picks the single closest branch for each restaurant brand (no Python loop).
    4. Filters by budget in SQL.
    5. Retrieves top-N candidate restaurants ordered by vector cosine similarity using pgvector HNSW index.
"""

import os
import sys
from typing import List, Dict, Any, Optional
from sqlalchemy import text
from sqlalchemy.orm import Session

# Ensure backend directory is in sys.path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(CURRENT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from database.connection import engine, SessionLocal, get_db_context
from config import FASTEMBED_CACHE_DIR, EMBEDDING_MODEL_NAME

try:
    from fastembed import TextEmbedding
    HAS_FASTEMBED = True
except ImportError:
    HAS_FASTEMBED = False


class EmbeddingService:
    """
    Singleton service managing the BAAI/bge-small-en-v1.5 ONNX embedding model.
    Guarantees fast in-memory embedding without PyTorch or external API overhead.
    """
    _instance: Optional["EmbeddingService"] = None
    _model: Optional["TextEmbedding"] = None
    MODEL_NAME = "BAAI/bge-small-en-v1.5"

    @classmethod
    def get_instance(cls) -> "EmbeddingService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        if not HAS_FASTEMBED:
            raise RuntimeError("FastEmbed is not installed. Install with `pip install fastembed`.")
        if EmbeddingService._model is None:
            EmbeddingService._model = TextEmbedding(self.MODEL_NAME, cache_dir=FASTEMBED_CACHE_DIR)

    def embed_query(self, query: str) -> List[float]:
        """Embeds a single query string into a 384-dimensional vector."""
        clean_query = query.strip() if query else "food dining restaurant"
        embeddings = list(EmbeddingService._model.embed([clean_query]))
        return embeddings[0].tolist()

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Batch embeds multiple texts into a list of 384-dimensional vectors."""
        embeddings = list(EmbeddingService._model.embed(texts))
        return [emb.tolist() for emb in embeddings]


# Single SQL Query Template for Candidate Retrieval
CANDIDATE_RETRIEVAL_SQL = """
WITH nearby_locations AS (
    -- 1. Compute Haversine distance from centroid to each known location & cap distance
    SELECT 
        id AS location_id,
        name AS location_name,
        latitude,
        longitude,
        (
            6371 * 2 * ASIN(
                SQRT(
                    POWER(SIN(RADIANS(latitude - :user_lat) / 2), 2) +
                    COS(RADIANS(:user_lat)) * COS(RADIANS(latitude)) *
                    POWER(SIN(RADIANS(longitude - :user_lng) / 2), 2)
                )
            )
        ) AS distance_km
    FROM locations
    WHERE (
        6371 * 2 * ASIN(
            SQRT(
                POWER(SIN(RADIANS(latitude - :user_lat) / 2), 2) +
                COS(RADIANS(:user_lat)) * COS(RADIANS(latitude)) *
                POWER(SIN(RADIANS(longitude - :user_lng) / 2), 2)
            )
        )
    ) <= :max_distance_km
),
eligible_branches AS (
    -- 2. Join branches on nearby locations and rank them by proximity per restaurant
    SELECT 
        b.id AS branch_id,
        b.restaurant_id,
        b.rate AS branch_rate,
        b.cost AS branch_cost,
        b.online_order,
        b.book_table,
        nl.location_name,
        nl.latitude AS branch_lat,
        nl.longitude AS branch_lng,
        nl.distance_km,
        ROW_NUMBER() OVER (
            PARTITION BY b.restaurant_id 
            ORDER BY nl.distance_km ASC
        ) AS proximity_rank
    FROM branches b
    JOIN nearby_locations nl ON b.location_id = nl.location_id
),
closest_branches AS (
    -- 3. Pick the SINGLE closest branch for each restaurant brand within distance cap
    SELECT * 
    FROM eligible_branches 
    WHERE proximity_rank = 1
)
-- 4. Join restaurants and vector chunks, apply budget filter, and rank by HNSW vector similarity
SELECT 
    r.id AS restaurant_id,
    r.name AS restaurant_name,
    r.cuisines,
    r.rest_type,
    r.cost AS approx_cost,
    r.mean_rating,
    r.votes,
    cb.branch_id,
    cb.location_name,
    cb.branch_lat,
    cb.branch_lng,
    cb.distance_km,
    cb.online_order,
    cb.book_table,
    c.id AS chunk_id,
    c.text AS chunk_text,
    c.source AS chunk_source,
    (c.embedding <=> CAST(:query_vector AS vector)) AS similarity_distance,
    (1 - (c.embedding <=> CAST(:query_vector AS vector))) AS similarity_score
FROM closest_branches cb
JOIN restaurants r ON r.id = cb.restaurant_id
JOIN restaurant_chunks c ON c.restaurant_id = r.id
WHERE (:max_budget IS NULL OR r.cost <= :max_budget OR cb.branch_cost <= :max_budget)
  AND (:cuisines IS NULL OR r.cuisines && CAST(:cuisines AS text[]))
ORDER BY c.embedding <=> CAST(:query_vector AS vector) ASC
LIMIT :top_n;
"""


def retrieve_candidates(
    query_text: str,
    user_lat: float,
    user_lng: float,
    max_budget: Optional[int] = None,
    max_distance_km: float = 10.0,
    top_n: int = 20,
    cuisines: Optional[List[str]] = None,
    db: Optional[Session] = None,
) -> List[Dict[str, Any]]:
    """
    Retrieves top-N restaurant candidates using a single PostgreSQL query.

    Args:
        query_text: The user craving / preference string (e.g. 'crispy thin crust pizza and craft beer').
        user_lat: Latitude of group centroid.
        user_lng: Longitude of group centroid.
        max_budget: Maximum budget for two people in INR (optional).
        max_distance_km: Maximum acceptable distance in km (default 10.0 km).
        top_n: Number of candidates to return (default 20).
        cuisines: Optional list of cuisines to filter (e.g. ['italian', 'pizza']).
        db: Optional SQLAlchemy Session. If None, uses default connection engine.

    Returns:
        List of candidate dictionaries with restaurant details, closest branch, distance, and vector similarity.
    """
    # 1. Generate 384-dim query vector using ONNX BAAI/bge-small-en-v1.5
    embedder = EmbeddingService.get_instance()
    query_vector = embedder.embed_query(query_text)

    # 2. Prepare query parameters
    params = {
        "user_lat": float(user_lat),
        "user_lng": float(user_lng),
        "max_distance_km": float(max_distance_km),
        "max_budget": int(max_budget) if max_budget else None,
        "cuisines": cuisines if cuisines else None,
        "query_vector": str(query_vector),
        "top_n": int(top_n),
    }

    # 3. Execute the single SQL query
    def _execute(conn):
        result = conn.execute(text(CANDIDATE_RETRIEVAL_SQL), params)
        candidates = []
        for row in result:
            candidates.append({
                "restaurant_id": row.restaurant_id,
                "restaurant_name": row.restaurant_name,
                "cuisines": row.cuisines or [],
                "rest_type": row.rest_type or [],
                "approx_cost": row.approx_cost,
                "mean_rating": float(row.mean_rating) if row.mean_rating is not None else None,
                "votes": row.votes,
                "branch_id": row.branch_id,
                "location_name": row.location_name,
                "branch_lat": row.branch_lat,
                "branch_lng": row.branch_lng,
                "distance_km": round(float(row.distance_km), 2),
                "online_order": row.online_order,
                "book_table": row.book_table,
                "chunk_id": row.chunk_id,
                "chunk_text": row.chunk_text,
                "chunk_source": row.chunk_source,
                "similarity_distance": round(float(row.similarity_distance), 4),
                "similarity_score": round(float(row.similarity_score), 4),
            })
        return candidates

    if db is not None:
        return _execute(db)
    else:
        with engine.connect() as conn:
            return _execute(conn)
