"""File-unit claim generation tests (#9).

Offline — LLM mocked. Mirrors test_pipeline.py's shape: a tiny source file,
a FakeFileGenerator returning canned claims (some with valid spans, some with
bad ones), exercising the file path + grounding verification + skeletonization.
"""

from __future__ import annotations

import pytest

from claimgen.file_pipeline import generate_claimset_for_file, skeletonize
from claimgen.prompt import FILE_PROMPT_VERSION
from claimgen.schema import Claim, ClaimType, Grounding, GroundingRelation

# Two functions + a module docstring + an import; 10 lines, well under the
# skeletonization threshold.
SOURCE = (
    '"""Module docstring."""\n'
    "import os\n"
    "\n"
    "\n"
    "def compute_total(a, b):\n"
    "    return a + b\n"
    "\n"
    "\n"
    "def format_label(name):\n"
    "    return f'label: {name}'\n"
)


class FakeFileGenerator:
    """Mimics ClaimGenerator.generate() but returns canned claims.

    Captures what it was called with so the test can assert the file path and
    that the line-numbered source was actually fed in.
    """

    def __init__(self, claims: list[Claim]) -> None:
        self._claims = claims
        self.last_call: tuple[str, str] | None = None

    def generate(self, file_path: str, line_numbered_source: str) -> list[Claim]:
        assert line_numbered_source, "file path/source was empty"
        # Confirm line numbers are present in the source (the LLM cites from these).
        assert "1|" in line_numbered_source, "source is not line-numbered"
        self.last_call = (file_path, line_numbered_source)
        return [c.model_copy() for c in self._claims]


def _claim(text: str, groundings: list[Grounding]) -> Claim:
    return Claim(
        claim_type=ClaimType.BEHAVIOR_CONTRACT, claim_text=text, groundings=groundings
    )


@pytest.fixture
def repo_with_file(tmp_path):
    (tmp_path / "mymod.py").write_text(SOURCE)
    return tmp_path


def test_file_pipeline_verifies_and_downgrades(repo_with_file):
    claims = [
        _claim(
            "compute_total returns the sum",
            [
                Grounding(
                    file_path="mymod.py",
                    start_line=5,
                    end_line=6,
                    relation=GroundingRelation.EVIDENCE,
                )
            ],
        ),
        # out-of-range lines -> dropped -> claim downgraded to hypothesis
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
        # missing file -> dropped -> claim downgraded to hypothesis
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
    cs = generate_claimset_for_file(
        str(repo_with_file),
        "mymod.py",
        FakeFileGenerator(claims),
        model="fake-model",
        prompt_version=FILE_PROMPT_VERSION,
    )

    # target envelope reflects the file path (no node — this is file-unit).
    assert cs.target.file_path == "mymod.py"
    assert cs.target.qualified_name == "mymod.py"
    assert cs.target.node_id == ""  # no node — file-unit
    assert len(cs.claims) == 3

    assert cs.claims[0].promotion_class.value == "soft_validated"
    assert len(cs.claims[0].groundings) == 1

    assert cs.claims[1].promotion_class.value == "hypothesis"
    assert cs.claims[1].groundings == []

    assert cs.claims[2].promotion_class.value == "hypothesis"
    assert cs.claims[2].groundings == []

    # JSON survives a round-trip (and stays store-load-ready for #4).
    from claimgen.schema import ClaimSet

    ClaimSet.model_validate_json(cs.model_dump_json())


def test_file_pipeline_stamps_git_commit_when_repo_is_git(repo_with_file):
    # tmp_path is not a git repo -> commit stamp is None.
    cs = generate_claimset_for_file(
        str(repo_with_file),
        "mymod.py",
        FakeFileGenerator([]),
        model="fake-model",
        prompt_version=FILE_PROMPT_VERSION,
    )
    assert cs.generated_at_commit is None


# --- skeletonize ----------------------------------------------------------


def test_skeletonize_strips_function_bodies_keeps_signatures_and_module_lines():
    src = (
        '"""Module docstring."""\n'
        "import os\n"
        "\n"
        "def compute_total(a, b):\n"
        "    return a + b\n"
        "\n"
        "def format_label(name):\n"
        "    return f'label: {name}'\n"
    )
    out = skeletonize(src)
    lines = out.split("\n")
    # Signatures preserved.
    assert "def compute_total(a, b):" in out
    assert "def format_label(name):" in out
    # Bodies stripped — no `return` lines.
    assert not any("return" in ln for ln in lines)
    # Module-level lines (docstring, import) preserved.
    assert '"""Module docstring."""' in out
    assert "import os" in out


def test_skeletonize_preserves_line_count_so_line_numbers_stay_valid():
    # The whole point of stripping bodies rather than removing them: line
    # numbers in the skeletonized source still point at the same lines in the
    # original. So skeletonize must preserve the total line count.
    src = (
        "def f():\n"
        "    x = 1\n"
        "    y = 2\n"
        "    return x + y\n"
        "\n"
        "def g():\n"
        "    return 42\n"
    )
    assert skeletonize(src).count("\n") == src.count("\n")


def test_skeletonize_handles_classes_and_nested_defs():
    src = (
        "class Adder:\n"
        "    def add(self, a, b):\n"
        "        return a + b\n"
        "\n"
        "    def mul(self, a, b):\n"
        "        return a * b\n"
    )
    out = skeletonize(src)
    assert "class Adder:" in out
    assert "def add(self, a, b):" in out
    assert "def mul(self, a, b):" in out
    assert "return" not in out


def test_skeletonize_is_idempotent_on_already_skeletonized_source():
    src = "def f():\n    pass\n"
    # First pass removes `pass` (a body), leaving the signature.
    once = skeletonize(src)
    twice = skeletonize(once)
    assert once == twice
