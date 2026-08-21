import os
import subprocess
import sys

import typer

from rich.console import Console
from rich.panel import Panel

from rscwordforge.core.generator import (
    DEFAULT_SAFE_LIMIT_BYTES,
    estimate_combinations,
    estimate_size_bytes,
    generate_wordlist,
    human_size,
)

from rscwordforge.core.charsets import (
    get_preset,
)

from rscwordforge.core.pattern import (
    analyze_pattern,
    generate_pattern_wordlist,
)


app = typer.Typer(
    help="RSC WordForge - Advanced Wordlist Generator"
)

console = Console()


@app.command()
def start():
    """Launch the RSC WordForge graphical interface."""

    try:
        env = os.environ.copy()

        if getattr(sys, "frozen", False):
            command = [
                sys.executable,
                "__rsc_wordforge_gui__",
            ]
        else:
            command = [
                sys.executable,
                "-m",
                "rscwordforge.gui.main",
            ]

        subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            env=env,
        )

        console.print(
            "[green]RSC WordForge iniciado en segundo plano.[/green]"
        )

    except Exception as exc:
        console.print(
            f"[red]Error al iniciar RSC WordForge:[/red] {exc}"
        )
        raise typer.Exit(code=1)


@app.command()
def version():
    """Show RSC WordForge version."""

    console.print(
        Panel.fit(
            "[bold]RSC WordForge[/bold]\n"
            "Version: 0.1.0\n"
            "Advanced Wordlist Generator\n"
            "Routing • Switching • Cyber\n"
            "Desarrollado por: Eddy Infante M",
            title="RSC",
        )
    )


@app.command()
def status():
    """Show currently available modules."""

    console.print(
        "[bold]RSC WordForge Status[/bold]"
    )

    console.print()

    console.print(
        "Combination engine   : [green]Available[/green]"
    )

    console.print(
        "Pattern engine       : [green]Available[/green]"
    )

    console.print(
        "Charset presets      : [green]Available[/green]"
    )

    console.print(
        "Size estimator       : [green]Available[/green]"
    )

    console.print(
        "Safety limit         : [green]Available[/green]"
    )

    console.print(
        "GUI                  : [green]Available[/green]"
    )

    console.print()

    console.print(
        "Desarrollado por Eddy Infante M"
    )


def resolve_charset(
    charset: str | None,
    preset: str | None,
) -> str:

    if charset and preset:
        raise ValueError(
            "Utilice --charset o --preset, no ambos."
        )

    if not charset and not preset:
        raise ValueError(
            "Debe especificar --charset o --preset."
        )

    if preset:
        return get_preset(
            preset
        )

    assert charset is not None

    return charset


@app.command()
def estimate(
    minimum: int = typer.Option(
        ...,
        "--min",
        help="Minimum word length.",
    ),
    maximum: int = typer.Option(
        ...,
        "--max",
        help="Maximum word length.",
    ),
    charset: str | None = typer.Option(
        None,
        "--charset",
        help="Characters used to generate combinations.",
    ),
    preset: str | None = typer.Option(
        None,
        "--preset",
        help="Charset preset: digits, lowercase, uppercase, alpha, alnum or symbols.",
    ),
):
    """Estimate combinations and output size."""

    try:
        resolved_charset = resolve_charset(
            charset,
            preset,
        )

        combinations = estimate_combinations(
            minimum,
            maximum,
            resolved_charset,
        )

        estimated_bytes = estimate_size_bytes(
            minimum,
            maximum,
            resolved_charset,
        )

    except ValueError as exc:
        console.print(
            f"[red]Error:[/red] {exc}"
        )
        raise typer.Exit(code=1)

    source = (
        f"preset:{preset}"
        if preset
        else "custom charset"
    )

    console.print(
        Panel.fit(
            "[bold]RSC WordForge - Estimate[/bold]\n\n"
            f"Minimum length : {minimum}\n"
            f"Maximum length : {maximum}\n"
            f"Source         : {source}\n"
            f"Charset size   : {len(resolved_charset)}\n"
            f"Combinations   : {combinations:,}\n"
            f"Estimated size : {human_size(estimated_bytes)}",
            title="WordForge",
        )
    )


@app.command()
def generate(
    minimum: int = typer.Option(
        ...,
        "--min",
        help="Minimum word length.",
    ),
    maximum: int = typer.Option(
        ...,
        "--max",
        help="Maximum word length.",
    ),
    charset: str | None = typer.Option(
        None,
        "--charset",
        help="Characters used to generate combinations.",
    ),
    preset: str | None = typer.Option(
        None,
        "--preset",
        help="Charset preset: digits, lowercase, uppercase, alpha, alnum or symbols.",
    ),
    output: str = typer.Option(
        ...,
        "--output",
        "-o",
        help="Output wordlist file.",
    ),
    force: bool = typer.Option(
        False,
        "--force",
        help="Allow generation above the default safety limit.",
    ),
):
    """Generate a wordlist using a charset or preset."""

    try:
        resolved_charset = resolve_charset(
            charset,
            preset,
        )

        combinations = estimate_combinations(
            minimum,
            maximum,
            resolved_charset,
        )

        estimated_bytes = estimate_size_bytes(
            minimum,
            maximum,
            resolved_charset,
        )

    except ValueError as exc:
        console.print(
            f"[red]Error:[/red] {exc}"
        )
        raise typer.Exit(code=1)

    source = (
        f"preset:{preset}"
        if preset
        else "custom charset"
    )

    console.print()

    console.print(
        Panel.fit(
            "[bold]RSC WordForge - Generation Plan[/bold]\n\n"
            f"Minimum length : {minimum}\n"
            f"Maximum length : {maximum}\n"
            f"Source         : {source}\n"
            f"Charset size   : {len(resolved_charset)}\n"
            f"Combinations   : {combinations:,}\n"
            f"Estimated size : {human_size(estimated_bytes)}\n"
            f"Output         : {output}",
            title="WordForge",
        )
    )

    if (
        estimated_bytes > DEFAULT_SAFE_LIMIT_BYTES
        and not force
    ):
        console.print()

        console.print(
            "[yellow]Generación bloqueada por seguridad.[/yellow]"
        )

        console.print(
            "La wordlist supera el límite preventivo de "
            f"{human_size(DEFAULT_SAFE_LIMIT_BYTES)}."
        )

        console.print(
            "Revise primero el tamaño o utilice "
            "[bold]--force[/bold] si realmente desea continuar."
        )

        raise typer.Exit(code=2)

    result = generate_wordlist(
        minimum=minimum,
        maximum=maximum,
        charset=resolved_charset,
        output=output,
    )

    console.print()

    console.print(
        Panel.fit(
            "[green]Wordlist generated successfully[/green]\n\n"
            f"Output        : {result['output']}\n"
            f"Words written : {result['written']:,}\n"
            f"File size     : {human_size(result['file_size'])}",
            title="RSC WordForge",
        )
    )


@app.command()
def pattern(
    template: str = typer.Option(
        ...,
        "--template",
        "-t",
        help="Pattern used to generate the wordlist.",
    ),
    output: str = typer.Option(
        ...,
        "--output",
        "-o",
        help="Output wordlist file.",
    ),
    force: bool = typer.Option(
        False,
        "--force",
        help="Allow generation above the default safety limit.",
    ),
):
    """Generate a wordlist using a character pattern."""

    try:
        analysis = analyze_pattern(
            template
        )

    except ValueError as exc:
        console.print(
            f"[red]Error:[/red] {exc}"
        )
        raise typer.Exit(code=1)

    console.print()

    console.print(
        Panel.fit(
            "[bold]RSC WordForge - Pattern Plan[/bold]\n\n"
            f"Pattern            : {template}\n"
            f"Variable positions : {analysis['variable_positions']}\n"
            f"Combinations       : {analysis['combinations']:,}\n"
            f"Estimated size     : {analysis['estimated_size_human']}\n"
            f"Output             : {output}",
            title="WordForge",
        )
    )

    if (
        analysis["estimated_size"]
        > DEFAULT_SAFE_LIMIT_BYTES
        and not force
    ):
        console.print()

        console.print(
            "[yellow]Generación bloqueada por seguridad.[/yellow]"
        )

        console.print(
            "La wordlist supera el límite preventivo de "
            f"{human_size(DEFAULT_SAFE_LIMIT_BYTES)}."
        )

        console.print(
            "Utilice [bold]--force[/bold] únicamente "
            "si desea continuar."
        )

        raise typer.Exit(code=2)

    result = generate_pattern_wordlist(
        template=template,
        output=output,
    )

    console.print()

    console.print(
        Panel.fit(
            "[green]Pattern wordlist generated successfully[/green]\n\n"
            f"Output        : {result['output']}\n"
            f"Words written : {result['written']:,}\n"
            f"File size     : {human_size(result['file_size'])}",
            title="RSC WordForge",
        )
    )


if __name__ == "__main__":
    app()
