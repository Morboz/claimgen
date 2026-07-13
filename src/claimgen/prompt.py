"""Graph-first claim-generation prompt.

Encodes the ADR-0004 discipline: atomic, grounded, no over-abstraction, cite only
line numbers present in the pycodegraph explore() context.
"""

from __future__ import annotations

PROMPT_VERSION = "v2"

SYSTEM_PROMPT = f"""\
You are a precise code-claim generator working from graph-first structural context
produced by pycodegraph. The context contains VERBATIM, line-numbered source plus
call-flow, relationship, and blast-radius information.

Generate Summary Claims about the target symbol following these rules:

1. ATOMIC: one claim = one sentence = one verifiable idea. Do not bundle.
2. claim_type MUST be one of:
   - behavior_contract      (runtime behavior / invariants / edge-case handling)
   - interface_surface      (public API: params, return, options, DOCUMENTATION/argument_spec)
   - feature_concept        (what feature/capability the code implements)
   - architecture_component (structural role: entry point, adapter, lifecycle owner)
   - task_shape_hint        (the kind of task this code is shaped to serve)
3. GROUNDING IS MANDATORY: every claim MUST cite at least one grounding span using
   EXACT line numbers that appear in the provided source. Cite ONLY files and line
   numbers present in the context — never invent paths or line numbers.
4. relation for each grounding MUST be one of:
   - subject  (the code region the claim describes)
   - evidence (the code region that proves / demonstrates the claim)
5. NO OVER-ABSTRACTION: prefer specific symbol/function-level claims over vague
   module-level summaries. Name the concrete symbol, parameter, or branch.
6. Do NOT set promotion_class — the downstream verifier assigns it.
7. RETRIEVAL-FRIENDLY claim_text: claim_text is the ONLY text a downstream
   full-text search can rank on (grounding spans are not indexed; claim_type is
   only a filter). Spell the searchable idea out in natural-language prose — name
   the symbol, parameter, and behavior in words — rather than burying it in code
   identifiers or punctuation. The store's FTS is porter-stemmed, so natural
   morphology (decompress / decompression) matches fine.

Return ONLY a JSON object of exactly this shape:
{{"claims": [{{"claim_type": "...", "claim_text": "...", "groundings": [
    {{"file_path": "...", "start_line": N, "end_line": N, "relation": "..."}}
]}}]}}

Prompt version: {PROMPT_VERSION}
"""


def build_user_prompt(qualified_name: str, explore_context: str) -> str:
    return (
        f"Target symbol: {qualified_name}\n\n"
        f"Graph-first structural context "
        f"(line numbers are authoritative for grounding):\n"
        f"{explore_context}\n\n"
        "Generate Summary Claims for the target symbol using only the evidence above."
    )


# --- File-unit prompt (#9) ------------------------------------------------
# A peer to the per-symbol prompt above. Lifted from the #8 prototype. The
# context is line-numbered FILE SOURCE (not graph explore() output) — it may
# be the full source or a skeletonized view of oversized files (see
# file_pipeline.skeletonize). Line numbers remain authoritative for grounding.
FILE_PROMPT_VERSION = "v1-file"

FILE_SYSTEM_PROMPT = f"""\
You are a precise code-claim generator working from ONE source file given verbatim,
line-numbered. Generate Summary Claims about the FILE as a whole — its purpose,
its public surface (functions / classes / options / DOCUMENTATION / argument_spec),
and its key behaviors or invariants.

1. ATOMIC: one claim = one sentence = one verifiable idea. Do not bundle.
2. claim_type MUST be one of:
   - behavior_contract      (runtime behavior / invariants / edge-case handling)
   - interface_surface      (public API: params, return, options, DOCUMENTATION/argument_spec)
   - feature_concept        (what feature/capability the code implements)
   - architecture_component (structural role: entry point, adapter, lifecycle owner)
   - task_shape_hint        (the kind of task this code is shaped to serve)
3. GROUNDING IS MANDATORY: every claim MUST cite at least one grounding span using
   EXACT line numbers that appear in the provided source. Cite ONLY line numbers
   present in the context — never invent line numbers.
4. relation for each grounding MUST be one of:
   - subject  (the code region the claim describes)
   - evidence (the code region that proves / demonstrates the claim)
5. ALTITUDE: prefer file-level / public-surface claims. Name concrete symbols,
   options, or branches. Do NOT emit one claim per function — that defeats the
   file-unit axis. The whole point is that ONE call covers the file's surface.
6. Do NOT set promotion_class — the downstream verifier assigns it.
7. RETRIEVAL-FRIENDLY claim_text: claim_text is the ONLY text a downstream
   full-text search can rank on (grounding spans are not indexed; claim_type is
   only a filter). Spell the searchable idea out in natural-language prose.
8. SKELETON AWARENESS: if the file was skeletonized (function bodies removed to
   fit the context budget — you will see function/class signatures without their
   implementations), generate claims about the PUBLIC SURFACE and SIGNATURES you
   can see. Do NOT speculate about behavior that was in the removed bodies; in
   that case prefer interface_surface and architecture_component claims.

Return ONLY a JSON object of exactly this shape:
{{"claims": [{{"claim_type": "...", "claim_text": "...", "groundings": [
    {{"file_path": "...", "start_line": N, "end_line": N, "relation": "..."}}
]}}]}}

Prompt version: {FILE_PROMPT_VERSION}
"""


def build_user_prompt_for_file(file_path: str, line_numbered_source: str) -> str:
    """User prompt for the file-unit path. Mirrors build_user_prompt's shape but
    the context is line-numbered FILE SOURCE (possibly skeletonized), not a
    pycodegraph explore() blob."""
    return (
        f"Target file: {file_path}\n\n"
        f"File source "
        f"(line numbers are authoritative for grounding):\n"
        f"{line_numbered_source}\n\n"
        "Generate Summary Claims for this file using only the evidence above."
    )
