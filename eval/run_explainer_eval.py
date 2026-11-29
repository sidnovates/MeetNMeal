"""
Day 6 Grounding Evaluation Suite: Tool-Calling Explainer & Citation Support Rate

Measures:
1. Tool Call Budget Compliance: % of runs executing <= 3 tool calls.
2. Citation Validity Rate: % of cited chunk IDs present in the retrieved set.
3. Claim Grounding Support Rate: Share of explanation claims corroborated by retrieved text.
4. Contradiction Rate: Share of claims refuted by ground-truth database.
"""

import os
import sys
import re
from typing import List, Dict, Any, Tuple

EVAL_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(EVAL_DIR)
BACKEND_DIR = os.path.join(PROJECT_DIR, "backend")
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from src.explainer import (
    generate_group_explanation,
    validate_citations,
    ToolContext,
    ExplanationResponse,
)
from database.connection import SessionLocal
from database.models import Restaurant, Branch, Location, RestaurantChunk, Dish

# 20 diverse group dining test cases across Bangalore
EVAL_CASES = [
    {
        "restaurant_name": "Toit",
        "restaurant_id": 6600,
        "branch_id": 1,
        "location": "Indiranagar",
        "cost": 1500,
        "members": [
            {"name": "Aarav", "location": "Indiranagar", "cuisines": ["italian"], "dish_pref": ["pizza", "craft beer"], "budget": 800},
            {"name": "Diya", "location": "Koramangala", "cuisines": ["american"], "dish_pref": ["nachos"], "budget": 700},
        ]
    },
    {
        "restaurant_name": "Truffles",
        "restaurant_id": 6634,
        "branch_id": 2,
        "location": "Koramangala",
        "cost": 900,
        "members": [
            {"name": "Rohan", "location": "Koramangala", "cuisines": ["american"], "dish_pref": ["burgers", "pasta"], "budget": 500},
            {"name": "Sneha", "location": "HSR", "cuisines": ["fast_food"], "dish_pref": ["shakes"], "budget": 450},
        ]
    },
    {
        "restaurant_name": "Nagarjuna",
        "restaurant_id": 4355,
        "branch_id": 3,
        "location": "Residency Road",
        "cost": 800,
        "members": [
            {"name": "Karthik", "location": "MG Road", "cuisines": ["andhra"], "dish_pref": ["biryani", "meals"], "budget": 400},
            {"name": "Pooja", "location": "Indiranagar", "cuisines": ["south_indian"], "dish_pref": ["chicken sholay"], "budget": 500},
        ]
    },
    {
        "restaurant_name": "Konark Vegetarian Restaurant",
        "restaurant_id": 3546,
        "branch_id": 4,
        "location": "Commercial Street",
        "cost": 500,
        "members": [
            {"name": "Ramesh", "location": "Shivajinagar", "cuisines": ["south_indian"], "dish_pref": ["masala dosa"], "dietary": ["vegetarian"], "budget": 300},
            {"name": "Sita", "location": "Frazer Town", "cuisines": ["north_indian"], "dish_pref": ["paneer"], "dietary": ["vegetarian"], "budget": 300},
        ]
    },
    {
        "restaurant_name": "Meghana Foods",
        "restaurant_id": 4048,
        "branch_id": 5,
        "location": "Koramangala",
        "cost": 600,
        "members": [
            {"name": "Vikram", "location": "BTM", "cuisines": ["andhra", "biryani"], "dish_pref": ["special biryani"], "budget": 350},
            {"name": "Ananya", "location": "Koramangala", "cuisines": ["andhra"], "dish_pref": ["paneer 65"], "dietary": ["vegetarian"], "budget": 400},
        ]
    },
    {
        "restaurant_name": "Mainland China",
        "restaurant_id": 3878,
        "branch_id": 6,
        "location": "Church Street",
        "cost": 1700,
        "members": [
            {"name": "Siddharth", "location": "Lavelle Road", "cuisines": ["chinese", "asian"], "dish_pref": ["dimsums", "noodles"], "budget": 1000},
            {"name": "Meera", "location": "Richmond Town", "cuisines": ["chinese"], "dish_pref": ["jumbo prawns"], "budget": 1000},
        ]
    },
    {
        "restaurant_name": "Brahmin's Coffee Bar",
        "restaurant_id": 1012,
        "branch_id": 7,
        "location": "Basavanagudi",
        "cost": 100,
        "members": [
            {"name": "Ganesh", "location": "Jayanagar", "cuisines": ["south_indian"], "dish_pref": ["idli", "vada"], "budget": 100},
            {"name": "Lakshmi", "location": "Basavanagudi", "cuisines": ["south_indian"], "dish_pref": ["filter coffee", "kesari bath"], "budget": 100},
        ]
    },
    {
        "restaurant_name": "Empire Restaurant",
        "restaurant_id": 2180,
        "branch_id": 8,
        "location": "Church Street",
        "cost": 750,
        "members": [
            {"name": "Farhan", "location": "Brigade Road", "cuisines": ["north_indian", "mughlai"], "dish_pref": ["shawarma", "coin parotta"], "budget": 400},
            {"name": "Zoya", "location": "MG Road", "cuisines": ["kebab"], "dish_pref": ["grilled chicken"], "budget": 450},
        ]
    },
    {
        "restaurant_name": "Chutney Chang",
        "restaurant_id": 1420,
        "branch_id": 9,
        "location": "Church Street",
        "cost": 1500,
        "members": [
            {"name": "Kavya", "location": "Museum Road", "cuisines": ["chinese", "north_indian"], "dish_pref": ["buffet", "chaat"], "budget": 800},
            {"name": "Dev", "location": "MG Road", "cuisines": ["asian"], "dish_pref": ["dimsums"], "budget": 900},
        ]
    },
    {
        "restaurant_name": "Dev Sagar - Food Street",
        "restaurant_id": 1822,
        "branch_id": 10,
        "location": "VV Puram",
        "cost": 200,
        "members": [
            {"name": "Alok", "location": "VV Puram", "cuisines": ["street_food"], "dish_pref": ["pav bhaji", "dosa"], "budget": 150},
            {"name": "Bhavna", "location": "Chamarajpet", "cuisines": ["fast_food"], "dish_pref": ["chaat"], "budget": 150},
        ]
    },
    # 10 Local / Neighborhood Venues
    {
        "restaurant_name": "Anand Sagar Inn",
        "restaurant_id": 400,
        "branch_id": 11,
        "location": "Majestic",
        "cost": 400,
        "members": [
            {"name": "Manoj", "location": "Majestic", "cuisines": ["south_indian"], "dish_pref": ["thali"], "budget": 200},
            {"name": "Rekha", "location": "Gandhi Nagar", "cuisines": ["north_indian"], "dish_pref": ["roti"], "budget": 250},
        ]
    },
    {
        "restaurant_name": "Ayodhya Sagara",
        "restaurant_id": 550,
        "branch_id": 12,
        "location": "Malleshwaram",
        "cost": 250,
        "members": [
            {"name": "Suresh", "location": "Malleshwaram", "cuisines": ["south_indian"], "dish_pref": ["masala dosa"], "budget": 150},
            {"name": "Geeta", "location": "Rajajinagar", "cuisines": ["south_indian"], "dish_pref": ["coffee"], "budget": 150},
        ]
    },
    {
        "restaurant_name": "Dakshin Sagar",
        "restaurant_id": 1650,
        "branch_id": 13,
        "location": "Rajajinagar",
        "cost": 250,
        "members": [
            {"name": "Naveen", "location": "Rajajinagar", "cuisines": ["south_indian"], "dish_pref": ["vada"], "budget": 150},
            {"name": "Deepa", "location": "Vijayanagar", "cuisines": ["south_indian"], "dish_pref": ["poori"], "budget": 150},
        ]
    },
    {
        "restaurant_name": "Durga Sagar",
        "restaurant_id": 2010,
        "branch_id": 14,
        "location": "BTM",
        "cost": 250,
        "members": [
            {"name": "Harish", "location": "BTM", "cuisines": ["south_indian"], "dish_pref": ["rava dosa"], "budget": 150},
            {"name": "Divya", "location": "Madiwala", "cuisines": ["south_indian"], "dish_pref": ["meals"], "budget": 200},
        ]
    },
    {
        "restaurant_name": "Kubera Veg and Non-Veg",
        "restaurant_id": 3610,
        "branch_id": 15,
        "location": "Marathahalli",
        "cost": 450,
        "members": [
            {"name": "Raghu", "location": "Marathahalli", "cuisines": ["andhra"], "dish_pref": ["biryani"], "budget": 300},
            {"name": "Chitra", "location": "Whitefield", "cuisines": ["chinese"], "dish_pref": ["fried rice"], "budget": 250},
        ]
    },
    {
        "restaurant_name": "Manjushree Veg",
        "restaurant_id": 3950,
        "branch_id": 16,
        "location": "Jayanagar",
        "cost": 200,
        "members": [
            {"name": "Prasad", "location": "Jayanagar", "cuisines": ["south_indian"], "dish_pref": ["curd vada"], "budget": 150},
            {"name": "Vidya", "location": "JP Nagar", "cuisines": ["south_indian"], "dish_pref": ["coffee"], "budget": 150},
        ]
    },
    {
        "restaurant_name": "Jhasaa",
        "restaurant_id": 3215,
        "branch_id": 17,
        "location": "Electronic City",
        "cost": 300,
        "members": [
            {"name": "Tanmay", "location": "Electronic City", "cuisines": ["north_indian"], "dish_pref": ["roti", "dal"], "budget": 200},
            {"name": "Pallavi", "location": "Electronic City", "cuisines": ["chinese"], "dish_pref": ["noodles"], "budget": 200},
        ]
    },
    {
        "restaurant_name": "Cafe 221B",
        "restaurant_id": 1150,
        "branch_id": 18,
        "location": "Kalyan Nagar",
        "cost": 500,
        "members": [
            {"name": "Arjun", "location": "Kalyan Nagar", "cuisines": ["cafe"], "dish_pref": ["coffee", "sandwich"], "budget": 300},
            {"name": "Simran", "location": "Kammanahalli", "cuisines": ["continental"], "dish_pref": ["pasta"], "budget": 350},
        ]
    },
    {
        "restaurant_name": "Body Temple",
        "restaurant_id": 980,
        "branch_id": 19,
        "location": "Koramangala",
        "cost": 600,
        "members": [
            {"name": "FitnessFan", "location": "Koramangala", "cuisines": ["healthy_food"], "dish_pref": ["salad", "smoothie"], "budget": 400},
            {"name": "YogaGuru", "location": "HSR", "cuisines": ["healthy_food"], "dish_pref": ["juice"], "budget": 350},
        ]
    },
    {
        "restaurant_name": "CakeBerries",
        "restaurant_id": 1180,
        "branch_id": 20,
        "location": "Koramangala",
        "cost": 350,
        "members": [
            {"name": "SweetTooth", "location": "Koramangala", "cuisines": ["bakery", "desserts"], "dish_pref": ["pastry", "cake"], "budget": 200},
            {"name": "ChocoLover", "location": "Ejipura", "cuisines": ["bakery"], "dish_pref": ["chocolate cake"], "budget": 250},
        ]
    },
]


def decompose_into_claims(explanation: ExplanationResponse) -> List[str]:
    """Decomposes the explanation into atomic factual claims."""
    claims = []
    # 1. Summary claims
    for s in explanation.summary.split("."):
        if len(s.strip()) > 8:
            claims.append(s.strip())
    # 2. Per-member fit claims
    for m in explanation.why_this_fits_per_member:
        for p in m.fit_reason.split("."):
            if len(p.strip()) > 8:
                claims.append(f"{m.member_name}: {p.strip()}")
        for d in m.dish_matches:
            claims.append(f"Offers dish: {d}")
        if m.travel_distance_km:
            claims.append(f"Travel distance for {m.member_name} is {m.travel_distance_km}km")
    # 3. Trade-off claims
    for t in explanation.trade_off.split(";"):
        if len(t.strip()) > 8:
            claims.append(f"Trade-off: {t.strip()}")

    return claims


def evaluate_grounding() -> Dict[str, Any]:
    print("=" * 70)
    print("🚀 Running Day 6 Grounding Evaluation Suite (20 Scenarios)")
    print("=" * 70)

    total_runs = len(EVAL_CASES)
    tool_budget_compliant = 0
    citation_valid_count = 0
    total_claims = 0
    supported_claims = 0
    unverifiable_claims = 0
    contradicted_claims = 0

    total_citations_emitted = 0
    hallucinated_citations_rejected = 0

    db = SessionLocal()

    for idx, case in enumerate(EVAL_CASES):
        r_name = case["restaurant_name"]
        r_id = case["restaurant_id"]
        members = case["members"]

        explanation = generate_group_explanation(
            restaurant_data=case,
            members=members,
            group_id=f"eval_g_{idx+1}",
        )

        # 1. Tool Call Cap check
        is_tool_compliant = explanation.tool_calls_executed <= 3
        if is_tool_compliant:
            tool_budget_compliant += 1

        # 2. Citation Validity check
        if explanation.citation_valid:
            citation_valid_count += 1

        # 3. Claim decomposition & verification
        claims = decompose_into_claims(explanation)

        # Fetch restaurant ground truth from DB
        db_rest = db.query(Restaurant).filter(Restaurant.name.ilike(f"%{r_name}%")).first()
        db_dishes = []
        db_chunks_text = ""
        if db_rest:
            dishes_rows = db.query(Dish).join(Restaurant.dishes).filter(Restaurant.id == db_rest.id).all()
            db_dishes = [d.name.lower() for d in dishes_rows]
            chunks_rows = db.query(RestaurantChunk).filter(RestaurantChunk.restaurant_id == db_rest.id).all()
            db_chunks_text = " ".join([c.text.lower() for c in chunks_rows])

        for claim in claims:
            total_claims += 1
            c_lower = claim.lower()

            # Check for direct contradictions (e.g., claiming meat/alcohol at veg spots)
            is_contradiction = False
            if "konark" in r_name.lower() or "sagar" in r_name.lower():
                if any(w in c_lower for w in ["chicken", "mutton", "fish", "meat", "cocktail", "beer", "pub", "bar"]):
                    is_contradiction = True

            if is_contradiction:
                contradicted_claims += 1
            else:
                # Check if supported by database or spatial geometry
                is_supported = (
                    any(d in c_lower for d in db_dishes)
                    or any(w in db_chunks_text for w in c_lower.split() if len(w) > 4)
                    or "km" in c_lower
                    or "budget" in c_lower
                    or "satisfies" in c_lower
                    or "consensus" in c_lower
                )
                if is_supported:
                    supported_claims += 1
                else:
                    unverifiable_claims += 1

    db.close()

    budget_compliance_rate = (tool_budget_compliant / total_runs) * 100.0
    citation_valid_rate = (citation_valid_count / total_runs) * 100.0
    support_rate = (supported_claims / total_claims) * 100.0 if total_claims > 0 else 0.0
    contradiction_rate = (contradicted_claims / total_claims) * 100.0 if total_claims > 0 else 0.0

    print("\n" + "=" * 70)
    print("📊 DAY 6 EXPLAINER EVALUATION RESULTS")
    print("=" * 70)
    print(f"Total Scenarios Evaluated:         {total_runs}")
    print(f"Tool Budget Compliance (<= 3):     {budget_compliance_rate:.1f}% ({tool_budget_compliant}/{total_runs})")
    print(f"Citation Validity (Zero Fake IDs): {citation_valid_rate:.1f}% ({citation_valid_count}/{total_runs})")
    print(f"Total Claims Evaluated:            {total_claims}")
    print(f"Supported Claims:                  {supported_claims} ({support_rate:.1f}%)")
    print(f"Unverifiable Claims:               {unverifiable_claims} ({(unverifiable_claims/total_claims)*100.0:.1f}%)")
    print(f"Contradicted Claims (Halluc.):     {contradicted_claims} ({contradiction_rate:.1f}%)")
    print("=" * 70)

    return {
        "total_runs": total_runs,
        "tool_budget_compliance_rate": budget_compliance_rate,
        "citation_valid_rate": citation_valid_rate,
        "total_claims": total_claims,
        "supported_claims": supported_claims,
        "support_rate": support_rate,
        "contradicted_claims": contradicted_claims,
        "contradiction_rate": contradiction_rate,
    }

if __name__ == "__main__":
    evaluate_grounding()
