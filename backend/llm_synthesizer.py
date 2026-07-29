from __future__ import annotations

import json
import urllib.request
import urllib.error
from typing import Any

from backend.contracts import (
    ExtractedShockDetail,
    NewsSynthesisRequest,
    NewsSynthesisResponse,
)

OLLAMA_ENDPOINT = "http://localhost:11434/api/generate"

PROMPT_STRATEGY_TEMPLATES = {
    "fomc_statement": "Analyze this FOMC statement/central bank communication for monetary policy signals, rate guidance, and credit conditions:\n\n{text}",
    "earnings_call": "Analyze this corporate earnings transcript for sectoral revenue pressures, margin compressions, and debt leverage signals:\n\n{text}",
    "geopolitical_news": "Analyze this geopolitical news text for commodity supply disruptions, energy price spikes, and risk-off sentiment:\n\n{text}",
    "supply_chain_report": "Analyze this freight/shipping report for port delays, container shortages, and trade corridor bottlenecks:\n\n{text}",
    "general_macro": "Analyze this macroeconomic report for monetary, inflation, labor, sectoral, and supply chain pressure signals:\n\n{text}",
}

KEYWORD_NODE_MAP = [
    ({"rate", "rates", "fed", "fomc", "yield", "tightening", "hike", "interest"}, "rates", "Rates", 0.60, "HAWKISH"),
    ({"inflation", "cpi", "ppi", "price index", "cost of living"}, "inflation", "Inflation", 0.55, "HAWKISH"),
    ({"credit", "spread", "default", "yield curve", "banking", "deposit"}, "credit", "Credit", 0.50, "RISK_OFF"),
    ({"oil", "gas", "energy", "petroleum", "crude", "opec"}, "energy", "Energy", 0.65, "SUPPLY_CRUNCH"),
    ({"port", "strike", "shipping", "freight", "suez", "panama", "container"}, "freight_container_index", "Freight Container Index", 0.70, "SUPPLY_CRUNCH"),
    ({"housing", "home", "mortgage", "construction", "real estate", "reit"}, "housing", "Housing", 0.45, "RISK_OFF"),
    ({"chip", "semiconductor", "wafer", "fab", "foundry", "supply chain"}, "semiconductor_supply_chain", "Semiconductor Supply Chain", 0.75, "SUPPLY_CRUNCH"),
    ({"job", "labor", "unemployment", "wage", "payroll"}, "labor", "Labor", 0.40, "NEUTRAL"),
    ({"war", "conflict", "sanction", "geopolitical", "risk off", "vix"}, "market_sentiment", "Market Sentiment", 0.65, "RISK_OFF"),
    ({"software", "cloud", "saas", "tech"}, "gics_software", "Software & Services", 0.35, "NEUTRAL"),
    ({"automotive", "auto", "car", "ev"}, "gics_automotive", "Automobiles & Components", 0.50, "RISK_OFF"),
]


def synthesize_macro_news(request: NewsSynthesisRequest) -> NewsSynthesisResponse:
    # Try calling local Ollama server if available
    llm_result = _try_ollama_synthesis(request)
    if llm_result:
        return llm_result

    # Fallback to local deterministic keyword extraction engine
    return _fallback_deterministic_synthesis(request)


def _try_ollama_synthesis(request: NewsSynthesisRequest) -> NewsSynthesisResponse | None:
    prompt = PROMPT_STRATEGY_TEMPLATES.get(
        request.prompt_strategy, PROMPT_STRATEGY_TEMPLATES["general_macro"]
    ).format(text=request.text)

    sys_instruction = (
        "You are an expert macro economic analyst. Synthesize the input text into a JSON object with fields: "
        "'headline', 'summary', 'overall_sentiment' (HAWKISH|DOVISH|RISK_OFF|SUPPLY_CRUNCH|NEUTRAL), "
        "'confidence' (0.0-1.0), 'extracted_shocks' (list of {node_id, node_label, shock_magnitude, wave_delay, duration, reasoning}), "
        "and 'extracted_entities' (list of str). Respond strictly with valid JSON."
    )

    payload = {
        "model": request.ollama_model,
        "prompt": f"{sys_instruction}\n\n{prompt}",
        "stream": False,
        "format": "json",
    }

    try:
        req = urllib.request.Request(
            OLLAMA_ENDPOINT,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            raw_response = data.get("response", "")
            parsed = json.loads(raw_response)

            extracted_shocks = [
                ExtractedShockDetail(
                    node_id=s.get("node_id", "rates"),
                    node_label=s.get("node_label", s.get("node_id", "Rates")),
                    shock_magnitude=min(1.0, max(0.0, float(s.get("shock_magnitude", 0.5)))),
                    wave_delay=int(s.get("wave_delay", 0)),
                    duration=int(s.get("duration", 2)),
                    reasoning=s.get("reasoning", "Extracted by Local LLM"),
                )
                for s in parsed.get("extracted_shocks", [])
            ]

            return NewsSynthesisResponse(
                headline=parsed.get("headline", "Local LLM Synthesis"),
                summary=parsed.get("summary", request.text[:120]),
                overall_sentiment=parsed.get("overall_sentiment", "NEUTRAL"),
                confidence=min(1.0, max(0.0, float(parsed.get("confidence", 0.8)))),
                extracted_shocks=extracted_shocks,
                extracted_entities=parsed.get("extracted_entities", []),
                is_local_llm=True,
            )
    except Exception:
        # Fall back gracefully if Ollama is offline or times out
        return None


def _fallback_deterministic_synthesis(request: NewsSynthesisRequest) -> NewsSynthesisResponse:
    text_lower = request.text.lower()
    words = set(text_lower.replace(",", " ").replace(".", " ").split())

    shocks: list[ExtractedShockDetail] = []
    sentiment = "NEUTRAL"
    entities: list[str] = []

    for keywords, node_id, node_label, base_mag, node_sentiment in KEYWORD_NODE_MAP:
        matches = keywords.intersection(words)
        if matches:
            matched_str = ", ".join(sorted(matches))
            shocks.append(
                ExtractedShockDetail(
                    node_id=node_id,
                    node_label=node_label,
                    shock_magnitude=base_mag,
                    wave_delay=0 if len(shocks) == 0 else 1,
                    duration=2,
                    reasoning=f"Matched macro key terms: [{matched_str}]",
                )
            )
            entities.extend(list(matches))
            sentiment = node_sentiment

    if not shocks:
        shocks.append(
            ExtractedShockDetail(
                node_id="market_sentiment",
                node_label="Market Sentiment",
                shock_magnitude=0.30,
                wave_delay=0,
                duration=2,
                reasoning="General macro baseline shock",
            )
        )

    confidence = round(min(0.90, 0.40 + 0.15 * len(shocks)), 2)
    headline = f"Synthesized {request.prompt_strategy.replace('_', ' ').title()}"
    summary = f"Parsed text with {len(shocks)} shock vector(s) identified across graph nodes."

    return NewsSynthesisResponse(
        headline=headline,
        summary=summary,
        overall_sentiment=sentiment,
        confidence=confidence,
        extracted_shocks=shocks,
        extracted_entities=list(set(entities)),
        is_local_llm=False,
    )
