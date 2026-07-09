"""Light prompt-regression harness (wayfinder #5).

Makes prompt changes OBSERVABLE **without a gold correctness metric** — graded
eval is out of scope (= effect validation). Two operations:

- :func:`report` — structured, assertable properties of one run (claim_count,
  type distribution, grounding total, soft_validated/hypothesis, sorted
  ``claim_text`` list).
- :func:`diff_claimsets` — a readable delta between two runs (typically the same
  target under two prompt versions): ``claim_text`` added/removed, count and
  type-distribution deltas.

No gold text, no score: the human eyeballs the diff. CLI::

    python -m claimgen.eval report claims.json
    python -m claimgen.eval diff a.json b.json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from .schema import ClaimSet


def report(claimset: ClaimSet) -> dict:
    """Structured, assertable properties of one ClaimSet (no gold text)."""
    claims = claimset.claims
    return {
        "target": claimset.target.qualified_name,
        "prompt_version": claimset.generator.prompt_version,
        "model": claimset.generator.model,
        "claim_count": len(claims),
        "type_distribution": dict(Counter(c.claim_type.value for c in claims)),
        "grounding_total": sum(len(c.groundings) for c in claims),
        "soft_validated": sum(
            1 for c in claims if c.promotion_class.value == "soft_validated"
        ),
        "hypothesis": sum(
            1 for c in claims if c.promotion_class.value == "hypothesis"
        ),
        "claim_texts": sorted(c.claim_text.strip() for c in claims),
    }


def diff_claimsets(a: ClaimSet, b: ClaimSet) -> dict:
    """Readable delta between two runs (e.g. prompt v1 vs v2 on one target)."""
    ra, rb = report(a), report(b)
    sa, sb = set(ra["claim_texts"]), set(rb["claim_texts"])
    return {
        "target": ra["target"],
        "a_prompt_version": ra["prompt_version"],
        "b_prompt_version": rb["prompt_version"],
        "claim_count": {
            "a": ra["claim_count"],
            "b": rb["claim_count"],
            "delta": rb["claim_count"] - ra["claim_count"],
        },
        "added_texts": sorted(sb - sa),
        "removed_texts": sorted(sa - sb),
        "common_texts": len(sa & sb),
        "type_distribution": {"a": ra["type_distribution"], "b": rb["type_distribution"]},
        "soft_validated": {"a": ra["soft_validated"], "b": rb["soft_validated"]},
        "grounding_total": {"a": ra["grounding_total"], "b": rb["grounding_total"]},
    }


def render_diff_markdown(d: dict) -> str:
    """Human-readable markdown diff for eyeballing (the 'no-score' judgment)."""
    a, b = d["a_prompt_version"], d["b_prompt_version"]
    cc = d["claim_count"]
    lines = [
        f"# Prompt diff — {d['target']}  ({a} → {b})",
        "",
        f"- claims: **{cc['a']} → {cc['b']}** (Δ {cc['delta']:+d})",
        f"- soft_validated: {d['soft_validated']['a']} → {d['soft_validated']['b']}",
        f"- groundings: {d['grounding_total']['a']} → {d['grounding_total']['b']}",
        f"- type distribution: {d['type_distribution']['a']} → {d['type_distribution']['b']}",
        f"- claim_text overlap: **{d['common_texts']}** exact (LLM rephrasing ⇒ expect ~0; "
        "judge by behavior coverage, not string equality)",
        "",
        f"## Added in {b} ({len(d['added_texts'])})",
        *[f"- {t}" for t in d["added_texts"]],
        "",
        f"## Removed in {b} ({len(d['removed_texts'])})",
        *[f"- {t}" for t in d["removed_texts"]],
        "",
    ]
    return "\n".join(lines)


def _load(path: str) -> ClaimSet:
    return ClaimSet.model_validate_json(Path(path).read_text())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="claimgen.eval", description="Light prompt-regression harness"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    pr = sub.add_parser("report", help="structured report for one claims JSON")
    pr.add_argument("claims")
    pd = sub.add_parser("diff", help="markdown diff between two claims JSONs")
    pd.add_argument("a")
    pd.add_argument("b")
    args = parser.parse_args(argv)

    if args.cmd == "report":
        print(json.dumps(report(_load(args.claims)), indent=2))
    else:
        print(render_diff_markdown(diff_claimsets(_load(args.a), _load(args.b))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
