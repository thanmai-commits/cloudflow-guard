"""Terminal entry point."""

from importlib.metadata import version as installed_version
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from .config import ScenarioError, load_scenario
from .doctor import diagnostics
from .reporters import run_and_report

app = typer.Typer(
    help="Local cloud application reliability checks.", add_completion=False
)


@app.command()
def version() -> None:
    """Print the installed CloudFlow Guard version."""
    typer.echo(f"CloudFlow Guard {installed_version('cloudflow-guard')}")


@app.command()
def doctor() -> None:
    """Check local tools and Floci health without creating resources."""
    console = Console()
    checks = diagnostics()
    for label, (ok, detail) in checks.items():
        console.print(f"{'OK' if ok else 'FAIL'}  {label}  {detail}", markup=False)
    if not all(ok for ok, _ in checks.values()):
        console.print("Local checks incomplete. Review failed checks above.")
        raise typer.Exit(2)
    console.print("Local checks passed. SQS ListQueues succeeded.")


@app.command()
def validate(scenario: Path) -> None:
    """Check a local scenario without contacting Docker or SQS."""
    try:
        parsed = load_scenario(scenario)
    except ScenarioError as exc:
        typer.echo(f"Invalid scenario: {exc}", err=True)
        raise typer.Exit(2) from exc
    typer.echo(f"Valid scenario: {parsed.name} (v{parsed.version})")


@app.command()
def run(
    scenario: Path,
    worker: Annotated[
        Path,
        typer.Option(
            help="Explicit trusted Python adapter (.py). Runs with your permissions."
        ),
    ],
    report_dir: Annotated[
        Path, typer.Option(help="Output root for per-run JSON and JUnit files.")
    ] = Path("reports"),
) -> None:
    """Inject a local scenario, verify payments and write reports."""
    try:
        parsed = load_scenario(scenario)
        code = run_and_report(parsed, worker, report_dir)
    except ScenarioError as exc:
        typer.echo(f"Invalid scenario: {exc}", err=True)
        code = 2
    except KeyboardInterrupt:
        typer.echo("Interrupted. Check for incomplete reports.", err=True)
        code = 2
    except (OSError, ValueError):
        typer.echo(
            "Reporting error. Check --report-dir permissions, symlinks and traversal. Discard incomplete artifacts.",
            err=True,
        )
        code = 2
    raise typer.Exit(code)
