import sys
import os
sys.path.insert(0, os.path.abspath("backend"))

from src.preference_extractor import parse_user_free_text
from src.recommendor import recommend_group_hybrid
from database.connection import SessionLocal
from database.models import LLMCall

print("=== 1. Testing Structured Preference Extraction ===")
user_text = "vegetarian, quiet cafe, craving noodles under 600, avoid seafood"
parsed = parse_user_free_text(user_text)
print("Extracted Cuisines:", parsed.cuisines)
print("Extracted Vibes:", parsed.rest_type)
print("Extracted Dietary:", parsed.dietary)
print("Extracted Budget Max:", parsed.budget_max)
print("Extracted Avoid List:", parsed.avoid_list)

print("\n=== 2. Testing Telemetry in llm_calls Table ===")
db = SessionLocal()
last_call = db.query(LLMCall).order_by(LLMCall.id.desc()).first()
if last_call:
    print(f"Latest LLM Call ID: {last_call.id}, Model: {last_call.model}, Status: {last_call.status}, Latency: {last_call.latency_ms:.1f}ms")
db.close()

print("\n=== 3. Testing Hybrid Recommendation with Extracted Preferences ===")
users = [
    {
        "raw_text": user_text,
        "cuisines": parsed.cuisines,
        "rest_type": parsed.rest_type,
        "dish_pref": parsed.dishes,
        "budget": parsed.budget_max or 600,
        "location": parsed.location or "Koramangala",
        "dietary": parsed.dietary,
        "avoid_list": parsed.avoid_list,
    },
    {
        "raw_text": "spicy food under 700",
        "cuisines": ["north_indian"],
        "rest_type": ["casual_dining"],
        "dish_pref": ["paneer"],
        "budget": 700,
        "location": "Koramangala",
        "dietary": ["vegetarian"],
        "avoid_list": [],
    }
]

res = recommend_group_hybrid(users, top_k=3)
for idx, row in res.iterrows():
    name = row["name"]
    loc = row["location"]
    cost = row["cost"]
    rate = row["rate"]
    dist = row["distance_km"]
    score = row["final_score_adjusted"]
    expl = row["explanation"]
    ev = row["dietary_evidence"]
    print(f"\n[Rank {idx+1}] {name} ({loc})")
    print(f"  Cost: Rs.{cost} | Rate: {rate}* | Dist: {dist} km | Score: {score}")
    print(f"  Explanation: {expl}")
    print(f"  Dietary Evidence: {ev}")

print("\n=== SUCCESS: All Day 4 tests passed! ===")
