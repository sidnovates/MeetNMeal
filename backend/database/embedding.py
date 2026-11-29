"""
FastEmbed Vector Embedding Service (BAAI/bge-small-en-v1.5, 384 dims, ONNX)
Generates and updates dense embeddings for restaurant_chunks in PostgreSQL.
"""

import os
import sys
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from database.connection import SessionLocal
from database.models import RestaurantChunk
from fastembed import TextEmbedding
from sqlalchemy import text

from config import FASTEMBED_CACHE_DIR, EMBEDDING_MODEL_NAME

MODEL_NAME = EMBEDDING_MODEL_NAME


def get_embedding_model() -> TextEmbedding:
    """Returns the FastEmbed BAAI/bge-small-en-v1.5 ONNX model instance."""
    return TextEmbedding(MODEL_NAME, cache_dir=FASTEMBED_CACHE_DIR)


def embed_chunks(batch_size: int = 256, force_all: bool = False):
    """
    Computes and stores 384-dimensional vector embeddings for restaurant_chunks.
    By default, only embeds chunks where embedding IS NULL (unless force_all=True).
    """
    print(f"--> Initializing FastEmbed with {MODEL_NAME}...")
    model = get_embedding_model()
    db = SessionLocal()
    try:
        query = db.query(RestaurantChunk.id, RestaurantChunk.text)
        if not force_all:
            query = query.filter(RestaurantChunk.embedding.is_(None))

        chunks = query.all()
        total = len(chunks)

        if total == 0:
            print("--> All chunks already have embeddings. Nothing to do!")
            return

        print(f"--> Generating embeddings for {total} chunks using {MODEL_NAME}...")

        for i in range(0, total, batch_size):
            batch = chunks[i : i + batch_size]
            texts = [c.text for c in batch]
            ids = [c.id for c in batch]
            embeddings = list(model.embed(texts))

            id_array = ids
            vec_strings = [str(emb.tolist()) for emb in embeddings]

            # Fast batch update in PostgreSQL using UNNEST
            db.execute(
                text("""
                    UPDATE restaurant_chunks AS c
                    SET embedding = CAST(v.vec_str AS vector)
                    FROM (
                        SELECT UNNEST(CAST(:ids AS int[])) AS id, 
                               UNNEST(CAST(:vecs AS text[])) AS vec_str
                    ) AS v
                    WHERE c.id = v.id;
                """),
                {"ids": id_array, "vecs": vec_strings}
            )
            db.commit()
            print(f"    Embedded {min(i + batch_size, total)}/{total} chunks")

        print(f"✅ Vector embedding complete with {MODEL_NAME}!")
    finally:
        db.close()


if __name__ == "__main__":
    embed_chunks(force_all=False)
