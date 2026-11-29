## Schema for API responses (How messages should be recieved from the client or sent to the client)

from pydantic import BaseModel
from typing import List, Optional

class CreateGroupResponse(BaseModel):
    group_id: str

class JoinGroupResponse(BaseModel):
    user_id: str

class UserPreference(BaseModel):
    cuisines: Optional[List[str]] = None
    rest_type: Optional[List[str]] = None
    dish_pref: Optional[List[str]] = None
    budget: Optional[int] = None
    location: Optional[str] = None
    raw_text: Optional[str] = None
    dietary: Optional[List[str]] = None
    avoid_list: Optional[List[str]] = None

class RestaurantResponse(BaseModel):
    name: str
    rate: Optional[float] = None
    cuisines: str
    rest_type: str
    cost: float
    location: str
    distance_km: float
    distance_score: float
    final_score_adjusted: float
    semantic_score: Optional[float] = None
    explanation: Optional[str] = None
    score_breakdown: Optional[dict] = None
    dietary_evidence: Optional[str] = None
    trade_off: Optional[str] = None
    why_this_fits_per_member: Optional[List[dict]] = None
    cited_chunk_ids: Optional[List[int]] = None
    quoted_review_snippet: Optional[str] = None

class RecommendationResponse(BaseModel):
    restaurants: List[RestaurantResponse]

class HistoryItem(BaseModel):
    group_id: str
    created_at: str
    participants_count: int
    winner_name: str
    cuisines: Optional[str] = None
    cost: Optional[float] = None
    location: Optional[str] = None
    rate: Optional[float] = None
    explanation: Optional[str] = None
    trade_off: Optional[str] = None
    quoted_review_snippet: Optional[str] = None

class HistoryResponse(BaseModel):
    history: List[HistoryItem]
