"""claimgen — external Summary Claim generator for pycodegraph (ADR-0004).

Reads a pycodegraph index, asks an OpenAI-compatible LLM to emit grounded
Summary Claims about a single target symbol, verifies each cited grounding span
against real source, and writes the result as JSON. Claim generation is kept
out of pycodegraph itself (per ADR-0004); this project only *consumes*
pycodegraph's public read API.
"""

__version__ = "0.1.0"
