## Without Using Redis 

import uuid
from datetime import datetime, timedelta
from fastapi import HTTPException

from src.recommendor import recommend_group
from src import shared

GROUPS = {}

def ensure_group(group_id: str) -> bool:
    """Checks memory cache, rehydrates from PostgreSQL, or gracefully initializes."""
    if group_id in GROUPS:
        return True
    try:
        from database.connection import SessionLocal
        from database.models import Group as DBGroup, Participant as DBPart
        db = SessionLocal()
        db_grp = db.query(DBGroup).filter(DBGroup.id == group_id).first()
        if not db_grp:
            db_grp = DBGroup(id=group_id, status="active")
            db.add(db_grp)
            db.commit()

        participants = {}
        for p in db.query(DBPart).filter(DBPart.group_id == group_id).all():
            participants[p.id] = {
                "preferences": None,
                "ready": p.ready,
            }
        GROUPS[group_id] = {
            "participants": participants,
            "result": None,
            "created_at": db_grp.created_at or datetime.utcnow(),
            "expires_at": datetime.utcnow() + timedelta(minutes=60)
        }
        db.close()
        return True
    except Exception as e:
        print(f"[ensure_group] DB rehydration error: {e}")
        GROUPS[group_id] = {
            "participants": {},
            "result": None,
            "created_at": datetime.utcnow(),
            "expires_at": datetime.utcnow() + timedelta(minutes=60)
        }
        return True

def create_group():
    group_id = str(uuid.uuid4())[:8]
    GROUPS[group_id] = {
        "participants": {},
        "result": None,
        "created_at": datetime.utcnow(),
        "expires_at": datetime.utcnow() + timedelta(minutes=60)
    }
    # Persist to PostgreSQL so Render restarts never lose the group
    try:
        from database.connection import SessionLocal
        from database.models import Group as DBGroup
        db = SessionLocal()
        db.merge(DBGroup(id=group_id, status="active"))
        db.commit()
        db.close()
    except Exception as e:
        print(f"[create_group] DB persist error: {e}")
    return group_id

def cleanup_expired_groups():
    """
    Removes groups that have passed their expiration time.
    Returns the number of groups deleted.
    """
    now = datetime.utcnow()
    expired_ids = [gid for gid, data in GROUPS.items() if data["expires_at"] < now]
    
    for gid in expired_ids:
        del GROUPS[gid]       
    return len(expired_ids)


def add_user(group_id):
    ensure_group(group_id)

    ##check if group_id already computed results
    if GROUPS[group_id]["result"] is not None:
        raise HTTPException(
            status_code=400,
            detail="Group already computed results"
        )

    user_id = str(uuid.uuid4())[:6]
    GROUPS[group_id]["participants"][user_id] = {
        "preferences": None,
        "ready": False
    }
    return user_id

def submit_preferences(group_id, user_id, prefs):
    ensure_group(group_id)

    # Auto-register participant if server restarted
    if user_id not in GROUPS[group_id]["participants"]:
        GROUPS[group_id]["participants"][user_id] = {
            "preferences": None,
            "ready": False
        }

    try:
        pref_dict = prefs.dict() if hasattr(prefs, "dict") else dict(prefs)
        GROUPS[group_id]["participants"][user_id]["preferences"] = pref_dict
        GROUPS[group_id]["participants"][user_id]["ready"] = True
        return {"status": "submitted"}

    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to submit preferences: {str(e)}"
        )

##For getting group status
def group_status(group_id):
    if not ensure_group(group_id):
        raise HTTPException(
            status_code=404,
            detail="Group not found"
        ) 

    try: 
        participants = GROUPS[group_id]["participants"]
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
    if not ensure_group(group_id):
        raise HTTPException(
            status_code=404,
            detail="Group not found"
        )
    
    
    if not GROUPS[group_id]["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Group is empty"
        )
        
    participants = GROUPS[group_id]["participants"]
    # All joined group members must lock in their choices before computing consensus
    if not all(p.get("ready") for p in participants.values()):
        raise HTTPException(
            status_code=400,
            detail="Not all members are ready. Please wait for everyone in the group to lock in their choices!"
        )

    try:
        users = [
            p["preferences"]
            for p in participants.values()
            if p.get("ready") and p.get("preferences")
        ]

        if not users:
            raise HTTPException(
                status_code=400,
                detail="No ready users with preferences",
            )

        # Recommend
        result = recommend_group(
            df_full=shared.zomato_unique,
            coord_dict=shared.coord_dict,
            users_list=users,
            top_k=10,
        )

        # Day 6: Enrich recommendations with tool-grounded explanations
        from api.group_service import enrich_recommendations_with_explanations, save_group_session_to_db
        result = enrich_recommendations_with_explanations(result, users, group_id)

        GROUPS[group_id]["result"] = result

        # Day 7: Persist session to PostgreSQL for History page
        save_group_session_to_db(group_id, GROUPS[group_id]["participants"], result)

        return {"status": "computed"}

    except Exception as e:
        print(f"Error computing group choice: {e}") # Log to console
        raise HTTPException(
            status_code=400,
            detail=f"Failed to compute group choice: {str(e)}"
        )

## For getting computed result
def getComputedResult(group_id):
    if not ensure_group(group_id):
        raise HTTPException(
            status_code=404,
            detail="Group not found"
        )
    try:
        if GROUPS[group_id]["result"] is None:
            raise HTTPException(status_code=404, detail="Result not computed yet")
        else:
            return GROUPS[group_id]["result"]

    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail="Failed to get computed result"
        )


def close_group(group_id: str):
    """
    Sets group expiration to 30 seconds for cleanup.
    """
    if group_id in GROUPS:
        GROUPS[group_id]["expires_at"] = datetime.utcnow() + timedelta(seconds=30)
        return {"status": "closing", "time_left": 30}
    return {"status": "closed"}
