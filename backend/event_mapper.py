from __future__ import annotations

import re

from .contracts import EventMapping, ManualScenarioInputs

UNKNOWN_EVENT_NOTICE = "No supported event-to-shock mapping detected."

# Deterministic keyword -> manual shock input rules. Each rule contributes a
# fixed, moderate magnitude (0.5) to its mapped input when any of its
# keywords appear in the event text. Order is used only for reason ordering.
SHOCK_RULES: tuple[dict, ...] = (
    {
        "input_name": "shipping_delay",
        "keywords": frozenset(
            {"port", "ports", "dock", "docks", "strike", "strikes", "shipping", "freight", "container", "containers"}
        ),
        "magnitude": 0.5,
        "description": "shipping and port-disruption pressure",
    },
    {
        "input_name": "oil_price_up",
        "keywords": frozenset({"oil", "crude", "refinery", "refineries", "gasoline", "energy"}),
        "magnitude": 0.5,
        "description": "oil and energy input-cost pressure",
    },
    {
        "input_name": "rates_up",
        "keywords": frozenset({"fed", "rate", "rates", "interest", "hike", "hikes", "tightening"}),
        "magnitude": 0.5,
        "description": "policy-rate tightening pressure",
    },
    {
        "input_name": "consumer_demand_down",
        "keywords": frozenset(
            {"consumer", "consumers", "spending", "demand", "retail", "weakness", "weaken", "weakens", "weakening"}
        ),
        "magnitude": 0.5,
        "description": "consumer demand weakening",
    },
    {
        "input_name": "labor_pressure_up",
        "keywords": frozenset(
            {"labor", "labour", "wages", "wage", "shortage", "shortages", "hiring", "union", "unions"}
        ),
        "magnitude": 0.5,
        "description": "labor market pressure",
    },
)

# Deterministic keyword -> scenario preset rules, checked when no shock rule
# matches a stronger, more specific input mapping.
PRESET_RULES: tuple[dict, ...] = (
    {
        "preset_id": "risk-off-sentiment-v0",
        "keywords": frozenset({"volatility", "stress", "fear", "sentiment"}),
        "phrases": ("risk-off", "risk off", "bank stress", "credit fear"),
        "description": "broad risk-off sentiment and bank/credit stress",
    },
)

STOPWORDS = frozenset(
    {
        "a", "an", "the", "after", "of", "in", "on", "at", "to", "for", "and", "or", "is", "are",
        "was", "were", "with", "by", "from", "that", "this", "it", "its", "turn", "turns", "turned",
        "signals", "signal", "another", "hits", "hit", "another", "as",
    }
)

_TOKEN_PATTERN = re.compile(r"[a-z']+")


def _tokenize(text: str) -> list[str]:
    return _TOKEN_PATTERN.findall(text.lower())


def map_event_text(text: str) -> EventMapping:
    """Deterministically map plain-language event text to manual shock inputs
    and/or a scenario preset suggestion. No live data, no external calls, no
    LLM inference — a fixed keyword-rule table only.
    """

    lowered = text.lower()
    tokens = _tokenize(text)
    token_set = set(tokens)

    shock_matches: dict[str, set[str]] = {}
    for rule in SHOCK_RULES:
        hit = rule["keywords"] & token_set
        if hit:
            shock_matches[rule["input_name"]] = hit

    preset_matches: dict[str, set[str]] = {}
    for rule in PRESET_RULES:
        hit = rule["keywords"] & token_set
        phrase_hit = {phrase for phrase in rule["phrases"] if phrase in lowered}
        combined = hit | phrase_hit
        if combined:
            preset_matches[rule["preset_id"]] = combined

    mapped_inputs = ManualScenarioInputs()
    mapping_reasons: list[str] = []

    if shock_matches:
        values = {name: 0.0 for name in ManualScenarioInputs.model_fields}
        rule_by_name = {rule["input_name"]: rule for rule in SHOCK_RULES}
        for input_name, matched_keywords in shock_matches.items():
            rule = rule_by_name[input_name]
            values[input_name] = rule["magnitude"]
            mapping_reasons.append(
                f"Matched terms {sorted(matched_keywords)} to {input_name} "
                f"({rule['description']})."
            )
        mapped_inputs = ManualScenarioInputs(**values)

    suggested_preset_id: str | None = None
    if preset_matches:
        preset_rule_by_id = {rule["preset_id"]: rule for rule in PRESET_RULES}
        suggested_preset_id = max(preset_matches, key=lambda pid: len(preset_matches[pid]))
        rule = preset_rule_by_id[suggested_preset_id]
        mapping_reasons.append(
            f"Matched terms {sorted(preset_matches[suggested_preset_id])} to scenario preset "
            f"'{suggested_preset_id}' ({rule['description']})."
        )

    matched_term_count = sum(len(hits) for hits in shock_matches.values()) + sum(
        len(hits) for hits in preset_matches.values()
    )
    matched = bool(shock_matches) or bool(preset_matches)

    if matched:
        mapping_confidence = round(min(0.95, 0.55 + 0.1 * (matched_term_count - 1)), 2)
        descriptions = [rule["description"] for rule in SHOCK_RULES if rule["input_name"] in shock_matches]
        if suggested_preset_id:
            preset_rule = next(rule for rule in PRESET_RULES if rule["preset_id"] == suggested_preset_id)
            descriptions.append(preset_rule["description"])
        interpreted_event = "Interpreted event as: " + "; ".join(descriptions) + "."
        unsupported_terms: list[str] = []
    else:
        mapping_confidence = 0.0
        interpreted_event = UNKNOWN_EVENT_NOTICE
        unsupported_terms = sorted({token for token in token_set if token not in STOPWORDS})[:8]

    return EventMapping(
        matched=matched,
        interpreted_event=interpreted_event,
        mapped_inputs=mapped_inputs,
        suggested_preset_id=suggested_preset_id,
        mapping_confidence=mapping_confidence,
        mapping_reasons=mapping_reasons,
        unsupported_terms=unsupported_terms,
    )
