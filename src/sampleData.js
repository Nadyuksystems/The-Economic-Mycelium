window.economicMyceliumData = {
  graph: {
    nodes: [
      {
        id: "rates",
        label: "Rates",
        type: "policy",
        cluster: "monetary",
        stress: 28,
        liquidity: 45,
        inflation_heat: 42,
        credit_stress: 30,
        volatility: 36,
        growth_pressure: 25,
        resilience: 1.5,
        description:
          "Policy-rate channel that transmits tighter financing conditions into rate-sensitive activity.",
        evidence: [
          "Sample-only proxy for policy-rate pressure.",
          "Higher rates increase discount-rate and debt-service pressure in this toy model."
        ]
      },
      {
        id: "liquidity",
        label: "Liquidity",
        type: "funding",
        cluster: "monetary",
        stress: 24,
        liquidity: 66,
        inflation_heat: 22,
        credit_stress: 26,
        volatility: 28,
        growth_pressure: 21,
        resilience: 1.2,
        description:
          "Funding availability and market plumbing conditions for the simplified graph.",
        evidence: [
          "Local sample assumes liquidity is not the source of the rate-hike shock.",
          "Slight pressure can appear through the rates branch."
        ]
      },
      {
        id: "inflation",
        label: "Inflation",
        type: "macro",
        cluster: "price_level",
        stress: 36,
        liquidity: 42,
        inflation_heat: 68,
        credit_stress: 24,
        volatility: 35,
        growth_pressure: 32,
        resilience: 2,
        description: "Price-pressure node that can influence the rate reaction function.",
        evidence: [
          "Sample-only inflation heat starts elevated.",
          "No live CPI, PCE, wage, or survey data is used."
        ]
      },
      {
        id: "credit",
        label: "Credit",
        type: "financial",
        cluster: "credit_cycle",
        stress: 30,
        liquidity: 43,
        inflation_heat: 28,
        credit_stress: 52,
        volatility: 39,
        growth_pressure: 36,
        resilience: 1.5,
        description:
          "Aggregate credit conditions and debt-service stress across the sample economy.",
        evidence: [
          "Rate shocks lift borrowing costs in the local scenario.",
          "Credit stress can feed regional banks and consumers with a delay."
        ]
      },
      {
        id: "housing",
        label: "Housing",
        type: "real_asset",
        cluster: "rate_sensitive",
        stress: 32,
        liquidity: 38,
        inflation_heat: 30,
        credit_stress: 45,
        volatility: 42,
        growth_pressure: 48,
        resilience: 1.2,
        description:
          "Rate-sensitive housing demand, affordability, and transaction-volume pressure.",
        evidence: [
          "Local scenario assumes mortgage-rate sensitivity.",
          "Housing pressure can transmit into consumers and homebuilders."
        ]
      },
      {
        id: "labor",
        label: "Labor",
        type: "macro",
        cluster: "real_economy",
        stress: 22,
        liquidity: 50,
        inflation_heat: 34,
        credit_stress: 24,
        volatility: 24,
        growth_pressure: 30,
        resilience: 1.5,
        description:
          "Employment and income resilience, modeled as a delayed receiver of demand pressure.",
        evidence: [
          "Sample model treats labor as slower moving than credit or housing.",
          "Stress reaches labor through consumer and homebuilder branches."
        ]
      },
      {
        id: "energy",
        label: "Energy",
        type: "commodity",
        cluster: "input_costs",
        stress: 31,
        liquidity: 44,
        inflation_heat: 58,
        credit_stress: 22,
        volatility: 54,
        growth_pressure: 27,
        resilience: 2,
        description: "Energy price and input-cost pressure in the simplified macro map.",
        evidence: [
          "Energy is included as a local sample inflation-input node.",
          "No live futures or spot data is used."
        ]
      },
      {
        id: "commodities",
        label: "Commodities",
        type: "commodity",
        cluster: "input_costs",
        stress: 27,
        liquidity: 46,
        inflation_heat: 49,
        credit_stress: 20,
        volatility: 45,
        growth_pressure: 25,
        resilience: 2,
        description: "Broad commodity input pressure that can add to inflation heat.",
        evidence: [
          "Static placeholder for future input-cost indicators.",
          "No real commodity API is connected."
        ]
      },
      {
        id: "consumer",
        label: "Consumer",
        type: "household",
        cluster: "demand",
        stress: 28,
        liquidity: 48,
        inflation_heat: 37,
        credit_stress: 35,
        volatility: 31,
        growth_pressure: 39,
        resilience: 1.5,
        description: "Household demand, affordability, and debt-service pressure.",
        evidence: [
          "Consumer stress arrives after credit and housing pressure.",
          "The V0 scenario uses a small delayed direct shock only."
        ]
      },
      {
        id: "regional_banks",
        label: "Regional Banks",
        type: "financial",
        cluster: "credit_intermediaries",
        stress: 30,
        liquidity: 40,
        inflation_heat: 24,
        credit_stress: 57,
        volatility: 46,
        growth_pressure: 34,
        resilience: 1.2,
        description:
          "Funding, deposit, and asset-sensitivity pressure for smaller banking intermediaries.",
        evidence: [
          "Rate and credit stress branches both feed this node.",
          "This is a stylized local sample and not a bank-risk model."
        ]
      },
      {
        id: "homebuilders",
        label: "Homebuilders",
        type: "sector",
        cluster: "rate_sensitive",
        stress: 30,
        liquidity: 35,
        inflation_heat: 29,
        credit_stress: 43,
        volatility: 49,
        growth_pressure: 54,
        resilience: 1,
        description:
          "Rate-sensitive building activity exposed to housing demand and financing conditions.",
        evidence: [
          "Homebuilders receive pressure from both rates and housing.",
          "Local sample treats the node as highly rate sensitive."
        ]
      },
      {
        id: "market_sentiment",
        label: "Market Sentiment",
        type: "sentiment",
        cluster: "risk_appetite",
        stress: 34,
        liquidity: 52,
        inflation_heat: 30,
        credit_stress: 32,
        volatility: 60,
        growth_pressure: 33,
        resilience: 1.5,
        description: "Risk appetite and volatility mood in the simplified macro graph.",
        evidence: [
          "Static placeholder for future survey, volatility, and spread context.",
          "V0 does not generate market-action language."
        ]
      }
    ],
    edges: [
      {
        source: "rates",
        target: "housing",
        relationship_type: "mortgage_affordability",
        weight: 0.64,
        delay: 1,
        confidence: 0.92,
        direction: "pressure",
        explanation: "Higher rates increase financing pressure on housing activity."
      },
      {
        source: "rates",
        target: "credit",
        relationship_type: "debt_service_cost",
        weight: 0.48,
        delay: 1,
        confidence: 0.9,
        direction: "pressure",
        explanation:
          "Policy-rate stress can lift borrowing costs and tighten credit conditions."
      },
      {
        source: "rates",
        target: "regional_banks",
        relationship_type: "asset_liability_sensitivity",
        weight: 0.42,
        delay: 1,
        confidence: 0.86,
        direction: "pressure",
        explanation:
          "Rate stress can pressure funding, securities marks, and lending capacity."
      },
      {
        source: "rates",
        target: "homebuilders",
        relationship_type: "rate_sensitive_demand",
        weight: 0.58,
        delay: 1,
        confidence: 0.88,
        direction: "pressure",
        explanation:
          "Homebuilders are exposed to financing costs and mortgage affordability."
      },
      {
        source: "rates",
        target: "liquidity",
        relationship_type: "funding_tightness",
        weight: 0.05,
        delay: 1,
        confidence: 0.75,
        direction: "pressure",
        explanation: "Rate stress adds only slight liquidity pressure in the sample event."
      },
      {
        source: "liquidity",
        target: "credit",
        relationship_type: "funding_availability",
        weight: 0.16,
        delay: 1,
        confidence: 0.72,
        direction: "pressure",
        explanation: "Liquidity stress can tighten credit availability."
      },
      {
        source: "credit",
        target: "regional_banks",
        relationship_type: "loan_book_pressure",
        weight: 0.34,
        delay: 1,
        confidence: 0.82,
        direction: "pressure",
        explanation:
          "Credit stress can flow back into regional bank balance-sheet pressure."
      },
      {
        source: "credit",
        target: "consumer",
        relationship_type: "household_debt_service",
        weight: 0.3,
        delay: 1,
        confidence: 0.78,
        direction: "pressure",
        explanation: "Tighter credit can raise consumer debt-service pressure."
      },
      {
        source: "housing",
        target: "consumer",
        relationship_type: "housing_wealth_and_affordability",
        weight: 0.3,
        delay: 2,
        confidence: 0.76,
        direction: "pressure",
        explanation: "Housing stress can reach consumers with a lag."
      },
      {
        source: "housing",
        target: "homebuilders",
        relationship_type: "new_home_demand",
        weight: 0.34,
        delay: 1,
        confidence: 0.88,
        direction: "pressure",
        explanation: "Housing demand pressure transmits into builder activity."
      },
      {
        source: "homebuilders",
        target: "labor",
        relationship_type: "construction_employment",
        weight: 0.2,
        delay: 2,
        confidence: 0.7,
        direction: "pressure",
        explanation:
          "Builder stress can affect labor with a slower construction-employment lag."
      },
      {
        source: "consumer",
        target: "labor",
        relationship_type: "demand_to_hiring",
        weight: 0.18,
        delay: 2,
        confidence: 0.68,
        direction: "pressure",
        explanation: "Consumer demand pressure can eventually soften labor conditions."
      },
      {
        source: "energy",
        target: "inflation",
        relationship_type: "input_cost_pass_through",
        weight: 0.26,
        delay: 1,
        confidence: 0.7,
        direction: "pressure",
        explanation: "Energy stress can add to inflation heat."
      },
      {
        source: "commodities",
        target: "inflation",
        relationship_type: "broad_input_costs",
        weight: 0.22,
        delay: 1,
        confidence: 0.66,
        direction: "pressure",
        explanation: "Commodity stress can contribute to broad price pressure."
      },
      {
        source: "inflation",
        target: "rates",
        relationship_type: "policy_reaction_function",
        weight: 0.1,
        delay: 1,
        confidence: 0.6,
        direction: "pressure",
        explanation: "Inflation heat can keep policy-rate stress elevated."
      },
      {
        source: "market_sentiment",
        target: "credit",
        relationship_type: "risk_appetite",
        weight: 0.12,
        delay: 1,
        confidence: 0.62,
        direction: "pressure",
        explanation: "Risk-off sentiment can marginally pressure credit availability."
      }
    ]
  },
  event: {
    id: "fed-rate-hike-v0",
    label: "Fed rate hike",
    origin: "rates",
    summary:
      "A local sample shock that starts in Rates and flows through rate-sensitive branches.",
    description:
      "This event is a stylized tightening shock. It is not calibrated to live data and does not imply market-action guidance.",
    shocks: [
      {
        nodeId: "rates",
        shock: 72,
        delay: 0,
        duration: 2,
        note: "The policy-rate node receives the primary shock."
      },
      {
        nodeId: "housing",
        shock: 16,
        delay: 0,
        duration: 1,
        note: "Housing receives immediate affordability pressure."
      },
      {
        nodeId: "credit",
        shock: 11,
        delay: 0,
        duration: 1,
        note: "Credit receives debt-service pressure."
      },
      {
        nodeId: "regional_banks",
        shock: 9,
        delay: 0,
        duration: 1,
        note: "Regional banks receive first-order rate sensitivity pressure."
      },
      {
        nodeId: "homebuilders",
        shock: 14,
        delay: 0,
        duration: 1,
        note: "Homebuilders receive rate-sensitive demand pressure."
      },
      {
        nodeId: "consumer",
        shock: 5,
        delay: 1,
        duration: 1,
        note: "Consumer pressure appears after housing and credit begin transmitting."
      },
      {
        nodeId: "liquidity",
        shock: 1,
        delay: 0,
        duration: 1,
        note: "Liquidity is only slightly pressured in V0."
      }
    ]
  },
  events: [
    {
      id: "fed-rate-hike-v0",
      label: "Fed rate hike",
      origin: "rates",
      summary:
        "A local sample shock that starts in Rates and flows through rate-sensitive branches.",
      description:
        "This event is a stylized tightening shock. It is not calibrated to live data and does not imply market-action guidance.",
      shocks: [
        {
          nodeId: "rates",
          shock: 72,
          delay: 0,
          duration: 2,
          note: "The policy-rate node receives the primary shock."
        },
        {
          nodeId: "housing",
          shock: 16,
          delay: 0,
          duration: 1,
          note: "Housing receives immediate affordability pressure."
        },
        {
          nodeId: "credit",
          shock: 11,
          delay: 0,
          duration: 1,
          note: "Credit receives debt-service pressure."
        },
        {
          nodeId: "regional_banks",
          shock: 9,
          delay: 0,
          duration: 1,
          note: "Regional banks receive first-order rate sensitivity pressure."
        },
        {
          nodeId: "homebuilders",
          shock: 14,
          delay: 0,
          duration: 1,
          note: "Homebuilders receive rate-sensitive demand pressure."
        },
        {
          nodeId: "consumer",
          shock: 5,
          delay: 1,
          duration: 1,
          note: "Consumer pressure appears after housing and credit begin transmitting."
        },
        {
          nodeId: "liquidity",
          shock: 1,
          delay: 0,
          duration: 1,
          note: "Liquidity is only slightly pressured in V0."
        }
      ]
    },
    {
      id: "port-strike-v0",
      label: "Port strike and shipping shock",
      origin: "commodities",
      summary:
        "A local sample shock that starts in Commodities and Energy and flows into input-cost pressure.",
      description:
        "This event is a stylized global-shipping and port-disruption shock. It is not calibrated to live data and does not imply market-action guidance.",
      shocks: [
        {
          nodeId: "commodities",
          shock: 55,
          delay: 0,
          duration: 2,
          note: "Port congestion and shipping delays raise broad commodity input-cost pressure."
        },
        {
          nodeId: "energy",
          shock: 40,
          delay: 0,
          duration: 2,
          note: "Shipping disruption compounds energy input-cost pressure alongside commodities."
        }
      ]
    },
    {
      id: "risk-off-sentiment-v0",
      label: "Risk-off sentiment shock",
      origin: "market_sentiment",
      summary:
        "A local sample shock that starts in Market Sentiment and flows into credit intermediation.",
      description:
        "This event is a stylized risk-appetite shock. It is not calibrated to live data and does not imply market-action guidance.",
      shocks: [
        {
          nodeId: "market_sentiment",
          shock: 75,
          delay: 0,
          duration: 2,
          note: "Broad risk-off sentiment pressures the simplified macro graph."
        }
      ]
    }
  ]
};
