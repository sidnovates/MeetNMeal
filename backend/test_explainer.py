import os
import sys

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from src.explainer import (
    generate_group_explanation,
    ToolContext,
    search_reviews,
    get_menu,
    distance_to_members,
    validate_citations,
    ExplanationResponse,
    MemberFit
)

def run_tests():
    print("--- 1. Testing Concrete Tools ---")
    ctx = ToolContext(max_calls=3)
    revs = search_reviews(6600, "pizza craft beer", ctx)
    menu = get_menu(6600, ctx)
    members = [
        {"name": "Alice", "location": "Indiranagar", "cuisines": ["italian"], "dish_pref": ["pizza"]},
        {"name": "Bob", "location": "Koramangala", "cuisines": ["american"], "dish_pref": ["nachos"]}
    ]
    dists = distance_to_members(1, members, ctx)

    print(f"Executed tool calls: {ctx.calls_count} / {ctx.max_calls}")
    print(f"Retrieved chunk IDs: {ctx.retrieved_chunk_ids}")
    print(f"Retrieved dishes count: {len(ctx.retrieved_dishes)}")
    print(f"Member distances: {ctx.member_distances}")

    # Verify tool budget cap enforcement
    excess = search_reviews(6600, "extra call", ctx)
    print(f"Call #4 result (budget check): {excess}")
    assert ctx.calls_count == 3, "Tool call budget should be strictly capped at 3"

    print("\n--- 2. Testing Citation Validator ---")
    valid_id = list(ctx.retrieved_chunk_ids)[0]
    fake_id = 99999
    bad_explanation = ExplanationResponse(
        restaurant_id=6600,
        restaurant_name="Toit",
        summary="Top Bangalore microbrewery",
        why_this_fits_per_member=[
            MemberFit(
                member_name="Alice",
                fit_reason="Loves pizza",
                cited_chunk_ids=[fake_id, valid_id]
            )
        ],
        trade_off="Can get noisy on Friday night",
        cited_chunk_ids=[fake_id, valid_id]
    )

    cleaned, val_result = validate_citations(bad_explanation, ctx.retrieved_chunk_ids)
    print(f"Validator is_valid: {val_result.is_valid}")
    print(f"Rejected invalid citations: {val_result.invalid_citations}")
    print(f"Preserved valid citations: {val_result.valid_citations}")
    print(f"Cleaned cited_chunk_ids: {cleaned.cited_chunk_ids}")
    assert val_result.is_valid is False
    assert fake_id in val_result.invalid_citations
    assert fake_id not in cleaned.cited_chunk_ids
    assert valid_id in cleaned.cited_chunk_ids

    print("\n--- 3. Testing Full Orchestration ---")
    restaurant_data = {
        "restaurant_id": 6600,
        "name": "Toit",
        "branch_id": 1,
        "location": "Indiranagar",
        "cost": 1500,
    }
    explanation = generate_group_explanation(restaurant_data, members, group_id=None)
    print(f"Summary: {explanation.summary}")
    print(f"Trade-off: {explanation.trade_off}")
    print(f"Why it fits: {[m.fit_reason for m in explanation.why_this_fits_per_member]}")
    print(f"Citations valid: {explanation.citation_valid}")
    print(f"Cited IDs: {explanation.cited_chunk_ids}")
    print(f"Tool calls executed: {explanation.tool_calls_executed}")

    print("\nALL EXPLAINER UNIT TESTS PASSED!")

if __name__ == "__main__":
    run_tests()
