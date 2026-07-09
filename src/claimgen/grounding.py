"""Verify LLM-cited grounding spans against real source (risk-1 defense).

The LLM cites line numbers from the explore() context; this module confirms each
cited span actually resolves to real, non-empty source. Spans that don't resolve
(invented files / out-of-range lines) are dropped. A claim left with no surviving
span is downgraded to a hypothesis rather than emitted as a confident fact.

Deeper semantic support-checking (does the span text actually *prove* the claim?)
is intentionally deferred — this is the anti-hallucination floor for the tracer.
"""

from __future__ import annotations

from typing import Callable

from .schema import Claim, PromotionClass

# Returns the source text for (file_path, start, end), or None if unresolvable.
SpanReader = Callable[[str, int, int], "str | None"]


def verify_claim(claim: Claim, read_span: SpanReader) -> Claim:
    """Drop grounding spans that don't resolve; downgrade empty claims to hypothesis."""
    surviving = []
    for g in claim.groundings:
        text = read_span(g.file_path, g.start_line, g.end_line)
        if text is not None and text.strip():
            surviving.append(g)
    claim.groundings = surviving
    claim.promotion_class = (
        PromotionClass.SOFT_VALIDATED
        if surviving
        else PromotionClass.HYPOTHESIS
    )
    return claim
