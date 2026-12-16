"""Terminal entry point."""

from importlib.metadata import version as installed_version

import typer
from rich.console import Console

from .doctor import diagnostics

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
    console.print("Local checks passed. SQS operations remain untested.")
