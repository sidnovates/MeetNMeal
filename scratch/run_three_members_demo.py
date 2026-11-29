import os
import sys
import json

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(CURRENT_DIR)
BACKEND_DIR = os.path.join(PROJECT_DIR, "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import lifecycle
from api.routes import create_group_api, fetch_result_api
from api.session_redis import add_user, submit_preferences, compute_group_choice, getComputedResult
from api.schemas import UserPreference

def run_three_member_session():
    # Load backend assets
    lifecycle.load_assets()

    # Step 1: Create Group
    resp = create_group_api()
    group_id = resp["group_id"] if isinstance(resp, dict) else resp.group_id

    # Step 2: 3 Members Join
    u1 = add_user(group_id)
    u2 = add_user(group_id)
    u3 = add_user(group_id)

    # Member 1: Aarav (Indiranagar) - Italian & Pizza craving, budget ₹800
    p1 = UserPreference(
        cuisines=["italian"],
        dish_pref=["pizza", "pasta"],
        budget=800,
        location="Indiranagar",
        raw_text="Craving authentic woodfired pizza and creamy pasta near Indiranagar, budget around ₹800"
    )

    # Member 2: Diya (Koramangala) - American & Craft Beer / Finger Food, budget ₹750
    p2 = UserPreference(
        cuisines=["american", "finger_food"],
        dish_pref=["nachos", "burgers"],
        budget=750,
        location="Koramangala",
        raw_text="Looking for a lively spot with good nachos, craft beer vibe, and finger food in Koramangala or central Bangalore"
    )

    # Member 3: Rohan (MG Road) - Vegetarian, North Indian / Continental, budget ₹600
    p3 = UserPreference(
        cuisines=["continental", "north_indian"],
        dish_pref=["paneer", "garlic bread"],
        dietary=["vegetarian"],
        budget=600,
        location="MG Road",
        raw_text="Need vegetarian options like paneer or garlic bread, budget under ₹600 near MG Road / Central"
    )

    # Submit preferences
    submit_preferences(group_id, u1, p1)
    submit_preferences(group_id, u2, p2)
    submit_preferences(group_id, u3, p3)

    # Step 3: Compute recommendations with Day 6 Tool Explainer
    compute_group_choice(group_id)

    # Step 4: Fetch Results
    result = fetch_result_api(group_id)
    restaurants = result["restaurants"]

    output_data = {
        "group_id": group_id,
        "members": [
            {
                "user_id": u1,
                "name": "Aarav",
                "location": "Indiranagar",
                "cuisines": ["Italian"],
                "cravings": ["Woodfired Pizza", "Creamy Pasta"],
                "budget": "₹800",
                "raw_text": p1.raw_text,
            },
            {
                "user_id": u2,
                "name": "Diya",
                "location": "Koramangala",
                "cuisines": ["American", "Finger Food"],
                "cravings": ["Nachos", "Burgers"],
                "budget": "₹750",
                "raw_text": p2.raw_text,
            },
            {
                "user_id": u3,
                "name": "Rohan",
                "location": "MG Road",
                "cuisines": ["Continental", "North Indian"],
                "cravings": ["Paneer", "Garlic Bread"],
                "dietary": "Vegetarian",
                "budget": "₹600",
                "raw_text": p3.raw_text,
            }
        ],
        "winner": restaurants[0] if restaurants else None,
        "top_recommendations": restaurants[:5],
    }

    # Save to scratch json for reference
    with open(os.path.join(CURRENT_DIR, "three_members_output.json"), "w") as f:
        json.dump(output_data, f, indent=2)

    return output_data

if __name__ == "__main__":
    data = run_three_member_session()
    print("SESSION COMPLETE. Winner:", data["winner"]["name"])
