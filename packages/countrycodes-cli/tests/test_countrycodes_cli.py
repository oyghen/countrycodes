"""Tests for the countrycodes CLI package."""

import json
import subprocess
from importlib import metadata
from types import ModuleType

import countrycodes
import pytest
from countrycodes_cli.cli import app
from typer.testing import CliRunner


@pytest.fixture
def runner() -> CliRunner:
    """Return a fresh CLI runner for each test."""
    return CliRunner()


def test_project_name(project_name: str, project_pkg: ModuleType) -> None:
    assert project_pkg.__name__ == project_name


def test_project_version(project_pkg: ModuleType, distribution_name: str) -> None:
    assert project_pkg.__version__ == metadata.version(distribution_name)


def test_library_name() -> None:
    assert countrycodes.__name__ == "countrycodes"


def test_version_command_prints_name_and_short_version(runner: CliRunner) -> None:
    result = runner.invoke(app, ["--version"])

    assert result.exit_code == 0
    assert result.stdout.strip() == f"countrycodes {metadata.version('countrycodes')}"


def test_no_command_prints_help(runner: CliRunner) -> None:
    result = runner.invoke(app)

    assert result.exit_code == 2
    assert "Usage:" in result.stdout
    assert "Commands" in result.stdout


def test_lookup_command_prints_text(runner: CliRunner) -> None:
    result = runner.invoke(app, ["lookup", "gb"])

    assert result.exit_code == 0
    assert "#" not in result.stdout
    headers = _table_headers(result.stdout)
    assert "Alpha-2" in headers
    assert "Alpha-3" in headers
    assert "Numeric" in headers
    assert "Dial Code" in headers
    assert "Standard UTC Offset" in headers
    assert "Daylight UTC Offset" in headers
    assert "Continent" in headers
    assert "Country" in headers
    assert "GB" in result.stdout
    assert "GBR" in result.stdout
    assert "826" in result.stdout
    assert "+44" in result.stdout
    assert _offset_cell(result.stdout, "GB") == "0"
    assert _offset_cell(result.stdout, "GB", daylight=True) == "+1"
    assert "Europe" in result.stdout
    assert _table_cell(result.stdout, "GB", column_index=8) == "United Kingdom"
    assert (
        headers.index("Dial Code")
        < headers.index("Standard UTC Offset")
        < headers.index("Daylight UTC Offset")
        < headers.index("Continent")
    )


def test_lookup_displays_common_name(runner: CliRunner) -> None:
    result = runner.invoke(app, ["lookup", "TW"])

    assert result.exit_code == 0
    assert "Taiwan" in result.stdout
    assert "Province of China" not in result.stdout


def test_lookup_shows_dimmed_null_for_missing_dial_code(runner: CliRunner) -> None:
    result = runner.invoke(app, ["lookup", "AQ"])

    assert result.exit_code == 0
    assert "NULL" in result.stdout


def test_lookup_shows_null_for_missing_offsets(runner: CliRunner) -> None:
    result = runner.invoke(app, ["lookup", "BV"])

    assert result.exit_code == 0
    assert "Standard UTC Offset" in _table_headers(result.stdout)
    assert _offset_cell(result.stdout, "BV") == "NULL"
    assert _offset_cell(result.stdout, "BV", daylight=True) == "NULL"


def test_lookup_text_preserves_fractional_offsets(runner: CliRunner) -> None:
    india = runner.invoke(app, ["lookup", "IN"])
    nepal = runner.invoke(app, ["lookup", "NP"])

    assert india.exit_code == 0
    assert nepal.exit_code == 0
    assert _offset_cell(india.stdout, "IN") == "+5.5"
    assert _offset_cell(india.stdout, "IN", daylight=True) == "NULL"
    assert _offset_cell(nepal.stdout, "NP") == "+5.75"
    assert _offset_cell(nepal.stdout, "NP", daylight=True) == "NULL"


def test_lookup_command_accepts_fuzzy_country_name(runner: CliRunner) -> None:
    result = runner.invoke(app, ["lookup", "Untied States"])

    assert result.exit_code == 0
    assert "US" in result.stdout
    assert "Similarity" in _table_headers(result.stdout)
    assert "92.3%" in result.stdout
    assert "Showing only the top 5 matches." in result.stdout


def test_fuzzy_lookup_displays_combined_similarity(runner: CliRunner) -> None:
    result = runner.invoke(app, ["lookup", "Untied", "--limit", "3"])

    assert result.exit_code == 0
    assert "Similarity" in _table_headers(result.stdout)
    assert "Word score" not in result.stdout
    assert "60.9%" in result.stdout
    assert "59.5%" in result.stdout


def test_lookup_united_includes_united_kingdom_and_arab_emirates(
    runner: CliRunner,
) -> None:
    result = runner.invoke(app, ["lookup", "United", "--limit", "3"])

    assert result.exit_code == 0
    assert "GB" in result.stdout
    assert "AE" in result.stdout


def test_fuzzy_lookup_json_returns_top_five_matches(runner: CliRunner) -> None:
    result = runner.invoke(app, ["lookup", "Untied States", "--format", "json"])

    assert result.exit_code == 0
    countries = json.loads(result.stdout)
    assert len(countries) == 5
    assert countries[0]["alpha2"] == "US"


def test_fuzzy_lookup_limit_can_be_customized(runner: CliRunner) -> None:
    result = runner.invoke(
        app, ["lookup", "Untied States", "--limit", "2", "--format", "json"]
    )

    assert result.exit_code == 0
    countries = json.loads(result.stdout)
    assert len(countries) == 2
    assert countries[0]["alpha2"] == "US"


def test_lookup_command_accepts_dial_code(runner: CliRunner) -> None:
    result = runner.invoke(app, ["lookup", "+1"])

    assert result.exit_code == 0
    matching_countries = [
        country
        for country in countrycodes.list_countries()
        if country.dial_code == "+1"
    ]
    assert len(matching_countries) > 1
    displayed_alpha2 = {
        columns[1].strip()
        for line in result.stdout.splitlines()
        if line.startswith("│")
        if (columns := line.split("│"))[1].strip() not in {"", "Alpha-2"}
    }
    assert displayed_alpha2 == {country.alpha2 for country in matching_countries[:5]}
    assert "Showing only the top 5 matches." in result.stdout


def test_lookup_command_returns_all_dial_code_matches_as_json(
    runner: CliRunner,
) -> None:
    result = runner.invoke(app, ["lookup", "+1", "--limit", "50", "--format", "json"])

    assert result.exit_code == 0
    countries = json.loads(result.stdout)
    assert len(countries) > 1
    assert {country["dial_code"] for country in countries} == {"+1"}
    assert {country["alpha2"] for country in countries} == {
        country.alpha2
        for country in countrycodes.list_countries()
        if country.dial_code == "+1"
    }


def test_dial_code_lookup_respects_limit(runner: CliRunner) -> None:
    result = runner.invoke(app, ["lookup", "+1", "--limit", "2", "--format", "json"])

    assert result.exit_code == 0
    countries = json.loads(result.stdout)
    assert len(countries) == 2
    assert {country["dial_code"] for country in countries} == {"+1"}


def test_lookup_rejects_non_positive_limit(runner: CliRunner) -> None:
    result = runner.invoke(app, ["lookup", "US", "--limit", "0"])

    assert result.exit_code != 0


def test_lookup_command_accepts_unique_dial_code(runner: CliRunner) -> None:
    result = runner.invoke(app, ["lookup", "+81"])

    assert result.exit_code == 0
    assert "Japan" in result.stdout
    assert "+81" in result.stdout


def test_lookup_command_prints_json(runner: CliRunner) -> None:
    result = runner.invoke(app, ["lookup", "JP", "--format", "json"])

    assert result.exit_code == 0
    country = json.loads(result.stdout)

    assert country["alpha2"] == "JP"
    assert country["alpha3"] == "JPN"
    assert country["numeric"] == "392"
    assert country["dial_code"] == "+81"
    assert country["standard_utc_offsets"] == [9.0]
    assert country["daylight_utc_offsets"] is None
    assert "utc_offsets" not in country
    assert country["continent"] == "Asia"


def test_exact_lookup_does_not_show_similarity(runner: CliRunner) -> None:
    result = runner.invoke(app, ["lookup", "GB"])

    assert result.exit_code == 0
    assert "score" not in result.stdout


def test_empty_lookup_reports_error(runner: CliRunner) -> None:
    result = runner.invoke(app, ["lookup", ""])

    assert result.exit_code == 1
    assert "No country matches ''" in result.output


def test_unknown_dial_code_with_zero_similarity_reports_no_match(
    runner: CliRunner,
) -> None:
    result = runner.invoke(app, ["lookup", "+342"])

    assert result.exit_code == 1
    assert "No country matches '+342'" in result.output
    assert "Similarity" not in result.output


def test_console_entry_point_lists_countries() -> None:
    result = subprocess.run(
        ["countrycodes", "list", "--format", "json"],
        check=True,
        capture_output=True,
        text=True,
    )
    countries = json.loads(result.stdout)

    assert len(countries) == 249
    assert [country["alpha2"] for country in countries[:3]] == ["AD", "AE", "AF"]
    assert [country["continent"] for country in countries[:3]] == [
        "Europe",
        "Asia",
        "Asia",
    ]
    assert [country["alpha2"] for country in countries] == sorted(
        country["alpha2"] for country in countries
    )


def test_list_text_is_alpha2_sorted_and_numbered(runner: CliRunner) -> None:
    result = runner.invoke(app, ["list"])

    assert result.exit_code == 0
    headers = _table_headers(result.stdout)
    assert "Alpha-2" in headers
    assert "Alpha-3" in headers
    assert "Numeric" in headers
    assert "Dial Code" in headers
    assert "Standard UTC Offset" in headers
    assert "Daylight UTC Offset" in headers
    assert "Continent" in headers
    assert "Country" in headers
    assert "Europe" in result.stdout
    assert "Andorra" in result.stdout
    assert (
        "".join(
            _table_cell(result.stdout, "AF", column_index=9, alpha2_column=2).split()
        )
        == "Afghanistan"
    )
    assert "Zimbabwe" in result.stdout
    assert (
        result.stdout.index("AD")
        < result.stdout.index("AE")
        < result.stdout.index("AF")
    )
    assert "249" in result.stdout
    assert (
        headers.index("Dial Code")
        < headers.index("Standard UTC Offset")
        < headers.index("Daylight UTC Offset")
        < headers.index("Continent")
    )


def test_list_shows_null_for_missing_dial_code(runner: CliRunner) -> None:
    result = runner.invoke(app, ["list"])

    assert result.exit_code == 0
    antarctica_row = next(line for line in result.stdout.splitlines() if "AQ" in line)
    assert "NULL" in antarctica_row
    assert _offset_cell(result.stdout, "BV", list_mode=True) == "NULL"
    assert _offset_cell(result.stdout, "BV", list_mode=True, daylight=True) == "NULL"


def test_list_text_shows_sorted_offsets_with_positive_signs(
    runner: CliRunner,
) -> None:
    result = runner.invoke(app, ["list"])

    assert result.exit_code == 0
    assert _offset_cell(result.stdout, "AU", list_mode=True) == (
        "+8, +8.75, +9.5, +10, +10.5"
    )
    assert _offset_cell(result.stdout, "AU", list_mode=True, daylight=True) == (
        "+10.5, +11"
    )
    assert _offset_cell(result.stdout, "GB", list_mode=True) == "0"
    assert _offset_cell(result.stdout, "GB", list_mode=True, daylight=True) == "+1"
    assert _offset_cell(result.stdout, "US", list_mode=True) == (
        "-10, -9, -8, -7, -6, -5"
    )
    assert _offset_cell(result.stdout, "US", list_mode=True, daylight=True) == (
        "-9, -8, -7, -6, -5, -4"
    )


def test_list_json_includes_numeric_offsets_and_nulls(runner: CliRunner) -> None:
    result = runner.invoke(app, ["list", "--format", "json"])

    assert result.exit_code == 0
    countries = {country["alpha2"]: country for country in json.loads(result.stdout)}
    assert countries["GB"]["standard_utc_offsets"] == [0.0]
    assert countries["GB"]["daylight_utc_offsets"] == [1.0]
    assert countries["AU"]["standard_utc_offsets"] == [
        8.0,
        8.75,
        9.5,
        10.0,
        10.5,
    ]
    assert countries["AU"]["daylight_utc_offsets"] == [10.5, 11.0]
    assert countries["IN"]["standard_utc_offsets"] == [5.5]
    assert countries["IN"]["daylight_utc_offsets"] is None
    assert countries["NP"]["standard_utc_offsets"] == [5.75]
    assert countries["NP"]["daylight_utc_offsets"] is None
    assert countries["BV"]["standard_utc_offsets"] is None
    assert countries["BV"]["daylight_utc_offsets"] is None


def test_list_displays_common_name(runner: CliRunner) -> None:
    result = runner.invoke(app, ["list"])

    assert result.exit_code == 0
    taiwan_row = next(line for line in result.stdout.splitlines() if "TW" in line)
    assert "Taiwan" in taiwan_row
    assert "Province of China" not in taiwan_row


def test_table_headers_supports_windows_box_borders() -> None:
    output = (
        "┌─────────┬──────────────┐\n"
        "│ Alpha-2 │ Standard UTC │\n"
        "│         │ Offset       │\n"
        "├─────────┼──────────────┤\n"
        "│ GB      │ 0            │\n"
    )

    assert _table_headers(output) == ("Alpha-2", "Standard UTC Offset")


def _table_headers(output: str) -> tuple[str, ...]:
    """Reassemble Rich headers that wrap across multiple header rows."""
    rows = []
    border = None
    for line in output.splitlines():
        if line.startswith(("┃", "│")):
            if border is None:
                border = line[0]
            elif line[0] != border:
                break
            rows.append(line.split(border))
        elif rows:
            break
    return tuple(
        " ".join(filter(None, (row[index].strip() for row in rows)))
        for index in range(1, len(rows[0]) - 1)
    )


def _offset_cell(
    output: str,
    alpha2: str,
    *,
    list_mode: bool = False,
    daylight: bool = False,
) -> str:
    """Return a rendered offset cell, joining Rich's wrapped cell fragments."""
    alpha2_index = 2 if list_mode else 1
    timezone_index = (7 if daylight else 6) if list_mode else (6 if daylight else 5)
    lines = output.splitlines()
    start = next(
        index
        for index, line in enumerate(lines)
        if line.startswith("│")
        and len(cells := line.split("│")) > alpha2_index
        and cells[alpha2_index].strip() == alpha2
    )
    fragments = []
    for line_index in range(start, len(lines)):
        line = lines[line_index]
        if not line.startswith("│"):
            break
        cells = line.split("│")
        if line_index > start and cells[alpha2_index].strip():
            break
        fragments.append(cells[timezone_index].strip())
    return " ".join(
        fragment
        for index, fragment in enumerate(fragments)
        if index == 0 or fragments[index - 1].endswith(",")
    ).replace(" ,", ",")


def _table_cell(
    output: str, alpha2: str, *, column_index: int, alpha2_column: int = 1
) -> str:
    """Return a rendered cell, joining its wrapped fragments with spaces."""
    cells_by_line = [line.split("│") for line in output.splitlines()]
    start = next(
        index
        for index, cells in enumerate(cells_by_line)
        if len(cells) > alpha2_column and cells[alpha2_column].strip() == alpha2
    )
    fragments = []
    for cells in cells_by_line[start:]:
        if len(cells) <= column_index:
            break
        if fragments and cells[alpha2_column].strip():
            break
        fragments.append(cells[column_index].strip())
    return " ".join(filter(None, fragments))
