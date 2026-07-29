from __future__ import annotations

from typing import Any

from backend.plugin_system import BaseMyceliumPlugin


class CREExposurePlugin(BaseMyceliumPlugin):
    """Reference Plugin: Commercial Real Estate & Private Credit Risk Extension."""

    plugin_id: str = "cre_exposure"
    plugin_name: str = "Commercial Real Estate & Private Credit Risk Plugin"
    version: str = "1.0.0"
    author: str = "Economic Mycelium Core"
    description: str = (
        "Injects Commercial Real Estate (CRE) debt stress nodes and non-bank private credit risk tendrils."
    )

    def register_nodes(self) -> list[dict[str, Any]]:
        return [
            {
                "id": "commercial_real_estate",
                "label": "Commercial Real Estate Debt",
                "cluster": "housing",
                "stress": 0.45,
                "liquidity": 0.35,
                "volatility": 0.40,
                "resilience": 0.30,
                "description": "Office and retail commercial mortgage debt exposure across regional bank balance sheets.",
            }
        ]

    def register_edges(self) -> list[dict[str, Any]]:
        return [
            {
                "source": "rates",
                "target": "commercial_real_estate",
                "weight": 0.85,
                "confidence": 0.90,
                "delay": 1,
                "direction": "transmission",
                "relationship_type": "refinancing_cliff",
                "explanation": "Rate hikes amplify CRE debt refinancing costs at maturity.",
            },
            {
                "source": "commercial_real_estate",
                "target": "regional_banks",
                "weight": 0.90,
                "confidence": 0.95,
                "delay": 1,
                "direction": "transmission",
                "relationship_type": "loan_loss_provisions",
                "explanation": "CRE default waves trigger loan loss provisions on regional bank balance sheets.",
            },
        ]
