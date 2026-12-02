"""Command-line interface for country code lookups."""

import json
from dataclasses import asdict
from typing import Annotated, Literal

import countrycodes as cc
import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(add_completion=False, no_args_is_help=True)


@app.callback(invoke_without_command=True)
def main(
    version: Annotated[
        bool, typer.Option("--version", is_eager=True, help="Show version and exit.")
    ] = False,
) -> None:
    if version:
        typer.echo(f"{cc.__name__} {cc.__version__}")
        raise typer.Exit()


@app.command()
def lookup(
    query: Annotated[str, typer.Argument(help="Country name, ISO code, or dial code.")],
    output_format: Annotated[
        Literal["text", "json"],
        typer.Option("--format", help="Output format."),
    ] = "text",
    limit: Annotated[
        int,
        typer.Option("--limit", min=1, help="Maximum number of matches to show."),
    ] = 5,
) -> None:
    """Look up a country by name, ISO code, or dial code."""
    countries: tuple[cc.Country, ...] = (
        tuple(
            country
            for country in cc.list_countries()
            if country.dial_code == query.strip()
        )
        if query.strip().startswith("+")
        else ()
    )
    is_dial_code_lookup = bool(countries)
    has_more_matches = False
    is_fuzzy_lookup = False
    normalized_query = _normalize_query(query)

    if is_dial_code_lookup:
        has_more_matches = len(countries) > limit
        countries = countries[:limit]
    else:
        matches = cc.search_countries(query, limit=limit + 1)
        if not matches:
            typer.secho(f"No country matches {query!r}", fg=typer.colors.RED, err=True)
            raise typer.Exit(1)
        has_more_matches = len(matches) > limit
        countries = matches[:limit]
        first_country = countries[0]
        is_fuzzy_lookup = normalized_query not in {
            _normalize_query(value)
            for value in (
                first_country.alpha2,
                first_country.alpha3,
                first_country.numeric,
                first_country.dial_code,
                first_country.display_name,
            )
            if value is not None
        }
        if is_fuzzy_lookup and all(
            cc.country_name_similarity(query, country) == 0.0 for country in countries
        ):
            typer.secho(f"No country matches {query!r}", fg=typer.colors.RED, err=True)
            raise typer.Exit(1)

    if not countries:
        typer.secho(f"No country matches {query!r}", fg=typer.colors.RED, err=True)
        raise typer.Exit(1)

    if output_format == "json":
        first_country = next(iter(countries), None)
        result = (
            [asdict(country) for country in countries]
            if first_country is None or len(countries) > 1
            else asdict(first_country)
        )
        typer.echo(json.dumps(result, ensure_ascii=False))
    else:
        table = Table(show_lines=False)
        table.add_column("Alpha-2")
        table.add_column("Alpha-3")
        table.add_column("Numeric")
        table.add_column("Dial Code")
        table.add_column("Standard UTC Offset", overflow="fold", max_width=18)
        table.add_column("Daylight UTC Offset", overflow="fold", max_width=18)
        table.add_column("Continent", overflow="fold", max_width=11, min_width=9)
        table.add_column("Country", overflow="fold")
        if is_fuzzy_lookup:
            table.add_column("Similarity", justify="right", no_wrap=True)
        for country in countries:
            row = (
                country.alpha2,
                country.alpha3,
                country.numeric,
                country.dial_code or "[dim]NULL[/dim]",
                _format_utc_offsets(country.standard_utc_offsets)
                if country.standard_utc_offsets is not None
                else "[dim]NULL[/dim]",
                _format_utc_offsets(country.daylight_utc_offsets)
                if country.daylight_utc_offsets is not None
                else "[dim]NULL[/dim]",
                country.continent,
                country.display_name,
            )
            if is_fuzzy_lookup:
                score = cc.country_name_similarity(query, country)
                row += (f"{score:.1%}",)
            table.add_row(*row)
        Console(width=140).print(table)
        if has_more_matches:
            Console().print(f"[dim]Showing only the top {limit} matches.[/dim]")


@app.command(name="list")
def list_countries(
    output_format: Annotated[
        Literal["text", "json"],
        typer.Option("--format", help="Output format."),
    ] = "text",
) -> None:
    """List all countries and territories."""
    countries = cc.list_countries()
    if output_format == "json":
        typer.echo(
            json.dumps(
                [asdict(country) for country in countries],
                ensure_ascii=False,
            )
        )
    else:
        table = Table(show_lines=False)
        table.add_column("#")
        table.add_column("Alpha-2")
        table.add_column("Alpha-3")
        table.add_column("Numeric")
        table.add_column("Dial Code")
        table.add_column("Standard UTC Offset", overflow="fold", max_width=18)
        table.add_column("Daylight UTC Offset", overflow="fold", max_width=18)
        table.add_column("Continent", overflow="fold", max_width=11, min_width=9)
        table.add_column("Country", overflow="fold")
        for index, country in enumerate(countries, start=1):
            table.add_row(
                str(index),
                country.alpha2,
                country.alpha3,
                country.numeric,
                country.dial_code or "[dim]NULL[/dim]",
                _format_utc_offsets(country.standard_utc_offsets)
                if country.standard_utc_offsets is not None
                else "[dim]NULL[/dim]",
                _format_utc_offsets(country.daylight_utc_offsets)
                if country.daylight_utc_offsets is not None
                else "[dim]NULL[/dim]",
                country.continent,
                country.display_name,
            )
        Console(width=140).print(table)


def _normalize_query(value: str) -> str:
    """Return normalized text using the library's whitespace and case rules."""
    return " ".join(value.casefold().split())


def _format_utc_offsets(offsets: tuple[float, ...]) -> str:
    """Render UTC offsets in numeric hours, with an explicit positive sign."""
    return ", ".join("0" if offset == 0 else f"{offset:+g}" for offset in offsets)
