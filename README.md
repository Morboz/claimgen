# claimgen

External **Summary Claim generator** for [pycodegraph], per ADR-0004. Claim
generation is kept **outside** pycodegraph (which stays a deterministic,
LLM-free store/retriever). This project only *consumes* pycodegraph's public
read API and emits claims as JSON in the ADR-0004 shape.

The first iteration is a **single-target tracer**: given one already-indexed
repo and one target symbol, it produces grounded claims for just that target —
proving the graph-first → claim → grounded-span loop end-to-end.

## How it works

1. Opens a pycodegraph index of the target repo (`CodeGraph.open`).
2. Resolves the target symbol (`cg.search`).
3. Pulls **graph-first structural context** — verbatim, line-numbered source
   plus call-flow / relationships / blast radius — via `cg.explore(target)`.
4. Asks an **OpenAI-compatible LLM** to emit atomic, typed claims, each citing
   grounding spans by exact line number from that context.
5. **Verifies** every cited span against real source (via pycodegraph's
   `LocalFileProvider`); spans that don't resolve (invented files / out-of-range
   lines) are dropped, and a claim left with no surviving span is downgraded to
   a **hypothesis** rather than emitted as a confident fact.
6. Writes the result as JSON, stamped with the repo's `git HEAD` (cheap
   version-drift marker).

## Preconditions

The target repo must **already be pycodegraph-indexed** (a `.codegraph/`
directory present). claimgen does not index — that is pycodegraph's job.

```bash
# in the target repo:
cd /path/to/target-repo
python -c "from pycodegraph import CodeGraph; cg = CodeGraph.init('.'); cg.index_all(); cg.close()"
```

## Setup

```bash
cd claimgen
uv sync                       # installs claimgen + editable ../pycodegraph
```

## Configure the LLM (OpenAI-compatible)

claimgen talks to any OpenAI-compatible endpoint (OpenAI, ZhipuAI/GLM compat,
OpenRouter, local vLLM). Set:

```bash
export CLAIMGEN_LLM_BASE_URL=https://api.example.com/v1
export CLAIMGEN_LLM_API_KEY=sk-...
export CLAIMGEN_LLM_MODEL=gpt-4o-mini     # or glm-4.6, etc.
# (falls back to OPENAI_BASE_URL / OPENAI_API_KEY if the CLAIMGEN_ vars are unset)
```

## Usage

```bash
uv run claimgen generate \
  --repo /path/to/target-repo \
  --target Request.open \
  --out claims.json
```

## Output shape

```json
{
  "target": { "node_id": "...", "qualified_name": "...", "file_path": "..." },
  "generated_at_commit": "<git HEAD>",
  "generator": { "model": "...", "prompt_version": "v1" },
  "claims": [
    {
      "claim_type": "behavior_contract",
      "claim_text": "decompress=False preserves the raw compressed payload.",
      "promotion_class": "soft_validated",
      "groundings": [
        { "file_path": "...", "start_line": 142, "end_line": 158, "relation": "evidence" }
      ]
    }
  ]
}
```

`claim_type` ∈ {behavior_contract, interface_surface, feature_concept,
architecture_component, task_shape_hint}. `relation` ∈ {subject, evidence}.
`promotion_class` is `soft_validated` (≥1 verified span) or `hypothesis` (none).

## Tests

```bash
uv run pytest
```

Unit tests cover schema validation, grounding verification, LLM-JSON parsing,
and config — all offline. The pipeline test uses a real pycodegraph-indexed
fixture with the LLM mocked out, so it is deterministic.

## Out of scope (per ADR-0004 / the smoke-test stance)

- Batch / file / module / community-driven generation (tracer is single-target).
- Writing to the pycodegraph claim store (JSON only until #94 lands).
- Claim regeneration, dedup, idempotency, and a promotion state machine beyond
  the soft_validated/hypothesis tag emitted here.
- Effect validation of generated claims.
