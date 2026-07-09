"""One-shot: build a pycodegraph index for the ansible repo.

Run from the claimgen venv. Idempotent-ish: if .codegraph already exists, it
errors (CodeGraph.init guard); delete .codegraph/ first to rebuild.
"""
from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path

from pycodegraph import CodeGraph

REPO = "/Users/xx/software/wanggen/ansible-code-and-docs/ansible"


def main() -> int:
    # Clear any half-built index so CodeGraph.init's existence guard passes.
    cg_dir = Path(REPO) / ".codegraph"
    if cg_dir.exists():
        print(f"[clean] removing existing {cg_dir}", flush=True)
        shutil.rmtree(cg_dir)

    t0 = time.time()
    cg = CodeGraph.init(REPO)
    print(f"[init] .codegraph/ created in {time.time() - t0:.1f}s", flush=True)

    last = {"phase": None, "n": 0}

    # The orchestrator calls on_progress with 2-4 positional args depending on
    # the phase; normalize here.
    def on_progress(*args):  # noqa: ANN002
        phase = args[0] if isinstance(args[0], str) else "work"
        current = args[1] if len(args) >= 2 else 0
        total = args[2] if len(args) >= 3 else 0
        current_file = args[3] if len(args) >= 4 else ""
        if phase != last["phase"]:
            last["phase"] = phase
            last["n"] = 0
            print(f"[{phase}] total={total}", flush=True)
        if current - last["n"] >= 200 or (total and current == total):
            last["n"] = current
            print(f"[{phase}] {current}/{total}  {current_file}", flush=True)

    t1 = time.time()
    result = cg.index_all(on_progress=on_progress)
    dt = time.time() - t1
    print(
        f"[index_all] done in {dt:.1f}s  success={result.success} "
        f"files_indexed={getattr(result, 'files_indexed', '?')} "
        f"nodes={getattr(result, 'nodes_created', '?')} "
        f"edges={getattr(result, 'edges_created', '?')} "
        f"refs_resolved={getattr(result, 'refs_resolved', '?')} "
        f"refs_unresolved={getattr(result, 'refs_unresolved', '?')}",
        flush=True,
    )
    if getattr(result, "errors", None):
        print(f"[index_all] {len(result.errors)} extraction issues (first 5):", flush=True)
        for e in result.errors[:5]:
            print(f"  - {e}", flush=True)
    cg.close()
    print(f"[done] total wall {time.time() - t0:.1f}s", flush=True)
    return 0 if result.success else 1


if __name__ == "__main__":
    sys.exit(main())
