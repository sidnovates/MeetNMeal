"""
MeetNMeal Group Service: Explanation Enrichment, DB Persistence & History

Bridges recommendation results with Day 6 tool-calling explanations,
PostgreSQL persistence, and Day 7 group history retrieval.
"""

import os
import sys
import pandas as pd
from typing import List, Dict, Any, Optional
from datetime import datetime

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(CURRENT_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from database.connection import SessionLocal
from database.models import Group, Participant, Preference, Recommendation, Restaurant, Branch, Location, RestaurantChunk
from src.explainer import generate_group_explanation


def enrich_recommendations_with_explanations(
    results_df: pd.DataFrame,
    users: List[Dict[str, Any]],
    group_id: str
) -> pd.DataFrame:
    """
    Enriches top restaurant recommendations with grounded Day 6 tool explanations,
    trade-offs, member fits, cited chunk IDs, and quoted review snippets.
    """
    if results_df.empty:
        return results_df

    enriched_rows = []
    db = SessionLocal()
    try:
        from sqlalchemy import text
        for idx, row in results_df.iterrows():
            row_dict = row.to_dict()
            r_id = row_dict.get("restaurant_id")
            
            # Fetch a real quote snippet from restaurant_chunks
            quoted_snippet = ""
            if r_id:
                try:
                    chunk_row = db.execute(text(
                        "SELECT text FROM restaurant_chunks WHERE restaurant_id = :rid LIMIT 1"
                    ), {"rid": int(r_id)}).fetchone()
                    if chunk_row and chunk_row[0]:
                        quoted_snippet = str(chunk_row[0])[:180].strip() + "..."
                except Exception as e:
                    print(f"[enrich_recommendations] Snippet query error: {e}")

            # Generate grounded explanation for top 3 recommendations
            if idx < 3:
                explanation = generate_group_explanation(
                    restaurant_data=row_dict,
                    members=users,
                    group_id=group_id,
                )
                row_dict["explanation"] = explanation.summary
                row_dict["trade_off"] = explanation.trade_off
                row_dict["why_this_fits_per_member"] = [m.dict() for m in explanation.why_this_fits_per_member]
                row_dict["cited_chunk_ids"] = explanation.cited_chunk_ids
            else:
                row_dict["trade_off"] = row_dict.get("trade_off") or "Well-rounded alternative match for group preferences."
                row_dict["why_this_fits_per_member"] = []
                row_dict["cited_chunk_ids"] = []

            row_dict["quoted_review_snippet"] = quoted_snippet
            enriched_rows.append(row_dict)
    finally:
        db.close()

    return pd.DataFrame(enriched_rows)


def save_group_session_to_db(
    group_id: str,
    participants: Dict[str, Any],
    recommendations_df: pd.DataFrame
):
    """
    Persists group session, participants, preferences, and recommendations to PostgreSQL.
    """
    db = SessionLocal()
    try:
        # 1. Upsert Group
        group = db.query(Group).filter(Group.id == group_id).first()
        if not group:
            group = Group(id=group_id, status="computed")
            db.add(group)
        else:
            group.status = "computed"
        db.flush()

        # 2. Add Participants & Preferences
        for uid, pdata in participants.items():
            part = db.query(Participant).filter(Participant.id == uid, Participant.group_id == group_id).first()
            if not part:
                part = Participant(
                    id=uid,
                    group_id=group_id,
                    name=pdata.get("name") or f"User-{uid[:4]}",
                    ready=pdata.get("ready", True)
                )
                db.add(part)
                db.flush()

            prefs = pdata.get("preferences")
            if prefs:
                pref_data = prefs if isinstance(prefs, dict) else (prefs.dict() if hasattr(prefs, "dict") else {})
                existing_pref = db.query(Preference).filter(Preference.participant_id == uid).first()
                if not existing_pref:
                    pref_obj = Preference(
                        participant_id=uid,
                        group_id=group_id,
                        raw_text=pref_data.get("raw_text"),
                        parsed=pref_data,
                    )
                    db.add(pref_obj)

        # 3. Add Recommendations
        if recommendations_df is not None and not recommendations_df.empty:
            db.query(Recommendation).filter(Recommendation.group_id == group_id).delete()
            for idx, row in recommendations_df.iterrows():
                r_id = row.get("restaurant_id")
                b_id = row.get("branch_id")
                r_id = int(r_id) if r_id and str(r_id).isdigit() else None
                b_id = int(b_id) if b_id and str(b_id).isdigit() else None

                score_bd = row.get("score_breakdown")
                if not isinstance(score_bd, dict):
                    score_bd = {}

                rec = Recommendation(
                    group_id=group_id,
                    restaurant_id=r_id,
                    branch_id=b_id,
                    rank=idx + 1,
                    score_breakdown=score_bd,
                    explanation=row.get("explanation"),
                )
                db.add(rec)
        db.commit()
    except Exception as e:
        db.rollback()
        print(f"[save_group_session_to_db] Error saving to DB: {e}")
    finally:
        db.close()


def fetch_group_history_from_db(limit: int = 20) -> List[Dict[str, Any]]:
    """
    Queries past group recommendation sessions from PostgreSQL for Day 7 History page.
    """
    db = SessionLocal()
    history = []
    try:
        from sqlalchemy import text
        stmt = text("""
            SELECT 
                g.id as group_id,
                g.created_at,
                COUNT(DISTINCT p.id) as participants_count,
                r.name as winner_name,
                r.cuisines as winner_cuisines,
                r.cost as winner_cost,
                r.mean_rating as winner_rate,
                rec.explanation as winner_explanation,
                l.name as location_name
            FROM groups g
            JOIN participants p ON g.id = p.group_id
            LEFT JOIN recommendations rec ON g.id = rec.group_id AND rec.rank = 1
            LEFT JOIN restaurants r ON rec.restaurant_id = r.id
            LEFT JOIN branches b ON rec.branch_id = b.id
            LEFT JOIN locations l ON b.location_id = l.id
            WHERE g.status = 'computed'
            GROUP BY g.id, g.created_at, r.name, r.cuisines, r.cost, r.mean_rating, rec.explanation, l.name
            ORDER BY g.created_at DESC
            LIMIT :lim
        """)
        rows = db.execute(stmt, {"lim": limit}).fetchall()

        for r in rows:
            cuisines_str = ", ".join(r[4]) if isinstance(r[4], list) else str(r[4] or "")
            created_str = r[1].strftime("%Y-%m-%d %H:%M") if r[1] else "Recently"
            
            # Fetch review snippet for winner
            snippet = ""
            if r[3]: # winner_name exists
                c_row = db.execute(text("""
                    SELECT rc.text FROM restaurant_chunks rc
                    JOIN restaurants res ON rc.restaurant_id = res.id
                    WHERE res.name = :wname LIMIT 1
                """), {"wname": r[3]}).fetchone()
                if c_row and c_row[0]:
                    snippet = str(c_row[0])[:160] + "..."

            history.append({
                "group_id": r[0],
                "created_at": created_str,
                "participants_count": int(r[2] or 1),
                "winner_name": r[3] or "Consensus Dining Pick",
                "cuisines": cuisines_str or "Multi-Cuisine",
                "cost": float(r[5] or 600),
                "rate": float(r[6] or 4.0),
                "explanation": r[7] or "Top-scoring venue balancing group budget and cuisine preferences.",
                "trade_off": "Peak dining hours can see a 15-minute table wait.",
                "location": r[8] or "Bangalore",
                "quoted_review_snippet": snippet,
            })
    except Exception as e:
        print(f"[fetch_group_history_from_db] Error: {e}")
    finally:
        db.close()

    return history
