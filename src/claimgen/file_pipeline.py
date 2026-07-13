"""File-unit claim generation (#9).

The file-axis peer to :mod:`claimgen.pipeline`. One LLM call per file, fed
line-numbered file source (possibly skeletonized to fit the context budget for
oversized files — the ~2% case #8 found). Grounding is verified against real
source exactly as the per-symbol path does, so a ClaimSet produced here is
store-load-ready via :mod:`claimgen.store_io` (the #4 adapter).
"""

from __future__ import annotations

import ast
import subprocess
from typing import Protocol

from pycodegraph.fs import LocalFileProvider

from .grounding import verify_claim
from .schema import Claim, ClaimSet, GeneratorInfo, Target

# Above this many chars the source is skeletonized (function bodies removed)
# before being fed to the LLM. #8 found 98% of ansible lib/ fits without it;
# the tail (user.py 115K, basic.py 86K, ...) needs this fallback. Picked to
# leave headroom under a ~100K-char single-call budget.
SKELETONIZE_THRESHOLD = 100_000


class FileGenerator(Protocol):
    """Generates claims for one file. Mirrors pipeline.Generator but the call
    signature takes (file_path, line_numbered_source) instead of
    (qualified_name, explore_context)."""

    def generate(self, file_path: str, line_numbered_source: str) -> list[Claim]: ...


def generate_claimset_for_file(
    repo_root: str,
    file_path: str,
    generator: FileGenerator,
    model: str,
    prompt_version: str,
) -> ClaimSet:
    """Generate grounded Summary Claims for one file (file-unit axis, #9)."""
    provider = LocalFileProvider(repo_root)
    src = provider.read_file(file_path)
    if src is None:
        raise FileNotFoundError(f"file not found in repo: {file_path}")

    if len(src) > SKELETONIZE_THRESHOLD:
        src = skeletonize(src)

    line_numbered = _line_number(src)
    raw_claims = generator.generate(file_path, line_numbered)

    def read_span(f: str, s: int, e: int) -> str | None:
        content = provider.read_file(f)
        if content is None:
            return None
        lines = content.split("\n")
        if s < 1 or e < s or e > len(lines):
            return None
        return "\n".join(lines[s - 1 : e])

    claims = [verify_claim(c, read_span) for c in raw_claims]
    return ClaimSet(
        target=Target(
            node_id="",  # no Node — file-unit (ADR-0004: claims aren't Nodes)
            qualified_name=file_path,  # file path stands in for qn in the envelope
            file_path=file_path,
        ),
        generated_at_commit=_git_head(repo_root),
        generator=GeneratorInfo(model=model, prompt_version=prompt_version),
        claims=claims,
    )


def skeletonize(source: str) -> str:
    """Strip function/method bodies, keep signatures and module-level lines.

    Removes the body of every ``def`` / ``async def`` (and inside classes too),
    preserving **every newline** so line numbers in the skeletonized source stay
    identical to the original — the LLM cites from these line numbers, and
    :func:`grounding.verify_claim` checks them against the real (un-skeletonized)
    source on disk. Bodies become blank lines; signatures, class headers,
    docstrings at module level, imports, and assignments are left alone.

    Idempotent: skeletonizing an already-skeletonized source is a no-op.
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return source  # let the LLM see the raw source; better than crashing

    # Line ranges to blank (1-indexed, inclusive). Each is the body of some
    # function — every line from the first body line through the last line the
    # function's body occupies, dedented or otherwise.
    blank_ranges: list[tuple[int, int]] = []
    for node in _walk_function_defs(tree):
        body_start = node.body[0].lineno
        # The function ends at node.end_lineno; decorators and the signature
        # line itself are above body_start and stay intact.
        blank_ranges.append((body_start, node.end_lineno or body_start))

    lines = source.split("\n")
    for start, end in blank_ranges:
        for i in range(start, end + 1):
            if 1 <= i <= len(lines):
                lines[i - 1] = ""
    return "\n".join(lines)


def _walk_function_defs(tree: ast.AST):
    """Yield every FunctionDef / AsyncFunctionDef (top-level or inside classes).

    Nested defs inside a body are still yielded by ast.walk — that's fine; their
    body lines are a subset of the outer function's body lines and blanking
    overlap is idempotent.
    """
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield node


def _line_number(source: str) -> str:
    """Format source with ``N| `` prefixes, 1-indexed."""
    return "\n".join(f"{i+1}| {ln}" for i, ln in enumerate(source.split("\n")))


def _git_head(repo_root: str) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", repo_root, "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    return out.stdout.strip() or None
