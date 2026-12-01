"""Turn a plain-language brief into a deck spec.

NoModel is the default. It plans one sample brief and does not call a service.
If MODEL_API_KEY, MODEL_BASE_URL, or MODEL_NAME is set, planning stops.
This module does not open a network connection.

Cover and section slides stay text. A comparison or metric list on
03 Standard Content can carry one native table. Charts and pictures are not used.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any, Protocol

import yaml

from core.paths import project_root
from design_system.errors import DesignSystemError
from powerpoint.checks import prepare_deck
from powerpoint.writer import generate_deck

EXAMPLE_BRIEF = (
    "Create a 10-slide corporate presentation introducing our AI Contact Centre "
    "solution to an insurance company."
)
BRIEF_OUTPUT_NAME = "ai-contact-centre.pptx"
_MODEL_ENV = ("MODEL_API_KEY", "MODEL_BASE_URL", "MODEL_NAME")


class DeckPlanner(Protocol):
    def plan(self, brief: str) -> dict[str, Any]:
        """Return a deck spec for *brief*."""


class NoModelPlanner:
    """Deterministic planner. It knows the sample insurance brief only."""

    def plan(self, brief: str) -> dict[str, Any]:
        if _normalize(brief) != _normalize(EXAMPLE_BRIEF):
            raise DesignSystemError(
                "NoModel can plan only the sample brief: " + EXAMPLE_BRIEF
            )
        return insurance_contact_centre_deck()


class OptionalModelPlanner:
    """Placeholder for a later model adapter.

    Constructing this object means a model setting is present. ``plan`` does
    not read the key, does not build a request, and does not contact a host.
    """

    def plan(self, brief: str) -> dict[str, Any]:
        raise DesignSystemError(
            "A model setting is present, but this build does not call a model. "
            "Unset MODEL_API_KEY, MODEL_BASE_URL, and MODEL_NAME to use NoModel."
        )


def planner_from_environment() -> DeckPlanner:
    if any(os.environ.get(name, "").strip() for name in _MODEL_ENV):
        return OptionalModelPlanner()
    return NoModelPlanner()


def plan_brief(brief: str, planner: DeckPlanner | None = None) -> dict[str, Any]:
    chosen = planner if planner is not None else planner_from_environment()
    return chosen.plan(brief)


def generate_from_brief(brief: str, output_path: Path | None = None) -> Path:
    """Plan *brief*, check it once, and fill the Corporate Minimal template."""

    spec = prepare_deck(plan_brief(brief))
    destination = output_path if output_path is not None else project_root() / "output" / BRIEF_OUTPUT_NAME
    with tempfile.TemporaryDirectory() as temporary:
        spec_path = Path(temporary) / "deck.yaml"
        spec_path.write_text(
            yaml.safe_dump(spec, sort_keys=False, allow_unicode=True),
            encoding="utf-8",
        )
        return generate_deck(spec_path, destination)


def insurance_contact_centre_deck() -> dict[str, Any]:
    """Ten English slides for the sample insurance brief. No charts or tables."""

    footer = "Insurance briefing"
    return {
        "metadata": {
            "title": "AI Contact Centre for insurers",
            "theme": "corporate-minimal",
        },
        "slides": [
            {
                "layout": "01 Cover",
                "title": "AI Contact Centre",
                "subtitle": "An introduction for insurance leaders",
                "body": (
                    "How an insurer can answer routine policyholder calls "
                    "without growing the contact-centre floor."
                ),
                "footer": footer,
            },
            {
                "layout": "02 Section Divider",
                "title": "The service gap",
                "subtitle": "What policyholders feel today",
                "body": "Claims and billing calls wait in the same queue as simple questions.",
                "footer": footer,
            },
            {
                "layout": "03 Standard Content",
                "title": "The calls that repeat",
                "subtitle": "Four requests dominate the day",
                "body": "Most of the queue is these four requests.",
                "footer": footer,
                "table": {
                    "kind": "metric_list",
                    "headers": ["Request", "What the caller wants"],
                    "rows": [
                        ["Open a claim", "Report a new loss"],
                        ["Claim status", "Ask where the claim stands"],
                        ["Billing", "Question a charge"],
                        ["Policy change", "Update a policy detail"],
                    ],
                },
            },
            {
                "layout": "03 Standard Content",
                "title": "The cost of the queue",
                "subtitle": "Time, complaints, and coverage",
                "body": (
                    "Long waits increase complaints. After-hours callers leave a message. "
                    "Skilled agents spend the hour on questions a policy document already answers."
                ),
                "footer": footer,
            },
            {
                "layout": "02 Section Divider",
                "title": "AI Contact Centre",
                "subtitle": "A governed assistant",
                "body": (
                    "It handles the repetitive insurance calls and passes the rest "
                    "to a person with the context attached."
                ),
                "footer": footer,
            },
            {
                "layout": "03 Standard Content",
                "title": "What the assistant handles",
                "subtitle": "Routine calls, then a handoff",
                "body": (
                    "It confirms the caller, reads the policy context, and answers status, "
                    "payment, and wording questions from approved text. A disputed claim "
                    "or a vulnerable customer goes to an agent."
                ),
                "footer": footer,
            },
            {
                "layout": "03 Standard Content",
                "title": "Insurance scenarios",
                "subtitle": "Where it fits first",
                "body": "Routine answers stay with the assistant. Decisions stay with a person.",
                "footer": footer,
                "table": {
                    "kind": "comparison",
                    "headers": ["Request", "Assistant", "Person"],
                    "rows": [
                        ["Claim status", "Reads the approved status", "Takes a dispute"],
                        ["Billing", "Explains a posted charge", "Reviews a complaint"],
                        ["Coverage exception", "Does not decide", "Makes the decision"],
                    ],
                },
            },
            {
                "layout": "03 Standard Content",
                "title": "Control stays with you",
                "subtitle": "Wording, logs, and people",
                "body": (
                    "Supervisors approve every answer. Each call is stored. "
                    "The assistant cannot offer a settlement or change a coverage decision."
                ),
                "footer": footer,
            },
            {
                "layout": "02 Section Divider",
                "title": "Start with one queue",
                "subtitle": "Claims status",
                "body": "Prove handle time and transfer quality on one line before opening the next.",
                "footer": footer,
            },
            {
                "layout": "03 Standard Content",
                "title": "The first 90 days",
                "subtitle": "Connect, run beside, then review",
                "body": (
                    "The first month connects the claims-status queue and the approved answers. "
                    "The second month runs beside the agents. "
                    "The third month reviews the logs and chooses the next queue."
                ),
                "footer": footer,
            },
        ],
    }


def _normalize(brief: str) -> str:
    return " ".join(brief.strip().lower().rstrip(".").split())
