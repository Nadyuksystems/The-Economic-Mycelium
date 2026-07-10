# Blended Research Synthesis V0

the economy is not a spreadsheet. It is a living dependency system. A Fed move, port strike, cyberattack, factory closure, war event, credit seizure, or housing shock does not “hit the market” evenly. It travels through exposed branches. Your product idea is valuable because it tries to make those propagation paths visible.

Now the correction: Google’s plan has the right aesthetic philosophy, but it is overconfident in the wrong places. The deep research plan is more strategically sound. The merged plan should be: local-first macro stress terminal, not local-only world simulator. Biomimetic interface, not biomimetic fantasy. Codex builds. Claude audits. Antigravity researches and plans. GitHub governs.

The bullseye version is this:

Economic Mycelium V0 is a North America macro stress observatory with 12 to 40 major clusters, live-enough event ingestion, public-market overlays, and drill-down projections. It does not try to ingest every company, every supplier, and every establishment first. It models the economy hierarchically, then expands only where stress appears. 🌱

The bullshit to kill immediately: “millions of nodes” is not the first system. That is an ego trap. Your first system should make one event propagate visibly through 12 macro clusters and explain why.

Here is the coherent plan.

The foundation should be a typed economic graph, not a random graph. Google’s mention of Erdős–Rényi graphs is useful only as a toy simulation. Real economic networks are not random. They are hierarchical, weighted, sectoral, geographic, and time-dependent. Your nodes should have types: country, region, industry, sector, company, security, establishment, event, indicator, and source. Your edges should also have types: supplies, depends_on, correlated_with, owned_by, trades_as, located_in, exposed_to, and reported_by.

The first graph is not millions of dots. It is a compressed macro skeleton. BEA input-output data is directly relevant because it describes production relationships among industries and commodities, including direct and indirect supply-chain requirements. Statistics Canada’s supply and use tables trace production and imports into intermediate and final uses. INEGI’s DENUE API gives Mexico establishment-level identification, location, activity, and size for more than 5 million establishments. Those are your skeleton sources, not random scraped internet sludge.

Your source stack should be phased.

Phase 0 uses fake data. Twelve nodes. One shock. One stress propagation algorithm. One 3D-ish map. This is what Codex should do first.

Phase 1 uses official macro and market proxies: FRED, BLS release calendars, BEA input-output, SEC EDGAR, GDELT, and a cheap market data feed. FRED exposes economic data through an API. BLS publishes releases on a schedule. SEC EDGAR APIs expose company submissions and XBRL company facts. GDELT’s GKG and Event Database update every 15 minutes, which fits your “no more than 30 minutes behind world events” goal better than most affordable sources.

Phase 2 adds public-company drill-down. Start with U.S. listed companies because SEC data is strongest. Use CIK, ticker, SIC/NAICS mapping, FIGI/LEI later. Canada and Mexico come after the U.S. public-company spine works.

Phase 3 adds establishment and corridor depth. U.S. County Business Patterns gives subnational establishment data. INEGI DENUE is unusually good for Mexico establishment mapping. Canada is more fragmented, so do not pretend it will be clean on day one.

Phase 4 adds “operator actions”: event memos, exposed sectors, first-order effects, second-order effects, missing data, and follow-up targets. This is where it becomes useful instead of pretty.

Phase 5 adds serious 3D. Not before.

The architecture should be local-first hybrid.

Google’s local-first instinct is correct for privacy and control. But “fully local” conflicts with your live-event goal. Your terminal can store and compute locally, but the feeds are external. The right setup is:

Local machine:
Vite + React + TypeScript frontend.
FastAPI Python backend.
SQLite for config and lightweight metadata.
DuckDB + Parquet for local analytical history.
NetworkX for early graph algorithms.
A local /data folder with raw, normalized, and derived layers.

Later server:
Postgres/Timescale for hot time-series data.
Object storage for Parquet history.
Optional Redpanda or Kafka-compatible stream layer only after ingestion becomes painful.
Optional Neo4j/FalkorDB only after the graph workload proves SQLite/DuckDB/NetworkX is no longer enough.

Do not start with FalkorDBLite, Neo4j, Redpanda, OpenBB widgets, shaders, and a multi-agent orchestra all at once. That is architecture cosplay. Start with a boring engine that works.

OpenBB can be used, but not as the spine of your custom app yet. Use it as a possible data adapter layer. Do not lock your UI to OpenBB’s widget architecture. Your UI is unique. Your data contracts should be yours.

The visual stack should be staged too. For large-scale geospatial and surface visualization, deck.gl is built for high-performance large data visualization. For graph neighborhoods, Sigma.js uses WebGL to render larger graphs faster than Canvas/SVG approaches. For immersive 3D product language, React Three Fiber gives you a React renderer for three.js. The conclusion: use React Three Fiber or a 3D force graph for the small V0 mycelium, but use projection layers and precomputed summaries for serious scale.

The mathematical model should be simple first.

Each node gets state variables:

Liquidity/moisture.
Inflation/heat.
Credit/root strength.
Volatility/disturbance.
Demand/growth pressure.
Supply fragility/decay load.
Event exposure/inflammation.

Each edge gets weights:

Exposure strength.
Direction.
Delay.
Confidence.
Evidence source.
Decay rate.

The first propagation formula can be explicit:

new_stress = prior_stress * decay + direct_shock + weighted_neighbor_stress * sensitivity - resilience

Then each event becomes a shock packet:

Event type: Fed hike, port strike, cyberattack, war event, earnings shock, bank failure, tariff, weather disaster.
Location: country, state, metro, port, company HQ, facility.
Sector mapping: housing, rates, energy, credit, logistics, labor, commodities.
Confidence: based on source reliability and repeat mentions.
Half-life: how quickly the signal decays.

This is not financial advice. It is event-to-exposure intelligence. Keep that boundary hard. Do not build a market-action machine around catastrophe. Build an evidence system that shows stress, dependencies, uncertainty, and possible consequences. That keeps you out of ethical rot and future compliance trouble.
