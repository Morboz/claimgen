"""End-to-end pipeline test with a real pycodegraph-indexed fixture.

The LLM is replaced by a FakeGenerator returning canned claims (some with valid
spans, some with bogus spans / missing files), so the test is deterministic and
offline. Exercises: target resolution, explore(), grounding verification, JSON
round-trip, and the commit stamp.
"""

from __future__ import annotations

import pytest
from pycodegraph import CodeGraph

from claimgen.pipeline import generate_claimset
from claimgen.schema import Claim, ClaimSet, ClaimType, Grounding, GroundingRelation

SOURCE = (
    "def compute_total(a, b):\n"
    "    return a + b\n"
    "\n"
    "\n"
    "def format_label(name):\n"
    "    return f'label: {name}'\n"
)


class FakeGenerator:
    def __init__(self, claims: list[Claim]) -> None:
        self._claims = claims

    def generate(self, qualified_name: str, explore_context: str) -> list[Claim]:
        # Confirm the pipeline actually fed us graph-first context.
        assert explore_context, "explore() returned empty context"
        return [c.model_copy() for c in self._claims]


def _claim(text: str, groundings: list[Grounding]) -> Claim:
    return Claim(
        claim_type=ClaimType.BEHAVIOR_CONTRACT, claim_text=text, groundings=groundings
    )


@pytest.fixture
def indexed_repo(tmp_path):
    (tmp_path / "mymod.py").write_text(SOURCE)
    cg = CodeGraph.init(str(tmp_path))
    cg.index_all()
    cg.close()
    return tmp_path


def test_pipeline_verifies_and_downgrades(indexed_repo):
    claims = [
        _claim(
            "compute_total returns the sum",
            [
                Grounding(
                    file_path="mymod.py",
                    start_line=1,
                    end_line=2,
                    relation=GroundingRelation.EVIDENCE,
                )
            ],
        ),
        _claim(
            "bogus line range",
            [
                Grounding(
                    file_path="mymod.py",
                    start_line=100,
                    end_line=200,
                    relation=GroundingRelation.EVIDENCE,
                )
            ],
        ),
        _claim(
            "missing file",
            [
                Grounding(
                    file_path="nope.py",
                    start_line=1,
                    end_line=2,
                    relation=GroundingRelation.EVIDENCE,
                )
            ],
        ),
    ]
    cs = generate_claimset(
        str(indexed_repo),
        "compute_total",
        FakeGenerator(claims),
        model="fake-model",
        prompt_version="test",
    )

    assert cs.target.file_path == "mymod.py"
    assert cs.target.qualified_name.endswith("compute_total")
    assert len(cs.claims) == 3

    assert cs.claims[0].promotion_class.value == "soft_validated"
    assert len(cs.claims[0].groundings) == 1

    assert cs.claims[1].promotion_class.value == "hypothesis"
    assert cs.claims[1].groundings == []

    assert cs.claims[2].promotion_class.value == "hypothesis"
    assert cs.claims[2].groundings == []

    # tmp_path is not a git repo -> commit stamp is None.
    assert cs.generated_at_commit is None

    # JSON survives a round-trip through the schema.
    ClaimSet.model_validate_json(cs.model_dump_json())
