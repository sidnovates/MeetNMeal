"""
Ingestion Pipeline for MeetNMeal (Day 1)
Parses Zomato dataset, populates PostgreSQL tables, and generates 384-dimensional embeddings.

Supports:
1. Raw zomato.csv (extracts locations, restaurants, branches, dishes, and up to 8 reviews per restaurant).
2. Existing preprocessed pickle files as fallback (zomato_uniqueBranches.pkl, zomato_allBranches.pkl, BLRCoordinates.csv).
"""

import os
import sys
import ast
import re
import argparse
import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Set, Optional

# Add parent directory to sys.path so backend imports work
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from database.connection import engine, SessionLocal, init_db, DATABASE_URL
from database.models import (
    Base, Location, Restaurant, Branch, Dish, RestaurantChunk, restaurant_dishes
)
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert

try:
    from fastembed import TextEmbedding
    HAS_FASTEMBED = True
except ImportError:
    HAS_FASTEMBED = False

DATA_DIR = os.path.join(BASE_DIR, "data")


DEFAULT_EMBED_MODEL = "BAAI/bge-small-en-v1.5"

def clean_dish_token(dish: str) -> str:
    """Normalize dish name string."""
    if not isinstance(dish, str):
        return ""
    d = dish.strip().lower()
    d = re.sub(r"[^\w\s-]", "", d)
    return d.replace(" ", "_")


def parse_reviews_list(raw_reviews, max_reviews: int = 8) -> List[Tuple[Optional[float], str]]:
    """
    Parses Kaggle Zomato reviews_list string into structured tuples of (rating, text).
    Example raw: "[('Rated 4.0', 'RATED\\n  A beautiful place to dine in...'), ...]"
    """
    if pd.isna(raw_reviews) or not str(raw_reviews).strip():
        return []

    reviews = []
    try:
        parsed = ast.literal_eval(str(raw_reviews))
        if isinstance(parsed, list):
            for item in parsed:
                if isinstance(item, (tuple, list)) and len(item) >= 2:
                    rate_str, text_str = item[0], item[1]
                    # Extract numeric rate if present
                    rating_val = None
                    m = re.search(r"(\d+(\.\d+)?)", str(rate_str))
                    if m:
                        try:
                            rating_val = float(m.group(1))
                        except ValueError:
                            pass

                    # Clean review text
                    cleaned_text = re.sub(r"^RATED\s*\n\s*", "", str(text_str).strip())
                    cleaned_text = re.sub(r"\s+", " ", cleaned_text).strip()
                    if cleaned_text and len(cleaned_text) > 10:
                        reviews.append((rating_val, cleaned_text))
                        if len(reviews) >= max_reviews:
                            break
    except Exception:
        # Fallback regex parser if ast.literal_eval fails on weirdly formatted quotes
        matches = re.findall(r"\('Rated\s*([\d\.]+)',\s*['\"](.*?)['\"]\)", str(raw_reviews), re.DOTALL)
        for r_val, t_val in matches[:max_reviews]:
            cleaned = re.sub(r"^RATED\s*\\n\s*", "", t_val).strip()
            cleaned = re.sub(r"\s+", " ", cleaned).strip()
            if cleaned and len(cleaned) > 10:
                try:
                    reviews.append((float(r_val), cleaned))
                except ValueError:
                    reviews.append((None, cleaned))

    return reviews


def ingest_locations(db, coords_csv_path: str) -> Dict[str, int]:
    """
    Ingests locations from BLRCoordinates.csv. Returns a mapping of location_name_lower -> location_id.
    """
    print(f"--> Ingesting locations from {coords_csv_path}...")
    coords_df = pd.read_csv(coords_csv_path)
    
    existing_locs = {l.name.lower().strip(): l.id for l in db.query(Location.name, Location.id).all()}
    location_map = dict(existing_locs)

    new_locations = []
    for _, row in coords_df.iterrows():
        raw_name = str(row["location"]).strip()
        norm_name = raw_name.lower()
        if norm_name not in location_map:
            lat = float(row["latitude"])
            lng = float(row["longitude"])
            new_locations.append({"name": raw_name, "latitude": lat, "longitude": lng})

    if new_locations:
        db.bulk_insert_mappings(Location, new_locations)
        db.commit()
        # Refresh map
        location_map = {l.name.lower().strip(): l.id for l in db.query(Location.name, Location.id).all()}

    # Add common aliases present in dataset
    if "itpl main road" in location_map and "itpl main road, whitefield" not in location_map:
        location_map["itpl main road, whitefield"] = location_map["itpl main road"]
    if "varthur main road" in location_map and "varthur main road, whitefield" not in location_map:
        location_map["varthur main road, whitefield"] = location_map["varthur main road"]

    print(f"    Locations in DB: {len(location_map)} entries ready.")
    return location_map


def func_lower(col):
    return text(f"LOWER({col.name})")


def ingest_from_pickles(db, location_map: Dict[str, int], max_reviews: int = 8, generate_embeddings: bool = True):
    """
    Fallback ingestion pipeline using preprocessed pickle datasets.
    """
    unique_path = os.path.join(DATA_DIR, "zomato_uniqueBranches.pkl")
    all_path = os.path.join(DATA_DIR, "zomato_allBranches.pkl")

    print(f"--> Ingesting from pickle files:\n    {unique_path}\n    {all_path}")
    unique_df = pd.read_pickle(unique_path)
    all_df = pd.read_pickle(all_path)

    # 1. Ingest Dishes
    print("--> Extracting and ingesting unique dishes...")
    all_dish_names: Set[str] = set()
    for dishes_list in unique_df["dish_liked"].dropna():
        if isinstance(dishes_list, (list, set)):
            for d in dishes_list:
                clean = clean_dish_token(str(d))
                if clean:
                    all_dish_names.add(clean)

    dish_map = {}
    existing_dishes = {d.normalized_name: d.id for d in db.query(Dish).all()}

    new_dishes = []
    for d_name in all_dish_names:
        if d_name not in existing_dishes:
            display_name = d_name.replace("_", " ").title()
            new_dishes.append({"name": display_name, "normalized_name": d_name})

    if new_dishes:
        db.bulk_insert_mappings(Dish, new_dishes)
        db.commit()

    dish_map = {d.normalized_name: d.id for d in db.query(Dish).all()}
    print(f"    Dishes indexed: {len(dish_map)} total dishes.")

    # 2. Ingest Restaurants
    print(f"--> Ingesting {len(unique_df)} unique restaurant brands...")
    existing_restaurants = {r.name: r.id for r in db.query(Restaurant.name, Restaurant.id).all()}

    rest_inserts = []
    for _, row in unique_df.iterrows():
        r_name = str(row["name"]).strip()
        if r_name in existing_restaurants:
            continue

        cuisines = list(row["cuisines"]) if isinstance(row.get("cuisines"), (list, set, np.ndarray)) else []
        rest_type = list(row["rest_type"]) if isinstance(row.get("rest_type"), (list, set, np.ndarray)) else []
        
        cost_val = row.get("approx_cost(for two people)")
        cost = int(float(cost_val)) if pd.notna(cost_val) else None

        rating_val = row.get("MeanRating")
        mean_rating = float(rating_val) if pd.notna(rating_val) else None

        votes_val = row.get("votes")
        votes = int(votes_val) if pd.notna(votes_val) else 0

        rest_inserts.append({
            "name": r_name,
            "cuisines": cuisines,
            "rest_type": rest_type,
            "cost": cost,
            "mean_rating": mean_rating,
            "votes": votes,
        })

    if rest_inserts:
        print(f"    Bulk inserting {len(rest_inserts)} restaurants...")
        db.bulk_insert_mappings(Restaurant, rest_inserts)
        db.commit()

    restaurant_map = {r.name: r.id for r in db.query(Restaurant.name, Restaurant.id).all()}
    print(f"    Restaurants in DB: {len(restaurant_map)} brands active.")

    # Collect dish associations in bulk
    print("--> Linking restaurants to dishes...")
    rest_dish_pairs = []
    for _, row in unique_df.iterrows():
        r_name = str(row["name"]).strip()
        if r_name not in restaurant_map:
            continue
        rest_id = restaurant_map[r_name]
        dishes = row.get("dish_liked")
        if isinstance(dishes, (list, set, np.ndarray)):
            for d in dishes:
                norm_d = clean_dish_token(str(d))
                if norm_d in dish_map:
                    rest_dish_pairs.append({
                        "restaurant_id": rest_id,
                        "dish_id": dish_map[norm_d]
                    })

    if rest_dish_pairs:
        chunk_size = 5000
        for i in range(0, len(rest_dish_pairs), chunk_size):
            batch = rest_dish_pairs[i : i + chunk_size]
            stmt = insert(restaurant_dishes).values(batch).on_conflict_do_nothing()
            db.execute(stmt)
            db.commit()
    print(f"    Linked {len(rest_dish_pairs)} restaurant-dish relations.")

    # 3. Ingest Branches
    print(f"--> Ingesting {len(all_df)} restaurant branches...")
    default_loc_id = location_map.get("koramangala", next(iter(location_map.values())))
    branch_count = 0

    branch_objects = []
    for _, row in all_df.iterrows():
        r_name = str(row["name"]).strip()
        if r_name not in restaurant_map:
            continue

        rest_id = restaurant_map[r_name]
        loc_str = str(row["location"]).lower().strip()
        loc_id = location_map.get(loc_str, default_loc_id)

        orig_id = row.get("restaurant_id")
        orig_id = int(orig_id) if pd.notna(orig_id) else None

        rate_val = row.get("rate")
        rate = float(rate_val) if pd.notna(rate_val) else None

        votes_val = row.get("votes")
        votes = int(votes_val) if pd.notna(votes_val) else 0

        cost_val = row.get("approx_cost(for two people)")
        cost = int(cost_val) if pd.notna(cost_val) else None

        online = bool(str(row.get("online_order", "")).lower() == "yes")
        book = bool(str(row.get("book_table", "")).lower() == "yes")

        branch_objects.append({
            "original_restaurant_id": orig_id,
            "restaurant_id": rest_id,
            "location_id": loc_id,
            "rate": rate,
            "votes": votes,
            "cost": cost,
            "online_order": online,
            "book_table": book,
        })
        branch_count += 1

        if len(branch_objects) >= 5000:
            db.bulk_insert_mappings(Branch, branch_objects)
            db.commit()
            branch_objects = []

    if branch_objects:
        db.bulk_insert_mappings(Branch, branch_objects)
        db.commit()
    print(f"    Branches ingested: {branch_count} total branches linked.")

    # 4. Generate Restaurant Chunks & Embeddings
    if generate_embeddings and HAS_FASTEMBED:
        ingest_profile_chunks(db, restaurant_map)
        from database.embedding import embed_chunks
        embed_chunks()


def ingest_profile_chunks(db, restaurant_map: Dict[str, int]):
    """
    Generates profile chunks for restaurants.
    """
    existing_chunk_rest_ids = {c.restaurant_id for c in db.query(RestaurantChunk.restaurant_id).filter(RestaurantChunk.source == 'profile').all()}

    rests_to_embed = db.query(Restaurant).filter(~Restaurant.id.in_(existing_chunk_rest_ids)).all()
    if not rests_to_embed:
        print("    Profile chunks already exist. Skipping creation.")
        return

    print(f"--> Creating profile chunks for {len(rests_to_embed)} restaurants...")

    batch_size = 500
    for i in range(0, len(rests_to_embed), batch_size):
        batch = rests_to_embed[i : i + batch_size]
        chunk_objects = []

        for r in batch:
            cuisines_str = ", ".join(r.cuisines) if r.cuisines else "various cuisines"
            rest_type_str = ", ".join(r.rest_type) if r.rest_type else "dining"
            cost_str = f"Approx cost for two: ₹{r.cost}" if r.cost else ""
            rating_str = f"Rating: {r.mean_rating}/5 ({r.votes} votes)" if r.mean_rating else ""

            profile_text = (
                f"{r.name} is a {rest_type_str} serving {cuisines_str}. "
                f"{cost_str}. {rating_str}."
            ).strip()

            chunk_objects.append({
                "restaurant_id": r.id,
                "source": "profile",
                "text": profile_text,
                "embedding": None,  # Will be embedded in batch by database.embedding
                "metadata": {
                    "name": r.name,
                    "cuisines": r.cuisines,
                    "cost": r.cost,
                    "rating": float(r.mean_rating) if r.mean_rating else None,
                },
            })

        db.bulk_insert_mappings(RestaurantChunk, chunk_objects)
        db.commit()
    print(f"    Profile chunks created: {len(rests_to_embed)} chunks ready.")


def ingest_from_csv(db, csv_path: str, location_map: Dict[str, int], max_reviews: int = 8, generate_embeddings: bool = True):
    """
    Ingests directly from original Zomato CSV, capturing up to max_reviews per restaurant into chunks.
    """
    print(f"--> Parsing full CSV: {csv_path}...")
    df = pd.read_csv(csv_path)

    # 1. Clean rates and cost
    print("--> Preprocessing raw CSV columns...")
    df = df[df['name'].notna()].copy()
    
    # Process reviews and build chunks
    print(f"--> Ingesting restaurants and up to {max_reviews} reviews per restaurant...")
    
    # Run pickle/structured ingestion for core data, then enrich with reviews
    ingest_from_pickles(db, location_map, max_reviews, generate_embeddings=False)

    if 'reviews_list' in df.columns:
        print(f"--> Extracting up to {max_reviews} reviews per restaurant from raw CSV...")
        embed_model = TextEmbedding(DEFAULT_EMBED_MODEL) if (generate_embeddings and HAS_FASTEMBED) else None

        existing_rests = {r.name: r.id for r in db.query(Restaurant).all()}
        chunk_inserts = []

        # Group by restaurant name to collect unique reviews up to max_reviews
        for r_name, group in df.groupby("name"):
            if r_name not in existing_rests:
                continue
            rest_id = existing_rests[r_name]

            collected_reviews = []
            for _, row in group.iterrows():
                reviews = parse_reviews_list(row.get("reviews_list"), max_reviews=max_reviews)
                for r_val, r_text in reviews:
                    if r_text not in [cr[1] for cr in collected_reviews]:
                        collected_reviews.append((r_val, r_text))
                        if len(collected_reviews) >= max_reviews:
                            break
                if len(collected_reviews) >= max_reviews:
                    break

            for r_val, r_text in collected_reviews:
                chunk_inserts.append({
                    "rest_id": rest_id,
                    "source": "review",
                    "text": r_text,
                    "metadata": {"rating": r_val, "restaurant": r_name}
                })

        print(f"--> Total review chunks extracted: {len(chunk_inserts)}. Generating embeddings...")
        
        batch_size = 256
        for i in range(0, len(chunk_inserts), batch_size):
            batch = chunk_inserts[i : i + batch_size]
            texts = [b["text"] for b in batch]
            if embed_model:
                embs = [e.tolist() for e in embed_model.embed(texts)]
            else:
                embs = [None] * len(texts)

            records = []
            for b, emb in zip(batch, embs):
                records.append({
                    "restaurant_id": b["rest_id"],
                    "source": "review",
                    "text": b["text"],
                    "embedding": emb,
                    "metadata": b["metadata"]
                })

            db.bulk_insert_mappings(RestaurantChunk, records)
            db.commit()
            print(f"    Ingested review chunks: {min(i + batch_size, len(chunk_inserts))}/{len(chunk_inserts)}")

    # Also generate profile chunks if requested
    if generate_embeddings and HAS_FASTEMBED:
        existing_rests = {r.name: r.id for r in db.query(Restaurant).all()}
        ingest_profile_chunks(db, existing_rests)


def main():
    parser = argparse.ArgumentParser(description="MeetNMeal Database Ingestion Script (Day 1)")
    parser.add_argument("--csv", type=str, help="Path to raw zomato.csv dataset")
    parser.add_argument("--coords", type=str, default=os.path.join(DATA_DIR, "BLRCoordinates.csv"), help="Path to BLRCoordinates.csv")
    parser.add_argument("--max-reviews", type=int, default=8, help="Maximum reviews to keep per restaurant (default: 8)")
    parser.add_argument("--skip-embeddings", action="store_true", help="Skip generating vector embeddings")
    parser.add_argument("--db-url", type=str, help="Override DATABASE_URL")
    args = parser.parse_args()

    print("==========================================================")
    print("🍕 MeetNMeal Database Ingestion & Vector Setup (Day 1)")
    print("==========================================================")

    # 1. Initialize DB and tables
    print(f"--> Connecting to database: {DATABASE_URL[:40]}...")
    try:
        init_db()
        print("    Database tables and pgvector extension initialized successfully.")
    except Exception as e:
        print(f"    Database initialization warning / error: {e}")

    db = SessionLocal()
    try:
        # 2. Ingest Locations
        location_map = ingest_locations(db, args.coords)

        # 3. Determine ingestion source (CSV or Pickles)
        csv_file = args.csv or os.path.join(DATA_DIR, "zomato.csv")
        if os.path.exists(csv_file):
            print(f"--> Found CSV dataset at {csv_file}")
            ingest_from_csv(
                db=db,
                csv_path=csv_file,
                location_map=location_map,
                max_reviews=args.max_reviews,
                generate_embeddings=not args.skip_embeddings
            )
        else:
            print(f"--> CSV not found at {csv_file}. Using high-fidelity pickle datasets...")
            ingest_from_pickles(
                db=db,
                location_map=location_map,
                max_reviews=args.max_reviews,
                generate_embeddings=not args.skip_embeddings
            )

        print("\n==========================================================")
        print("✅ Ingestion Complete!")
        print(f"   Locations:    {db.query(Location).count()}")
        print(f"   Restaurants:  {db.query(Restaurant).count()}")
        print(f"   Branches:     {db.query(Branch).count()}")
        print(f"   Dishes:       {db.query(Dish).count()}")
        print(f"   Chunks:       {db.query(RestaurantChunk).count()}")
        print("==========================================================")

    except Exception as e:
        db.rollback()
        print(f"❌ Error during ingestion: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()
