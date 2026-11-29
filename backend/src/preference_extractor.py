"""
Structured Preference Extraction with Gemini & Pydantic (Day 4)

Uses Gemini 2.5 Flash to extract structured dining preferences from natural member input:
- Cuisines, dietary requirements, vibe terms, budget ranges, avoid list, dishes, and location.
- Strict Pydantic response schema with validation and 1 automatic retry.
- Gemini directly reasons over user input and maps onto target database categories.
- Free-form food cravings (e.g., 'spicy garlic noodles') are captured for FastEmbed vector search.
- Separation of Hard Constraints (budget, avoid) vs Soft Preferences (vibes, cravings).
- Telemetry logging for every LLM call directly into the database `llm_calls` table.
- Strict configuration check: Raises explicit error if GEMINI_API_KEY is not configured.
"""

import os
import sys
import re
import time
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

# Ensure backend directory is in sys.path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(CURRENT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from dotenv import load_dotenv
load_dotenv(os.path.join(BACKEND_DIR, ".env"))

from database.connection import SessionLocal
from database.models import LLMCall, Group

try:
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False


# ─────────────────────────────────────────────────────────────
# 📋 1. Target Database Vocabularies
# ─────────────────────────────────────────────────────────────

VALID_CUISINES = {
    'afghan', 'afghani', 'african', 'american', 'andhra', 'arabian', 'asian', 'assamese',
    'australian', 'awadhi', 'bbq', 'belgian', 'bengali', 'bihari', 'bohri', 'british',
    'burmese', 'cantonese', 'chettinad', 'chinese', 'continental', 'european', 'french',
    'german', 'goan', 'greek', 'grill', 'gujarati', 'hyderabadi', 'indonesian', 'iranian',
    'italian', 'japanese', 'jewish', 'kashmiri', 'kerala', 'konkan', 'korean', 'lebanese',
    'lucknowi', 'maharashtrian', 'malaysian', 'mangalore', 'mangalorean', 'mediterranean',
    'mexican', 'middle_eastern', 'modern_indian', 'mongolian', 'mughlai', 'naga', 'nepalese',
    'north_eastern', 'north_indian', 'oriya', 'pan_asian', 'parsi', 'portuguese', 'rajasthani',
    'russian', 'sindhi', 'singaporean', 'south_american', 'south_indian', 'spanish',
    'sri_lankan', 'thai', 'tibetan', 'turkish', 'vietnamese'
}

VALID_VIBES = {
    'bakery', 'bar', 'beverage_shop', 'bhojanalya', 'cafe', 'casual_dining', 'club',
    'confectionery', 'delivery', 'dessert_parlor', 'dhaba', 'drinks_only', 'fast_food',
    'fine_dining', 'finger_food', 'food_court', 'food_truck', 'irani_cafee', 'kiosk',
    'lounge', 'mess', 'microbrewery', 'pub', 'quick_bites', 'sweet_shop', 'takeaway'
}


# ─────────────────────────────────────────────────────────────
# 📐 2. Pydantic Response Schema for Gemini
# ─────────────────────────────────────────────────────────────

class ParsedPreference(BaseModel):
    cuisines: List[str] = Field(
        default_factory=list,
        description=(
            "Normalized cuisines mapped to standard categories, e.g. italian, chinese, north_indian, "
            "south_indian, mexican, japanese, continental, arabian, andhra, etc."
        )
    )
    dietary: List[str] = Field(
        default_factory=list,
        description="Dietary restrictions requested: vegetarian, vegan, halal, jain"
    )
    vibe_terms: List[str] = Field(
        default_factory=list,
        description=(
            "Normalized restaurant vibe/type: cafe (for quiet/cozy/work), microbrewery (for craft beer), "
            "pub (for drinks), fine_dining (for romantic/fancy), casual_dining (for family), quick_bites (for fast/street food)"
        )
    )
    budget_min: Optional[int] = Field(
        default=None,
        description="Minimum budget for two in INR, or null"
    )
    budget_max: Optional[int] = Field(
        default=None,
        description="Maximum budget for two in INR, or null (e.g. 'under 600' -> 600)"
    )
    avoid_list: List[str] = Field(
        default_factory=list,
        description="Things to strictly avoid, like seafood, alcohol, meat, pub, crowded"
    )
    location: Optional[str] = Field(
        default=None,
        description="Bangalore neighborhood mentioned like Koramangala, Indiranagar, HSR, Whitefield, or null"
    )
    dishes: List[str] = Field(
        default_factory=list,
        description="Specific dishes or food cravings as stated (e.g. noodles, butter chicken, dim sum, pizza)"
    )


class StructuredGroupPreferences(BaseModel):
    """
    Separation of Hard Constraints (strict dealbreakers) vs Soft Preferences (scoring boosts).
    """
    # Hard Constraints (Strict filters)
    budget_max: Optional[int] = None
    budget_min: Optional[int] = None
    avoid_list: List[str] = Field(default_factory=list)
    location: Optional[str] = None

    # Soft Preferences (Ranking boosts)
    cuisines: List[str] = Field(default_factory=list)
    rest_type: List[str] = Field(default_factory=list)
    dietary: List[str] = Field(default_factory=list)
    dishes: List[str] = Field(default_factory=list)
    vibe_terms: List[str] = Field(default_factory=list)
    raw_text: Optional[str] = None


# ─────────────────────────────────────────────────────────────
# 📊 3. Telemetry Logging to llm_calls Table
# ─────────────────────────────────────────────────────────────

def log_llm_call(
    group_id: Optional[str],
    prompt_version: str,
    latency_ms: float,
    prompt_tokens: Optional[int],
    completion_tokens: Optional[int],
    total_tokens: Optional[int],
    model: str,
    status: str = "success",
    error_message: Optional[str] = None,
    tool_calls: Optional[List[Dict[str, Any]]] = None,
):
    """Logs an LLM call into the PostgreSQL llm_calls table for telemetry and audit."""
    try:
        db = SessionLocal()
        call_group_id = None
        if group_id:
            exists = db.query(Group).filter(Group.id == group_id).first()
            if exists:
                call_group_id = group_id

        call_record = LLMCall(
            group_id=call_group_id,
            prompt_version=prompt_version,
            latency_ms=latency_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            model=model,
            status=status,
            error_message=error_message,
            tool_calls=tool_calls or [],
        )
        db.add(call_record)
        db.commit()
        db.close()
    except Exception as e:
        print(f"[Telemetry Warning] Failed to log LLM call: {e}")


# ─────────────────────────────────────────────────────────────
# 🤖 4. Gemini Extraction with Retry & Strict Key Check
# ─────────────────────────────────────────────────────────────

PROMPT_VERSION = "v2.0-native-llm-extraction"

SYSTEM_INSTRUCTION = f"""You are an expert dining preference extraction assistant for MeetNMeal in Bangalore.
Extract dining preferences from natural human text into a strictly formatted JSON response.

Use your world knowledge to categorize dishes and vibes into standard database categories:
- Cuisines: Map dishes and cuisines to standard tags ({', '.join(sorted(list(VALID_CUISINES))[:30])}, etc.).
  For example: pizza/pasta -> italian, noodles/dumplings -> chinese, ramen/sushi -> japanese, tacos/burritos -> mexican, biryani/butter chicken -> north_indian, dosa/idli -> south_indian.
- Vibes: Map atmosphere to standard restaurant types ({', '.join(sorted(list(VALID_VIBES)))}).
  For example: quiet/cozy/work -> cafe, beer/brewery -> microbrewery, drinks -> pub, romantic/fancy -> fine_dining, quick/street food -> quick_bites, family -> casual_dining.
- Dietary: Extract vegetarian, vegan, halal, jain.
- Budget: Extract budget_max and budget_min (in INR for two people, e.g. 'under 600' -> budget_max=600).
- Avoid: Extract avoid_list for things the user strictly dislikes or does NOT want (e.g. 'no seafood', 'avoid pubs' -> ['seafood', 'pub']).
- Location: Extract Bangalore neighborhood if mentioned (e.g. Koramangala, Indiranagar, HSR, Whitefield).
- Dishes: Extract specific dishes craved (e.g. noodles, biryani, pasta, pizza).
"""


def extract_preferences_with_gemini(
    raw_text: str,
    group_id: Optional[str] = None,
    model_name: str = "gemini-3-flash-preview",
) -> ParsedPreference:
    """
    Calls Google Gemini with Pydantic structured output, with 1 automatic retry.
    Raises RuntimeError if GEMINI_API_KEY is not configured.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not configured in backend/.env. "
            "Please provide a valid Gemini API key to use natural language preference extraction."
        )

    if not HAS_GENAI:
        raise RuntimeError(
            "google-genai package is not installed. Install with `pip install google-genai`."
        )

    client = genai.Client(api_key=api_key)
    max_retries = 1
    last_error = None

    for attempt in range(max_retries + 1):
        t0 = time.time()
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=f"User dining preference statement:\n\"{raw_text}\"",
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    response_mime_type="application/json",
                    response_schema=ParsedPreference,
                    temperature=0.1,
                ),
            )
            latency_ms = (time.time() - t0) * 1000.0

            # Parse returned JSON into Pydantic model
            parsed: ParsedPreference = response.parsed

            # Token telemetry
            prompt_tokens = getattr(response.usage_metadata, "prompt_token_count", None) if hasattr(response, "usage_metadata") else None
            completion_tokens = getattr(response.usage_metadata, "candidates_token_count", None) if hasattr(response, "usage_metadata") else None
            total_tokens = getattr(response.usage_metadata, "total_token_count", None) if hasattr(response, "usage_metadata") else None

            # Log to DB
            log_llm_call(
                group_id=group_id,
                prompt_version=PROMPT_VERSION,
                latency_ms=latency_ms,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                model=model_name,
                status="success",
            )

            return parsed

        except Exception as e:
            latency_ms = (time.time() - t0) * 1000.0
            last_error = str(e)
            print(f"[Gemini Error] Attempt {attempt + 1}/{max_retries + 1} failed: {e}")

            if attempt < max_retries:
                time.sleep(0.5)  # brief backoff before retry

    # If all attempts failed, log failure and raise error
    log_llm_call(
        group_id=group_id,
        prompt_version=PROMPT_VERSION,
        latency_ms=0.0,
        prompt_tokens=None,
        completion_tokens=None,
        total_tokens=None,
        model=model_name,
        status="failed",
        error_message=last_error,
    )
    raise RuntimeError(f"Gemini preference extraction failed after retry: {last_error}")


# ─────────────────────────────────────────────────────────────
# 🌟 5. Public Preference Parser Entry Point
# ─────────────────────────────────────────────────────────────

def parse_user_free_text(
    free_text: str,
    group_id: Optional[str] = None,
) -> StructuredGroupPreferences:
    """
    Main extraction pipeline:
    1. Calls Gemini with native world-knowledge semantic categorization.
    2. Validates output against database valid sets (normalizing tokens).
    3. Separates Hard Constraints vs Soft Preferences.
    Raises RuntimeError if GEMINI_API_KEY is missing.
    """
    if not free_text or not free_text.strip():
        return StructuredGroupPreferences()

    raw_parsed = extract_preferences_with_gemini(free_text.strip(), group_id=group_id)

    # Normalize extracted tokens to lowercase underscore format
    normalized_cuisines = [
        c.lower().strip().replace(" ", "_").replace("-", "_")
        for c in raw_parsed.cuisines
        if c.strip()
    ]
    normalized_vibes = [
        v.lower().strip().replace(" ", "_").replace("-", "_")
        for v in raw_parsed.vibe_terms
        if v.strip()
    ]

    # Filter to valid database tokens if present
    valid_cuisines = [c for c in normalized_cuisines if c in VALID_CUISINES] or normalized_cuisines
    valid_vibes = [v for v in normalized_vibes if v in VALID_VIBES] or normalized_vibes

    return StructuredGroupPreferences(
        budget_max=raw_parsed.budget_max,
        budget_min=raw_parsed.budget_min,
        avoid_list=[a.lower().strip() for a in raw_parsed.avoid_list if a.strip()],
        location=raw_parsed.location,
        cuisines=valid_cuisines,
        rest_type=valid_vibes,
        dietary=raw_parsed.dietary,
        dishes=raw_parsed.dishes,
        vibe_terms=raw_parsed.vibe_terms,
        raw_text=free_text.strip(),
    )
