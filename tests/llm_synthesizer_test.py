import unittest
from backend.contracts import NewsSynthesisRequest, NewsSynthesisResponse
from backend.llm_synthesizer import synthesize_macro_news


class LLMSynthesizerTestCase(unittest.TestCase):
    def test_synthesize_fomc_statement_deterministic_fallback(self) -> None:
        req = NewsSynthesisRequest(
            text="The Federal Reserve raised interest rates by 50 bps as inflation heat remains high.",
            prompt_strategy="fomc_statement",
        )
        res = synthesize_macro_news(req)

        self.assertIsInstance(res, NewsSynthesisResponse)
        self.assertIn("Rates", [s.node_label for s in res.extracted_shocks])
        self.assertGreaterEqual(res.confidence, 0.40)
        self.assertIn(res.overall_sentiment, ["HAWKISH", "DOVISH", "RISK_OFF", "SUPPLY_CRUNCH", "NEUTRAL"])

    def test_synthesize_supply_chain_report(self) -> None:
        req = NewsSynthesisRequest(
            text="West coast port strike and suez canal delays cause massive freight container rates spike.",
            prompt_strategy="supply_chain_report",
        )
        res = synthesize_macro_news(req)

        self.assertIsInstance(res, NewsSynthesisResponse)
        self.assertIn("Freight Container Index", [s.node_label for s in res.extracted_shocks])
        self.assertEqual(res.overall_sentiment, "SUPPLY_CRUNCH")

    def test_synthesize_general_macro_fallback(self) -> None:
        req = NewsSynthesisRequest(
            text="Global markets experienced unusual calm.",
            prompt_strategy="general_macro",
        )
        res = synthesize_macro_news(req)

        self.assertIsInstance(res, NewsSynthesisResponse)
        self.assertEqual(len(res.extracted_shocks), 1)
        self.assertEqual(res.extracted_shocks[0].node_id, "market_sentiment")


if __name__ == "__main__":
    unittest.main()
