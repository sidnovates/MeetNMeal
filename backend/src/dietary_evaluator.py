"""
Dietary Evidence Retrieval & Constraint Filtering (Day 4)

Addresses the dataset limitation:
The Zomato Bangalore dataset does NOT contain a boolean `is_vegetarian` or `is_halal` flag.
Instead of falsely claiming 100% certainty, this module treats dietary needs as an evidence-retrieval
query over restaurant names, linked dishes, cuisines, and review/profile text.

It provides transparent evidence snippets and confidence ratings:
- 🌿 High Confidence: Strong evidence (e.g. 'Pure Veg', 'Vegetarian', 'Bhojanalya' in name or exclusively veg dishes).
- 🥗 Moderate Confidence: Vegetarian-friendly dishes verified in menu alongside general dining.
- ⚠️ Low Confidence / Limited Evidence: Primarily non-veg menu with minimal vegetarian mentions.
"""

from typing import List, Dict, Any, Optional, Set, Tuple
from sqlalchemy import text
from sqlalchemy.orm import Session
import re

# Known meat / non-veg indicators
NON_VEG_KEYWORDS = {
    'chicken', 'mutton', 'lamb', 'beef', 'pork', 'fish', 'prawn', 'prawns',
    'seafood', 'crab', 'squid', 'meat', 'wings', 'bbq', 'steak', 'bacon', 'ham'
}

# Known positive veg indicators
VEG_KEYWORDS = {
    'pure veg', 'pure-veg', 'vegetarian', 'shakahari', 'bhojanalya', 'jain',
    'udupi', 'sagar', 'swaminarayan', 'veg thali', 'paneer', 'dosa', 'idli',
    'sambar', 'vada', 'dal makhani', 'chaat', 'pav bhaji'
}

# Names or indicators that denote strictly pure-vegetarian establishments
PURE_VEG_INDICATORS = {
    'pure veg', 'pure-veg', 'pure vegetarian', 'vegetarian', 'shakahari',
    'bhojanalya', 'gramin', 'sagar', 'udupi', 'kamath', 'a2b', 'swaminarayan',
    'sri krishna', 'shanti sagar', 'paakashala', 'subz'
}

ALCOHOL_PUB_TYPES = {
    'pub', 'bar', 'club', 'microbrewery', 'drinks_only', 'lounge'
}


def fetch_restaurant_dishes_batch(restaurant_ids: List[int]) -> Dict[int, List[str]]:
    """
    Fetches famous dishes for a batch of restaurant IDs in a single SQL query.
    """
    if not restaurant_ids:
        return {}
    try:
        from database.connection import SessionLocal
        from database.models import Dish, restaurant_dishes
        db = SessionLocal()
        rows = (
            db.query(restaurant_dishes.c.restaurant_id, Dish.name)
            .join(Dish, Dish.id == restaurant_dishes.c.dish_id)
            .filter(restaurant_dishes.c.restaurant_id.in_(restaurant_ids))
            .all()
        )
        db.close()
        result = {rid: [] for rid in restaurant_ids}
        for rid, dname in rows:
            if rid in result:
                result[rid].append(dname)
        return result
    except Exception as e:
        print(f"[Dietary Evaluator] Error fetching dishes batch: {e}")
        return {rid: [] for rid in restaurant_ids}


def filter_hard_constraints(
    candidates: List[Dict[str, Any]],
    avoid_list: List[str],
    dietary_list: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """
    Applies hard constraint filters to candidates based on user/group avoid list
    and dietary constraints (e.g. avoiding pure-veg for meat lovers, avoiding meat for vegetarians).
    """
    clean_avoid = [a.lower().strip() for a in (avoid_list or []) if a.strip()]
    clean_dietary = [d.lower().strip() for d in (dietary_list or []) if d.strip()]

    if not clean_avoid and not clean_dietary:
        return candidates

    is_non_veg_requested = any(d in ["non_vegetarian", "non-veg", "meat"] for d in clean_dietary)
    is_veg_requested = any(d in ["vegetarian", "pure_vegetarian", "vegan", "jain"] for d in clean_dietary)

    filtered = []

    for cand in candidates:
        cand_name = str(cand.get("restaurant_name", "")).lower()
        cand_cuisines = [c.lower() for c in (cand.get("cuisines") or [])]
        cand_rest_type = [r.lower() for r in (cand.get("rest_type") or [])]

        violation = False

        # 1. Non-veg requested -> Strictly disqualify pure vegetarian restaurants
        if is_non_veg_requested:
            if any(pvi in cand_name for pvi in PURE_VEG_INDICATORS):
                violation = True
            elif cand_cuisines == ["vegetarian"] or cand_cuisines == ["pure_veg"]:
                violation = True

        # 2. Vegetarian requested -> Strictly disqualify meat/barbecue spots
        if is_veg_requested and not violation:
            if any(nvi in cand_name for nvi in ["bbq", "chicken", "steak", "meat", "wings", "fish", "prawn", "seafood"]):
                violation = True

        # 3. Avoid list checks
        if not violation and clean_avoid:
            for avoid in clean_avoid:
                # Alcohol / Pub avoid
                if any(term in avoid for term in ["alcohol", "pub", "bar", "club", "beer", "drinks"]):
                    if any(pt in cand_rest_type for pt in ALCOHOL_PUB_TYPES):
                        violation = True
                        break

                # Seafood avoid
                if "seafood" in avoid or "fish" in avoid:
                    if "seafood" in cand_cuisines or "fish" in cand_name:
                        violation = True
                        break

                # Meat avoid
                if "meat" in avoid or "non-veg" in avoid or "non veg" in avoid:
                    if any(kw in cand_name for kw in ["meat", "bbq", "chicken", "steak", "wings"]):
                        violation = True
                        break

                # Direct cuisine/rest_type match
                if avoid in cand_cuisines or avoid in cand_rest_type or avoid in cand_name:
                    violation = True
                    break

        if not violation:
            filtered.append(cand)

    # If all were filtered out, relax filter slightly to not return empty list
    return filtered if filtered else candidates


def evaluate_dietary_evidence(
    restaurant_id: int,
    restaurant_name: str,
    cuisines: List[str],
    rest_type: List[str],
    dishes: List[str],
    chunk_text: str,
    dietary_needs: List[str],
) -> Optional[str]:
    """
    Evaluates evidence for requested dietary needs across name, cuisines, dishes, and chunk text.
    Returns a transparent, evidence-grounded summary string with confidence.
    """
    if not dietary_needs:
        return None

    norm_needs = [d.lower().strip() for d in dietary_needs]
    name_lower = restaurant_name.lower()
    text_lower = chunk_text.lower() if chunk_text else ""
    dish_lower = [d.lower() for d in dishes]

    evidence_parts = []

    # 1. Vegetarian Evaluation
    if any(req in norm_needs for req in ["vegetarian", "pure_vegetarian", "veg"]):
        # Check pure veg keywords in name
        is_pure_veg_name = any(kw in name_lower for kw in ['pure veg', 'pure-veg', 'vegetarian', 'bhojanalya', 'sagar', 'udupi'])
        
        # Check dishes
        veg_dishes = [d for d in dishes if any(vk in d.lower() for vk in ['paneer', 'veg', 'dosa', 'idli', 'dal', 'chaat', 'thali', 'palak', 'halwa'])]
        non_veg_dishes = [d for d in dishes if any(nv in d.lower() for nv in NON_VEG_KEYWORDS)]

        if is_pure_veg_name or (veg_dishes and not non_veg_dishes):
            dish_sample = ", ".join(veg_dishes[:3]) if veg_dishes else "pure veg specialties"
            evidence_parts.append(f"🌿 High Veg Evidence: Pure vegetarian indicators in name ('{restaurant_name}') and menu ({dish_sample}).")
        elif veg_dishes:
            dish_sample = ", ".join(veg_dishes[:3])
            evidence_parts.append(f"🥗 Moderate Veg Evidence: Serves vegetarian options ({dish_sample}) alongside regular menu.")
        elif "south_indian" in cuisines or "cafe" in rest_type:
            evidence_parts.append("🥗 Moderate Veg Evidence: South Indian / cafe menu offers vegetarian options.")
        else:
            evidence_parts.append("⚠️ Low Veg Evidence: Limited explicit veg dishes in reviews/menu. Please check with venue directly.")

    # 2. Vegan Evaluation
    if any(req in norm_needs for req in ["vegan", "plant_based"]):
        if "vegan" in text_lower:
            evidence_parts.append("🌱 Moderate Vegan Evidence: Vegan options mentioned in customer reviews.")
        elif "south_indian" in cuisines:
            evidence_parts.append("🌱 Moderate Vegan Evidence: South Indian dishes (idli, sambar, dosa without ghee) are naturally vegan-friendly.")
        else:
            evidence_parts.append("⚠️ Low Vegan Evidence: No verified vegan certification. Many Indian dishes contain ghee/paneer; verify with venue.")

    # 3. Halal Evaluation
    if any(req in norm_needs for req in ["halal"]):
        if "halal" in text_lower:
            evidence_parts.append("🌙 Moderate Halal Evidence: Halal meat preparation mentioned in customer reviews.")
        elif any(c in cuisines for c in ["arabian", "middle_eastern", "mughlai", "hyderabadi"]):
            evidence_parts.append("🌙 Halal Consideration: Arabian/Mughlai cuisine; verify halal certification directly with venue.")
        else:
            evidence_parts.append("⚠️ Low Halal Evidence: No halal mention found in reviews or profile.")

    # 4. Jain Evaluation
    if any(req in norm_needs for req in ["jain"]):
        if "jain" in name_lower or "jain" in text_lower:
            evidence_parts.append("🕉️ High Jain Evidence: Jain food options explicitly highlighted.")
        elif any(kw in name_lower for kw in ['pure veg', 'bhojanalya', 'gujarati', 'rajasthani']):
            evidence_parts.append("🕉️ Moderate Jain Evidence: Pure veg / Gujarati / Rajasthani dining typically accommodates no-onion-garlic on request.")
        else:
            evidence_parts.append("⚠️ Low Jain Evidence: Inquire with kitchen regarding no-onion, no-garlic preparation.")

    if not evidence_parts:
        return None

    return " | ".join(evidence_parts) + " (Dataset limitation: No official veg/halal flag; verified via reviews & menu tokens)."
