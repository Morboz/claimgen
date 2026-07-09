"""Adapt a generated ClaimSet to pycodegraph's SummaryClaim store shape (#94).

claimgen emits a JSON envelope (``ClaimSet``) for human/audit readability; the
pycodegraph claim store (ADR-0004, issue #94) wants flat ``SummaryClaim``
objects grounded through ``ClaimGrounding`` line-range spans. This module is the
single seam between the two. It is a pure, **read-only view** — it does not call
``CodeGraph.load_claims``. Writing into the store is pycodegraph #94's caller's
job (out of scope for this generator); claimgen only guarantees its claims are
*load-ready*.

Dropped on adaptation (no destination in the store schema):
- ``promotion_class`` — regenerable generation-side provenance; the
  ``summary_claims`` table has no such column. Accepted in the scope-boundary
  decision (#3).
- the envelope (``target`` / ``generated_at_commit`` / ``generator``).

Mapped: ``ClaimType`` / ``GroundingRelation`` enums -> their string ``.value``
(the store's ``claim_type`` / ``relation`` are open ``str``; claimgen's
vocabulary is a valid subset). ``id`` is intentionally NOT generated here —
pycodegraph assigns ``uuid4().hex`` on load (``pycodegraph/claims/store.py``).
"""

from __future__ import annotations

from pycodegraph.types import ClaimGrounding, SummaryClaim

from .schema import ClaimSet


def to_summary_claims(claimset: ClaimSet) -> list[SummaryClaim]:
    """Project a ClaimSet into store-load-ready pycodegraph SummaryClaims.

    Pure read-only view: no ``id`` (store-assigned), no ``promotion_class`` (no
    store column), no envelope. Groundings map 1:1; enum fields serialize to
    their string values.
    """
    return [
        SummaryClaim(
            claim_type=claim.claim_type.value,
            claim_text=claim.claim_text,
            groundings=[
                ClaimGrounding(
                    file_path=g.file_path,
                    start_line=g.start_line,
                    end_line=g.end_line,
                    relation=g.relation.value,
                )
                for g in claim.groundings
            ],
        )
        for claim in claimset.claims
    ]
