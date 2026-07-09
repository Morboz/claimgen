"""Grounding verification tests (no LLM, fake span reader)."""

from claimgen.grounding import verify_claim
from claimgen.schema import (
    Claim,
    ClaimType,
    Grounding,
    GroundingRelation,
    PromotionClass,
)


def _claim(groundings):
    return Claim(
        claim_type=ClaimType.BEHAVIOR_CONTRACT, claim_text="x", groundings=groundings
    )


def test_keeps_a_span_that_resolves_to_real_source():
    reader = lambda f, s, e: "real code" if f == "ok.py" else None  # noqa: E731
    c = _claim(
        [Grounding(file_path="ok.py", start_line=1, end_line=2, relation=GroundingRelation.EVIDENCE)]
    )
    verify_claim(c, reader)
    assert c.promotion_class == PromotionClass.SOFT_VALIDATED
    assert len(c.groundings) == 1


def test_drops_unresolvable_span_and_downgrades_to_hypothesis():
    reader = lambda f, s, e: None  # noqa: E731
    c = _claim(
        [Grounding(file_path="bad.py", start_line=1, end_line=2, relation=GroundingRelation.EVIDENCE)]
    )
    verify_claim(c, reader)
    assert c.promotion_class == PromotionClass.HYPOTHESIS
    assert c.groundings == []


def test_mixed_spans_keeps_surviving_and_stays_validated():
    def reader(f, s, e):
        return "code" if f == "ok.py" else None

    c = _claim(
        [
            Grounding(file_path="ok.py", start_line=1, end_line=1, relation=GroundingRelation.SUBJECT),
            Grounding(file_path="bad.py", start_line=1, end_line=1, relation=GroundingRelation.EVIDENCE),
        ]
    )
    verify_claim(c, reader)
    assert c.promotion_class == PromotionClass.SOFT_VALIDATED
    assert [g.file_path for g in c.groundings] == ["ok.py"]


def test_whitespace_only_span_is_dropped():
    reader = lambda f, s, e: "   \n  "  # noqa: E731
    c = _claim(
        [Grounding(file_path="ok.py", start_line=1, end_line=1, relation=GroundingRelation.EVIDENCE)]
    )
    verify_claim(c, reader)
    assert c.promotion_class == PromotionClass.HYPOTHESIS
