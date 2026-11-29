import os
import uuid
import json
import redis
import pandas as pd
from datetime import datetime, timedelta
from fastapi import HTTPException

from src.recommendor import recommend_group
from src import shared
from .schemas import UserPreference
from . import session_store
from api.group_service import enrich_recommendations_with_explanations, save_group_session_to_db

# For Deployment
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
EXPIRATION_SECONDS = 600  # 10 minutes

_redis_online = None

def is_redis_available() -> bool:
    global _redis_online
    try:
        redis_client.ping()
        _redis_online = True
        return True
    except Exception:
        _redis_online = False
        return False

def get_group_from_redis(group_id: str):
    if not is_redis_available():
        return session_store.GROUPS.get(group_id)
    try:
        data = redis_client.get(group_id)
    except redis.exceptions.ConnectionError:
        return session_store.GROUPS.get(group_id)
        
    if not data:
        raise HTTPException(
            status_code=404,
            detail="Group not found"
        )
    return json.loads(data)

def save_group_to_redis(group_id: str, data: dict):
    if not is_redis_available():
        session_store.GROUPS[group_id] = data
        return
    try:
        redis_client.setex(group_id, EXPIRATION_SECONDS, json.dumps(data))
    except Exception:
        session_store.GROUPS[group_id] = data

def create_group():
    if not is_redis_available():
        return session_store.create_group()
    group_id = str(uuid.uuid4())[:8]
    group_data = {
        "participants": {},
        "result": None,
    }
    save_group_to_redis(group_id, group_data)
    return group_id

def add_user(group_id):
    if not is_redis_available():
        return session_store.add_user(group_id)
    group = get_group_from_redis(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    if group["result"] is not None:
        raise HTTPException(status_code=400, detail="Group already computed results")

    user_id = str(uuid.uuid4())[:6]
    group["participants"][user_id] = {
        "preferences": None,
        "ready": False
    }
    save_group_to_redis(group_id, group)
    return user_id

def submit_preferences(group_id, user_id, prefs: UserPreference):
    if not is_redis_available():
        return session_store.submit_preferences(group_id, user_id, prefs)
    group = get_group_from_redis(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    if user_id not in group["participants"]:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )
    
    ## Checking if a user has already submitted preferences
    if group["participants"][user_id]["ready"]:
        raise HTTPException(
            status_code=400,
            detail="User already submitted preferences"
        )

    try:
        # prefs is a Pydantic model, convert to dict for storage
        group["participants"][user_id]["preferences"] = prefs.dict()
        group["participants"][user_id]["ready"] = True
        
        save_group_to_redis(group_id, group)
        return {"status": "submitted"}

    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail="Failed to submit preferences"
        )

##For getting group status
def group_status(group_id):
    if not is_redis_available():
        return session_store.group_status(group_id)
    group = get_group_from_redis(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    try: 
        participants = group["participants"]
        ready_count = sum(p["ready"] for p in participants.values())

        return {
            "total": len(participants),
            "ready": ready_count,
        }
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail="Failed to get group status"
        )

##For computing group choice
def compute_group_choice(group_id):
    if not is_redis_available():
        return session_store.compute_group_choice(group_id)
    group = get_group_from_redis(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    if not group["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Group is empty"
        )
        
    participants = group["participants"]
    if not all(p["ready"] for p in participants.values()):
        raise HTTPException(
            status_code=400,
            detail="Not all users are ready"
        )

    try:
        users = [
            p["preferences"]
            for p in group["participants"].values()
            if p["ready"] and p["preferences"]
        ]

        if not users:
            raise HTTPException(
                status_code=400,
                detail="No ready users with preferences",
            )

        # Recommend
        result_df = recommend_group(
            df_full=shared.zomato_unique,
            coord_dict=shared.coord_dict,
            users_list=users,
            top_k=10,
        )

        # Day 6 & 7: Enrich recommendations with grounded explanations & persist to Postgres
        result_df = enrich_recommendations_with_explanations(result_df, users, group_id)
        save_group_session_to_db(group_id, group["participants"], result_df)

        # store result as list of dicts (JSON serializable)
        group["result"] = result_df.to_dict(orient="records")
        
        save_group_to_redis(group_id, group)

        return {"status": "computed"}

    except Exception as e:
        print(f"Error computing group choice: {e}")
        raise HTTPException(
            status_code=400,
            detail=f"Failed to compute group choice: {str(e)}"
        )

## For getting computed result
def getComputedResult(group_id):
    if not is_redis_available():
        return session_store.getComputedResult(group_id)
    group = get_group_from_redis(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    try:
        if group["result"] is None:
            raise HTTPException(status_code=404, detail="Result not computed yet")
        else:
            return pd.DataFrame(group["result"])

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail="Failed to get computed result"
        )
        

def close_group(group_id: str):
    if not is_redis_available():
        return session_store.close_group(group_id)
    try:
        if redis_client.exists(group_id):
            redis_client.expire(group_id, 30)
            return {"status": "closing", "time_left": 30}
    except Exception as e:
        print(f"[close_group] Redis error: {e}")
    return session_store.close_group(group_id)