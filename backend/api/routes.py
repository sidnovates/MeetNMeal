from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from .websockets import manager

from .schemas import (
    CreateGroupResponse,
    JoinGroupResponse,
    UserPreference,
    RecommendationResponse,
    HistoryResponse,
)

# from .session_store import (
#     create_group,
#     add_user,
#     submit_preferences,
#     group_status,
#     compute_group_choice,
#     getComputedResult
# )

from .session_redis import (
    create_group,
    add_user,
    submit_preferences,
    group_status,
    compute_group_choice,
    getComputedResult,
    close_group
)
from src import shared
from src.preference_extractor import parse_user_free_text

router = APIRouter()

def normalize_cuisine(c: str) -> str:
    """
    Converts 'Middle Eastern' -> 'middle_eastern'
    Handles 'None' -> ''
    """
    if not c or c.lower() == "none":
        return ""
    return c.lower().replace(" ", "_")

# ─────────────────────────────────────────────
# ➕ Create Group
# ─────────────────────────────────────────────
@router.post("/group/create", response_model=CreateGroupResponse)
def create_group_api():
    """
    Creates a new group session and returns a group_id.
    """
    group_id = create_group()
    return {"group_id": group_id}


# ─────────────────────────────────────────────
# ➕ Join Group
# ─────────────────────────────────────────────
@router.post("/group/join/{group_id}", response_model=JoinGroupResponse)
async def join_group_api(group_id: str):
    """
    Adds a user to an existing group and returns a user_id.
    """
    user_id = add_user(group_id)
    
    # Get updated status
    status = group_status(group_id)
    
    # Broadcast update via WebSocket
    await manager.broadcast(group_id, {
        "type": "USER_JOINED",
        "joined_count": status["total"],
        "ready_count": status["ready"]
    })
    
    return {"user_id": user_id}


# ─────────────────────────────────────────────
# 📝 Submit User Preferences
# ─────────────────────────────────────────────
@router.post("/group/submit/{group_id}/{user_id}")
async def submit_preferences_api(
    group_id: str,
    user_id: str,
    prefs: UserPreference,
):
    """
    Stores preferences for a user and marks them as ready.
    If raw_text is provided, uses Day 4 Gemini structured preference extraction
    with Pydantic validation, 1 retry, and enum/vocabulary mapping.
    """
    
    # Day 4: Structured Free-Text Extraction
    if prefs.raw_text and prefs.raw_text.strip():
        try:
            extracted = parse_user_free_text(prefs.raw_text.strip(), group_id=group_id)
        except Exception as e:
            print(f"[submit_preferences] LLM extraction fallback to keyword rules: {e}")
            from src.preference_extractor import StructuredGroupPreferences
            raw_lower = prefs.raw_text.lower()
            cuisines = [c for c in ["north_indian", "chinese", "italian", "american", "south_indian", "biryani", "fast_food", "continental", "cafe"] if c.replace("_", " ") in raw_lower]
            dishes = [w for w in ["chicken wings", "wings", "pasta", "pizza", "burger", "biryani", "noodles", "dosa", "paneer"] if w in raw_lower]
            dietary = ["vegetarian"] if "vegetarian" in raw_lower or "pure veg" in raw_lower or ("veg" in raw_lower and "non veg" not in raw_lower) else []
            extracted = StructuredGroupPreferences(
                cuisines=cuisines,
                rest_type=[],
                dishes=dishes,
                dietary=dietary,
                avoid_list=[],
                budget_max=prefs.budget or 600,
                location=prefs.location,
            )

        # Merge extracted cuisines with any button selections
        merged_cuisines = list(set((prefs.cuisines or []) + extracted.cuisines))
        prefs.cuisines = merged_cuisines if merged_cuisines else extracted.cuisines

        # Merge extracted vibes with any button selections
        merged_vibes = list(set((prefs.rest_type or []) + extracted.rest_type))
        prefs.rest_type = merged_vibes if merged_vibes else extracted.rest_type

        # Merge extracted dishes
        merged_dishes = list(set((prefs.dish_pref or []) + extracted.dishes))
        prefs.dish_pref = merged_dishes if merged_dishes else extracted.dishes

        # Budget: prioritize extracted budget from natural text craving over default slider
        if extracted.budget_max:
            prefs.budget = extracted.budget_max
        elif not prefs.budget:
            prefs.budget = 600

        # Location: prioritize extracted location from natural text craving
        if extracted.location:
            prefs.location = extracted.location

        # Dietary and avoid list
        if not prefs.dietary and extracted.dietary:
            prefs.dietary = extracted.dietary
        if not prefs.avoid_list and extracted.avoid_list:
            prefs.avoid_list = extracted.avoid_list

    # Ensure robust defaults if still unset
    if not prefs.cuisines:
        prefs.cuisines = ["north_indian"]
    if not prefs.rest_type:
        prefs.rest_type = ["casual_dining"]
    if not prefs.dish_pref:
        prefs.dish_pref = []
    if not prefs.budget:
        prefs.budget = 600
    if not prefs.location:
        prefs.location = "Koramangala"

    # Normalize cuisines (e.g. "Middle Eastern" -> "middle_eastern")
    if prefs.cuisines:
        prefs.cuisines = [normalize_cuisine(c) for c in prefs.cuisines]

    if prefs.rest_type:
        prefs.rest_type = [normalize_cuisine(c) for c in prefs.rest_type]

    if prefs.dish_pref:
        prefs.dish_pref = [normalize_cuisine(d) for d in prefs.dish_pref]

    result = submit_preferences(group_id, user_id, prefs)

    # Get updated status to send correct counts
    status = group_status(group_id)
    
    # Broadcast update via WebSocket
    await manager.broadcast(group_id, {
        "type": "USER_READY",
        "user_id": user_id,
        "status": "ready",
        "joined_count": status["total"],
        "ready_count": status["ready"]
    })
    
    return result

# ─────────────────────────────────────────────
# 📊 Group Status
# ─────────────────────────────────────────────
@router.get("/group/status/{group_id}")
def group_status_api(group_id: str):
    """
    Returns total users and how many are ready.
    """
    
    return group_status(group_id)

# ─────────────────────────────────────────────
# ⚙️ Compute Group Recommendation
# ─────────────────────────────────────────────
@router.post("/group/compute/{group_id}")
async def compute_group_api(group_id: str):
    """
    Runs group recommendation once all users are ready.
    """

    result = compute_group_choice(group_id)

    # Broadcast update via WebSocket
    await manager.broadcast(group_id, {
        "type": "RESULT_COMPUTED",
        "event": "RESULT_COMPUTED"
    })
    
    return result


# ─────────────────────────────────────────────
# 📦 Fetch Recommendation Result
# ─────────────────────────────────────────────
@router.get("/group/result/{group_id}", response_model=RecommendationResponse)
def fetch_result_api(group_id: str):
    """
    Returns top-k restaurant recommendations for the group with grounded Day 6 tool explanations.
    """

    df = getComputedResult(group_id)

    # Select columns safely
    desired_cols = [
        "name",
        "rate",
        "cuisines",
        "rest_type",
        "approx_cost(for two people)",
        "location",
        "distance_km",
        "distance_score",
        "final_score_adjusted",
        "semantic_score",
        "explanation",
        "score_breakdown",
        "dietary_evidence",
        "trade_off",
        "why_this_fits_per_member",
        "cited_chunk_ids",
        "quoted_review_snippet",
    ]
    
    existing_cols = [c for c in desired_cols if c in df.columns]
    filtered_df = df[existing_cols].copy()

    # Handle NaN values which crash JSON serialization
    for col in filtered_df.columns:
        if col in ["why_this_fits_per_member", "cited_chunk_ids", "score_breakdown"]:
            filtered_df[col] = filtered_df[col].apply(lambda x: x if isinstance(x, (list, dict)) else ([] if "list" in str(type(x)) else {}))
        elif col in ["rate", "cost", "distance_km", "distance_score", "final_score_adjusted", "semantic_score"]:
            filtered_df[col] = filtered_df[col].fillna(0.0)
        else:
            filtered_df[col] = filtered_df[col].fillna("")

    filtered_df = filtered_df.rename(
        columns={
            "approx_cost(for two people)": "cost"
        }
    )

    # Convert list fields to string for schema safety
    def list_to_str(val):
        if isinstance(val, list):
            return ", ".join(map(str, val))
        return str(val)

    filtered_df["cuisines"] = filtered_df["cuisines"].apply(list_to_str)
    filtered_df["rest_type"] = filtered_df["rest_type"].apply(list_to_str)

    restaurants = filtered_df.to_dict(orient="records")

    return {"restaurants": restaurants}


# ─────────────────────────────────────────────
# 📜 Day 7: Group Recommendation History
# ─────────────────────────────────────────────
@router.get("/group/history", response_model=HistoryResponse)
def fetch_history_api():
    """
    Returns past group recommendation sessions from PostgreSQL.
    """
    from api.group_service import fetch_group_history_from_db
    history_items = fetch_group_history_from_db(limit=25)
    return {"history": history_items}

# ─────────────────────────────────────────────
# 🏁 Close Group Session (Expire in 30s)
# ─────────────────────────────────────────────
@router.post("/group/close/{group_id}")
async def close_group_api(group_id: str):
    """
    Triggers 30s expiration for the group and notifies users.
    """
    try:
        close_group(group_id)
    except Exception as e:
        print(f"[close_group_api] Non-fatal close note: {e}")
    
    try:
        await manager.broadcast(group_id, {
            "type": "SESSION_CLOSING",
            "time_left": 30,
            "message": "Session ending in 30 seconds"
        })
    except Exception as e:
        print(f"[close_group_api] Broadcast warning: {e}")
    
    return {"status": "closing"}

# # ─────────────────────────────────────────────
# # 🔌 WebSocket Endpoint
# # ─────────────────────────────────────────────
@router.websocket("/ws/{group_id}/{user_id}")
async def websocket_endpoint(websocket: WebSocket, group_id: str, user_id: str):
    await manager.connect(websocket, group_id)
    try:
        while True:
            ## waits for msg from client forever when connected
            ## when the client disconnects due to reasons like refreshing a browser, closing a tab,etc.abs
            ## client sends WebSocketDisconnect event and this is caught in the except block
            ## we then remove the client from the group
            
            # Keep connection alive; currently we only push from server
            data = await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket, group_id)
