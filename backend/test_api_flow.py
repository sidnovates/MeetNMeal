import os
import sys

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import lifecycle
from api.routes import create_group_api, fetch_history_api, fetch_result_api
from api.session_redis import add_user, submit_preferences, compute_group_choice, getComputedResult
from api.schemas import UserPreference

def run_flow():
    print("Loading assets...")
    lifecycle.load_assets()

    # 1. Create group
    resp = create_group_api()
    gid = resp["group_id"] if isinstance(resp, dict) else resp.group_id
    print(f"1. Created Group: {gid}")

    # 2. Add users & preferences
    u1 = add_user(gid)
    u2 = add_user(gid)

    p1 = UserPreference(
        cuisines=["italian"],
        dish_pref=["pizza"],
        budget=800,
        location="Indiranagar",
        raw_text="Craving woodfired pizza and pasta in Indiranagar",
    )
    p2 = UserPreference(
        cuisines=["american"],
        dish_pref=["nachos"],
        budget=700,
        location="Koramangala",
        raw_text="Want some good beer and appetizers",
    )
    submit_preferences(gid, u1, p1)
    submit_preferences(gid, u2, p2)
    print("2. Preferences submitted for both users.")

    # 3. Compute group recommendations with Day 6 Explainer
    print("3. Computing group choice with Day 6 tool explainer...")
    compute_res = compute_group_choice(gid)
    print("Compute result:", compute_res)

    # 4. Fetch result via API route
    res = fetch_result_api(gid)
    assert len(res["restaurants"]) > 0
    winner = res["restaurants"][0]
    print("\n--- WINNER DETAILS ---")
    print(f"Name: {winner['name']} ({winner['location']})")
    print(f"Rating: {winner['rate']}★ | Cost: ₹{winner['cost']}")
    print(f"Explanation: {winner['explanation']}")
    print(f"Trade-Off: {winner['trade_off']}")
    print(f"Quoted Review Snippet: {winner['quoted_review_snippet']}")
    print(f"Member Fits: {winner['why_this_fits_per_member']}")
    print(f"Cited Chunk IDs: {winner['cited_chunk_ids']}")

    # 5. Fetch History
    print("\n--- DAY 7 HISTORY CHECK ---")
    hist_resp = fetch_history_api()
    history_list = hist_resp.get("history", []) if isinstance(hist_resp, dict) else hist_resp.history
    print(f"Total history entries: {len(history_list)}")
    if history_list:
        top_hist = history_list[0]
        print(f"Latest Session Group ID: {top_hist.get('group_id')}")
        print(f"Winner: {top_hist.get('winner_name')}")
        print(f"Created: {top_hist.get('created_at')}")
        print(f"Participants: {top_hist.get('participants_count')}")
        print(f"Explanation: {top_hist.get('explanation')}")

    print("\nEND-TO-END FLOW VERIFICATION COMPLETE!")

if __name__ == "__main__":
    run_flow()
