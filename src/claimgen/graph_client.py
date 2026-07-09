"""Read-only wrapper around pycodegraph's CodeGraph.

The generator uses three things from pycodegraph: resolve a target symbol
(``search``), get graph-first structural context (``explore`` — line-numbered
source the LLM cites), and read real source lines to verify those citations
(``LocalFileProvider``; pycodegraph exposes no span reader, so we slice here).
"""

from __future__ import annotations

from pycodegraph import CodeGraph
from pycodegraph.fs import LocalFileProvider
from pycodegraph.types import Node


class TargetNotFoundError(RuntimeError):
    pass


class GraphClient:
    """Thin facade over CodeGraph for claim generation (read-only)."""

    def __init__(self, cg: CodeGraph) -> None:
        self._cg = cg
        self._files = LocalFileProvider(cg.project_root)

    @classmethod
    def open(cls, repo_root: str) -> "GraphClient":
        return cls(CodeGraph.open(repo_root))

    def close(self) -> None:
        self._cg.close()

    @property
    def project_root(self) -> str:
        return self._cg.project_root

    def resolve_target(self, name: str) -> Node:
        results = self._cg.search(name, limit=20)
        if not results:
            raise TargetNotFoundError(
                f"No symbol matching {name!r} in {self._cg.project_root}"
            )

        def score(n: Node) -> int:
            if n.qualified_name == name or n.name == name:
                return 3
            if n.qualified_name.endswith(name) or n.name == name.split(".")[-1]:
                return 2
            return 1

        return max(results, key=score)

    def explore(self, name: str) -> str:
        return self._cg.explore(name)

    def read_span(self, file_path: str, start_line: int, end_line: int) -> str | None:
        """Return the real source text for a span, or None if it doesn't resolve."""
        content = self._files.read_file(file_path)
        if content is None:
            return None
        lines = content.split("\n")
        if start_line < 1 or end_line < start_line or end_line > len(lines):
            return None
        return "\n".join(lines[start_line - 1 : end_line])
