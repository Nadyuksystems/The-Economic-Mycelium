var SAMPLE_GRAPH = {
  "graph": {
    "nodes": [
      {
        "id": "rates",
        "label": "Rates",
        "type": "policy",
        "cluster": "monetary",
        "stress": 28,
        "liquidity": 45,
        "inflation_heat": 42,
        "credit_stress": 30,
        "volatility": 36,
        "growth_pressure": 25,
        "resilience": 1.5,
        "description": "Policy-rate channel that transmits tighter financing conditions into rate-sensitive activity.",
        "evidence": [
          "Sample-only proxy for policy-rate pressure.",
          "Higher rates increase discount-rate and debt-service pressure in this toy model."
        ]
      },
      {
        "id": "liquidity",
        "label": "Liquidity",
        "type": "funding",
        "cluster": "monetary",
        "stress": 24,
        "liquidity": 66,
        "inflation_heat": 22,
        "credit_stress": 26,
        "volatility": 28,
        "growth_pressure": 21,
        "resilience": 1.2,
        "description": "Funding availability and market plumbing conditions for the simplified graph.",
        "evidence": [
          "Local sample assumes liquidity is not the source of the rate-hike shock.",
          "Slight pressure can appear through the rates branch."
        ]
      },
      {
        "id": "inflation",
        "label": "Inflation",
        "type": "macro",
        "cluster": "price_level",
        "stress": 36,
        "liquidity": 42,
        "inflation_heat": 68,
        "credit_stress": 24,
        "volatility": 35,
        "growth_pressure": 32,
        "resilience": 2,
        "description": "Price-pressure node that can influence the rate reaction function.",
        "evidence": [
          "Sample-only inflation heat starts elevated.",
          "No live CPI, PCE, wage, or survey data is used."
        ]
      },
      {
        "id": "credit",
        "label": "Credit",
        "type": "financial",
        "cluster": "credit_cycle",
        "stress": 30,
        "liquidity": 43,
        "inflation_heat": 28,
        "credit_stress": 52,
        "volatility": 39,
        "growth_pressure": 36,
        "resilience": 1.5,
        "description": "Aggregate credit conditions and debt-service stress across the sample economy.",
        "evidence": [
          "Rate shocks lift borrowing costs in the local scenario.",
          "Credit stress can feed regional banks and consumers with a delay."
        ]
      },
      {
        "id": "housing",
        "label": "Housing",
        "type": "real_asset",
        "cluster": "rate_sensitive",
        "stress": 32,
        "liquidity": 38,
        "inflation_heat": 30,
        "credit_stress": 45,
        "volatility": 42,
        "growth_pressure": 48,
        "resilience": 1.2,
        "description": "Rate-sensitive housing demand, affordability, and transaction-volume pressure.",
        "evidence": [
          "Local scenario assumes mortgage-rate sensitivity.",
          "Housing pressure can transmit into consumers and homebuilders."
        ]
      },
      {
        "id": "labor",
        "label": "Labor",
        "type": "macro",
        "cluster": "real_economy",
        "stress": 22,
        "liquidity": 50,
        "inflation_heat": 34,
        "credit_stress": 24,
        "volatility": 24,
        "growth_pressure": 30,
        "resilience": 1.5,
        "description": "Employment and income resilience, modeled as a delayed receiver of demand pressure.",
        "evidence": [
          "Sample model treats labor as slower moving than credit or housing.",
          "Stress reaches labor through consumer and homebuilder branches."
        ]
      },
      {
        "id": "energy",
        "label": "Energy",
        "type": "commodity",
        "cluster": "input_costs",
        "stress": 31,
        "liquidity": 44,
        "inflation_heat": 58,
        "credit_stress": 22,
        "volatility": 54,
        "growth_pressure": 27,
        "resilience": 2,
        "description": "Energy price and input-cost pressure in the simplified macro map.",
        "evidence": [
          "Energy is included as a local sample inflation-input node.",
          "No live futures or spot data is used."
        ]
      },
      {
        "id": "commodities",
        "label": "Commodities",
        "type": "commodity",
        "cluster": "input_costs",
        "stress": 27,
        "liquidity": 46,
        "inflation_heat": 49,
        "credit_stress": 20,
        "volatility": 45,
        "growth_pressure": 25,
        "resilience": 2,
        "description": "Broad commodity input pressure that can add to inflation heat.",
        "evidence": [
          "Static placeholder for future input-cost indicators.",
          "No real commodity API is connected."
        ]
      },
      {
        "id": "consumer",
        "label": "Consumer",
        "type": "household",
        "cluster": "demand",
        "stress": 28,
        "liquidity": 48,
        "inflation_heat": 37,
        "credit_stress": 35,
        "volatility": 31,
        "growth_pressure": 39,
        "resilience": 1.5,
        "description": "Household demand, affordability, and debt-service pressure.",
        "evidence": [
          "Consumer stress arrives after credit and housing pressure.",
          "The V0 scenario uses a small delayed direct shock only."
        ]
      },
      {
        "id": "regional_banks",
        "label": "Regional Banks",
        "type": "financial",
        "cluster": "credit_intermediaries",
        "stress": 30,
        "liquidity": 40,
        "inflation_heat": 24,
        "credit_stress": 57,
        "volatility": 46,
        "growth_pressure": 34,
        "resilience": 1.2,
        "description": "Funding, deposit, and asset-sensitivity pressure for smaller banking intermediaries.",
        "evidence": [
          "Rate and credit stress branches both feed this node.",
          "This is a stylized local sample and not a bank-risk model."
        ]
      },
      {
        "id": "homebuilders",
        "label": "Homebuilders",
        "type": "sector",
        "cluster": "rate_sensitive",
        "stress": 30,
        "liquidity": 35,
        "inflation_heat": 29,
        "credit_stress": 43,
        "volatility": 49,
        "growth_pressure": 54,
        "resilience": 1,
        "description": "Rate-sensitive building activity exposed to housing demand and financing conditions.",
        "evidence": [
          "Homebuilders receive pressure from both rates and housing.",
          "Local sample treats the node as highly rate sensitive."
        ]
      },
      {
        "id": "market_sentiment",
        "label": "Market Sentiment",
        "type": "sentiment",
        "cluster": "risk_appetite",
        "stress": 34,
        "liquidity": 52,
        "inflation_heat": 30,
        "credit_stress": 32,
        "volatility": 60,
        "growth_pressure": 33,
        "resilience": 1.5,
        "description": "Risk appetite and volatility mood in the simplified macro graph.",
        "evidence": [
          "Static placeholder for future survey, volatility, and spread context.",
          "V0 does not generate market-action language."
        ]
      },
      {
        "id": "gics_software",
        "label": "Software & Services",
        "type": "sector",
        "cluster": "technology",
        "gics_code": "4510",
        "gics_sector": "Information Technology",
        "leverage_ratio": 1.4,
        "beta_sensitivity": 1.25,
        "stress": 22,
        "liquidity": 68,
        "inflation_heat": 20,
        "credit_stress": 22,
        "volatility": 32,
        "growth_pressure": 25,
        "resilience": 1.5,
        "description": "Enterprise software, SaaS platforms, and digital cloud infrastructure.",
        "evidence": [
          "High recurring revenue margins with elevated valuation discount sensitivity."
        ]
      },
      {
        "id": "gics_hardware_semi",
        "label": "Semiconductors & Hardware",
        "type": "sector",
        "cluster": "technology",
        "gics_code": "4530",
        "gics_sector": "Information Technology",
        "leverage_ratio": 1.8,
        "beta_sensitivity": 1.4,
        "stress": 35,
        "liquidity": 55,
        "inflation_heat": 32,
        "credit_stress": 30,
        "volatility": 48,
        "growth_pressure": 42,
        "resilience": 1.2,
        "description": "Semiconductor fabrication, microchips, and technology hardware assembly.",
        "evidence": [
          "Subject to global supply chain lead times and foundry capacity limits."
        ]
      },
      {
        "id": "gics_it_services",
        "label": "IT Services & Consulting",
        "type": "sector",
        "cluster": "technology",
        "gics_code": "451020",
        "gics_sector": "Information Technology",
        "leverage_ratio": 1.5,
        "beta_sensitivity": 1.05,
        "stress": 24,
        "liquidity": 62,
        "inflation_heat": 24,
        "credit_stress": 25,
        "volatility": 28,
        "growth_pressure": 30,
        "resilience": 1.3,
        "description": "Digital transformation consulting and tech implementation services.",
        "evidence": [
          "Enterprise IT capex spend maps directly to corporate earnings outlooks."
        ]
      },
      {
        "id": "gics_banks",
        "label": "Diversified Banks",
        "type": "sector",
        "cluster": "financials",
        "gics_code": "4010",
        "gics_sector": "Financials",
        "leverage_ratio": 9.5,
        "beta_sensitivity": 1.15,
        "stress": 38,
        "liquidity": 42,
        "inflation_heat": 28,
        "credit_stress": 45,
        "volatility": 40,
        "growth_pressure": 36,
        "resilience": 1.1,
        "description": "Global systemic and money-center banking institutions.",
        "evidence": [
          "NIM expansion balanced against credit default loss provisions."
        ]
      },
      {
        "id": "gics_diversified_financials",
        "label": "Capital Markets & Asset Mgmt",
        "type": "sector",
        "cluster": "financials",
        "gics_code": "4020",
        "gics_sector": "Financials",
        "leverage_ratio": 4.2,
        "beta_sensitivity": 1.3,
        "stress": 32,
        "liquidity": 58,
        "inflation_heat": 22,
        "credit_stress": 34,
        "volatility": 44,
        "growth_pressure": 32,
        "resilience": 1.2,
        "description": "Investment banking, market-making, and asset management firms.",
        "evidence": [
          "AUM fee revenues follow equity market levels and deal volumes."
        ]
      },
      {
        "id": "gics_insurance",
        "label": "Insurance Carriers",
        "type": "sector",
        "cluster": "financials",
        "gics_code": "4030",
        "gics_sector": "Financials",
        "leverage_ratio": 3.1,
        "beta_sensitivity": 0.85,
        "stress": 26,
        "liquidity": 65,
        "inflation_heat": 30,
        "credit_stress": 24,
        "volatility": 26,
        "growth_pressure": 28,
        "resilience": 1.4,
        "description": "Property, casualty, life, and health insurance underwriters.",
        "evidence": [
          "Benefit from higher investment yields on fixed-income float portfolios."
        ]
      },
      {
        "id": "gics_oil_gas_exploration",
        "label": "Oil & Gas Exploration",
        "type": "sector",
        "cluster": "energy_sector",
        "gics_code": "101010",
        "gics_sector": "Energy",
        "leverage_ratio": 2.2,
        "beta_sensitivity": 1.45,
        "stress": 42,
        "liquidity": 50,
        "inflation_heat": 62,
        "credit_stress": 38,
        "volatility": 58,
        "growth_pressure": 40,
        "resilience": 1.1,
        "description": "Upstream oil and natural gas exploration and production.",
        "evidence": [
          "Cash flow scales directly with WTI and Brent crude benchmark pricing."
        ]
      },
      {
        "id": "gics_oil_gas_equipment",
        "label": "Oilfield Services",
        "type": "sector",
        "cluster": "energy_sector",
        "gics_code": "101020",
        "gics_sector": "Energy",
        "leverage_ratio": 2.8,
        "beta_sensitivity": 1.6,
        "stress": 46,
        "liquidity": 44,
        "inflation_heat": 55,
        "credit_stress": 42,
        "volatility": 64,
        "growth_pressure": 46,
        "resilience": 1.0,
        "description": "Drilling rigs, pressure pumping, and oilfield equipment supply.",
        "evidence": [
          "Rig counts respond to producer capex budgets with a 1-quarter lag."
        ]
      },
      {
        "id": "gics_renewable_energy",
        "label": "Renewable Clean Energy",
        "type": "sector",
        "cluster": "energy_sector",
        "gics_code": "101030",
        "gics_sector": "Energy",
        "leverage_ratio": 3.4,
        "beta_sensitivity": 1.35,
        "stress": 38,
        "liquidity": 48,
        "inflation_heat": 35,
        "credit_stress": 36,
        "volatility": 52,
        "growth_pressure": 50,
        "resilience": 1.2,
        "description": "Solar PV manufacturing, wind turbines, and clean power generation.",
        "evidence": [
          "Capital intensive installations sensitive to long-term interest rates."
        ]
      },
      {
        "id": "gics_aerospace_defense",
        "label": "Aerospace & Defense",
        "type": "sector",
        "cluster": "industrials_sector",
        "gics_code": "201010",
        "gics_sector": "Industrials",
        "leverage_ratio": 2.4,
        "beta_sensitivity": 0.75,
        "stress": 22,
        "liquidity": 60,
        "inflation_heat": 28,
        "credit_stress": 20,
        "volatility": 24,
        "growth_pressure": 22,
        "resilience": 1.5,
        "description": "Commercial aircraft, defense systems, and military hardware contracts.",
        "evidence": [
          "Multi-year government procurement backlogs offer defensive revenue visibility."
        ]
      },
      {
        "id": "gics_building_products",
        "label": "Building Products",
        "type": "sector",
        "cluster": "industrials_sector",
        "gics_code": "201020",
        "gics_sector": "Industrials",
        "leverage_ratio": 2.1,
        "beta_sensitivity": 1.2,
        "stress": 36,
        "liquidity": 50,
        "inflation_heat": 38,
        "credit_stress": 34,
        "volatility": 42,
        "growth_pressure": 48,
        "resilience": 1.2,
        "description": "HVAC equipment, roofing materials, and construction supplies.",
        "evidence": [
          "Directly tied to new housing starts and commercial real estate build-outs."
        ]
      },
      {
        "id": "gics_transportation",
        "label": "Freight & Logistics",
        "type": "sector",
        "cluster": "industrials_sector",
        "gics_code": "2030",
        "gics_sector": "Industrials",
        "leverage_ratio": 2.5,
        "beta_sensitivity": 1.3,
        "stress": 40,
        "liquidity": 48,
        "inflation_heat": 45,
        "credit_stress": 32,
        "volatility": 46,
        "growth_pressure": 44,
        "resilience": 1.1,
        "description": "Rail freight, intermodal trucking, air cargo, and ocean shipping lines.",
        "evidence": [
          "Volumes reflect real economic throughput and port bottleneck disruptions."
        ]
      },
      {
        "id": "gics_automotive",
        "label": "Automobiles & Components",
        "type": "sector",
        "cluster": "consumer_discretionary",
        "gics_code": "2510",
        "gics_sector": "Consumer Discretionary",
        "leverage_ratio": 2.9,
        "beta_sensitivity": 1.38,
        "stress": 44,
        "liquidity": 45,
        "inflation_heat": 36,
        "credit_stress": 42,
        "volatility": 50,
        "growth_pressure": 52,
        "resilience": 1.1,
        "description": "Vehicle OEMs, EV manufacturers, and auto component suppliers.",
        "evidence": [
          "Highly sensitive to auto loan interest rates and chip supply availability."
        ]
      },
      {
        "id": "gics_retail",
        "label": "Broadline & Specialty Retail",
        "type": "sector",
        "cluster": "consumer_discretionary",
        "gics_code": "2550",
        "gics_sector": "Consumer Discretionary",
        "leverage_ratio": 2.3,
        "beta_sensitivity": 1.18,
        "stress": 38,
        "liquidity": 52,
        "inflation_heat": 42,
        "credit_stress": 38,
        "volatility": 42,
        "growth_pressure": 46,
        "resilience": 1.2,
        "description": "E-commerce platforms, department stores, and specialty retailers.",
        "evidence": [
          "Exposed to consumer discretionary credit burdens and shipping container rates."
        ]
      },
      {
        "id": "gics_hotels_leisure",
        "label": "Hotels, Restaurants & Leisure",
        "type": "sector",
        "cluster": "consumer_discretionary",
        "gics_code": "2530",
        "gics_sector": "Consumer Discretionary",
        "leverage_ratio": 3.2,
        "beta_sensitivity": 1.28,
        "stress": 35,
        "liquidity": 48,
        "inflation_heat": 38,
        "credit_stress": 36,
        "volatility": 45,
        "growth_pressure": 40,
        "resilience": 1.2,
        "description": "Hospitality chains, resort operators, and food service dining.",
        "evidence": [
          "Consumer travel budgets tighten quickly during real wage contraction."
        ]
      },
      {
        "id": "gics_food_beverage",
        "label": "Food & Staple Retailing",
        "type": "sector",
        "cluster": "consumer_staples",
        "gics_code": "3010",
        "gics_sector": "Consumer Staples",
        "leverage_ratio": 1.7,
        "beta_sensitivity": 0.6,
        "stress": 18,
        "liquidity": 68,
        "inflation_heat": 35,
        "credit_stress": 18,
        "volatility": 20,
        "growth_pressure": 20,
        "resilience": 1.6,
        "description": "Grocery stores, packaged food manufacturers, and household essentials.",
        "evidence": [
          "Inelastic end-user demand provides defensive margin stability."
        ]
      },
      {
        "id": "gics_household_products",
        "label": "Household Products",
        "type": "sector",
        "cluster": "consumer_staples",
        "gics_code": "3030",
        "gics_sector": "Consumer Staples",
        "leverage_ratio": 1.8,
        "beta_sensitivity": 0.65,
        "stress": 20,
        "liquidity": 65,
        "inflation_heat": 32,
        "credit_stress": 20,
        "volatility": 22,
        "growth_pressure": 22,
        "resilience": 1.5,
        "description": "Personal care, cleaning products, and consumer paper goods.",
        "evidence": [
          "Strong brand pricing power pass-through against input cost inflation."
        ]
      },
      {
        "id": "gics_pharmaceuticals",
        "label": "Pharmaceuticals",
        "type": "sector",
        "cluster": "healthcare",
        "gics_code": "352010",
        "gics_sector": "Health Care",
        "leverage_ratio": 1.6,
        "beta_sensitivity": 0.55,
        "stress": 16,
        "liquidity": 72,
        "inflation_heat": 22,
        "credit_stress": 16,
        "volatility": 18,
        "growth_pressure": 18,
        "resilience": 1.7,
        "description": "Global prescription drugs and therapeutic treatments.",
        "evidence": [
          "Defensive cash flows insulated from broader economic downturns."
        ]
      },
      {
        "id": "gics_biotechnology",
        "label": "Biotechnology",
        "type": "sector",
        "cluster": "healthcare",
        "gics_code": "352020",
        "gics_sector": "Health Care",
        "leverage_ratio": 1.3,
        "beta_sensitivity": 1.22,
        "stress": 30,
        "liquidity": 55,
        "inflation_heat": 20,
        "credit_stress": 28,
        "volatility": 52,
        "growth_pressure": 38,
        "resilience": 1.3,
        "description": "Clinical R&D, gene therapy, and novel biopharmaceutical platforms.",
        "evidence": [
          "High capital burn rate sensitive to biotech venture funding markets."
        ]
      },
      {
        "id": "gics_healthcare_equipment",
        "label": "Medical Devices & Supplies",
        "type": "sector",
        "cluster": "healthcare",
        "gics_code": "351010",
        "gics_sector": "Health Care",
        "leverage_ratio": 1.9,
        "beta_sensitivity": 0.8,
        "stress": 22,
        "liquidity": 64,
        "inflation_heat": 26,
        "credit_stress": 20,
        "volatility": 24,
        "growth_pressure": 24,
        "resilience": 1.5,
        "description": "Surgical instruments, diagnostic equipment, and hospital supplies.",
        "evidence": [
          "Elective procedure volume tracks healthcare facility staffing capacity."
        ]
      },
      {
        "id": "gics_metals_mining",
        "label": "Metals & Mining",
        "type": "sector",
        "cluster": "materials",
        "gics_code": "151040",
        "gics_sector": "Materials",
        "leverage_ratio": 2.0,
        "beta_sensitivity": 1.35,
        "stress": 38,
        "liquidity": 52,
        "inflation_heat": 58,
        "credit_stress": 32,
        "volatility": 52,
        "growth_pressure": 42,
        "resilience": 1.2,
        "description": "Industrial metals, iron ore, copper, and precious metal extraction.",
        "evidence": [
          "Direct price realization linkage to copper and commodity indices."
        ]
      },
      {
        "id": "gics_chemicals",
        "label": "Specialty & Basic Chemicals",
        "type": "sector",
        "cluster": "materials",
        "gics_code": "151010",
        "gics_sector": "Materials",
        "leverage_ratio": 2.2,
        "beta_sensitivity": 1.15,
        "stress": 34,
        "liquidity": 55,
        "inflation_heat": 48,
        "credit_stress": 28,
        "volatility": 38,
        "growth_pressure": 38,
        "resilience": 1.3,
        "description": "Petrochemicals, industrial gases, and agricultural fertilizers.",
        "evidence": [
          "Energy feedstock cost pass-through influences manufacturing margins."
        ]
      },
      {
        "id": "gics_utilities",
        "label": "Electric & Gas Utilities",
        "type": "sector",
        "cluster": "utilities_sector",
        "gics_code": "5510",
        "gics_sector": "Utilities",
        "leverage_ratio": 4.5,
        "beta_sensitivity": 0.5,
        "stress": 28,
        "liquidity": 48,
        "inflation_heat": 32,
        "credit_stress": 30,
        "volatility": 22,
        "growth_pressure": 25,
        "resilience": 1.4,
        "description": "Regulated electric, gas, and water distribution utilities.",
        "evidence": [
          "High capital expenditures funded by debt makes yield sensitivity notable."
        ]
      },
      {
        "id": "gics_reits",
        "label": "Real Estate Investment Trusts",
        "type": "sector",
        "cluster": "real_estate_sector",
        "gics_code": "6010",
        "gics_sector": "Real Estate",
        "leverage_ratio": 5.8,
        "beta_sensitivity": 0.95,
        "stress": 42,
        "liquidity": 42,
        "inflation_heat": 30,
        "credit_stress": 48,
        "volatility": 36,
        "growth_pressure": 45,
        "resilience": 1.1,
        "description": "Commercial, industrial, residential, and retail property REITs.",
        "evidence": [
          "Cap rates expand under higher benchmark risk-free discount rates."
        ]
      },
      {
        "id": "choke_suez",
        "label": "Suez Canal Corridor",
        "type": "corridor",
        "cluster": "supply_chain_corridor",
        "stress": 32,
        "liquidity": 40,
        "inflation_heat": 55,
        "credit_stress": 25,
        "volatility": 50,
        "growth_pressure": 45,
        "resilience": 1.1,
        "description": "Critical maritime container trade link between Asia, Europe, and US East Coast.",
        "evidence": [
          "Major bottleneck for container shipping and crude oil transit."
        ],
        "throughput_capacity_pct": 0.85,
        "transit_delay_days": 4,
        "freight_rate_multiplier": 1.4,
        "chokepoint_type": "maritime_canal"
      },
      {
        "id": "choke_panama",
        "label": "Panama Canal Transit",
        "type": "corridor",
        "cluster": "supply_chain_corridor",
        "stress": 38,
        "liquidity": 38,
        "inflation_heat": 58,
        "credit_stress": 28,
        "volatility": 52,
        "growth_pressure": 48,
        "resilience": 1.0,
        "description": "Freshwater draught bottleneck connecting Pacific trade with Atlantic and US Gulf ports.",
        "evidence": [
          "Draught restrictions cause vessel queuing and freight surcharges."
        ],
        "throughput_capacity_pct": 0.8,
        "transit_delay_days": 6,
        "freight_rate_multiplier": 1.5,
        "chokepoint_type": "maritime_canal"
      },
      {
        "id": "choke_malacca",
        "label": "Strait of Malacca",
        "type": "corridor",
        "cluster": "supply_chain_corridor",
        "stress": 30,
        "liquidity": 45,
        "inflation_heat": 48,
        "credit_stress": 22,
        "volatility": 42,
        "growth_pressure": 38,
        "resilience": 1.2,
        "description": "Primary maritime oil and raw material transit corridor for East Asia.",
        "evidence": [
          "High density shipping lane for Middle East oil supplies."
        ],
        "throughput_capacity_pct": 0.9,
        "transit_delay_days": 2,
        "freight_rate_multiplier": 1.2,
        "chokepoint_type": "strait"
      },
      {
        "id": "freight_container_index",
        "label": "Container Freight Index",
        "type": "supply_chain",
        "cluster": "supply_chain_corridor",
        "stress": 35,
        "liquidity": 50,
        "inflation_heat": 60,
        "credit_stress": 30,
        "volatility": 55,
        "growth_pressure": 40,
        "resilience": 1.1,
        "description": "Global ocean container freight rate benchmark (FBX / Drewry).",
        "evidence": [
          "Spikes in container rates pass directly into landed retail inventory costs."
        ],
        "throughput_capacity_pct": 0.75,
        "transit_delay_days": 8,
        "freight_rate_multiplier": 1.8,
        "chokepoint_type": "shipping_index"
      },
      {
        "id": "port_congestion_la_lb",
        "label": "LA/Long Beach Port Node",
        "type": "supply_chain",
        "cluster": "supply_chain_corridor",
        "stress": 40,
        "liquidity": 42,
        "inflation_heat": 52,
        "credit_stress": 26,
        "volatility": 48,
        "growth_pressure": 46,
        "resilience": 1.1,
        "description": "Primary US West Coast intermodal gateway for trans-Pacific imports.",
        "evidence": [
          "Vessel dwell times and rail yard congestion bottleneck import flows."
        ],
        "throughput_capacity_pct": 0.78,
        "transit_delay_days": 7,
        "freight_rate_multiplier": 1.5,
        "chokepoint_type": "port_terminal"
      },
      {
        "id": "semiconductor_supply_chain",
        "label": "Semiconductors & Foundry Bottleneck",
        "type": "supply_chain",
        "cluster": "supply_chain_corridor",
        "stress": 42,
        "liquidity": 48,
        "inflation_heat": 40,
        "credit_stress": 32,
        "volatility": 50,
        "growth_pressure": 55,
        "resilience": 1.0,
        "description": "Advanced node foundry capacity, substrate availability, and packaging leads.",
        "evidence": [
          "Critical dependency for tech hardware and automotive OEMs."
        ],
        "throughput_capacity_pct": 0.82,
        "transit_delay_days": 14,
        "freight_rate_multiplier": 1.6,
        "chokepoint_type": "manufacturing_fab"
      }
    ],
    "edges": [
      {
        "source": "rates",
        "target": "housing",
        "relationship_type": "mortgage_affordability",
        "weight": 0.64,
        "delay": 1,
        "confidence": 0.92,
        "direction": "pressure",
        "explanation": "Higher rates increase financing pressure on housing activity."
      },
      {
        "source": "rates",
        "target": "credit",
        "relationship_type": "debt_service_cost",
        "weight": 0.48,
        "delay": 1,
        "confidence": 0.9,
        "direction": "pressure",
        "explanation": "Policy-rate stress can lift borrowing costs and tighten credit conditions."
      },
      {
        "source": "rates",
        "target": "regional_banks",
        "relationship_type": "asset_liability_sensitivity",
        "weight": 0.42,
        "delay": 1,
        "confidence": 0.86,
        "direction": "pressure",
        "explanation": "Rate stress can pressure funding, securities marks, and lending capacity."
      },
      {
        "source": "rates",
        "target": "homebuilders",
        "relationship_type": "rate_sensitive_demand",
        "weight": 0.58,
        "delay": 1,
        "confidence": 0.88,
        "direction": "pressure",
        "explanation": "Homebuilders are exposed to financing costs and mortgage affordability."
      },
      {
        "source": "rates",
        "target": "liquidity",
        "relationship_type": "funding_tightness",
        "weight": 0.05,
        "delay": 1,
        "confidence": 0.75,
        "direction": "pressure",
        "explanation": "Rate stress adds only slight liquidity pressure in the sample event."
      },
      {
        "source": "liquidity",
        "target": "credit",
        "relationship_type": "funding_availability",
        "weight": 0.16,
        "delay": 1,
        "confidence": 0.72,
        "direction": "pressure",
        "explanation": "Liquidity stress can tighten credit availability."
      },
      {
        "source": "credit",
        "target": "regional_banks",
        "relationship_type": "loan_book_pressure",
        "weight": 0.34,
        "delay": 1,
        "confidence": 0.82,
        "direction": "pressure",
        "explanation": "Credit stress can flow back into regional bank balance-sheet pressure."
      },
      {
        "source": "credit",
        "target": "consumer",
        "relationship_type": "household_debt_service",
        "weight": 0.3,
        "delay": 1,
        "confidence": 0.78,
        "direction": "pressure",
        "explanation": "Tighter credit can raise consumer debt-service pressure."
      },
      {
        "source": "housing",
        "target": "consumer",
        "relationship_type": "housing_wealth_and_affordability",
        "weight": 0.3,
        "delay": 2,
        "confidence": 0.76,
        "direction": "pressure",
        "explanation": "Housing stress can reach consumers with a lag."
      },
      {
        "source": "housing",
        "target": "homebuilders",
        "relationship_type": "new_home_demand",
        "weight": 0.34,
        "delay": 1,
        "confidence": 0.88,
        "direction": "pressure",
        "explanation": "Housing demand pressure transmits into builder activity."
      },
      {
        "source": "homebuilders",
        "target": "labor",
        "relationship_type": "construction_employment",
        "weight": 0.2,
        "delay": 2,
        "confidence": 0.7,
        "direction": "pressure",
        "explanation": "Builder stress can affect labor with a slower construction-employment lag."
      },
      {
        "source": "consumer",
        "target": "labor",
        "relationship_type": "demand_to_hiring",
        "weight": 0.18,
        "delay": 2,
        "confidence": 0.68,
        "direction": "pressure",
        "explanation": "Consumer demand pressure can eventually soften labor conditions."
      },
      {
        "source": "energy",
        "target": "inflation",
        "relationship_type": "input_cost_pass_through",
        "weight": 0.26,
        "delay": 1,
        "confidence": 0.7,
        "direction": "pressure",
        "explanation": "Energy stress can add to inflation heat."
      },
      {
        "source": "commodities",
        "target": "inflation",
        "relationship_type": "broad_input_costs",
        "weight": 0.22,
        "delay": 1,
        "confidence": 0.66,
        "direction": "pressure",
        "explanation": "Commodity stress can contribute to broad price pressure."
      },
      {
        "source": "inflation",
        "target": "rates",
        "relationship_type": "policy_reaction_function",
        "weight": 0.1,
        "delay": 1,
        "confidence": 0.6,
        "direction": "pressure",
        "explanation": "Inflation heat can keep policy-rate stress elevated."
      },
      {
        "source": "market_sentiment",
        "target": "credit",
        "relationship_type": "risk_appetite",
        "weight": 0.12,
        "delay": 1,
        "confidence": 0.62,
        "direction": "pressure",
        "explanation": "Risk-off sentiment can marginally pressure credit availability."
      },
      {
        "source": "rates",
        "target": "gics_banks",
        "relationship_type": "yield_curve_and_deposits",
        "weight": 0.35,
        "delay": 1,
        "confidence": 0.85,
        "direction": "pressure",
        "explanation": "Rapid rate hikes elevate deposit competition and bank funding costs."
      },
      {
        "source": "rates",
        "target": "gics_reits",
        "relationship_type": "cap_rate_expansion",
        "weight": 0.4,
        "delay": 1,
        "confidence": 0.88,
        "direction": "pressure",
        "explanation": "High discount rates lower real estate property valuations."
      },
      {
        "source": "rates",
        "target": "gics_utilities",
        "relationship_type": "debt_refinancing_cost",
        "weight": 0.3,
        "delay": 1,
        "confidence": 0.8,
        "direction": "pressure",
        "explanation": "Refinancing heavy capital expenditure debt burdens utility margins."
      },
      {
        "source": "rates",
        "target": "gics_software",
        "relationship_type": "valuation_multiple_compression",
        "weight": 0.32,
        "delay": 1,
        "confidence": 0.82,
        "direction": "pressure",
        "explanation": "Higher interest rates compress tech growth multiples."
      },
      {
        "source": "credit",
        "target": "gics_automotive",
        "relationship_type": "auto_loan_origination",
        "weight": 0.3,
        "delay": 1,
        "confidence": 0.8,
        "direction": "pressure",
        "explanation": "Tighter auto lending standards slow vehicle sales volume."
      },
      {
        "source": "credit",
        "target": "gics_retail",
        "relationship_type": "consumer_revolving_credit",
        "weight": 0.28,
        "delay": 1,
        "confidence": 0.78,
        "direction": "pressure",
        "explanation": "Higher credit card interest rates restrain discretionary retail spending."
      },
      {
        "source": "energy",
        "target": "gics_oil_gas_exploration",
        "relationship_type": "commodity_pricing_cycle",
        "weight": 0.45,
        "delay": 0,
        "confidence": 0.9,
        "direction": "pressure",
        "explanation": "Upstream oil & gas revenues track raw energy prices directly."
      },
      {
        "source": "energy",
        "target": "gics_transportation",
        "relationship_type": "fuel_input_costs",
        "weight": 0.38,
        "delay": 1,
        "confidence": 0.85,
        "direction": "pressure",
        "explanation": "Diesel and jet fuel price spikes pressure transportation margins."
      },
      {
        "source": "commodities",
        "target": "gics_metals_mining",
        "relationship_type": "resource_realization_price",
        "weight": 0.42,
        "delay": 0,
        "confidence": 0.88,
        "direction": "pressure",
        "explanation": "Industrial metals prices directly drive mining sector earnings."
      },
      {
        "source": "commodities",
        "target": "gics_chemicals",
        "relationship_type": "feedstock_costs",
        "weight": 0.35,
        "delay": 1,
        "confidence": 0.82,
        "direction": "pressure",
        "explanation": "Petrochemical feedstock price increases lower chemical profit margins."
      },
      {
        "source": "freight_container_index",
        "target": "gics_retail",
        "relationship_type": "import_shipping_cost",
        "weight": 0.36,
        "delay": 1,
        "confidence": 0.84,
        "direction": "pressure",
        "explanation": "High ocean freight rates inflate landed retail inventory costs."
      },
      {
        "source": "port_congestion_la_lb",
        "target": "gics_transportation",
        "relationship_type": "intermodal_dwell_delay",
        "weight": 0.4,
        "delay": 1,
        "confidence": 0.86,
        "direction": "pressure",
        "explanation": "Port congestion backs up rail freight and trucking turnarounds."
      },
      {
        "source": "semiconductor_supply_chain",
        "target": "gics_hardware_semi",
        "relationship_type": "fab_lead_times",
        "weight": 0.44,
        "delay": 1,
        "confidence": 0.89,
        "direction": "pressure",
        "explanation": "Foundry bottlenecks delay tech hardware deliveries."
      },
      {
        "source": "semiconductor_supply_chain",
        "target": "gics_automotive",
        "relationship_type": "chip_shortage_assembly",
        "weight": 0.32,
        "delay": 2,
        "confidence": 0.8,
        "direction": "pressure",
        "explanation": "Microcontroller shortages disrupt auto manufacturing lines."
      },
      {
        "source": "choke_suez",
        "target": "freight_container_index",
        "relationship_type": "maritime_rerouting",
        "weight": 0.48,
        "delay": 1,
        "confidence": 0.9,
        "direction": "pressure",
        "explanation": "Suez canal disruptions force Cape of Good Hope rerouting, spiking container rates."
      },
      {
        "source": "choke_panama",
        "target": "port_congestion_la_lb",
        "relationship_type": "cargo_diversion",
        "weight": 0.42,
        "delay": 1,
        "confidence": 0.85,
        "direction": "pressure",
        "explanation": "Panama Canal vessel queues divert container traffic to US West Coast ports."
      }
    ]
  },
  "event": {
    "id": "fed-rate-hike-v0",
    "label": "Fed rate hike",
    "origin": "rates",
    "summary": "A local sample shock that starts in Rates and flows through rate-sensitive branches.",
    "description": "This event is a stylized tightening shock. It is not calibrated to live data and does not imply market-action guidance.",
    "shocks": [
      {
        "nodeId": "rates",
        "shock": 72,
        "delay": 0,
        "duration": 2,
        "note": "The policy-rate node receives the primary shock."
      },
      {
        "nodeId": "housing",
        "shock": 16,
        "delay": 0,
        "duration": 1,
        "note": "Housing receives immediate affordability pressure."
      },
      {
        "nodeId": "credit",
        "shock": 11,
        "delay": 0,
        "duration": 1,
        "note": "Credit receives debt-service pressure."
      },
      {
        "nodeId": "regional_banks",
        "shock": 9,
        "delay": 0,
        "duration": 1,
        "note": "Regional banks receive first-order rate sensitivity pressure."
      },
      {
        "nodeId": "homebuilders",
        "shock": 14,
        "delay": 0,
        "duration": 1,
        "note": "Homebuilders receive rate-sensitive demand pressure."
      },
      {
        "nodeId": "consumer",
        "shock": 5,
        "delay": 1,
        "duration": 1,
        "note": "Consumer pressure appears after housing and credit begin transmitting."
      },
      {
        "nodeId": "liquidity",
        "shock": 1,
        "delay": 0,
        "duration": 1,
        "note": "Liquidity is only slightly pressured in V0."
      }
    ]
  },
  "events": [
    {
      "id": "fed-rate-hike-v0",
      "label": "Fed rate hike",
      "origin": "rates",
      "summary": "A local sample shock that starts in Rates and flows through rate-sensitive branches.",
      "description": "This event is a stylized tightening shock. It is not calibrated to live data and does not imply market-action guidance.",
      "shocks": [
        {
          "nodeId": "rates",
          "shock": 72,
          "delay": 0,
          "duration": 2,
          "note": "The policy-rate node receives the primary shock."
        },
        {
          "nodeId": "housing",
          "shock": 16,
          "delay": 0,
          "duration": 1,
          "note": "Housing receives immediate affordability pressure."
        },
        {
          "nodeId": "credit",
          "shock": 11,
          "delay": 0,
          "duration": 1,
          "note": "Credit receives debt-service pressure."
        },
        {
          "nodeId": "regional_banks",
          "shock": 9,
          "delay": 0,
          "duration": 1,
          "note": "Regional banks receive first-order rate sensitivity pressure."
        },
        {
          "nodeId": "homebuilders",
          "shock": 14,
          "delay": 0,
          "duration": 1,
          "note": "Homebuilders receive rate-sensitive demand pressure."
        },
        {
          "nodeId": "consumer",
          "shock": 5,
          "delay": 1,
          "duration": 1,
          "note": "Consumer pressure appears after housing and credit begin transmitting."
        },
        {
          "nodeId": "liquidity",
          "shock": 1,
          "delay": 0,
          "duration": 1,
          "note": "Liquidity is only slightly pressured in V0."
        }
      ]
    },
    {
      "id": "port-strike-v0",
      "label": "Port strike and shipping shock",
      "origin": "commodities",
      "summary": "A local sample shock that starts in Commodities and Energy and flows into input-cost pressure.",
      "description": "This event is a stylized global-shipping and port-disruption shock. It is not calibrated to live data and does not imply market-action guidance.",
      "shocks": [
        {
          "nodeId": "commodities",
          "shock": 55,
          "delay": 0,
          "duration": 2,
          "note": "Port congestion and shipping delays raise broad commodity input-cost pressure."
        },
        {
          "nodeId": "energy",
          "shock": 40,
          "delay": 0,
          "duration": 2,
          "note": "Shipping disruption compounds energy input-cost pressure alongside commodities."
        }
      ]
    },
    {
      "id": "risk-off-sentiment-v0",
      "label": "Risk-off sentiment shock",
      "origin": "market_sentiment",
      "summary": "A local sample shock that starts in Market Sentiment and flows into credit intermediation.",
      "description": "This event is a stylized risk-appetite shock. It is not calibrated to live data and does not imply market-action guidance.",
      "shocks": [
        {
          "nodeId": "market_sentiment",
          "shock": 75,
          "delay": 0,
          "duration": 2,
          "note": "Broad risk-off sentiment pressures the simplified macro graph."
        }
      ]
    }
  ]
};

if (typeof window !== 'undefined') {
  window.SAMPLE_GRAPH = SAMPLE_GRAPH;
  window.economicMyceliumData = SAMPLE_GRAPH;
}
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { SAMPLE_GRAPH, economicMyceliumData: SAMPLE_GRAPH };
}
