"""Shared live case context for workbook navigation."""

from __future__ import annotations

from collections.abc import Mapping

from contracts import DEAL_PRESETS
from model_data import SCENARIOS


def _selector_caption(selector: str, captions: tuple[str, ...], invalid: str) -> str:
    """Read a caption only when the selector is a valid whole number."""
    choices = ",".join('"' + caption.replace('"', '""') + '"' for caption in captions)
    return (
        f"IF(IF(ISNUMBER({selector}),AND({selector}=INT({selector}),{selector}>=1,"
        f'{selector}<={len(captions)}),FALSE),CHOOSE({selector},{choices}),"{invalid}")'
    )


def active_case_caption(assumptions: Mapping[str, str]) -> str:
    """Return an Excel formula for the named deal and scenario selected in Inputs."""
    deal = _selector_caption(
        assumptions.get("active_deal_id", "1"), tuple(preset.short_label for preset in DEAL_PRESETS), "Invalid deal ID"
    )
    scenario = _selector_caption(
        assumptions.get("scenario_id", "1"), tuple(scenario.name for scenario in SCENARIOS), "Invalid scenario ID"
    )
    return f'={deal}&"  •  "&{scenario}'
