"""Schema (pydantic) round-trip and validation tests."""

import pytest

from claimgen.schema import (
    Claim,
    ClaimSet,
    ClaimType,
    GeneratorInfo,
    Grounding,
    GroundingRelation,
    Target,
)


def test_claim_defaults_to_soft_validated_with_no_groundings():
    c = Claim(claim_type=ClaimType.BEHAVIOR_CONTRACT, claim_text="x")
    assert c.promotion_class.value == "soft_validated"
    assert c.groundings == []


def test_invalid_claim_type_is_rejected():
    with pytest.raises(Exception):
        Claim.model_validate({"claim_type": "nonsense", "claim_text": "x"})


def test_invalid_grounding_relation_is_rejected():
    with pytest.raises(Exception):
        Grounding.model_validate(
            {"file_path": "a.py", "start_line": 1, "end_line": 2, "relation": "wrong"}
        )


def test_claimset_roundtrips_through_json():
    cs = ClaimSet(
        target=Target(node_id="n1", qualified_name="mod.foo", file_path="mod.py"),
        generated_at_commit="abc123",
        generator=GeneratorInfo(model="m", prompt_version="v1"),
        claims=[
            Claim(
                claim_type=ClaimType.INTERFACE_SURFACE,
                claim_text="foo is public",
                groundings=[
                    Grounding(
                        file_path="mod.py",
                        start_line=1,
                        end_line=2,
                        relation=GroundingRelation.SUBJECT,
                    )
                ],
            )
        ],
    )
    revived = ClaimSet.model_validate_json(cs.model_dump_json())
    assert revived.generated_at_commit == "abc123"
    assert revived.claims[0].groundings[0].relation == GroundingRelation.SUBJECT
