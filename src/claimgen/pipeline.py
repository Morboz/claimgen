"""End-to-end claim generation orchestration.

Kept separate from the CLI so it is testable with an injected (fake) generator
and a real pycodegraph-indexed fixture, with no live LLM call.
"""

from __future__ import annotations

import subprocess
from typing import Protocol

from .graph_client import GraphClient
from .grounding import verify_claim
from .schema import Claim, ClaimSet, GeneratorInfo, Target


class Generator(Protocol):
    def generate(self, qualified_name: str, explore_context: str) -> list[Claim]: ...


def generate_claimset(
    repo_root: str,
    target: str,
    generator: Generator,
    model: str,
    prompt_version: str,
) -> ClaimSet:
    gc = GraphClient.open(repo_root)
    try:
        node = gc.resolve_target(target)
        context = gc.explore(target)
        raw_claims = generator.generate(node.qualified_name, context)
        claims = [verify_claim(c, gc.read_span) for c in raw_claims]
        return ClaimSet(
            target=Target(
                node_id=node.id,
                qualified_name=node.qualified_name,
                file_path=node.file_path,
            ),
            generated_at_commit=_git_head(repo_root),
            generator=GeneratorInfo(model=model, prompt_version=prompt_version),
            claims=claims,
        )
    finally:
        gc.close()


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
