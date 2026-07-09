"""Store-shape adapter tests: ClaimSet -> pycodegraph SummaryClaim (#94)."""

from __future__ import annotations

from pycodegraph import CodeGraph
from pycodegraph.types import ClaimGrounding, SummaryClaim

from claimgen.schema import (
    Claim,
    ClaimSet,
    ClaimType,
    GeneratorInfo,
    Grounding,
    GroundingRelation,
    PromotionClass,
    Target,
)
from claimgen.store_io import to_summary_claims

SOURCE = "def add(a, b):\n    return a + b\n"


def _claimset() -> ClaimSet:
    return ClaimSet(
        target=Target(node_id="n1", qualified_name="mymod::add", file_path="mymod.py"),
        generated_at_commit="abc123",
        generator=GeneratorInfo(model="m", prompt_version="v2"),
        claims=[
            Claim(
                claim_type=ClaimType.BEHAVIOR_CONTRACT,
                claim_text="add returns the sum of its two arguments",
                promotion_class=PromotionClass.SOFT_VALIDATED,
                groundings=[
                    Grounding(
                        file_path="mymod.py",
                        start_line=1,
                        end_line=2,
                        relation=GroundingRelation.SUBJECT,
                    ),
                    Grounding(
                        file_path="mymod.py",
                        start_line=1,
                        end_line=1,
                        relation=GroundingRelation.EVIDENCE,
                    ),
                ],
            ),
            # No groundings — still loadable (groundings optional in the store).
            Claim(
                claim_type=ClaimType.FEATURE_CONCEPT,
                claim_text="add wraps integer addition",
            ),
        ],
    )


def test_enums_serialize_to_strings_and_groundings_map_one_to_one():
    out = to_summary_claims(_claimset())

    # Enums -> their string values; groundings map 1:1; promotion_class/envelope
    # simply not carried (SummaryClaim has no such fields).
    assert out[0] == SummaryClaim(
        claim_type="behavior_contract",
        claim_text="add returns the sum of its two arguments",
        groundings=[
            ClaimGrounding(file_path="mymod.py", start_line=1, end_line=2, relation="subject"),
            ClaimGrounding(file_path="mymod.py", start_line=1, end_line=1, relation="evidence"),
        ],
    )
    assert out[1] == SummaryClaim(
        claim_type="feature_concept",
        claim_text="add wraps integer addition",
        groundings=[],
    )


def test_adapted_claims_load_and_retrieve_via_pycodegraph(tmp_path):
    """Acceptance: adapted claims are load-ready and FTS-retrievable (#94)."""
    (tmp_path / "mymod.py").write_text(SOURCE)
    cg = CodeGraph.init(str(tmp_path))
    cg.index_all()
    cg.close()

    summary = to_summary_claims(_claimset())
    cg = CodeGraph.open(str(tmp_path))
    try:
        cg.load_claims(summary)  # store-load-ready: no field errors
        hits = cg.search_claims_fts("sum")  # porter-stemmed retrieval
        assert hits, "claim not retrieved by 'sum'"
        hit = hits[0]
        assert hit.claim_type == "behavior_contract"
        assert "sum" in hit.claim_text.lower()
        assert hit.groundings, "grounding spans not bundled with the hit"
        assert hit.groundings[0].file_path == "mymod.py"
        assert hit.groundings[0].relation == "subject"
    finally:
        cg.clear_claims()  # leave the fixture store clean
        cg.close()
