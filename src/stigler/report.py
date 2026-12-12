"""Presentation shared by the CLI and the terminal UI: parse a request, lay out a result.

Not logic: nothing here changes an answer. It keeps loops and formatting out of the adapters,
which the architecture tests require to stay thin.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from rich.console import Group
from rich.table import Table
from rich.text import Text

from stigler.core.models import OptimizationRequest, OptimizationResult
from stigler.core.nutrients import NUTRIENTS, Nutrient

FOOD_HEADERS = ("Food", "Grams", "Cost")
NUTRIENT_HEADERS = ("Nutrient", "Unit", "Total", "Min", "Max", "OK")


def read_request(source: str) -> OptimizationRequest:
    """Parse a request from a JSON file path, or from standard input when ``source`` is ``-``.

    An empty ``source`` means the built-in example. Raises ``ValueError`` with a readable message
    for a missing file, bad JSON or a request that fails validation.
    """
    if not source.strip():
        from stigler.core.examples import example_request

        return example_request()
    if source == "-":
        return parse_request(sys.stdin.read())
    path = Path(source).expanduser()
    if not path.is_file():
        raise ValueError(f"no such file: {source}")
    return parse_request(path.read_text())


def parse_request(text: str) -> OptimizationRequest:
    """Parse a request from JSON text. Raises ``ValueError`` on bad JSON or bad fields."""
    try:
        return OptimizationRequest.model_validate(json.loads(text))
    except json.JSONDecodeError as exc:
        raise ValueError(f"not valid JSON: {exc}") from exc


def food_rows(result: OptimizationResult) -> list[tuple[str, str, str]]:
    """One row per food in the diet: name, grams, cost."""
    return [
        (f.food_name, f"{f.quantity_grams:,.1f}", f"{f.cost:,.2f}")
        for f in result.optimal_quantities
    ]


def nutrient_rows(
    result: OptimizationResult, request: OptimizationRequest
) -> list[tuple[str, str, str, str, str, str]]:
    """One row per nutrient: label, unit, total, floor, ceiling, whether it is within bounds."""
    totals = result.nutritional_summary.model_dump()
    ok = result.constraint_satisfaction.model_dump()
    bounds = request.constraints
    return [
        (
            n.label,
            n.unit,
            f"{totals[f'total_{n.key}']:,.1f}",
            f"{bounds.lower(n.key):,.1f}",
            f"{bounds.upper(n.key):,.1f}",
            "yes" if ok[f"{n.key}_within_bounds"] else "no",
        )
        for n in NUTRIENTS
    ]


def headline(result: OptimizationResult) -> str:
    """One line: the status, and the daily cost when there is a diet."""
    if result.status == "optimal":
        grams = sum(f.quantity_grams for f in result.optimal_quantities)
        foods = len(result.optimal_quantities)
        return f"Optimal: {result.total_cost:,.2f} per day, {foods} foods, {grams:,.0f} g in total."
    return "Infeasible: no mix of these foods meets every bound. Widen a bound or add foods."


def _table(title: str, headers: tuple[str, ...], rows: list[tuple[str, ...]]) -> Table:
    table = Table(title=title, title_justify="left")
    for i, header in enumerate(headers):
        table.add_column(header, justify="left" if i == 0 else "right")
    for row in rows:
        table.add_row(*row)
    return table


def rich_report(result: OptimizationResult, request: OptimizationRequest) -> Group:
    """The result as Rich tables, for the CLI."""
    # Plain on purpose: scripts read this first line, and FORCE_COLOR must not wrap it in escapes.
    parts: list[Table | Text] = [Text(headline(result))]
    if result.status == "optimal":
        parts.append(_table("Diet", FOOD_HEADERS, list(food_rows(result))))
        parts.append(_table("Nutrients", NUTRIENT_HEADERS, list(nutrient_rows(result, request))))
    return Group(*parts)


def text_report(result: OptimizationResult, request: OptimizationRequest) -> str:
    """The result as aligned plain text, for the terminal UI."""
    lines = [headline(result)]
    if result.status == "optimal":
        lines += ["", f"{'Food':<32}{'Grams':>10}{'Cost':>10}"]
        lines += [f"{name:<32}{grams:>10}{cost:>10}" for name, grams, cost in food_rows(result)]
        lines += ["", f"{'Nutrient':<14}{'Unit':<9}{'Total':>10}{'Min':>10}{'Max':>10}  OK"]
        lines += [
            f"{label:<14}{unit:<9}{total:>10}{low:>10}{high:>10}  {ok}"
            for label, unit, total, low, high, ok in nutrient_rows(result, request)
        ]
    return "\n".join(lines)


def nutrient_catalog_table(nutrients: list[Nutrient]) -> Table:
    """The nutrient catalog as a Rich table."""
    return _table(
        "Nutrients", ("Key", "Label", "Unit"), [(n.key, n.label, n.unit) for n in nutrients]
    )


def catalog_json(nutrients: list[Nutrient]) -> str:
    """The nutrient catalog as indented JSON."""
    return json.dumps([n.model_dump() for n in nutrients], indent=2)


def catalog_text(nutrients: list[Nutrient]) -> str:
    """The nutrient catalog as aligned plain text."""
    return "\n".join(f"{n.label:<14}{n.unit:<9}{n.key}" for n in nutrients)
