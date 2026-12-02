<div align="center">

# countrycodes-cli

[![GitHub](https://img.shields.io/badge/GitHub-code-blue)](https://github.com/oyghen/countrycodes/tree/main/packages/countrycodes-cli)
[![PyPI](https://img.shields.io/pypi/v/countrycodes-cli?label=PyPI)](https://pypi.org/project/countrycodes-cli/)
[![License](https://img.shields.io/badge/License-BSD--3--Clause-blue)](https://github.com/oyghen/countrycodes/blob/main/packages/countrycodes-cli/LICENSE)
[![CI](https://github.com/oyghen/countrycodes/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/oyghen/countrycodes/actions/workflows/ci.yml)

</div>

Command-line interface for the [`countrycodes`](https://pypi.org/project/countrycodes/)
ISO 3166-1 lookup library.

## Installation

Install as a command-line tool with [uv](https://docs.astral.sh/uv/):

```console
uv tool install countrycodes-cli
```

Or install into the active Python environment:

```console
python -m pip install countrycodes-cli
```

Requires Python 3.11 or newer. The library dependency is installed automatically.

## Usage

Look up a country by code or name:

```console
countrycodes lookup US
countrycodes lookup "United Kingdom"
countrycodes lookup +1
countrycodes lookup Untied --limit 3
```

Lookups are displayed as a table by default. Choose JSON output or list all
countries:

```console
countrycodes lookup GBR --format json
countrycodes list
countrycodes list --format json
```

The `--limit` option controls the maximum number of matches shown for a lookup
(default: 5), including countries sharing a dial code. When the text output is
truncated, the CLI notes that it is showing only the top matches. JSON lookup
output is a single record for one match or an array for multiple matches. The
default list is rendered as a table sorted by alpha-2 code, with a row number,
and JSON list output is an unnumbered array. Text tables show a country's
common name when available, falling back to its source name. The tables include
the international dial code and separate Standard UTC Offset and Daylight UTC
Offset columns. Each shows distinct numeric-hour offsets across mapped regions,
sorted numerically. For example, standard offsets can be `-7, -6`, while
daylight offsets can be `+5.5, +5.75`. Positive offsets include a plus sign;
zero is shown as `0`. Countries without daylight saving—or without source
offset data—display `NULL` in the daylight column. Fuzzy text lookup tables
include a combined word-level and full displayed-name similarity percentage
for each result. Fuzzy matching uses transposition-aware edit-distance scoring.
Country name data is retained as provided by its source; inclusion does not
imply endorsement of any political position.

The version command prints the CLI name and installed `countrycodes` library
version, for example `countrycodes 1.0.0`. See it and all available options
with:

```console
countrycodes --version
countrycodes --help
```

## License

The CLI code is licensed under BSD 3-Clause. The separately distributed
`countrycodes` library includes ISO registry data under LGPL-2.1-or-later and
continent assignments, dial codes, and standard and daylight-saving UTC
offsets from GeoNames under CC BY 4.0; installing the CLI installs that library
as a dependency.
