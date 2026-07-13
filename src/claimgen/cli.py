"""Typer CLI for claimgen."""

from __future__ import annotations

from pathlib import Path

import typer

from .config import ConfigError, LLMConfig
from .file_pipeline import generate_claimset_for_file
from .graph_client import TargetNotFoundError
from .llm import ClaimGenerator, LLMError
from .pipeline import generate_claimset
from .prompt import FILE_PROMPT_VERSION, PROMPT_VERSION

app = typer.Typer(add_completion=False, help="Generate Summary Claims from a pycodegraph index.")


@app.callback()
def _callback() -> None:
    """claimgen — external Summary Claim generator for pycodegraph (ADR-0004)."""
    # Forces subcommand mode so `claimgen generate ...` stays stable as more
    # commands are added in later iterations.


@app.command()
def generate(
    repo: str = typer.Option(..., help="Path to an already pycodegraph-indexed repo."),
    target: str = typer.Option(..., help="Target symbol name (e.g. 'Request.open')."),
    out: str = typer.Option("claims.json", help="Output JSON path."),
) -> None:
    """Generate grounded Summary Claims for a single target symbol."""
    try:
        config = LLMConfig.from_env()
    except ConfigError as exc:
        typer.echo(f"config error: {exc}", err=True)
        raise typer.Exit(code=2) from exc

    generator = ClaimGenerator(config)
    try:
        claimset = generate_claimset(
            repo_root=repo,
            target=target,
            generator=generator,
            model=config.model,
            prompt_version=PROMPT_VERSION,
        )
    except TargetNotFoundError as exc:
        typer.echo(f"target not found: {exc}\n(is the repo indexed?)", err=True)
        raise typer.Exit(code=1) from exc
    except LLMError as exc:
        typer.echo(f"llm error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    Path(out).write_text(claimset.model_dump_json(indent=2))
    n_soft = sum(
        1 for c in claimset.claims if c.promotion_class.value == "soft_validated"
    )
    n_hyp = len(claimset.claims) - n_soft
    typer.echo(
        f"wrote {len(claimset.claims)} claims to {out} "
        f"({n_soft} soft_validated, {n_hyp} hypothesis)"
    )


@app.command("generate-file")
def generate_file(
    repo: str = typer.Option(..., help="Path to a pycodegraph-indexed repo."),
    file: str = typer.Option(..., help="Repo-relative path to one source file."),
    out: str = typer.Option("claims.json", help="Output JSON path."),
) -> None:
    """Generate grounded Summary Claims for one file (file-unit axis, #9)."""
    try:
        config = LLMConfig.from_env()
    except ConfigError as exc:
        typer.echo(f"config error: {exc}", err=True)
        raise typer.Exit(code=2) from exc

    generator = ClaimGenerator(config)
    try:
        claimset = generate_claimset_for_file(
            repo_root=repo,
            file_path=file,
            generator=generator,
            model=config.model,
            prompt_version=FILE_PROMPT_VERSION,
        )
    except FileNotFoundError as exc:
        typer.echo(f"file not found: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    except LLMError as exc:
        typer.echo(f"llm error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    Path(out).write_text(claimset.model_dump_json(indent=2))
    n_soft = sum(
        1 for c in claimset.claims if c.promotion_class.value == "soft_validated"
    )
    n_hyp = len(claimset.claims) - n_soft
    typer.echo(
        f"wrote {len(claimset.claims)} claims to {out} "
        f"({n_soft} soft_validated, {n_hyp} hypothesis)"
    )


def main() -> None:
    app()
