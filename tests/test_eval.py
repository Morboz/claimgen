"""Light prompt-regression harness tests (#5)."""

from claimgen.eval import diff_claimsets, report
from claimgen.schema import (
    Claim,
    ClaimSet,
    ClaimType,
    GeneratorInfo,
    Grounding,
    GroundingRelation,
    Target,
)


def _cs(version: str, texts_with_types):
    return ClaimSet(
        target=Target(node_id="n", qualified_name="mod::foo", file_path="mod.py"),
        generator=GeneratorInfo(model="m", prompt_version=version),
        claims=[
            Claim(
                claim_type=t,
                claim_text=text,
                groundings=[
                    Grounding(
                        file_path="mod.py",
                        start_line=1,
                        end_line=1,
                        relation=GroundingRelation.SUBJECT,
                    )
                ],
            )
            for t, text in texts_with_types
        ],
    )


def test_report_counts_types_groundings_and_texts():
    cs = _cs(
        "v1",
        [
            (ClaimType.BEHAVIOR_CONTRACT, "foo returns x"),
            (ClaimType.BEHAVIOR_CONTRACT, "foo caches y"),
        ],
    )
    r = report(cs)
    assert r["claim_count"] == 2
    assert r["type_distribution"] == {"behavior_contract": 2}
    assert r["grounding_total"] == 2
    assert r["soft_validated"] == 2
    assert r["hypothesis"] == 0
    assert r["claim_texts"] == ["foo caches y", "foo returns x"]  # sorted


def test_diff_flags_added_removed_overlap_and_type_shift():
    a = _cs(
        "v1",
        [(ClaimType.BEHAVIOR_CONTRACT, "old A"), (ClaimType.BEHAVIOR_CONTRACT, "kept")],
    )
    b = _cs(
        "v2",
        [(ClaimType.BEHAVIOR_CONTRACT, "kept"), (ClaimType.FEATURE_CONCEPT, "new B")],
    )
    d = diff_claimsets(a, b)
    assert d["added_texts"] == ["new B"]
    assert d["removed_texts"] == ["old A"]
    assert d["common_texts"] == 1
    assert d["claim_count"] == {"a": 2, "b": 2, "delta": 0}
    assert d["type_distribution"]["a"] == {"behavior_contract": 2}
    assert d["type_distribution"]["b"] == {"behavior_contract": 1, "feature_concept": 1}
