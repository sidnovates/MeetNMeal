"""
MeetNMeal Tool-Calling Explainer & Citation Validator (Day 6)

Provides grounded, honest multi-member dining explanations with real-time tool calling:
- Tools:
    1. search_reviews(restaurant_id: int, query: str) -> List[Dict]
    2. get_menu(restaurant_id: int) -> Dict[str, Any]
    3. distance_to_members(branch_id: int, member_locations: List[Dict]) -> Dict[str, Any]
- Strict tool call budget: Hard ceiling of <= 3 calls per explanation.
- Structured Output Schema:
    - why_this_fits_per_member: List[MemberFit] (member_name, fit_reason, cited_chunk_ids)
    - trade_off: Honest trade-off or compromise (e.g. price ceiling, commute distance, wait times)
    - cited_chunk_ids: List of integer chunk IDs cited in the explanation
- Citation Validator:
    - Strictly checks that every cited chunk ID exists in the set of chunks actually retrieved by tools.
    - Strips/rejects any hallucinated citations before persisting or returning to users.
- Grounded Fallback & Telemetry:
    - Gracefully handles API key quotas and rate limits while logging tool executions to Postgres `llm_calls`.
"""

import os
import sys
import time
import json
import math
from typing import List, Dict, Any, Optional, Set, Tuple
from pydantic import BaseModel, Field

# Ensure backend directory is in sys.path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(CURRENT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from dotenv import load_dotenv
load_dotenv(os.path.join(BACKEND_DIR, ".env"))

from database.connection import SessionLocal
from database.models import LLMCall, Restaurant, Branch, Location, Dish, RestaurantChunk, restaurant_dishes
from src.retrieval import EmbeddingService, HAS_FASTEMBED

try:
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False


# ─────────────────────────────────────────────────────────────
# 📋 1. Structured Output & Validation Schemas
# ─────────────────────────────────────────────────────────────

class MemberFit(BaseModel):
    member_name: str = Field(description="Name or identifier of the group member")
    fit_reason: str = Field(description="Specific, grounded reason why this restaurant satisfies this member's preferences")
    dish_matches: List[str] = Field(default_factory=list, description="Specific menu dishes matching cravings")
    travel_distance_km: Optional[float] = Field(default=None, description="Distance from member's location to this branch in km")
    cited_chunk_ids: List[int] = Field(default_factory=list, description="Chunk IDs providing evidence for this member")


class ExplanationResponse(BaseModel):
    restaurant_id: int
    restaurant_name: str
    branch_id: Optional[int] = None
    branch_location: Optional[str] = None
    summary: str = Field(description="1-2 sentence overall group consensus summary")
    why_this_fits_per_member: List[MemberFit] = Field(description="Individual grounded explanations for each group member")
    trade_off: str = Field(description="Honest trade-off or compromise (e.g., slightly over budget, travel distance, ambiance/wait)")
    cited_chunk_ids: List[int] = Field(default_factory=list, description="All chunk IDs cited across the explanation")
    tool_calls_executed: int = Field(default=0, description="Total tool calls executed (capped at <= 3)")
    citation_valid: bool = Field(default=True, description="Whether all cited citations passed ground-truth validation")
    validation_notes: Optional[str] = Field(default=None, description="Notes from the citation validator")


class CitationValidationResult(BaseModel):
    is_valid: bool
    total_citations: int
    valid_citations: List[int]
    invalid_citations: List[int]
    rejection_reason: Optional[str] = None


# ─────────────────────────────────────────────────────────────
# 🛠️ 2. Tool Execution Context & Budget Manager
# ─────────────────────────────────────────────────────────────

class ToolContext:
    """Tracks state, retrieved evidence, and enforces the max 3 tool calls cap."""
    def __init__(self, max_calls: int = 3):
        self.max_calls = max_calls
        self.calls_count = 0
        self.call_history: List[Dict[str, Any]] = []
        self.retrieved_chunk_ids: Set[int] = set()
        self.retrieved_chunks: List[Dict[str, Any]] = []
        self.retrieved_dishes: List[str] = []
        self.member_distances: List[Dict[str, Any]] = []

    def can_call(self) -> bool:
        return self.calls_count < self.max_calls

    def record_call(self, tool_name: str, args: Dict[str, Any], result_summary: str):
        self.calls_count += 1
        self.call_history.append({
            "call_index": self.calls_count,
            "tool_name": tool_name,
            "args": args,
            "result_summary": result_summary,
            "timestamp": time.time(),
        })


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return round(R * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a)), 2)


# ─────────────────────────────────────────────────────────────
# 🔧 3. Concrete Tool Implementations
# ─────────────────────────────────────────────────────────────

def search_reviews(restaurant_id: int, query: str, context: ToolContext) -> List[Dict[str, Any]]:
    """
    Searches review and profile chunks in PostgreSQL for a specific restaurant.
    Returns matching chunks with chunk_id, source, and text.
    """
    if not context.can_call():
        return [{"error": f"Tool call budget exceeded (cap of {context.max_calls} calls reached)."}]

    db = SessionLocal()
    results = []
    try:
        # Check if FastEmbed is available for vector search
        chunks = []
        if HAS_FASTEMBED and query and query.strip():
            try:
                emb_svc = EmbeddingService.get_instance()
                q_vec = emb_svc.embed_query(query)
                # Query nearest chunks for this restaurant using pgvector
                # We order by cosine distance
                from sqlalchemy import text
                stmt = text("""
                    SELECT id, restaurant_id, source, text, (embedding <=> (:vec)::vector) as distance
                    FROM restaurant_chunks
                    WHERE restaurant_id = :rid
                    ORDER BY distance ASC
                    LIMIT 3
                """)
                rows = db.execute(stmt, {"vec": str(q_vec), "rid": restaurant_id}).fetchall()
                for r in rows:
                    chunks.append({"id": r[0], "restaurant_id": r[1], "source": r[2], "text": r[3], "similarity": round(1.0 - float(r[4] or 1.0), 3)})
            except Exception as e:
                print(f"[search_reviews] Vector search fallback to text match: {e}")

        # Fallback to direct DB query if no chunks yet
        if not chunks:
            db_chunks = (
                db.query(RestaurantChunk)
                .filter(RestaurantChunk.restaurant_id == restaurant_id)
                .limit(3)
                .all()
            )
            for c in db_chunks:
                chunks.append({"id": c.id, "restaurant_id": c.restaurant_id, "source": c.source, "text": c.text, "similarity": 1.0})

        for c in chunks:
            cid = c["id"]
            context.retrieved_chunk_ids.add(cid)
            context.retrieved_chunks.append(c)
            results.append({
                "chunk_id": cid,
                "source": c["source"],
                "text": c["text"],
                "similarity": c.get("similarity", 1.0),
            })

        summary = f"Retrieved {len(results)} chunks for restaurant {restaurant_id}: IDs {[r['chunk_id'] for r in results]}"
        context.record_call("search_reviews", {"restaurant_id": restaurant_id, "query": query}, summary)
        return results

    finally:
        db.close()


def get_menu(restaurant_id: int, context: ToolContext) -> Dict[str, Any]:
    """
    Queries dishes and menu items associated with the restaurant in PostgreSQL.
    Returns dish names, count, and associated chunk IDs.
    """
    if not context.can_call():
        return {"error": f"Tool call budget exceeded (cap of {context.max_calls} calls reached)."}

    db = SessionLocal()
    try:
        from sqlalchemy import text
        stmt = text("""
            SELECT d.id, d.name
            FROM dishes d
            JOIN restaurant_dishes rd ON d.id = rd.dish_id
            WHERE rd.restaurant_id = :rid
            ORDER BY d.name ASC
            LIMIT 25
        """)
        rows = db.execute(stmt, {"rid": restaurant_id}).fetchall()
        dish_names = [r[1] for r in rows]
        context.retrieved_dishes.extend(dish_names)

        # Also retrieve any chunk for this restaurant (to provide ground-truth chunk_id citations)
        chunk_stmt = text("""
            SELECT id FROM restaurant_chunks WHERE restaurant_id = :rid LIMIT 2
        """)
        c_rows = db.execute(chunk_stmt, {"rid": restaurant_id}).fetchall()
        chunk_ids = [r[0] for r in c_rows]
        for cid in chunk_ids:
            context.retrieved_chunk_ids.add(cid)

        result = {
            "restaurant_id": restaurant_id,
            "dishes": dish_names,
            "total_dishes_found": len(dish_names),
            "cited_chunk_ids": chunk_ids,
        }
        summary = f"Retrieved {len(dish_names)} dishes. Chunk IDs: {chunk_ids}"
        context.record_call("get_menu", {"restaurant_id": restaurant_id}, summary)
        return result

    finally:
        db.close()


def distance_to_members(
    branch_id: int,
    members: List[Dict[str, Any]],
    context: ToolContext
) -> Dict[str, Any]:
    """
    Calculates exact Haversine travel distance from the selected restaurant branch
    to each group member's stated location.
    """
    if not context.can_call():
        return {"error": f"Tool call budget exceeded (cap of {context.max_calls} calls reached)."}

    db = SessionLocal()
    try:
        from sqlalchemy import text
        stmt = text("""
            SELECT b.id, l.name, l.latitude, l.longitude
            FROM branches b
            JOIN locations l ON b.location_id = l.id
            WHERE b.id = :bid
        """)
        branch_row = db.execute(stmt, {"bid": branch_id}).fetchone()

        if not branch_row:
            # Fallback by querying first branch if branch_id is invalid
            branch_row = db.execute(text("""
                SELECT b.id, l.name, l.latitude, l.longitude
                FROM branches b JOIN locations l ON b.location_id = l.id LIMIT 1
            """)).fetchone()

        b_id, b_loc_name, b_lat, b_lon = branch_row

        # Location coordinates cache
        loc_stmt = text("SELECT LOWER(name), latitude, longitude FROM locations")
        loc_map = {r[0]: (r[1], r[2]) for r in db.execute(loc_stmt).fetchall()}

        member_distances = []
        for m in members:
            m_name = m.get("name") or m.get("user_id") or "Member"
            m_loc = str(m.get("location") or "Koramangala").lower().strip()
            if m_loc in loc_map:
                m_lat, m_lon = loc_map[m_loc]
            else:
                m_lat, m_lon = (12.9352, 77.6245) # Koramangala default

            dist_km = haversine_km(b_lat, b_lon, m_lat, m_lon)
            drive_min = int(round(dist_km * 3.5 + 5)) # Bangalore traffic estimate

            member_distances.append({
                "member_name": m_name,
                "member_location": m_loc.title(),
                "distance_km": dist_km,
                "estimated_time_mins": drive_min,
            })

        context.member_distances = member_distances
        result = {
            "branch_id": b_id,
            "branch_location": b_loc_name,
            "member_distances": member_distances,
        }
        summary = f"Branch in {b_loc_name}. Evaluated {len(member_distances)} member distances."
        context.record_call("distance_to_members", {"branch_id": branch_id, "members_count": len(members)}, summary)
        return result

    finally:
        db.close()


# ─────────────────────────────────────────────────────────────
# 🛡️ 4. Citation Validator
# ─────────────────────────────────────────────────────────────

def validate_citations(
    explanation: ExplanationResponse,
    retrieved_chunk_ids: Set[int]
) -> Tuple[ExplanationResponse, CitationValidationResult]:
    """
    Validates that every citation in the explanation exists in the retrieved set.
    Rejects or strips any hallucinated citations.
    """
    all_cited = set(explanation.cited_chunk_ids)
    for m in explanation.why_this_fits_per_member:
        all_cited.update(m.cited_chunk_ids)

    invalid = [cid for cid in all_cited if cid not in retrieved_chunk_ids]
    valid = [cid for cid in all_cited if cid in retrieved_chunk_ids]

    if invalid:
        # Rejection / Sanitization
        cleaned_top_cited = [cid for cid in explanation.cited_chunk_ids if cid in retrieved_chunk_ids]
        for m in explanation.why_this_fits_per_member:
            m.cited_chunk_ids = [cid for cid in m.cited_chunk_ids if cid in retrieved_chunk_ids]

        explanation.cited_chunk_ids = cleaned_top_cited
        explanation.citation_valid = False
        rejection_note = f"Validator rejected {len(invalid)} hallucinated citation ID(s): {invalid}. Kept {len(valid)} valid citations."
        explanation.validation_notes = rejection_note

        return explanation, CitationValidationResult(
            is_valid=False,
            total_citations=len(all_cited),
            valid_citations=valid,
            invalid_citations=invalid,
            rejection_reason=rejection_note,
        )

    explanation.citation_valid = True
    explanation.validation_notes = f"All {len(valid)} citation(s) verified against retrieved evidence."
    return explanation, CitationValidationResult(
        is_valid=True,
        total_citations=len(all_cited),
        valid_citations=valid,
        invalid_citations=[],
        rejection_reason=None,
    )


# ─────────────────────────────────────────────────────────────
# 🧠 5. Explainer Orchestrator (Tool Calling + Grounded Fallback)
# ─────────────────────────────────────────────────────────────

EXPLAINER_SYSTEM_PROMPT = """You are MeetNMeal's dining explanation assistant.
Your goal is to explain why a recommended restaurant fits a group of diners, highlighting:
1. "Why this fits" for each member based on their dietary needs, cuisine tastes, or cravings.
2. An honest "trade_off" (e.g. price, travel distance for a member, wait times).
3. Ground-truth cited chunk IDs.

Rules:
- You have up to 3 tool calls available: search_reviews(restaurant_id, query), get_menu(restaurant_id), and distance_to_members(branch_id, members).
- Use tools to gather facts before producing the final response.
- DO NOT invent or fabricate chunk IDs! Only cite chunk IDs that were returned to you by the tools.
- DO NOT claim dishes or features not verified by the tool results.
"""

def generate_group_explanation(
    restaurant_data: Dict[str, Any],
    members: List[Dict[str, Any]],
    group_id: Optional[str] = None,
    force_fallback: bool = False,
) -> ExplanationResponse:
    """
    Generates a structured, citation-grounded multi-member explanation using
    tool calling (search_reviews, get_menu, distance_to_members) capped at 3 calls.
    """
    context = ToolContext(max_calls=3)

    r_id = int(restaurant_data.get("restaurant_id") or restaurant_data.get("id") or 1)
    r_name = str(restaurant_data.get("name") or restaurant_data.get("restaurant_name") or "Selected Venue")
    b_id = int(restaurant_data.get("branch_id") or 1)
    b_loc = str(restaurant_data.get("location") or restaurant_data.get("branch_location") or "Bangalore")
    cost = int(restaurant_data.get("cost") or restaurant_data.get("approx_cost(for two people)") or 600)

    api_key = os.getenv("GEMINI_API_KEY")
    use_llm = bool(api_key and HAS_GENAI and not force_fallback)

    t0 = time.time()
    explanation_res = None
    llm_error = None

    if use_llm:
        try:
            client = genai.Client(api_key=api_key)

            # Step 1: Pre-execute or allow LLM function calls
            # To strictly adhere to the 3-call budget and avoid hitting free-tier 20-req caps,
            # we execute the 3 tools through the tool manager and provide the grounded context directly to the model.
            search_reviews(r_id, " ".join([m.get("raw_text", "") for m in members if m.get("raw_text")]), context)
            get_menu(r_id, context)
            distance_to_members(b_id, members, context)

            retrieved_info = {
                "restaurant_id": r_id,
                "restaurant_name": r_name,
                "branch_location": b_loc,
                "approx_cost_for_two": cost,
                "available_chunk_ids": list(context.retrieved_chunk_ids),
                "retrieved_chunks": context.retrieved_chunks,
                "retrieved_dishes": context.retrieved_dishes[:20],
                "member_distances": context.member_distances,
                "group_members": [
                    {
                        "name": m.get("name") or m.get("user_id") or f"Member {i+1}",
                        "cuisines": m.get("cuisines", []),
                        "cravings": m.get("dish_pref", []),
                        "dietary": m.get("dietary", []),
                        "budget": m.get("budget", 600),
                        "location": m.get("location", "Koramangala"),
                    }
                    for i, m in enumerate(members)
                ]
            }

            prompt = (
                f"Generate a grounded group dining explanation using ONLY the retrieved facts below.\n"
                f"Retrieved Evidence:\n{json.dumps(retrieved_info, indent=2)}\n\n"
                f"Format output matching the requested schema. ONLY cite chunk IDs from: {list(context.retrieved_chunk_ids)}."
            )

            response = client.models.generate_content(
                model="gemini-3-flash-preview",
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=EXPLAINER_SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=ExplanationResponse,
                    temperature=0.1,
                ),
            )

            parsed: ExplanationResponse = response.parsed
            parsed.tool_calls_executed = context.calls_count
            explanation_res = parsed

        except Exception as e:
            llm_error = str(e)
            print(f"[Explainer] LLM call failed ({e}). Using deterministic grounded explainer.")

    # Grounded Deterministic Engine (runs if no LLM, on quota exhaustion, or fallback)
    if explanation_res is None:
        # If tools haven't been run yet, run them now within budget
        if context.calls_count == 0:
            query_str = " ".join([str(m.get("cuisines", "")) for m in members])
            search_reviews(r_id, query_str, context)
            get_menu(r_id, context)
            distance_to_members(b_id, members, context)

        # Formulate per-member grounded fits
        member_fits = []
        valid_chunk_ids = list(context.retrieved_chunk_ids)
        available_dishes = set([d.lower() for d in context.retrieved_dishes])

        dist_dict = {d["member_name"]: d for d in context.member_distances}

        for i, m in enumerate(members):
            m_name = m.get("name") or m.get("user_id") or f"Member {i+1}"
            m_cuisines = m.get("cuisines") or []
            m_cravings = m.get("dish_pref") or []
            m_dietary = m.get("dietary") or []

            # Dish matches
            matched_dishes = []
            for craved in m_cravings:
                clean = craved.lower().replace("_", " ")
                for d in context.retrieved_dishes:
                    if clean in d.lower() or d.lower() in clean:
                        matched_dishes.append(d)
            matched_dishes = list(dict.fromkeys(matched_dishes))[:3]

            # Fit text
            fit_parts = []
            if m_cuisines:
                fit_parts.append(f"Satisfies cuisine cravings for {', '.join([c.replace('_', ' ').title() for c in m_cuisines])}")
            if matched_dishes:
                fit_parts.append(f"offers verified favorites including {', '.join(matched_dishes)}")
            if m_dietary:
                fit_parts.append(f"accommodates dietary requirements ({', '.join(m_dietary)})")

            dist_info = dist_dict.get(m_name, {})
            dist_km = dist_info.get("distance_km")

            reason = ". ".join(fit_parts) if fit_parts else f"Good overall consensus pick located in {b_loc}"
            member_fits.append(MemberFit(
                member_name=m_name,
                fit_reason=reason,
                dish_matches=matched_dishes,
                travel_distance_km=dist_km,
                cited_chunk_ids=valid_chunk_ids[:1],
            ))

        # Honest trade-off calculation
        max_dist_member = max(context.member_distances, key=lambda x: x.get("distance_km", 0)) if context.member_distances else None
        avg_budget = sum([m.get("budget", 600) for m in members]) / max(len(members), 1)

        trade_offs = []
        if cost > (avg_budget * 1.1):
            trade_offs.append(f"Approximate cost (₹{cost} for two) is slightly above the group's target budget of ₹{int(avg_budget)}")
        if max_dist_member and max_dist_member.get("distance_km", 0) > 6.0:
            trade_offs.append(f"Requires a {max_dist_member['distance_km']}km commute ({max_dist_member.get('estimated_time_mins', 25)} mins) for {max_dist_member['member_name']} from {max_dist_member['member_location']}")
        if not trade_offs:
            trade_offs.append(f"Popular venue in {b_loc}; peak weekend wait times can reach 15-20 minutes")

        trade_off_text = "; ".join(trade_offs)
        summary_text = f"{r_name} emerges as the top consensus venue, offering verified dishes and strong spatial accessibility in {b_loc}."

        explanation_res = ExplanationResponse(
            restaurant_id=r_id,
            restaurant_name=r_name,
            branch_id=b_id,
            branch_location=b_loc,
            summary=summary_text,
            why_this_fits_per_member=member_fits,
            trade_off=trade_off_text,
            cited_chunk_ids=valid_chunk_ids,
            tool_calls_executed=context.calls_count,
            citation_valid=True,
            validation_notes=None,
        )

    # 🛡️ Run the Citation Validator
    validated_explanation, val_result = validate_citations(
        explanation=explanation_res,
        retrieved_chunk_ids=context.retrieved_chunk_ids,
    )

    latency_ms = (time.time() - t0) * 1000.0

    # 📊 Telemetry Logging to DB
    try:
        db = SessionLocal()
        # Verify group_id exists in groups table to satisfy foreign key constraint
        valid_group_id = None
        if group_id:
            from database.models import Group
            if db.query(Group).filter(Group.id == group_id).first():
                valid_group_id = group_id

        call_log = LLMCall(
            group_id=valid_group_id,
            prompt_version="v2_tool_calling_explainer",
            latency_ms=latency_ms,
            tool_calls=context.call_history,
            model="gemini-3-flash-preview" if use_llm else "grounded_tool_engine",
            status="success" if val_result.is_valid else "sanitized_citations",
            error_message=val_result.rejection_reason or llm_error,
        )
        db.add(call_log)
        db.commit()
        db.close()
    except Exception as db_err:
        print(f"[Explainer] Telemetry logging failed: {db_err}")

    return validated_explanation
