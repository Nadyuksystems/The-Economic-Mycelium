(() => {
  const DEFAULT_PROPAGATION_OPTIONS = {
    decay: 0.92,
    sensitivity: 0.4,
    steps: 2
  };
  const LOCAL_BACKEND_URL = "http://localhost:8000";
  const BACKEND_FETCH_TIMEOUT_MS = 900;
  const BACKEND_MODE = "backend";
  const LOCAL_FALLBACK_MODE = "local_fallback";
  const SCORE_MIN = 0;
  const SCORE_MAX = 1;
  const LEGACY_PERCENT_SCALE = 100;
  const NORMALIZED_SCALE = 1;
  const TRACE_MATERIAL_THRESHOLD = 0.01;
  const MANUAL_INPUT_DEFINITIONS = [
    ["rates_up", "Rates up"],
    ["oil_price_up", "Oil price up"],
    ["shipping_delay", "Shipping delay"],
    ["consumer_demand_down", "Consumer demand down"],
    ["labor_pressure_up", "Labor pressure up"]
  ];
  const SCENARIO_PRESETS = [
    { id: "fed-rate-hike-v0", label: "Fed rate hike" },
    { id: "port-strike-v0", label: "Port strike & shipping shock" },
    { id: "risk-off-sentiment-v0", label: "Risk-off sentiment shock" }
  ];
  const UNKNOWN_EVENT_NOTICE = "No supported event-to-shock mapping detected.";
  const EVENT_SHOCK_RULES = [
    {
      inputName: "shipping_delay",
      keywords: new Set(["port", "ports", "dock", "docks", "strike", "strikes", "shipping", "freight", "container", "containers"]),
      magnitude: 0.5,
      description: "shipping and port-disruption pressure"
    },
    {
      inputName: "oil_price_up",
      keywords: new Set(["oil", "crude", "refinery", "refineries", "gasoline", "energy"]),
      magnitude: 0.5,
      description: "oil and energy input-cost pressure"
    },
    {
      inputName: "rates_up",
      keywords: new Set(["fed", "rate", "rates", "interest", "hike", "hikes", "tightening"]),
      magnitude: 0.5,
      description: "policy-rate tightening pressure"
    },
    {
      inputName: "consumer_demand_down",
      keywords: new Set(["consumer", "consumers", "spending", "demand", "retail", "weakness", "weaken", "weakens", "weakening"]),
      magnitude: 0.5,
      description: "consumer demand weakening"
    },
    {
      inputName: "labor_pressure_up",
      keywords: new Set(["labor", "labour", "wages", "wage", "shortage", "shortages", "hiring", "union", "unions"]),
      magnitude: 0.5,
      description: "labor market pressure"
    }
  ];
  const EVENT_PRESET_RULES = [
    {
      presetId: "risk-off-sentiment-v0",
      keywords: new Set(["volatility", "stress", "fear", "sentiment"]),
      phrases: ["risk-off", "risk off", "bank stress", "credit fear"],
      description: "broad risk-off sentiment and bank/credit stress"
    }
  ];
  const EVENT_STOPWORDS = new Set([
    "a", "an", "the", "after", "of", "in", "on", "at", "to", "for", "and", "or", "is", "are",
    "was", "were", "with", "by", "from", "that", "this", "it", "its", "turn", "turns", "turned",
    "signals", "signal", "another", "hits", "hit", "as"
  ]);
  // External Data Adapter V0 parity port of backend/external_adapter.py's
  // SIGNAL_RULES. Static-fixture-only local mirror — no network call, no
  // key, matching backend/fixtures/sample_external_signals.json.
  const UNMAPPED_SIGNAL_NOTICE = "No supported external signal mapping detected for this series_id.";
  const SIGNAL_RULES = [
    { seriesId: "FEDFUNDS", nodeId: "rates", scaleDivisor: 2.0, description: "federal funds policy-rate change" },
    { seriesId: "DCOILWTICO", nodeId: "energy", scaleDivisor: 50.0, description: "WTI crude oil spot price change" },
    { seriesId: "MORTGAGE30US", nodeId: "housing", scaleDivisor: 3.0, description: "30-year fixed mortgage rate change" },
    { seriesId: "T10Y2Y", nodeId: "credit", scaleDivisor: 1.5, description: "10Y-2Y Treasury yield spread change" },
    { seriesId: "CPIAUCSL", nodeId: "inflation", scaleDivisor: 5.0, description: "Consumer Price Index change" },
    { seriesId: "UNRATE", nodeId: "labor", scaleDivisor: 2.0, description: "unemployment rate change" },
    { seriesId: "BAMLH0A0HYM2", nodeId: "market_sentiment", scaleDivisor: 3.0, description: "high-yield option-adjusted spread change" },
    { seriesId: "GDP", nodeId: "consumer", scaleDivisor: 3.0, description: "Real GDP change" },
    { seriesId: "PCE", nodeId: "inflation", scaleDivisor: 4.0, description: "Personal Consumption Expenditures price change" },
    { seriesId: "PPIACO", nodeId: "commodities", scaleDivisor: 10.0, description: "Producer Price Index change" },
    { seriesId: "ECI", nodeId: "labor", scaleDivisor: 2.0, description: "Employment Cost Index change" },
    { seriesId: "CES0000000001", nodeId: "labor", scaleDivisor: 250.0, description: "nonfarm payroll employment change" }
  ];
  const LOCAL_EXTERNAL_SIGNALS = [
    { source: "FRED", series_id: "FEDFUNDS", value_change: 1.0, unit: "pct_points", as_of_date: "2026-06-01" },
    { source: "FRED", series_id: "DCOILWTICO", value_change: 12.5, unit: "usd_per_bbl", as_of_date: "2026-06-15" },
    { source: "FRED", series_id: "MORTGAGE30US", value_change: 0.75, unit: "pct_points", as_of_date: "2026-06-18" },
    { source: "FRED", series_id: "T10Y2Y", value_change: 0.45, unit: "pct_points", as_of_date: "2026-06-20" },
    { source: "FRED", series_id: "CPIAUCSL", value_change: 2.5, unit: "index_points", as_of_date: "2026-06-10" },
    { source: "FRED", series_id: "UNRATE", value_change: 0.5, unit: "pct_points", as_of_date: "2026-06-05" },
    { source: "FRED", series_id: "BAMLH0A0HYM2", value_change: 0.9, unit: "pct_points", as_of_date: "2026-06-22" },
    { source: "BEA", series_id: "GDP", value_change: -1.5, unit: "pct_points", as_of_date: "2026-06-01" },
    { source: "BEA", series_id: "PCE", value_change: 2.0, unit: "pct_points", as_of_date: "2026-06-10" },
    { source: "BLS", series_id: "PPIACO", value_change: 5.0, unit: "index_points", as_of_date: "2026-06-12" },
    { source: "BLS", series_id: "ECI", value_change: 1.0, unit: "pct_points", as_of_date: "2026-06-15" },
    { source: "BLS", series_id: "CES0000000001", value_change: -125.0, unit: "thousands", as_of_date: "2026-06-05" },
    { source: "FRED", series_id: "UNKNOWN_SERIES_ID", value_change: 3.0, unit: "unspecified", as_of_date: "2026-06-20" }
  ];
  const layout = {
    rates: { x: 26, y: 18 },
    liquidity: { x: 48, y: 16 },
    inflation: { x: 68, y: 24 },
    credit: { x: 39, y: 38 },
    housing: { x: 22, y: 55 },
    labor: { x: 58, y: 73 },
    energy: { x: 82, y: 42 },
    commodities: { x: 72, y: 58 },
    consumer: { x: 48, y: 56 },
    regional_banks: { x: 15, y: 34 },
    homebuilders: { x: 30, y: 78 },
    market_sentiment: { x: 78, y: 76 },

    // 24 GICS Industry Sectors
    gics_software: { x: 14, y: 12 },
    gics_hardware_semi: { x: 28, y: 8 },
    gics_it_services: { x: 18, y: 8 },
    gics_banks: { x: 32, y: 46 },
    gics_insurance: { x: 44, y: 46 },
    gics_capital_markets: { x: 35, y: 26 },
    gics_oil_gas_exploration: { x: 88, y: 34 },
    gics_oil_services: { x: 92, y: 46 },
    gics_utilities: { x: 12, y: 24 },
    gics_capital_goods: { x: 64, y: 64 },
    gics_transportation: { x: 54, y: 82 },
    gics_commercial_services: { x: 66, y: 82 },
    gics_reits: { x: 12, y: 64 },
    gics_real_estate_dev: { x: 26, y: 68 },
    gics_consumer_staples: { x: 58, y: 14 },
    gics_retail: { x: 70, y: 66 },
    gics_automotive: { x: 62, y: 48 },
    gics_leisure: { x: 82, y: 66 },
    gics_pharma_biotech: { x: 84, y: 16 },
    gics_health_equipment: { x: 88, y: 24 },
    gics_metals_mining: { x: 78, y: 88 },
    gics_chemicals: { x: 68, y: 88 },
    gics_telecom: { x: 78, y: 14 },
    gics_media: { x: 92, y: 14 },

    // 6 Supply Chain & Shipping Corridors
    choke_suez: { x: 12, y: 88 },
    choke_panama: { x: 24, y: 88 },
    choke_malacca: { x: 36, y: 88 },
    freight_container_index: { x: 48, y: 88 },
    port_congestion_la_lb: { x: 58, y: 88 },
    semiconductor_supply_chain: { x: 88, y: 88 },

    // Global OECD ICIO & Maritime Chokepoints Pack (16 nodes, clean 4x4 grid with right-edge breathing room)
    fin_usd_funding: { x: 13, y: 18 },
    fin_sovereign_credit: { x: 35, y: 18 },
    bloc_mena_energy: { x: 58, y: 18 },
    sec_semiconductors: { x: 80, y: 18 },
    bloc_na: { x: 13, y: 39 },
    bloc_eu: { x: 35, y: 39 },
    corridor_hormuz: { x: 58, y: 39 },
    bloc_east_asia: { x: 80, y: 39 },
    corridor_panama: { x: 13, y: 60 },
    corridor_suez: { x: 35, y: 60 },
    sec_energy_refining: { x: 58, y: 60 },
    corridor_malacca: { x: 80, y: 60 },
    bloc_latam: { x: 13, y: 80 },
    sec_agri_fertilizer: { x: 35, y: 80 },
    sec_industrial_mfg: { x: 58, y: 80 },
    bloc_asean_india: { x: 80, y: 80 },

    // Eurozone Macro, Energy & Industrial Pack (10 nodes)
    ecb_policy_rate: { x: 20, y: 18 },
    eu_sovereign_spreads: { x: 18, y: 44 },
    eu_banking_credit: { x: 24, y: 68 },
    port_rotterdam: { x: 48, y: 16 },
    eu_ttf_gas_lng: { x: 52, y: 36 },
    eu_power_grid: { x: 52, y: 58 },
    eu_semiconductors_asml: { x: 80, y: 20 },
    eu_chemicals_materials: { x: 78, y: 42 },
    eu_automotive_mfg: { x: 78, y: 64 },
    eu_households_demand: { x: 50, y: 82 }
  };

  let activePackGraphMode = false;

  function getNodePosition(nodeId, allNodes = []) {
    if (layout[nodeId]) {
      return layout[nodeId];
    }
    const idx = Math.max(0, allNodes.findIndex((n) => n.id === nodeId));
    const count = Math.max(1, allNodes.length);
    const angle = (2 * Math.PI * idx) / count - Math.PI / 2;
    return {
      x: Math.round(50 + 34 * Math.cos(angle)),
      y: Math.round(50 + 32 * Math.sin(angle))
    };
  }

  let currentLodLevel = 0; // 0=Macro, 1=Sectoral, 2=Full Detail

  function isNodeVisibleAtLod(node, lod) {
    if (activePackGraphMode || lod >= 2) return true;
    const isCorridor = node.type === "corridor" || node.type === "supply_chain";
    const isSector = node.type === "sector" || Boolean(node.gics_code);
    if (lod === 0) return !isCorridor && !isSector;
    if (lod === 1) return !isCorridor;
    return true;
  }

  const RUN_HISTORY_LIMIT = 20;
  const RUN_HISTORY_CHANGE_THRESHOLD = 0.005;
  const NODE_CHANGED_SINCE_THRESHOLD = 0.02;
  const SCENARIO_MATRIX_MIN_RUNS = 2;
  const SCENARIO_MATRIX_MAX_RUNS = 6;

  // Research Cockpit V0: presentation-only workspace state. In-memory only
  // (never persisted to localStorage/URL) and never holds application-global
  // state such as activeGraph, runHistory, or selectedNodeId -- see
  // docs/architecture/research-cockpit-v0.md section 4 "State ownership".
  const COCKPIT_WORKSPACES = ["scenario", "ingest", "history", "trace"];
  const COCKPIT_WORKSPACE_LABELS = {
    scenario: "Scenario",
    ingest: "Ingest",
    history: "History",
    trace: "Trace"
  };
  let cockpitUiState = {
    activeWorkspace: "scenario",
    workspaceCollapsed: false,
    scenarioAccordion: "preset",
    ingestTab: "event",
    traceSection: "summary",
    inspectorCollapsedOnNarrow: false,
    railExpanded: false
  };

  const app = document.querySelector("#app");
  let selectedNodeId = "rates";
  let selectedEdgeKey = null;
  let activeGraph = null;
  let activeEvent = null;
  let activeRuntimeMode = LOCAL_FALLBACK_MODE;
  let manualInputs = emptyManualInputs();
  let selectedEventId = SCENARIO_PRESETS[0].id;
  let loadedLibraryScenarioId = null;
  let eventInputText = "";
  let lastEventMapping = null;
  let lastSignalResult = null;
  let lastSignalIsLive = false;
  let lastSignalFetchError = null;
  let selectedFixtureSignalIndex = 0;
  let liveSeriesIdInput = "FEDFUNDS";
  let newsSynthesizerText = "";
  let newsPromptStrategy = "general_macro";
  let lastNewsSynthesis = null;
  let isSynthesizingNews = false;
  let shockMatrixRows = [
    { nodeId: "rates", magnitude: 0.40, waveDelay: 0, duration: 2 },
    { nodeId: "energy", magnitude: 0.30, waveDelay: 2, duration: 3 }
  ];
  let pathSensitivitySourceId = "rates";
  let pathSensitivityTargetId = "housing";
  let regionalSimRequest = { us_rate_shock_bps: 0, global_trade_shock_pct: 0, risk_off_sentiment: 0 };
  let lastRegionalReport = null;
  let isSimulatingRegional = false;
  let lastAnomalyRadarReport = null;
  let isScanningAnomalyRadar = false;
  let monteCarloIterations = 500;
  let monteCarloVariance = 0.15;
  let lastMonteCarloReport = null;
  let isRunningMonteCarlo = false;
  let lastPluginReport = null;
  let isReloadingPlugins = false;
  let lastFreshnessReport = null;
  let lastPackRefreshReport = null;
  let isRefreshingPack = false;
  let isRunningFromLkg = false;
  let lastFreshnessFetchError = null;
  let runHistory = [];
  let runCounter = 0;
  let baselineRunSnapshot = null;
  let selectedHistoryRunId = null;
  let lastRenderArgs = null;
  let comparisonMatrixSelection = new Set();
  let scenarioMatrixRunIds = null;
  let scenarioMatrixMessage = null;
  let activeDynamicsEngine = "v2_coupled";
  let lastSpectralReport = null;
  let selectedGlobalPackId = "global-oecd-icio";
  let selectedGlobalPackNode = "corridor_hormuz";
  let globalPackShockMag = 0.80;
  let lastGlobalPackSim = null;
  let isRunningGlobalPack = false;

  async function refreshSpectralReport() {
    if (activeRuntimeMode !== BACKEND_MODE) {
      lastSpectralReport = null;
      return;
    }
    try {
      lastSpectralReport = await fetchBackendJson(`/dynamics/spectral?lod=${currentLodLevel}`);
    } catch {
      lastSpectralReport = null;
    }
  }

  async function boot() {
    if (!app) {
      throw new Error("App root not found");
    }

    const data = await loadScenarioData();

    if (!data?.graph || !data?.event) {
      renderError("Local sample data was not loaded.");
      return;
    }

    activeRuntimeMode = data.mode ?? LOCAL_FALLBACK_MODE;
    activeGraph = normalizeGraph(data.graph);
    activeEvent = normalizeEvent(data.event);
    validateScenarioInput(activeGraph, activeEvent);
    await refreshFreshnessReport();
    await refreshSpectralReport();

    if (data.scenarioResult) {
      renderScenarioResult(data.scenarioResult);
      return;
    }

    renderLocalScenario(false);
  }

  async function loadScenarioData() {
    const localData = window.economicMyceliumData;

    if (window.location.protocol !== "http:" && window.location.protocol !== "https:") {
      return localData;
    }

    try {
      const scenarioResult = await fetchBackendJson("/scenario/reset", {
        method: "POST"
      });

      return {
        graph: scenarioResult.graph,
        event: scenarioResult.event,
        scenarioResult,
        mode: BACKEND_MODE
      };
    } catch {
      return {
        graph: localData?.graph,
        event: localData?.event,
        mode: LOCAL_FALLBACK_MODE
      };
    }
  }

  async function fetchBackendJson(path, options = {}) {
    const controller = new AbortController();
    const timeoutId = window.setTimeout(
      () => controller.abort(),
      BACKEND_FETCH_TIMEOUT_MS
    );

    try {
      const response = await fetch(`${LOCAL_BACKEND_URL}${path}`, {
        ...options,
        headers: {
          "content-type": "application/json",
          ...(options.headers ?? {})
        },
        signal: controller.signal
      });

      if (!response.ok) {
        throw new Error(`Backend request failed: ${response.status}`);
      }

      return response.json();
    } finally {
      window.clearTimeout(timeoutId);
    }
  }

  async function renderScenario(scenarioApplied) {
    selectedEdgeKey = null;
    lastEventMapping = null;
    lastSignalResult = null;
    lastSignalIsLive = false;
    lastSignalFetchError = null;
    if (scenarioApplied) {
      manualInputs = readManualInputs();
      selectedEventId = readSelectedEventId();
    } else {
      manualInputs = emptyManualInputs();
      selectedEventId = SCENARIO_PRESETS[0].id;
      loadedLibraryScenarioId = null;
      eventInputText = "";
      // Reset Baseline clears the active comparison selection but keeps
      // run history intact, per Scenario Run History + Comparison V0.
      selectedHistoryRunId = null;
      // Multi-Scenario Comparison V0: also clear the matrix selection, not
      // run history, matching the same reset contract.
      comparisonMatrixSelection = new Set();
      scenarioMatrixRunIds = null;
      scenarioMatrixMessage = null;
      activePackGraphMode = false;
      refreshSpectralReport().catch(() => {});
    }

    if (activeRuntimeMode === BACKEND_MODE) {
      try {
        const scenarioResult = await fetchBackendJson(
          scenarioApplied ? "/scenario/run" : "/scenario/reset",
          {
            method: "POST",
            body: scenarioApplied ? JSON.stringify(buildScenarioRunPayload()) : undefined
          }
        );
        renderScenarioResult(scenarioResult);
        return;
      } catch {
        activeRuntimeMode = LOCAL_FALLBACK_MODE;
      }
    }

    renderLocalScenario(scenarioApplied);
  }

  function renderLocalScenario(scenarioApplied) {
    if (!activeGraph || !activeEvent) {
      renderError("Local scenario data is unavailable.");
      return;
    }

    const scenarioEvent = !scenarioApplied
      ? activeEvent
      : hasManualInputs(manualInputs)
        ? buildManualScenarioEvent(manualInputs)
        : getPresetEvent(selectedEventId);
    const result = runStressPropagation(activeGraph, scenarioEvent);
    const baselineStep = result.timeline[0];
    const finalStep = result.timeline[result.timeline.length - 1];
    const currentStep = scenarioApplied ? finalStep : baselineStep;

    renderShell(activeGraph, scenarioEvent, baselineStep, currentStep, scenarioApplied);
  }

  function emptyManualInputs() {
    return Object.fromEntries(
      MANUAL_INPUT_DEFINITIONS.map(([name]) => [name, 0])
    );
  }

  function readManualInputs() {
    const values = emptyManualInputs();
    document.querySelectorAll("[data-manual-input]").forEach((input) => {
      const name = input.dataset.manualInput;
      const value = Number(input.value);
      if (Object.hasOwn(values, name) && Number.isFinite(value)) {
        values[name] = roundScore(clampScore(value));
      }
    });
    return values;
  }

  function hasManualInputs(inputs) {
    return Object.values(inputs).some((value) => value > 0);
  }

  function readSelectedEventId() {
    const select = document.querySelector("#scenario-preset");
    const value = select?.value;
    return SCENARIO_PRESETS.some((preset) => preset.id === value)
      ? value
      : SCENARIO_PRESETS[0].id;
  }

  // Research Cockpit V0 fix (Fable audit, PR #8): workspace tab switches,
  // accordion toggles, and history/compare selection all trigger a pure
  // presentation re-render via renderShell, which rebuilds every control
  // from these module-level draft variables rather than from the DOM. Before
  // any such re-render, pull whatever the user currently has typed/selected
  // in still-mounted draft controls back into state, so switching tabs never
  // silently discards an in-progress event description, manual input, or
  // preset/signal selection. This never runs any scenario/mapping/fetch
  // logic -- it only keeps existing draft state variables in sync with the
  // DOM the user is looking at.
  function syncFormDraftsFromDom() {
    const eventInput = document.querySelector("#event-text-input");
    if (eventInput) eventInputText = eventInput.value;

    if (document.querySelector("[data-manual-input]")) {
      manualInputs = readManualInputs();
    }

    if (document.querySelector("#scenario-preset")) {
      selectedEventId = readSelectedEventId();
    }

    const fixtureSelect = document.querySelector("#fixture-signal-select");
    if (fixtureSelect) {
      const index = Number(fixtureSelect.value);
      if (Number.isInteger(index)) selectedFixtureSignalIndex = index;
    }

    const liveSeriesInput = document.querySelector("#live-series-id-input");
    if (liveSeriesInput) liveSeriesIdInput = liveSeriesInput.value;
  }

  function getLoadedLibraryScenario() {
    return window.EconomicMyceliumScenarioLibrary?.getScenario(loadedLibraryScenarioId) ?? null;
  }

  function getPresetEvent(id) {
    const preset = (window.economicMyceliumData?.events ?? []).find(
      (event) => event.id === id
    );
    return preset ? normalizeEvent(preset) : activeEvent;
  }

  function buildScenarioRunPayload() {
    const base = hasManualInputs(manualInputs)
      ? { manual_inputs: manualInputs }
      : { event_id: selectedEventId };
    return {
      ...base,
      options: { engine_version: activeDynamicsEngine }
    };
  }

  function buildManualScenarioEvent(inputs) {
    const mappings = {
      rates_up: ["rates", "Rates receive deterministic upward pressure from the manual rates_up input."],
      oil_price_up: ["energy", "Energy receives deterministic input-cost pressure from the manual oil_price_up input."],
      shipping_delay: ["commodities", "Commodities receive deterministic supply-friction pressure from the manual shipping_delay input."],
      consumer_demand_down: ["consumer", "Consumer receives deterministic demand pressure from the manual consumer_demand_down input."],
      labor_pressure_up: ["labor", "Labor receives deterministic pressure from the manual labor_pressure_up input."]
    };
    const activeNames = Object.keys(mappings).filter((name) => inputs[name] > 0);

    return {
      id: "manual-scenario-v0",
      label: "Manual controlled scenario",
      origin: "manual_inputs",
      summary: `Manual deterministic inputs: ${activeNames.join(", ")}.`,
      description: "A local deterministic scenario assembled from explicit manual inputs.",
      confidence: 1,
      shocks: activeNames.map((name) => ({
        nodeId: mappings[name][0],
        shock: inputs[name],
        delay: 0,
        duration: 1,
        note: mappings[name][1]
      }))
    };
  }

  function tokenizeEventText(text) {
    return text.toLowerCase().match(/[a-z']+/g) ?? [];
  }

  function mapEventTextLocal(text) {
    const lowered = text.toLowerCase();
    const tokenSet = new Set(tokenizeEventText(text));

    const shockMatches = new Map();
    EVENT_SHOCK_RULES.forEach((rule) => {
      const hit = [...rule.keywords].filter((keyword) => tokenSet.has(keyword));
      if (hit.length) shockMatches.set(rule.inputName, hit);
    });

    const presetMatches = new Map();
    EVENT_PRESET_RULES.forEach((rule) => {
      const keywordHit = [...rule.keywords].filter((keyword) => tokenSet.has(keyword));
      const phraseHit = rule.phrases.filter((phrase) => lowered.includes(phrase));
      const combined = [...new Set([...keywordHit, ...phraseHit])];
      if (combined.length) presetMatches.set(rule.presetId, combined);
    });

    const mappedInputs = emptyManualInputs();
    const mappingReasons = [];

    EVENT_SHOCK_RULES.forEach((rule) => {
      const hit = shockMatches.get(rule.inputName);
      if (!hit) return;
      mappedInputs[rule.inputName] = rule.magnitude;
      mappingReasons.push(
        `Matched terms [${[...hit].sort().map((word) => `'${word}'`).join(", ")}] to ${rule.inputName} (${rule.description}).`
      );
    });

    let suggestedPresetId = null;
    if (presetMatches.size) {
      suggestedPresetId = [...presetMatches.entries()].sort((a, b) => b[1].length - a[1].length)[0][0];
      const rule = EVENT_PRESET_RULES.find((candidate) => candidate.presetId === suggestedPresetId);
      const hit = presetMatches.get(suggestedPresetId);
      mappingReasons.push(
        `Matched terms [${[...hit].sort().map((word) => `'${word}'`).join(", ")}] to scenario preset '${suggestedPresetId}' (${rule.description}).`
      );
    }

    const matchedTermCount =
      [...shockMatches.values()].reduce((total, hit) => total + hit.length, 0) +
      [...presetMatches.values()].reduce((total, hit) => total + hit.length, 0);
    const matched = shockMatches.size > 0 || presetMatches.size > 0;

    let mappingConfidence = 0;
    let interpretedEvent = UNKNOWN_EVENT_NOTICE;
    let unsupportedTerms = [];

    if (matched) {
      mappingConfidence = Math.round(Math.min(0.95, 0.55 + 0.1 * (matchedTermCount - 1)) * 100) / 100;
      const descriptions = EVENT_SHOCK_RULES.filter((rule) => shockMatches.has(rule.inputName)).map(
        (rule) => rule.description
      );
      if (suggestedPresetId) {
        const rule = EVENT_PRESET_RULES.find((candidate) => candidate.presetId === suggestedPresetId);
        descriptions.push(rule.description);
      }
      interpretedEvent = `Interpreted event as: ${descriptions.join("; ")}.`;
    } else {
      unsupportedTerms = [...new Set([...tokenSet].filter((token) => !EVENT_STOPWORDS.has(token)))]
        .sort()
        .slice(0, 8);
    }

    return {
      matched,
      interpreted_event: interpretedEvent,
      mapped_inputs: mappedInputs,
      suggested_preset_id: suggestedPresetId,
      mapping_confidence: mappingConfidence,
      mapping_reasons: mappingReasons,
      unsupported_terms: unsupportedTerms
    };
  }

  // External Data Adapter V0 / Live V0 parity port of
  // backend/external_adapter.py's normalize_signal. Deterministic,
  // no network call — unmapped series_ids never fabricate a shock.
  function normalizeSignalLocal(signal) {
    const rule = SIGNAL_RULES.find((candidate) => candidate.seriesId === signal.series_id);

    if (!rule) {
      return {
        matched: false,
        interpreted_signal: UNMAPPED_SIGNAL_NOTICE,
        event: {
          id: "external-signal-unmapped-v0",
          label: "Unmapped external signal",
          origin: "external_signal",
          summary: UNMAPPED_SIGNAL_NOTICE,
          description: `series_id '${signal.series_id}' from source '${signal.source}' has no supported normalization rule, so no shock was fabricated.`,
          shocks: [],
          confidence: 0
        },
        normalization_confidence: 0,
        unmapped_series_id: signal.series_id
      };
    }

    const magnitude = clampScore(Math.abs(signal.value_change) / rule.scaleDivisor);

    return {
      matched: true,
      interpreted_signal: `Mapped ${signal.series_id} to node '${rule.nodeId}' (${rule.description}) with shock magnitude ${magnitude.toFixed(2)}.`,
      event: {
        id: `external-signal-${signal.series_id.toLowerCase()}-v0`,
        label: `External signal: ${signal.series_id}`,
        origin: "external_signal",
        summary: `${signal.source} ${signal.series_id} moved ${signal.value_change > 0 ? "+" : ""}${signal.value_change} ${signal.unit} as of ${signal.as_of_date}.`,
        description: `Normalized via the ${rule.description} rule.`,
        confidence: 0.5,
        shocks: [
          {
            nodeId: rule.nodeId,
            shock: magnitude,
            delay: 0,
            duration: 1,
            note: `Derived from ${signal.source} ${signal.series_id} (${rule.description}), value_change=${signal.value_change} ${signal.unit}.`
          }
        ]
      },
      normalization_confidence: 0.5,
      unmapped_series_id: null
    };
  }

  function renderSignalNormalizationResult(normalization, isLive) {
    lastEventMapping = null;
    lastSignalResult = normalization;
    lastSignalIsLive = isLive;
    selectedEdgeKey = null;

    const scenarioEvent = normalization.event;
    const result = runStressPropagation(activeGraph, scenarioEvent);
    const baselineStep = result.timeline[0];
    const finalStep = result.timeline[result.timeline.length - 1];

    renderShell(activeGraph, scenarioEvent, baselineStep, finalStep, true);
  }

  async function runFixtureSignalIngestion() {
    const select = document.querySelector("#fixture-signal-select");
    const index = Number(select?.value ?? selectedFixtureSignalIndex);
    selectedFixtureSignalIndex = Number.isInteger(index) ? index : 0;
    const signal = LOCAL_EXTERNAL_SIGNALS[selectedFixtureSignalIndex];
    if (!signal) return;

    lastEventMapping = null;
    lastSignalFetchError = null;
    // Cockpit workspace behavior rule: after loading/fetching a signal,
    // remain in the Ingest workspace's External Signal sub-tab so the
    // result is visible without a forced workspace switch.
    cockpitUiState.activeWorkspace = "ingest";
    cockpitUiState.ingestTab = "signal";

    if (activeRuntimeMode === BACKEND_MODE) {
      try {
        const result = await fetchBackendJson("/signal/ingest", {
          method: "POST",
          body: JSON.stringify({ signal })
        });
        lastSignalResult = result.normalization;
        lastSignalIsLive = false;
        selectedEdgeKey = null;
        renderScenarioResult(result.scenario);
        return;
      } catch {
        activeRuntimeMode = LOCAL_FALLBACK_MODE;
      }
    }

    if (!activeGraph) {
      renderError("Local scenario data is unavailable.");
      return;
    }

    renderSignalNormalizationResult(normalizeSignalLocal(signal), false);
  }

  async function runLiveSignalFetch() {
    // Live fetch is Backend-mode-only: the browser never holds or transmits
    // a FRED API key, and local-fallback mode has no server to ask.
    if (activeRuntimeMode !== BACKEND_MODE) {
      return;
    }

    const input = document.querySelector("#live-series-id-input");
    const seriesId = (input?.value ?? "").trim() || "FEDFUNDS";
    liveSeriesIdInput = seriesId;
    lastEventMapping = null;
    lastSignalFetchError = null;
    cockpitUiState.activeWorkspace = "ingest";
    cockpitUiState.ingestTab = "signal";

    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), BACKEND_FETCH_TIMEOUT_MS);
    let response;

    try {
      response = await fetch(`${LOCAL_BACKEND_URL}/signal/fetch-live`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ series_id: seriesId }),
        signal: controller.signal
      });
    } catch {
      lastSignalFetchError = "Live fetch failed: could not reach the backend.";
      if (lastRenderArgs) renderShell(...lastRenderArgs, false);
      return;
    } finally {
      window.clearTimeout(timeoutId);
    }

    if (!response.ok) {
      let detail = `Live fetch failed with HTTP ${response.status}.`;
      try {
        const payload = await response.json();
        if (payload?.detail) detail = payload.detail;
      } catch {
        // Keep the generic HTTP-status detail if the body isn't JSON.
      }
      lastSignalFetchError = detail;
      if (lastRenderArgs) renderShell(...lastRenderArgs, false);
      return;
    }

    const result = await response.json();
    lastSignalResult = result.normalization;
    lastSignalIsLive = true;
    selectedEdgeKey = null;
    renderScenarioResult(result.scenario);
  }

  async function runEventIngestion() {
    const textarea = document.querySelector("#event-text-input");
    const text = (textarea?.value ?? "").trim();

    if (!text) {
      return;
    }

    eventInputText = text;
    selectedEdgeKey = null;
    lastSignalResult = null;
    lastSignalIsLive = false;
    lastSignalFetchError = null;
    // Cockpit workspace behavior rule: after mapping an event, remain in the
    // Ingest workspace's Event sub-tab so the mapping result is visible.
    cockpitUiState.activeWorkspace = "ingest";
    cockpitUiState.ingestTab = "event";
    const manualOverride = readManualInputs();
    const currentPresetId = readSelectedEventId();

    if (activeRuntimeMode === BACKEND_MODE) {
      try {
        const result = await fetchBackendJson("/event/ingest", {
          method: "POST",
          body: JSON.stringify({
            event_text: text,
            selected_preset_id: currentPresetId,
            manual_inputs: hasManualInputs(manualOverride) ? manualOverride : null
          })
        });
        lastEventMapping = result.mapping;
        manualInputs = manualOverride;
        renderScenarioResult(result.scenario);
        return;
      } catch {
        activeRuntimeMode = LOCAL_FALLBACK_MODE;
      }
    }

    runLocalEventIngestion(text, manualOverride, currentPresetId);
  }

  function syncFormDraftsFromDom() {
    const eventTextEl = document.querySelector("#event-text-input");
    if (eventTextEl && typeof eventTextEl.value === "string") {
      eventInputText = eventTextEl.value;
    }
    const presetEl = document.querySelector("#scenario-preset");
    if (presetEl && presetEl.value) {
      selectedEventId = presetEl.value;
    }
    const fixtureEl = document.querySelector("#fixture-signal-select");
    if (fixtureEl && fixtureEl.value !== "" && fixtureEl.value !== undefined) {
      const idx = parseInt(fixtureEl.value, 10);
      if (!Number.isNaN(idx)) {
        selectedFixtureSignalIndex = idx;
      }
    }
    const liveInputEl = document.querySelector("#live-series-id-input");
    if (liveInputEl && typeof liveInputEl.value === "string" && liveInputEl.value.trim() !== "") {
      liveSeriesIdInput = liveInputEl.value;
    }
    document.querySelectorAll("[data-manual-input]").forEach((el) => {
      const name = el.dataset?.manualInput;
      if (name && el.value !== "" && el.value !== undefined) {
        const parsed = parseFloat(el.value);
        if (!Number.isNaN(parsed)) {
          manualInputs[name] = parsed;
        }
      }
    });

    const rowEls = document.querySelectorAll("[data-matrix-row]");
    if (rowEls.length > 0) {
      const parsedRows = [];
      rowEls.forEach((rowEl, index) => {
        const nodeEl = typeof rowEl?.querySelector === "function" ? rowEl.querySelector('[data-matrix-field="nodeId"]') : document.querySelector(`[data-matrix-field="nodeId"][data-row="${index}"]`);
        const magEl = typeof rowEl?.querySelector === "function" ? rowEl.querySelector('[data-matrix-field="magnitude"]') : document.querySelector(`[data-matrix-field="magnitude"][data-row="${index}"]`);
        const delayEl = typeof rowEl?.querySelector === "function" ? rowEl.querySelector('[data-matrix-field="waveDelay"]') : document.querySelector(`[data-matrix-field="waveDelay"][data-row="${index}"]`);
        const durEl = typeof rowEl?.querySelector === "function" ? rowEl.querySelector('[data-matrix-field="duration"]') : document.querySelector(`[data-matrix-field="duration"][data-row="${index}"]`);

        const nodeId = nodeEl?.value || shockMatrixRows[index]?.nodeId || "rates";
        const magnitude = parseFloat(magEl?.value || String(shockMatrixRows[index]?.magnitude ?? 0.5));
        const waveDelay = parseInt(delayEl?.value || String(shockMatrixRows[index]?.waveDelay ?? 0), 10);
        const duration = parseInt(durEl?.value || String(shockMatrixRows[index]?.duration ?? 1), 10);
        if (nodeId && !Number.isNaN(magnitude)) {
          parsedRows.push({
            nodeId,
            magnitude,
            waveDelay: Number.isNaN(waveDelay) ? 0 : waveDelay,
            duration: Number.isNaN(duration) ? 1 : duration
          });
        }
      });
      if (parsedRows.length > 0) {
        shockMatrixRows = parsedRows;
      }
    }
  }

  async function executeShockMatrix() {
    syncFormDraftsFromDom();
    if (!shockMatrixRows.length) return;

    selectedEdgeKey = null;
    lastSignalResult = null;
    lastSignalIsLive = false;
    lastSignalFetchError = null;
    lastEventMapping = null;
    cockpitUiState.activeWorkspace = "scenario";
    cockpitUiState.scenarioAccordion = "matrix";

    const payloadShocks = shockMatrixRows.map((r) => ({
      node_id: r.nodeId,
      magnitude: r.magnitude,
      wave_delay: r.waveDelay,
      duration: r.duration
    }));

    if (activeRuntimeMode === BACKEND_MODE) {
      try {
        const result = await fetchBackendJson("/scenario/run", {
          method: "POST",
          body: JSON.stringify({
            shock_matrix: payloadShocks
          })
        });
        renderScenarioResult(result.scenario);
        return;
      } catch {
        activeRuntimeMode = LOCAL_FALLBACK_MODE;
      }
    }

    runLocalMatrixScenario(shockMatrixRows);
  }

  function runLocalMatrixScenario(matrixRows) {
    if (!activeGraph) {
      renderError("Local scenario data is unavailable.");
      return;
    }

    const shocks = matrixRows.map((item) => ({
      nodeId: item.nodeId,
      shock: item.magnitude,
      delay: item.waveDelay,
      duration: item.duration,
      note: `Matrix shock applied to ${item.nodeId} (magnitude ${item.magnitude.toFixed(2)}, delay wave ${item.waveDelay + 1}, duration ${item.duration}).`
    }));

    const event = {
      id: "matrix-scenario-v0",
      label: "Compound shock matrix scenario",
      origin: "shock_matrix",
      summary: "Compound shock matrix across: " + shocks.map((s) => s.nodeId).join(", ") + ".",
      description: "A local, deterministic multi-shock scenario assembled from the Interactive Shock Matrix Builder.",
      shocks: shocks,
      confidence: 1.0
    };

    const result = runStressPropagation(activeGraph, event);
    const baselineStep = result.timeline[0];
    const finalStep = result.timeline[result.timeline.length - 1];

    renderShell(activeGraph, event, baselineStep, finalStep, true);
  }

  function runLocalEventIngestion(text, manualOverride, currentPresetId) {
    if (!activeGraph || !activeEvent) {
      renderError("Local scenario data is unavailable.");
      return;
    }

    const mapping = mapEventTextLocal(text);
    lastEventMapping = mapping;
    manualInputs = manualOverride;

    const overrideActive = hasManualInputs(manualOverride);
    const mappedActive = hasManualInputs(mapping.mapped_inputs);
    // Only a preset explicitly chosen away from the default counts as an
    // explicit fallback for unmapped text; the untouched default is
    // indistinguishable from "nothing was chosen" and must not fabricate
    // causality from text the parser could not interpret.
    const explicitPresetFallback = Boolean(
      currentPresetId && currentPresetId !== SCENARIO_PRESETS[0].id
    );

    if (!overrideActive && !mappedActive) {
      if (mapping.suggested_preset_id) {
        selectedEventId = mapping.suggested_preset_id;
      } else if (explicitPresetFallback) {
        selectedEventId = currentPresetId;
      }
    }

    const scenarioEvent = overrideActive
      ? buildManualScenarioEvent(manualOverride)
      : mappedActive
        ? buildManualScenarioEvent(mapping.mapped_inputs)
        : mapping.suggested_preset_id
          ? getPresetEvent(mapping.suggested_preset_id)
          : explicitPresetFallback
            ? getPresetEvent(currentPresetId)
            : buildManualScenarioEvent(emptyManualInputs());

    const result = runStressPropagation(activeGraph, scenarioEvent);
    const baselineStep = result.timeline[0];
    const finalStep = result.timeline[result.timeline.length - 1];

    renderShell(activeGraph, scenarioEvent, baselineStep, finalStep, true);
  }

  function renderScenarioResult(scenarioResult) {
    activeRuntimeMode = BACKEND_MODE;
    activeGraph = normalizeGraph(scenarioResult.graph);
    activeEvent = normalizeEvent(scenarioResult.event);

    const baselineStep = scenarioResult.propagation.timeline[0];
    const currentStep =
      scenarioResult.propagation.timeline[
        scenarioResult.propagation.timeline.length - 1
      ];

    renderShell(
      activeGraph,
      activeEvent,
      baselineStep,
      currentStep,
      scenarioResult.state === "scenario_applied",
      scenarioResult.view,
      scenarioResult.propagation.options
    );
  }

  function runStressPropagation(graph, event, options = {}) {
    const resolvedOptions = { ...DEFAULT_PROPAGATION_OPTIONS, ...options };
    const normalizedGraph = normalizeGraph(graph);
    const normalizedEvent = normalizeEvent(event);
    validateScenarioInput(normalizedGraph, normalizedEvent);
    const timeline = [
      {
        step: 0,
        label: "Baseline",
        nodes: cloneNodes(normalizedGraph.nodes),
        edgeImpacts: []
      }
    ];
    let priorNodes = cloneNodes(normalizedGraph.nodes);

    for (let step = 1; step <= resolvedOptions.steps; step += 1) {
      const priorById = new Map(priorNodes.map((node) => [node.id, node]));
      const edgeImpacts = getEdgeImpacts(
        normalizedGraph.edges,
        priorById,
        step,
        resolvedOptions.sensitivity
      );
      const nextNodes = priorNodes.map((node) => {
        const weightedNeighborStress = edgeImpacts
          .filter((edgeImpact) => edgeImpact.active && edgeImpact.target === node.id)
          .reduce(
            (total, edgeImpact) => total + edgeImpact.weightedNeighborStress,
            0
          );
        const directShock = getDirectShockForStep(normalizedEvent, node.id, step);
        const nextStress =
          node.stress * resolvedOptions.decay +
          directShock +
          weightedNeighborStress * resolvedOptions.sensitivity -
          node.resilience;

        return {
          ...node,
          stress: roundScore(clampScore(nextStress))
        };
      });

      timeline.push({
        step,
        label: `Propagation wave ${step}`,
        nodes: nextNodes,
        edgeImpacts
      });

      priorNodes = nextNodes;
    }

    return {
      finalGraph: {
        nodes: cloneNodes(priorNodes),
        edges: normalizedGraph.edges.map((edge) => ({ ...edge }))
      },
      timeline,
      options: resolvedOptions
    };
  }

  function getDirectShockForStep(event, nodeId, step) {
    const scale = getEventScale(event);

    return event.shocks
      .filter((shock) => shock.nodeId === nodeId)
      .filter((shock) => {
        const firstActiveStep = shock.delay + 1;
        return step >= firstActiveStep && step < firstActiveStep + shock.duration;
      })
      .reduce((total, shock) => total + normalizeBoundedScore(shock.shock, scale), 0);
  }

  function getEdgeImpacts(edges, priorById, step, sensitivity) {
    return edges.map((edge) => {
      const sourceNode = priorById.get(edge.source);
      const active = Boolean(sourceNode) && step >= edge.delay;
      const multiplier = edge.direction === "relief" ? -1 : 1;
      const weightedNeighborStress = active
        ? (sourceNode?.stress ?? 0) * edge.weight * edge.confidence * multiplier
        : 0;

      return {
        source: edge.source,
        target: edge.target,
        active,
        weightedNeighborStress,
        contribution: weightedNeighborStress * sensitivity,
        delay: edge.delay,
        relationship_type: edge.relationship_type,
        confidence: edge.confidence,
        explanation: edge.explanation
      };
    });
  }

  function getStressBand(stress) {
    if (stress < 0.25) {
      return "stable";
    }

    if (stress < 0.4) {
      return "neutral";
    }

    if (stress < 0.6) {
      return "elevated";
    }

    if (stress < 0.8) {
      return "high";
    }

    return "extreme";
  }

  function summarizeStress(nodes) {
    const averageStress =
      nodes.reduce((total, node) => total + node.stress, 0) / nodes.length;
    const sorted = [...nodes].sort((a, b) => b.stress - a.stress);
    const distribution = sorted.reduce((counts, node) => {
      const band = getStressBand(node.stress);
      counts[band] = (counts[band] ?? 0) + 1;
      return counts;
    }, {});

    return {
      averageStress: roundScore(averageStress),
      highestStressNode: sorted[0],
      distribution,
      topNodes: sorted.slice(0, 4)
    };
  }

  function cloneNodes(nodes, scale = getNodeScale(nodes)) {
    return nodes.map((node) => ({
      ...node,
      stress: normalizeBoundedScore(node.stress, scale),
      liquidity: normalizeBoundedScore(node.liquidity, scale),
      inflation_heat: normalizeBoundedScore(node.inflation_heat, scale),
      credit_stress: normalizeBoundedScore(node.credit_stress, scale),
      volatility: normalizeBoundedScore(node.volatility, scale),
      growth_pressure: normalizeBoundedScore(node.growth_pressure, scale),
      resilience: normalizeBoundedScore(node.resilience, scale),
      evidence: [...node.evidence]
    }));
  }

  function normalizeGraph(graph) {
    const scale = getNodeScale(graph.nodes);

    return {
      nodes: cloneNodes(graph.nodes, scale),
      edges: graph.edges.map((edge) => ({ ...edge }))
    };
  }

  function normalizeEvent(event) {
    const scale = getEventScale(event);

    return {
      ...event,
      shocks: event.shocks.map((shock) => ({
        ...shock,
        shock: normalizeBoundedScore(shock.shock, scale)
      }))
    };
  }

  function validateScenarioInput(graph, event) {
    if (!Array.isArray(graph.nodes) || graph.nodes.length === 0) {
      throw new Error("Scenario graph must include at least one node.");
    }

    if (!Array.isArray(graph.edges)) {
      throw new Error("Scenario graph must include an edge list.");
    }

    if (!Array.isArray(event.shocks)) {
      throw new Error("Scenario event must include shock packets.");
    }

    const nodeIds = new Set(graph.nodes.map((node) => node.id));

    if (nodeIds.size !== graph.nodes.length) {
      throw new Error("Scenario graph contains duplicate node ids.");
    }

    graph.nodes.forEach((node) => {
      if (!isNormalizedScore(node.stress) || !isNormalizedScore(node.resilience)) {
        throw new Error(`Node ${node.id} has a stress score outside 0..1.`);
      }
    });

    graph.edges.forEach((edge) => {
      if (!nodeIds.has(edge.source) || !nodeIds.has(edge.target)) {
        throw new Error(`Edge ${edge.source}->${edge.target} references a missing node.`);
      }
    });

    event.shocks.forEach((shock) => {
      if (!nodeIds.has(shock.nodeId)) {
        throw new Error(`Event shock references a missing node: ${shock.nodeId}.`);
      }
    });
  }

  // Scenario Run History + Comparison V0: in-session analytical memory only.
  // No database, no accounts, no live data, no AI analysis, no prediction,
  // and no investment advice — a deterministic, browser-memory run log.
  function classifyRunSource(scenarioApplied) {
    if (!scenarioApplied) return "default";
    if (getLoadedLibraryScenario()) return "library";
    if (lastSignalResult) return lastSignalIsLive ? "external-signal-live" : "external-signal-fixture";
    if (hasManualInputs(manualInputs)) return "manual";
    if (lastEventMapping) return "event-mapped";
    return "preset";
  }

  function buildRunLabel(source, event) {
    if (source === "library") return `Library: ${getLoadedLibraryScenario()?.name ?? event.label}`;
    if (source === "external-signal-live") return `Live signal: ${event.label}`;
    if (source === "external-signal-fixture") return `Fixture signal: ${event.label}`;
    if (source === "manual") return "Manual inputs";
    if (source === "event-mapped") {
      const trimmed =
        eventInputText.length > 42 ? `${eventInputText.slice(0, 39)}...` : eventInputText;
      return `Event: ${trimmed || "(untitled)"}`;
    }
    if (source === "preset") {
      const preset = SCENARIO_PRESETS.find((candidate) => candidate.id === selectedEventId);
      return preset ? `Preset: ${preset.label}` : event.label;
    }
    return "Baseline";
  }

  function buildLocalBaselineDeltas(baselineNodes, currentNodes) {
    const baselineById = new Map(baselineNodes.map((node) => [node.id, node]));
    return currentNodes
      .map((node) => {
        const baseline = baselineById.get(node.id);
        return {
          nodeId: node.id,
          label: node.label,
          change: roundScore(node.stress - (baseline?.stress ?? node.stress))
        };
      })
      .filter((delta) => Math.abs(delta.change) >= RUN_HISTORY_CHANGE_THRESHOLD);
  }

  function buildRunHistoryEntry(
    event,
    baselineStep,
    currentStep,
    scenarioApplied,
    scenarioView,
    organicMap,
    summary,
    edges,
    propagationOptions
  ) {
    const source = classifyRunSource(scenarioApplied);
    const topStressedNodes = (summary.topNodes ?? []).slice(0, 4).map((node) => ({
      id: node.id,
      label: node.label,
      stress: node.stress
    }));
    const clusterResponses = scenarioView?.cluster_stress_summary?.length
      ? scenarioView.cluster_stress_summary.map((cluster) => {
          const traceCluster = scenarioView.causal_trace?.clusters?.find(
            (candidate) => candidate.cluster === cluster.cluster
          );
          return {
            cluster: cluster.cluster,
            averageStress: cluster.average_stress,
            response: traceCluster?.response ?? "stable"
          };
        })
      : getLocalClusterChanges(baselineStep.nodes, currentStep.nodes).map((cluster) => ({
          cluster: cluster.cluster,
          averageStress: roundScore(cluster.current / cluster.count),
          response: cluster.response
        }));
    const baselineDeltas = scenarioView?.baseline_changes?.length
      ? scenarioView.baseline_changes.map((change) => ({
          nodeId: change.node_id,
          label: change.label,
          change: change.change
        }))
      : buildLocalBaselineDeltas(baselineStep.nodes, currentStep.nodes);
    const tracedEdges = [...organicMap.edges.entries()]
      .filter(([, mapEdge]) => mapEdge.role === "traced")
      .map(([key, mapEdge]) => ({
        key,
        contribution: roundScore(mapEdge.contribution),
        confidence: mapEdge.confidence
      }));
    const rootShocks = event.shocks.map((shock) => ({
      nodeId: shock.nodeId,
      shock: shock.shock
    }));
    const directNodeIds = [...organicMap.nodes.values()]
      .filter((mapNode) => mapNode.role === "direct" || mapNode.role === "root")
      .map((mapNode) => mapNode.node.id);
    const downstreamNodeIds = [...organicMap.nodes.values()]
      .filter((mapNode) => mapNode.role === "downstream")
      .map((mapNode) => mapNode.node.id);

    return {
      runSource: source,
      label: buildRunLabel(source, event),
      scenarioMetadata: source === "library"
        ? (() => { const scenario = getLoadedLibraryScenario(); return scenario ? { id: scenario.id, name: scenario.name, version: scenario.version, category: scenario.category, tags: [...scenario.tags] } : null; })()
        : null,
      eventText: source === "event-mapped" ? eventInputText : null,
      selectedPresetId: source === "preset" ? selectedEventId : null,
      manualInputs: source === "manual" ? { ...manualInputs } : null,
      mappedEventInputs: lastEventMapping ? { ...lastEventMapping.mapped_inputs } : null,
      eventId: event.id,
      eventLabel: event.label,
      scenarioApplied,
      confidence: typeof event.confidence === "number" ? event.confidence : null,
      topStressedNodes,
      causalTraceSummary: {
        rootShocks,
        directNodeIds,
        downstreamNodeIds,
        materialDownstreamPropagation: organicMap.materialDownstreamPropagation,
        propagationNotice: organicMap.propagationNotice
      },
      clusterResponses,
      tracedEdges,
      baselineDeltas,
      lowImpactFlag: !organicMap.materialDownstreamPropagation,
      nodeStress: Object.fromEntries(currentStep.nodes.map((node) => [node.id, node.stress])),
      provenanceLabel: describeEventProvenance(event).label,
      freshnessSnapshot: lastFreshnessReport
        ? {
            overall_health: lastFreshnessReport.overall_health,
            fresh_count: lastFreshnessReport.fresh_count,
            warning_count: lastFreshnessReport.warning_count,
            critical_count: lastFreshnessReport.critical_count,
            unobserved_count: lastFreshnessReport.unobserved_count,
            total_sources: lastFreshnessReport.total_sources,
            evaluated_at: lastFreshnessReport.evaluated_at
          }
        : null,
      // Exportable Scenario Report V0: the exact stored ingredients needed to
      // build a report later without rerunning or reinterpreting this run.
      executionMode: activeRuntimeMode,
      event,
      baselineNodes: baselineStep.nodes,
      currentNodes: currentStep.nodes,
      edges,
      edgeImpacts: currentStep.edgeImpacts,
      scenarioView: scenarioView ?? null,
      organicMap,
      propagationOptions
    };
  }

  function recordRunHistory(partialEntry) {
    runCounter += 1;
    const entry = {
      ...partialEntry,
      runId: `run-${runCounter}`,
      timestamp: new Date().toISOString()
    };
    runHistory = [entry, ...runHistory].slice(0, RUN_HISTORY_LIMIT);
    if (entry.runSource === "default" || !baselineRunSnapshot) {
      baselineRunSnapshot = entry;
    }
    return entry;
  }

  function diffByKey(currentItems, otherItems, keyFn, valueFn, threshold = RUN_HISTORY_CHANGE_THRESHOLD) {
    const currentMap = new Map(currentItems.map((item) => [keyFn(item), valueFn(item)]));
    const otherMap = new Map(otherItems.map((item) => [keyFn(item), valueFn(item)]));
    const keys = new Set([...currentMap.keys(), ...otherMap.keys()]);
    const changes = [];

    keys.forEach((key) => {
      const hasCurrent = currentMap.has(key);
      const hasOther = otherMap.has(key);
      const currentValue = currentMap.get(key);
      const otherValue = otherMap.get(key);

      if (hasCurrent && !hasOther) {
        changes.push({ key, status: "added", before: null, after: currentValue, delta: currentValue });
      } else if (!hasCurrent && hasOther) {
        changes.push({ key, status: "removed", before: otherValue, after: null, delta: -otherValue });
      } else if (Math.abs(currentValue - otherValue) >= threshold) {
        changes.push({
          key,
          status: "changed",
          before: otherValue,
          after: currentValue,
          delta: roundScore(currentValue - otherValue)
        });
      }
    });

    return changes.sort((a, b) => Math.abs(b.delta) - Math.abs(a.delta));
  }

  function mappedInputEntries(mapped) {
    const values = mapped ?? emptyManualInputs();
    return MANUAL_INPUT_DEFINITIONS.map(([name]) => ({ id: name, value: values[name] ?? 0 }));
  }

  function buildRunComparison(currentRun, otherRun) {
    if (!otherRun || otherRun.runId === currentRun.runId) return null;

    const changedShocks = diffByKey(
      currentRun.causalTraceSummary.rootShocks,
      otherRun.causalTraceSummary.rootShocks,
      (shock) => shock.nodeId,
      (shock) => shock.shock
    );
    const changedMappedInputs = diffByKey(
      mappedInputEntries(currentRun.mappedEventInputs),
      mappedInputEntries(otherRun.mappedEventInputs),
      (input) => input.id,
      (input) => input.value
    );
    const changedTopNodes = diffByKey(
      currentRun.topStressedNodes,
      otherRun.topStressedNodes,
      (node) => node.id,
      (node) => node.stress
    );
    const changedEdges = diffByKey(
      currentRun.tracedEdges,
      otherRun.tracedEdges,
      (edge) => edge.key,
      (edge) => edge.contribution
    );
    const changedClusters = diffByKey(
      currentRun.clusterResponses,
      otherRun.clusterResponses,
      (cluster) => cluster.cluster,
      (cluster) => cluster.averageStress
    );
    const confidenceDifference =
      typeof currentRun.confidence === "number" && typeof otherRun.confidence === "number"
        ? roundScore(currentRun.confidence - otherRun.confidence)
        : null;

    let calmNotice = null;
    if (currentRun.lowImpactFlag && !otherRun.lowImpactFlag) {
      calmNotice = `${currentRun.label} is calm with no material downstream propagation, while ${otherRun.label} shows material propagation across ${otherRun.causalTraceSummary.downstreamNodeIds.length} node(s).`;
    } else if (!currentRun.lowImpactFlag && otherRun.lowImpactFlag) {
      calmNotice = `${otherRun.label} is calm with no material downstream propagation, while ${currentRun.label} shows material propagation across ${currentRun.causalTraceSummary.downstreamNodeIds.length} node(s).`;
    } else if (currentRun.lowImpactFlag && otherRun.lowImpactFlag) {
      calmNotice = "Both runs are calm with no material downstream propagation.";
    }

    return {
      otherRunId: otherRun.runId,
      otherRunLabel: otherRun.label,
      calmNotice,
      changedShocks,
      changedMappedInputs,
      changedTopNodes,
      changedEdges,
      changedClusters,
      confidenceDifference
    };
  }

  function renderRunHistoryPanel(currentRun) {
    if (!runHistory.length) return "";

    return `
      <section class="summary-block run-history-panel" aria-label="Run history">
        <h2>Run History</h2>
        <div class="run-history-list">
          ${runHistory.map((run) => renderRunHistoryRow(run, run.runId === currentRun.runId)).join("")}
        </div>
        <p class="export-status" id="export-status" role="status" aria-live="polite"></p>
        <div class="scenario-matrix-controls">
          <button class="command-button" id="build-scenario-matrix" type="button">Build Comparison Matrix</button>
          <p class="manual-inputs-note">Check "Compare" on 2–6 runs above, then build a scenario &times; node stress matrix from already-stored history. No scenario is rerun or recomputed.</p>
          <p class="matrix-status" id="matrix-status" role="status" aria-live="polite">${scenarioMatrixMessage ? escapeHtml(scenarioMatrixMessage) : ""}</p>
        </div>
        ${renderScenarioMatrixPanel()}
        <p class="manual-inputs-note">In-session memory only, cleared on reload. Not saved, not synced, not investment guidance.</p>
      </section>
    `;
  }

  function renderRunHistoryRow(run, isCurrent) {
    const selected = run.runId === selectedHistoryRunId ? " selected" : "";
    const current = isCurrent ? " current" : "";
    const topLabel = run.lowImpactFlag
      ? "Calm / no propagation"
      : run.topStressedNodes[0]?.label ?? "—";
    const checked = comparisonMatrixSelection.has(run.runId) ? " checked" : "";

    return `
      <div class="run-history-item">
        <button class="run-history-row${selected}${current}" type="button" data-run-id="${run.runId}" ${isCurrent ? "disabled" : ""}>
          <span class="run-history-label">${escapeHtml(run.label)}${isCurrent ? " (current)" : ""}</span>
          <span class="run-history-meta">${titleCase(run.runSource)} · ${new Date(run.timestamp).toLocaleTimeString()}</span>
          <span class="run-history-top">${escapeHtml(topLabel)}</span>
          <span class="run-history-confidence">Conf ${typeof run.confidence === "number" ? formatStress(run.confidence) : "n/a"}</span>
        </button>
        <div class="run-history-actions">
          <button class="run-history-export" type="button" data-export-run-id="${run.runId}">Export report</button>
          <label class="run-history-compare">
            <input type="checkbox" id="compare-run-${run.runId}"${checked} />
            Compare
          </label>
        </div>
      </div>
    `;
  }

  function buildScenarioMatrix(runIds) {
    const runs = runIds
      .map((runId) => runHistory.find((run) => run.runId === runId))
      .filter(Boolean);

    const stressedSets = runs.map((run) => new Set(run.topStressedNodes.map((node) => node.id)));
    const rowOrder = [];
    const rowLabels = new Map();

    runs.forEach((run) => {
      run.topStressedNodes.forEach((node) => {
        if (!rowLabels.has(node.id)) {
          rowOrder.push(node.id);
          rowLabels.set(node.id, node.label);
        }
      });
    });

    const rows = rowOrder.map((nodeId) => ({
      nodeId,
      label: rowLabels.get(nodeId),
      isUniversal: stressedSets.every((set) => set.has(nodeId)),
      cells: runs.map((run) => run.nodeStress?.[nodeId] ?? 0)
    }));

    return { runs, rows };
  }

  function renderScenarioMatrixPanel() {
    if (!scenarioMatrixRunIds || scenarioMatrixRunIds.length < SCENARIO_MATRIX_MIN_RUNS) return "";
    const matrix = buildScenarioMatrix(scenarioMatrixRunIds);
    if (matrix.runs.length < SCENARIO_MATRIX_MIN_RUNS) return "";
    return renderScenarioMatrix(matrix);
  }

  function renderScenarioMatrix(matrix) {
    const header = matrix.runs.map((run) => `<th>${escapeHtml(run.label)}</th>`).join("");
    const rows = matrix.rows
      .map((row) => {
        const cells = row.cells.map((value) => `<td>${formatStress(value)}</td>`).join("");
        const badge = row.isUniversal
          ? ` <span class="badge badge-universal">Universal pressure point</span>`
          : "";
        return `
          <tr class="${row.isUniversal ? "universal-pressure-point" : ""}">
            <td>${escapeHtml(row.label)}${badge}</td>
            ${cells}
          </tr>
        `;
      })
      .join("");

    return `
      <div class="scenario-matrix" aria-label="Scenario comparison matrix">
        <h3>Scenario &times; Node Stress Matrix</h3>
        <p class="manual-inputs-note">Rows are the union of each selected run's Top Stressed Nodes. A highlighted row is a universal pressure point: stressed (top 4) in every selected run. Values are pulled directly from stored run history, never recomputed.</p>
        <div class="table-scroll">
          <table class="report-table">
            <thead><tr><th>Node</th>${header}</tr></thead>
            <tbody>${rows || `<tr><td colspan="${matrix.runs.length + 1}">No stressed nodes recorded across the selected runs.</td></tr>`}</tbody>
          </table>
        </div>
      </div>
    `;
  }

  function renderComparisonPanel(comparisons) {
    const blocks = [];
    if (comparisons.vsBaseline) blocks.push(renderComparisonBlock("Current vs Baseline", comparisons.vsBaseline));
    if (comparisons.vsPrevious) blocks.push(renderComparisonBlock("Current vs Previous Run", comparisons.vsPrevious));
    if (comparisons.vsSelected) {
      blocks.push(
        renderComparisonBlock(`Current vs Selected (${comparisons.vsSelected.otherRunLabel})`, comparisons.vsSelected)
      );
    }
    if (comparisons.selectedVsBaseline) {
      blocks.push(renderComparisonBlock("Selected Run vs Baseline", comparisons.selectedVsBaseline));
    }

    if (!blocks.length) return "";

    return `
      <section class="summary-block comparison-panel" aria-label="Scenario comparison">
        <h2>Comparison</h2>
        ${blocks.join("")}
      </section>
    `;
  }

  function renderComparisonBlock(title, comparison) {
    return `
      <div class="comparison-block">
        <h3>${escapeHtml(title)}</h3>
        ${comparison.calmNotice ? `<p class="trace-note">${escapeHtml(comparison.calmNotice)}</p>` : ""}
        <div class="trace-counts">
          <span>Confidence delta ${typeof comparison.confidenceDifference === "number" ? formatSignedStress(comparison.confidenceDifference) : "n/a"}</span>
          <span>${comparison.changedTopNodes.length} node change(s)</span>
          <span>${comparison.changedEdges.length} edge change(s)</span>
          <span>${comparison.changedClusters.length} cluster change(s)</span>
        </div>
        ${renderChangeList("Changed root shocks", comparison.changedShocks)}
        ${renderChangeList("Changed mapped inputs", comparison.changedMappedInputs)}
        ${renderChangeList("Changed top stressed nodes", comparison.changedTopNodes)}
        ${renderChangeList("Changed traced edges", comparison.changedEdges)}
        ${renderChangeList("Changed cluster responses", comparison.changedClusters)}
      </div>
    `;
  }

  function renderChangeList(title, changes) {
    if (!changes.length) return "";

    return `
      <div class="comparison-change-list">
        <p class="comparison-change-title">${title}</p>
        <ul>
          ${changes
            .map((change) => {
              const detail =
                change.status === "added"
                  ? `added at ${formatStress(change.after)}`
                  : change.status === "removed"
                    ? `removed (was ${formatStress(change.before)})`
                    : `${formatStress(change.before)} to ${formatStress(change.after)} (${formatSignedStress(change.delta)})`;
              return `<li><strong>${escapeHtml(String(change.key))}</strong> ${detail}</li>`;
            })
            .join("")}
        </ul>
      </div>
    `;
  }

  // Research Cockpit V0 shell composition. These functions only decide
  // layout, workspace visibility, and accordion/tab presentation; every one
  // of them delegates to the existing renderers above for actual content, so
  // no computation, request payload, or causal semantics change here. See
  // docs/architecture/research-cockpit-v0.md section 4 for the component plan.
  function renderAccordion(id, label, bodyHtml, expanded) {
    return `
      <div class="cockpit-accordion" data-accordion="${id}">
        <button type="button" class="accordion-toggle" data-accordion-toggle="${id}" aria-expanded="${expanded ? "true" : "false"}" aria-controls="accordion-body-${id}">
          <span>${label}</span>
          <i class="accordion-chevron" aria-hidden="true"></i>
        </button>
        <div class="accordion-body" id="accordion-body-${id}" ${expanded ? "" : "hidden"}>
          ${bodyHtml}
        </div>
      </div>
    `;
  }

  function renderScenarioWorkspace(scenarioApplied) {
    return `
      <div class="workspace-section-group">
        ${renderAccordion("preset", "Scenario preset", renderScenarioPresetControl(scenarioApplied), cockpitUiState.scenarioAccordion === "preset")}
        ${renderAccordion("laboratory", "Scenario Laboratory", renderScenarioLaboratory(scenarioApplied), cockpitUiState.scenarioAccordion === "laboratory")}
        ${renderAccordion("manual", "Manual inputs", renderManualInputControls(scenarioApplied), cockpitUiState.scenarioAccordion === "manual")}
        ${renderAccordion("matrix", "Shock Matrix Builder", renderShockMatrixBuilder(scenarioApplied), cockpitUiState.scenarioAccordion === "matrix")}
        ${renderAccordion("montecarlo", "Monte Carlo Simulation", renderMonteCarloControl() + renderMonteCarloResultPanel(), cockpitUiState.scenarioAccordion === "montecarlo")}
        ${renderAccordion("globalpack", "V2 Dynamics & Global I-O Pack", renderGlobalPackSimulator(), cockpitUiState.scenarioAccordion === "globalpack")}
      </div>
    `;
  }

  function renderGlobalPackSimulator() {
    const packCatalog = {
      "global-oecd-icio": [
        ["corridor_hormuz", "Strait of Hormuz (Energy Chokepoint)"],
        ["corridor_malacca", "Strait of Malacca (Asia Trade)"],
        ["corridor_suez", "Suez Canal Corridor"],
        ["corridor_panama", "Panama Canal Corridor"],
        ["sec_semiconductors", "Global Semiconductors (Low-sigma)"],
        ["fin_usd_funding", "Global USD Funding & Rates"],
        ["bloc_eu", "Eurozone Macro Bloc"],
        ["bloc_east_asia", "East Asia Manufacturing Bloc"]
      ],
      "eu-eurostat-ecb": [
        ["eu_ttf_gas_lng", "TTF Natural Gas & LNG Supply"],
        ["ecb_policy_rate", "ECB Policy Rate"],
        ["port_rotterdam", "Port of Rotterdam Corridor"],
        ["eu_semiconductors_asml", "EU Lithography & Photonics"],
        ["eu_sovereign_spreads", "Eurozone Sovereign Spreads"],
        ["eu_chemicals_materials", "EU Chemicals & Materials"]
      ]
    };
    const chokepoints = packCatalog[selectedGlobalPackId] || packCatalog["global-oecd-icio"];
    if (!chokepoints.some(([id]) => id === selectedGlobalPackNode)) {
      selectedGlobalPackNode = chokepoints[0][0];
    }
    const simNodes = lastGlobalPackSim?.nodes?.slice(0, 6) || [];
    return `
      <div class="global-pack-simulator" aria-label="V2 Dynamics and Global I-O Pack Simulator">
        <p class="manual-inputs-title">Solver Engine &amp; Regional I-O Packs <span>OECD ICIO / Eurostat</span></p>
        <div class="v2-control-row">
          <label for="dynamics-engine-select">Graph Solver Engine</label>
          <select id="dynamics-engine-select" class="scenario-select">
            <option value="v2_coupled" ${activeDynamicsEngine === "v2_coupled" ? "selected" : ""}>V2 Coupled (CES + Ghosh + ICR)</option>
            <option value="v1_legacy" ${activeDynamicsEngine === "v1_legacy" ? "selected" : ""}>V1 Legacy Linear Clamped</option>
          </select>
        </div>
        <div class="v2-control-row">
          <label for="global-pack-id-select">Active I-O Pack</label>
          <select id="global-pack-id-select" class="scenario-select">
            <option value="global-oecd-icio" ${selectedGlobalPackId === "global-oecd-icio" ? "selected" : ""}>Global Macro &amp; Chokepoints (global-oecd-icio)</option>
            <option value="eu-eurostat-ecb" ${selectedGlobalPackId === "eu-eurostat-ecb" ? "selected" : ""}>Eurozone Macro &amp; Energy (eu-eurostat-ecb)</option>
          </select>
        </div>
        <div class="v2-control-row">
          <label for="global-pack-node-select">Shock Origin (${escapeHtml(selectedGlobalPackId)})</label>
          <select id="global-pack-node-select" class="scenario-select">
            ${chokepoints
              .map(([id, label]) => `<option value="${id}" ${selectedGlobalPackNode === id ? "selected" : ""}>${escapeHtml(label)}</option>`)
              .join("")}
          </select>
        </div>
        <div class="v2-control-row">
          <label for="global-pack-mag-slider">Shock Magnitude: <strong id="global-pack-mag-val">${globalPackShockMag.toFixed(2)}</strong></label>
          <input id="global-pack-mag-slider" type="range" min="0.10" max="1.00" step="0.05" value="${globalPackShockMag}" />
        </div>
        <button class="command-button command-button--primary" id="run-global-pack-btn" type="button" ${isRunningGlobalPack ? "disabled" : ""}>
          ${isRunningGlobalPack ? "Simulating I-O Pack..." : "Run Global I-O Shock"}
        </button>
        ${
          lastGlobalPackSim
            ? `
          <div class="global-pack-results" id="global-pack-results">
            <p class="telemetry-spi__note">Pack: <strong>${escapeHtml(lastGlobalPackSim.pack_id || selectedGlobalPackId)}</strong> &middot; Kernel: <strong>${escapeHtml(lastGlobalPackSim.backend_engine || "local")}</strong> &middot; &rho;(J) = ${lastGlobalPackSim.spectral?.jacobian_spectral_radius ?? "n/a"} &middot; Ihara &rho;(B) = ${lastGlobalPackSim.spectral?.ihara_nonbacktracking_radius ?? "n/a"}</p>
            <div class="global-pack-table">
              ${simNodes
                .map(
                  (row) => `
                <div class="global-pack-row">
                  <span>${escapeHtml(row.node_id)}</span>
                  <span>${row.stress.toFixed(2)} (${row.delta >= 0 ? "+" : ""}${row.delta.toFixed(2)})</span>
                  <span>ICR ${row.stressed_icr}x</span>
                </div>
              `
                )
                .join("")}
            </div>
          </div>
        `
            : `<p class="telemetry-spi__note">Runs coupled CES bottleneck + Ghosh demand-pull + ICR financial accelerator across global &amp; regional I-O packs.</p>`
        }
      </div>
    `;
  }

  function renderShockMatrixBuilder(scenarioApplied) {
    const nodeOptions = [
      "rates", "housing", "credit", "regional_banks", "energy",
      "commodities", "inflation", "consumer", "labor", "market_sentiment",
      "homebuilders", "volatility"
    ];

    return `
      <div class="shock-matrix-builder" aria-label="Interactive Shock Matrix Builder">
        <p class="manual-inputs-title">Multi-Shock Composer <span>Staggered wave shocks</span></p>
        <p class="manual-inputs-note">Combine 3+ simultaneous or delayed shocks across graph nodes with custom wave delays and duration windows.</p>

        <div class="shock-matrix-table" id="shock-matrix-table">
          ${shockMatrixRows
            .map(
              (row, index) => `
            <div class="shock-matrix-row" data-matrix-row="${index}">
              <div class="shock-matrix-field">
                <label>Node</label>
                <select data-matrix-field="nodeId" data-row="${index}" ${scenarioApplied ? "disabled" : ""}>
                  ${nodeOptions.map((n) => `<option value="${n}" ${row.nodeId === n ? "selected" : ""}>${titleCase(n)}</option>`).join("")}
                </select>
              </div>
              <div class="shock-matrix-field">
                <label>Magnitude: <strong data-matrix-val="${index}">${row.magnitude.toFixed(2)}</strong></label>
                <input type="range" data-matrix-field="magnitude" data-row="${index}" min="0.00" max="1.00" step="0.01" value="${row.magnitude}" ${scenarioApplied ? "disabled" : ""} />
              </div>
              <div class="shock-matrix-field">
                <label>Wave Delay</label>
                <input type="number" data-matrix-field="waveDelay" data-row="${index}" min="0" max="10" step="1" value="${row.waveDelay}" ${scenarioApplied ? "disabled" : ""} />
              </div>
              <div class="shock-matrix-field">
                <label>Duration</label>
                <input type="number" data-matrix-field="duration" data-row="${index}" min="1" max="10" step="1" value="${row.duration}" ${scenarioApplied ? "disabled" : ""} />
              </div>
              <button type="button" class="remove-matrix-shock-row" data-remove-row="${index}" ${scenarioApplied ? "disabled" : ""}>&times;</button>
            </div>
          `
            )
            .join("")}
        </div>

        <div class="shock-matrix-actions">
          <button type="button" class="command-button command-button--quiet" id="add-matrix-shock-row" ${scenarioApplied ? "disabled" : ""}>+ Add Shock</button>
          <button type="button" class="command-button command-button--primary" id="execute-shock-matrix" ${scenarioApplied ? "disabled" : ""}>Execute Shock Matrix</button>
        </div>
      </div>
    `;
  }

  function runMonteCarloSimulationLocal(iterations = 500, variance = 0.15) {
    if (!activeGraph) return null;

    const baseInputs = { ...manualInputs };
    const nodes = activeGraph.nodes || [];
    const trialResults = {};
    nodes.forEach((n) => { trialResults[n.id] = []; });

    for (let i = 0; i < iterations; i++) {
      const perturbedInputs = {};
      Object.keys(baseInputs).forEach((k) => {
        const baseVal = baseInputs[k] || 0;
        const u1 = Math.max(0.0001, Math.random());
        const u2 = Math.random();
        const z0 = Math.sqrt(-2.0 * Math.log(u1)) * Math.cos(2.0 * Math.PI * u2);
        const noise = z0 * (variance * Math.max(0.1, baseVal));
        perturbedInputs[k] = Math.max(0.0, Math.min(1.0, baseVal + noise));
      });

      const rawTrialEvent = hasManualInputs(perturbedInputs)
        ? buildManualScenarioEvent(perturbedInputs)
        : activeEvent;
      const validNodeIds = new Set(activeGraph.nodes.map((node) => node.id));
      const trialEvent = {
        ...rawTrialEvent,
        shocks: (rawTrialEvent.shocks || []).filter((shock) => validNodeIds.has(shock.nodeId))
      };
      const trialRes = runStressPropagation(activeGraph, trialEvent);
      const trialNodes = trialRes.timeline[trialRes.timeline.length - 1].nodes;
      Object.keys(trialNodes).forEach((nid) => {
        if (nid in trialResults) {
          trialResults[nid].push(trialNodes[nid].stress || 0);
        }
      });
    }

    const distributions = {};
    Object.keys(trialResults).forEach((nid) => {
      const scores = trialResults[nid].sort((a, b) => a - b);
      const n = scores.length;
      if (!n) return;

      const getPercentile = (pct) => {
        const k = (n - 1) * pct;
        const f = Math.floor(k);
        const c = Math.ceil(k);
        if (f === c) return scores[f];
        return scores[f] * (c - k) + scores[c] * (k - f);
      };

      const meanVal = scores.reduce((sum, x) => sum + x, 0) / n;
      const medianVal = getPercentile(0.50);
      const p05Val = getPercentile(0.05);
      const p95Val = getPercentile(0.95);
      const varianceVal = scores.reduce((sum, x) => sum + Math.pow(x - meanVal, 2), 0) / Math.max(1, n - 1);
      const stdDev = Math.sqrt(varianceVal);
      const var95 = Math.max(0.0, p95Val - medianVal);
      const nodeObj = nodes.find((no) => no.id === nid);

      distributions[nid] = {
        node_id: nid,
        node_name: nodeObj ? nodeObj.label : nid,
        mean_stress: roundScore(meanVal),
        median_stress: roundScore(medianVal),
        p05_stress: roundScore(p05Val),
        p95_stress: roundScore(p95Val),
        std_dev: roundScore(stdDev),
        var_95: roundScore(var95)
      };
    });

    const sortedNodes = Object.keys(distributions).sort((a, b) => distributions[b].p95_stress - distributions[a].p95_stress);

    return {
      scenario_id: `mc-sim-${iterations}-iter`,
      iterations_run: iterations,
      confidence_level: 0.95,
      node_distributions: distributions,
      top_tail_risk_nodes: sortedNodes.slice(0, 5),
      boundary_notice: "Private research view; Monte Carlo distributions are stochastic model approximations and do not constitute financial advice."
    };
  }

  function renderMonteCarloControl() {
    return `
      <div class="mc-simulation-input" aria-label="Monte Carlo Simulator Controls">
        <p class="manual-inputs-title">Monte Carlo Stochastic Suite <span>Confidence bands &amp; VaR</span></p>
        <p class="manual-inputs-note">Executes N stochastic scenario trials by applying Gaussian perturbation noise around manual inputs to evaluate P5, P50, and P95 confidence bands.</p>
        
        <div style="display: grid; gap: 10px; margin-top: 10px;">
          <label style="display: flex; justify-content: space-between; align-items: center;">
            <span>Iterations (N): <strong id="mc-iterations-val">${monteCarloIterations}</strong></span>
            <input type="range" id="mc-iterations-slider" min="100" max="1000" step="50" value="${monteCarloIterations}" style="width: 50%;" />
          </label>
          <label style="display: flex; justify-content: space-between; align-items: center;">
            <span>Shock Variance (&sigma;): <strong id="mc-variance-val">${(monteCarloVariance * 100).toFixed(0)}%</strong></span>
            <input type="range" id="mc-variance-slider" min="0.05" max="0.30" step="0.01" value="${monteCarloVariance}" style="width: 50%;" />
          </label>
          <button class="command-button command-button--primary" id="run-monte-carlo-btn" type="button" ${isRunningMonteCarlo ? "disabled" : ""}>
            ${isRunningMonteCarlo ? "Executing Trials..." : "Execute Monte Carlo Run"}
          </button>
        </div>
      </div>
    `;
  }

  function renderMonteCarloResultPanel() {
    const report = lastMonteCarloReport || runMonteCarloSimulationLocal(100, 0.15);
    if (!report || !report.node_distributions) return "";

    const dists = report.node_distributions;
    const topTail = report.top_tail_risk_nodes || [];

    return `
      <section class="summary-block mc-simulation-panel" aria-label="Monte Carlo Results" style="margin-top: 10px;">
        <div class="fragility-score-header">
          <div>
            <h2>Monte Carlo Confidence Bands</h2>
            <span class="trace-note">${report.iterations_run} stochastic trials executed &middot; 95% confidence interval</span>
          </div>
          <span class="status-chip status-chip--mode">P5 / P50 / P95</span>
        </div>

        <h3 style="margin-top: 10px; font-size: 0.8rem;">Top Tail Risk Nodes (95th Percentile)</h3>
        <div class="sovereign-grid" style="grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); margin-top: 6px;">
          ${topTail.map((nid) => {
            const d = dists[nid];
            if (!d) return "";
            return `
              <div class="sovereign-card">
                <div class="sovereign-card-header">
                  <span class="sovereign-card-title">${escapeHtml(d.node_name)}</span>
                </div>
                <div class="metric-stack">
                  <div class="metric-row"><span>P50 (Median)</span><strong>${formatStress(d.median_stress)}</strong></div>
                  <div class="metric-row"><span>P95 (Tail Risk)</span><strong>${formatStress(d.p95_stress)}</strong></div>
                  <div class="metric-row"><span>VaR (95%)</span><strong>+${formatStress(d.var_95)}</strong></div>
                </div>
              </div>
            `;
          }).join("")}
        </div>

        <h3 style="margin-top: 12px; font-size: 0.8rem;">Full Node Distribution Ranges</h3>
        <div style="overflow-x: auto; margin-top: 6px;">
          <table class="trade-spillover-table mc-percentile-table">
            <thead>
              <tr>
                <th>Node Name</th>
                <th>P05 (Low)</th>
                <th>P50 (Median)</th>
                <th>P95 (Tail)</th>
                <th>Std Dev</th>
                <th>Visual Range (P05 &rarr; P95)</th>
              </tr>
            </thead>
            <tbody>
              ${Object.values(dists).map((d) => `
                <tr>
                  <td><strong>${escapeHtml(d.node_name)}</strong></td>
                  <td>${formatStress(d.p05_stress)}</td>
                  <td><strong>${formatStress(d.median_stress)}</strong></td>
                  <td><span class="distress-badge fragility-elevated">${formatStress(d.p95_stress)}</span></td>
                  <td>${d.std_dev.toFixed(3)}</td>
                  <td style="min-width: 140px;">
                    <div class="mc-percentile-bar" style="position: relative; width: 100%; height: 8px; background: rgba(255,255,255,0.08); border-radius: 4px; overflow: hidden;">
                      <div class="mc-range-fill" style="position: absolute; left: ${Math.min(100, d.p05_stress * 100).toFixed(1)}%; width: ${Math.max(2, (d.p95_stress - d.p05_stress) * 100).toFixed(1)}%; height: 100%; background: linear-gradient(90deg, #10b981, #f59e0b, #ef4444);"></div>
                    </div>
                  </td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </section>
    `;
  }

  function renderFreshnessStatusChip() {
    const report = lastFreshnessReport || evaluateFreshnessLocal();
    const chip = formatFreshnessChip(report, activeRuntimeMode !== BACKEND_MODE);
    return `<span class="status-chip ${chip.className}" id="freshness-status-chip" title="${escapeHtml(chip.title)}">${escapeHtml(chip.label)}</span>`;
  }

  function renderFreshnessTable() {
    const report = lastFreshnessReport || evaluateFreshnessLocal();
    const offline = activeRuntimeMode !== BACKEND_MODE;
    const ruleBySeries = new Map(SIGNAL_RULES.map((rule) => [rule.seriesId, rule]));
    const note = offline
      ? "Local fallback mode: every series is Unobserved / offline. The UI never fabricates Fresh without a live backend audit."
      : lastFreshnessFetchError
        ? `Freshness audit unavailable (${lastFreshnessFetchError}). Showing last known or offline-unobserved state.`
        : "Local snapshot audit against per-series SLA max age. Ages come only from stored vintages — zero outbound I/O.";

    return `
      <section class="summary-block freshness-table-panel" aria-label="Data Source Health & SLA">
        <h2>Data Source Health &amp; SLA Monitor</h2>
        <p class="trace-note">${escapeHtml(note)}</p>
        <p class="trace-note">Overall: <strong>${escapeHtml(report.overall_health)}</strong> · ${report.fresh_count} fresh · ${report.warning_count} warning · ${report.critical_count} critical · ${report.unobserved_count} unobserved</p>
        <div class="pack-refresh-controls" aria-label="Registered pack actions">
          <button class="command-button command-button--primary" id="refresh-registered-pack" type="button" ${offline || isRefreshingPack ? "disabled" : ""}>${isRefreshingPack ? "Refreshing pack…" : "Refresh registered pack"}</button>
          <button class="command-button" id="run-from-lkg" type="button" ${isRunningFromLkg ? "disabled" : ""}>${isRunningFromLkg ? "Running…" : offline ? "Run fixture pack" : "Run from latest-known-good"}</button>
          <p class="manual-inputs-note">${offline ? "Offline: Run fixture pack builds a compound scenario from static fixture signals only." : "Refresh walks FRED, BEA, and BLS registry series through LKG ingest. Missing keys are reported honestly. Not market-action guidance."}</p>
        </div>
        ${renderPackRefreshPanel()}
        <div class="edge-contribution-table">
          <div class="edge-contribution-row edge-contribution-head">
            <span>Series</span>
            <span>Target Node</span>
            <span>Age / SLA</span>
            <span>Status</span>
          </div>
          ${(report.sources || []).map((source) => {
            const rule = ruleBySeries.get(source.series_id);
            const ageLabel = source.age_days == null
              ? `n/a / ${source.max_age_days}d`
              : `${source.age_days}d / ${source.max_age_days}d`;
            const chipClass = freshnessStatusChipClass(source.status);
            const chipLabel = freshnessStatusLabel(source.status);
            return `
              <div class="edge-contribution-row">
                <span><strong>${escapeHtml(source.series_id)}</strong><br/><span class="text-tertiary">${escapeHtml(source.provider)}</span></span>
                <span>${escapeHtml(rule?.nodeId ?? "—")}</span>
                <span>${escapeHtml(ageLabel)}${source.latest_observation_date ? `<br/><span class="text-tertiary">as of ${escapeHtml(source.latest_observation_date)}</span>` : ""}</span>
                <span><span class="status-chip ${chipClass}">${escapeHtml(chipLabel)}</span></span>
              </div>
            `;
          }).join("")}
        </div>
      </section>
    `;
  }

  function renderPackRefreshPanel() {
    if (!lastPackRefreshReport) return "";
    const report = lastPackRefreshReport;
    return `
      <section class="summary-block pack-refresh-panel" aria-label="Pack refresh result">
        <h2>Pack Refresh Result</h2>
        <div class="trace-counts">
          <span>Fetched ${report.fetched_count}</span>
          <span>Skipped ${report.skipped_count}</span>
          <span>Failed ${report.failed_count}</span>
        </div>
        <ul class="event-mapping-reasons">
          ${(report.outcomes || []).map((row) =>
            `<li><strong>${escapeHtml(row.series_id)}</strong> · ${escapeHtml(row.status)} — ${escapeHtml(row.detail)}</li>`
          ).join("")}
        </ul>
      </section>
    `;
  }

  function freshnessStatusLabel(status) {
    if (status === "FRESH") return "Fresh";
    if (status === "STALE_WARNING") return "Pending release";
    if (status === "EXPIRED_CRITICAL") return "Stale / expired";
    return "Unobserved";
  }

  function freshnessStatusChipClass(status) {
    if (status === "FRESH") return "status-chip--calm";
    if (status === "STALE_WARNING") return "status-chip--warning";
    if (status === "EXPIRED_CRITICAL") return "status-chip--critical";
    return "status-chip--mode";
  }

  function formatFreshnessChip(report, offline) {
    if (offline) {
      return {
        label: "Unobserved / offline",
        className: "status-chip--mode",
        title: "Local fallback has no live SLA audit"
      };
    }
    const total = report.total_sources || 0;
    const fresh = report.fresh_count || 0;
    if (report.critical_count > 0) {
      return {
        label: `${report.critical_count} stale · ${fresh}/${total} fresh`,
        className: "status-chip--critical",
        title: "One or more series exceeded 1.5× SLA"
      };
    }
    if (report.warning_count > 0 || report.unobserved_count > 0) {
      return {
        label: `${fresh}/${total} fresh · ${report.unobserved_count} unobserved`,
        className: "status-chip--warning",
        title: "Degraded freshness — pending release or unobserved series"
      };
    }
    return {
      label: `${fresh}/${total} Fresh`,
      className: "status-chip--calm",
      title: "All observed series within SLA"
    };
  }

  function formatRadarStatusChip() {
    if (!lastAnomalyRadarReport) {
      return {
        label: "Radar idle",
        className: "status-chip--mode",
        title: "No scan this session. Fixture Z-scores are not live alerts."
      };
    }
    const freshness = lastFreshnessReport || evaluateFreshnessLocal();
    const packUnobserved = (freshness.unobserved_count || 0) >= (freshness.total_sources || 1);
    const count = lastAnomalyRadarReport.active_alerts?.length ?? 0;
    if (packUnobserved) {
      return {
        label: count ? `Fixture radar · ${count}` : "Radar idle",
        className: "status-chip--mode",
        title: "Pack observations are unobserved; radar used fixture signals only."
      };
    }
    if (count > 0) {
      return {
        label: `${count} Anomaly Alert${count === 1 ? "" : "s"}`,
        className: "status-chip--radar-alert",
        title: "Vintage-backed statistical outliers from the last explicit scan"
      };
    }
    return {
      label: "Radar calm",
      className: "status-chip--mode",
      title: "Last scan found no outliers against stored observations"
    };
  }

  function summarizePackByProvider(report) {
    const groups = new Map();
    for (const source of report?.sources || []) {
      const provider = source.provider || "unknown";
      if (!groups.has(provider)) {
        groups.set(provider, {
          provider,
          total: 0,
          fresh: 0,
          warning: 0,
          critical: 0,
          unobserved: 0
        });
      }
      const group = groups.get(provider);
      group.total += 1;
      if (source.status === "FRESH") group.fresh += 1;
      else if (source.status === "STALE_WARNING") group.warning += 1;
      else if (source.status === "EXPIRED_CRITICAL") group.critical += 1;
      else group.unobserved += 1;
    }
    return [...groups.values()];
  }

  function evaluateFreshnessLocal() {
    // Offline honesty: never claim Fresh from fixture ages in Local fallback.
    const sources = SIGNAL_RULES.map((rule) => ({
      source_id: `local-${rule.seriesId}`,
      provider: "offline",
      series_id: rule.seriesId,
      title: rule.seriesId,
      latest_observation_date: null,
      age_days: null,
      max_age_days: 45,
      status: "UNOBSERVED",
      expected_release_cadence: "offline"
    }));
    return {
      evaluated_at: new Date().toISOString(),
      total_sources: sources.length,
      fresh_count: 0,
      warning_count: 0,
      critical_count: 0,
      unobserved_count: sources.length,
      overall_health: "critical",
      sources
    };
  }

  async function refreshFreshnessReport() {
    lastFreshnessFetchError = null;
    if (activeRuntimeMode !== BACKEND_MODE) {
      lastFreshnessReport = evaluateFreshnessLocal();
      return lastFreshnessReport;
    }
    try {
      lastFreshnessReport = await fetchBackendJson("/data/freshness");
    } catch (err) {
      lastFreshnessFetchError = err?.message || "freshness request failed";
      lastFreshnessReport = evaluateFreshnessLocal();
    }
    return lastFreshnessReport;
  }

  async function runRefreshRegisteredPack() {
    if (activeRuntimeMode !== BACKEND_MODE) {
      lastFreshnessFetchError = "Pack refresh requires Backend mode.";
      return;
    }
    isRefreshingPack = true;
    cockpitUiState.activeWorkspace = "ingest";
    cockpitUiState.ingestTab = "freshness";
    rerenderCockpitNavigation("#refresh-registered-pack");
    try {
      const controller = new AbortController();
      const timeoutId = window.setTimeout(() => controller.abort(), 120000);
      try {
        const response = await fetch(`${LOCAL_BACKEND_URL}/signal/refresh-pack`, {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: "{}",
          signal: controller.signal
        });
        if (!response.ok) {
          throw new Error(`Backend request failed: ${response.status}`);
        }
        lastPackRefreshReport = await response.json();
        lastFreshnessReport = lastPackRefreshReport.freshness || (await refreshFreshnessReport());
      } finally {
        window.clearTimeout(timeoutId);
      }
    } finally {
      isRefreshingPack = false;
      rerenderCockpitNavigation("#refresh-registered-pack");
    }
  }

  async function runFromLkgOrFixturePack() {
    isRunningFromLkg = true;
    cockpitUiState.activeWorkspace = "ingest";
    cockpitUiState.ingestTab = "freshness";
    rerenderCockpitNavigation("#run-from-lkg");
    try {
      if (activeRuntimeMode === BACKEND_MODE) {
        const result = await fetchBackendJson("/signal/run-from-lkg", {
          method: "POST",
          body: "{}"
        });
        activeEvent = normalizeEvent(result.event);
        renderScenarioResult(result.scenario);
        await refreshFreshnessReport();
    await refreshSpectralReport();
      } else {
        runFixturePackLocal();
      }
    } finally {
      isRunningFromLkg = false;
    }
  }

  function runFixturePackLocal() {
    const shocksByNode = new Map();
    const provenances = [];
    LOCAL_EXTERNAL_SIGNALS.forEach((signal) => {
      const normalization = normalizeSignalLocal(signal);
      if (!normalization?.matched) return;
      (normalization.event.shocks || []).forEach((shock) => {
        const existing = shocksByNode.get(shock.nodeId);
        if (!existing || Math.abs(shock.shock) > Math.abs(existing.shock)) {
          shocksByNode.set(shock.nodeId, shock);
        }
      });
      (normalization.event.source_provenance || []).forEach((p) => provenances.push(p));
    });
    const scenarioEvent = {
      id: "fixture-pack-v0",
      label: "Fixture registered pack",
      origin: "external_signal",
      summary: `Compound macro stress from static fixture signals (${shocksByNode.size} nodes).`,
      description: "Offline fixture pack only. No live network call was made. Not market-action guidance.",
      shocks: [...shocksByNode.values()],
      confidence: 0.6,
      source_provenance: provenances
    };
    const result = runStressPropagation(activeGraph, scenarioEvent);
    const baselineStep = result.timeline[0];
    const finalStep = result.timeline[result.timeline.length - 1];
    activeEvent = scenarioEvent;
    renderShell(activeGraph, scenarioEvent, baselineStep, finalStep, true);
  }

  function runHistoricalCalibration2008() {
    const scenarioEvent = {
      id: "2008-housing-crisis-v0",
      label: "2008 Housing Crisis",
      origin: "housing",
      summary:
        "A local sample shock representing the 2008 housing-and-credit crisis: simultaneous direct pressure on Housing, Credit, Regional Banks, and Homebuilders.",
      description:
        "This is a stylized historical-calibration shock, not a backtest of 2008 prices or outcomes. It is not calibrated to live data and does not imply market-action guidance.",
      shocks: [
        { nodeId: "housing", shock: 0.8, delay: 0, duration: 2, note: "Housing demand and affordability collapse first-order." },
        { nodeId: "credit", shock: 0.55, delay: 0, duration: 2, note: "Credit conditions tighten sharply alongside the housing shock." },
        { nodeId: "regional_banks", shock: 0.6, delay: 0, duration: 2, note: "Regional bank funding and asset-quality pressure rises directly." },
        { nodeId: "homebuilders", shock: 0.45, delay: 0, duration: 1, note: "Builder activity is pressured directly by the housing collapse." }
      ],
      confidence: 0.7,
      source_provenance: [
        {
          id: "historical-calibration-v0-reference",
          title: "Human-authored historical scenario reference (V0)",
          source_type: "sample",
          publisher: "Economic Mycelium",
          reliability: 0.5,
          notes: "Documented historical expectation for calibration. Not live market data."
        }
      ]
    };
    const result = runStressPropagation(activeGraph, scenarioEvent);
    activeEvent = scenarioEvent;
    cockpitUiState.activeWorkspace = "trace";
    renderShell(
      activeGraph,
      scenarioEvent,
      result.timeline[0],
      result.timeline[result.timeline.length - 1],
      true
    );
  }

  function renderIngestWorkspace() {
    const activeTab = cockpitUiState.ingestTab || "event";
    return `
      <div class="workspace-subtabs" role="tablist" aria-label="Ingest source">
        <button type="button" class="workspace-subtab" data-ingest-tab="event" role="tab" aria-selected="${activeTab === "event"}">Event</button>
        <button type="button" class="workspace-subtab" data-ingest-tab="signal" role="tab" aria-selected="${activeTab === "signal"}">External Signal</button>
        <button type="button" class="workspace-subtab" data-ingest-tab="freshness" role="tab" aria-selected="${activeTab === "freshness"}">Freshness SLA</button>
        <button type="button" class="workspace-subtab" data-ingest-tab="synthesizer" role="tab" aria-selected="${activeTab === "synthesizer"}">LLM News Synthesizer</button>
        <button type="button" class="workspace-subtab" data-ingest-tab="contagion" role="tab" aria-selected="${activeTab === "contagion"}">Regional Contagion</button>
        <button type="button" class="workspace-subtab" data-ingest-tab="radar" role="tab" aria-selected="${activeTab === "radar"}">Anomaly Radar</button>
        <button type="button" class="workspace-subtab" data-ingest-tab="plugins" role="tab" aria-selected="${activeTab === "plugins"}">Plugin Manager</button>
      </div>
      <div class="workspace-subtab-panel" data-ingest-panel="event" ${activeTab === "event" ? "" : "hidden"}>
        ${renderEventInputControl()}
        ${renderEventMappingPanel()}
      </div>
      <div class="workspace-subtab-panel" data-ingest-panel="signal" ${activeTab === "signal" ? "" : "hidden"}>
        ${renderExternalSignalControl()}
        ${renderExternalSignalResultPanel()}
      </div>
      <div class="workspace-subtab-panel" data-ingest-panel="freshness" ${activeTab === "freshness" ? "" : "hidden"}>
        ${renderFreshnessTable()}
      </div>
      <div class="workspace-subtab-panel" data-ingest-panel="synthesizer" ${activeTab === "synthesizer" ? "" : "hidden"}>
        ${renderLlmSynthesizerControl()}
        ${renderLlmSynthesizerResultPanel()}
      </div>
      <div class="workspace-subtab-panel" data-ingest-panel="contagion" ${activeTab === "contagion" ? "" : "hidden"}>
        ${renderRegionalContagionControl()}
        ${renderRegionalContagionResultPanel()}
      </div>
      <div class="workspace-subtab-panel" data-ingest-panel="radar" ${activeTab === "radar" ? "" : "hidden"}>
        ${renderAnomalyRadarControl()}
        ${renderAnomalyRadarResultPanel()}
      </div>
      <div class="workspace-subtab-panel" data-ingest-panel="plugins" ${activeTab === "plugins" ? "" : "hidden"}>
        ${renderPluginControl()}
        ${renderPluginResultPanel()}
      </div>
    `;
  }

  function renderHistoryWorkspace(currentRun, comparisons) {
    return `
      ${renderRunHistoryPanel(currentRun)}
      ${renderComparisonPanel(comparisons)}
    `;
  }

  function renderTraceWorkspace(event, baselineStep, currentStep, scenarioApplied, scenarioView, summary) {
    return `
      <section class="summary-block" aria-label="Historical calibration trust check">
        <h2>Historical Calibration Spot-Check</h2>
        <p class="trace-note">Trust demo only: load the stylized 2008 housing-crisis shock through the same engine. Not a backtest and not market advice.</p>
        <button type="button" class="command-button" id="run-calibration-2008">Run 2008 calibration scenario</button>
      </section>

      <section class="summary-block">
        <h2>Macro Summary</h2>
        <div class="metric-stack">
          <div class="metric-row">
            <span>Average stress signal</span>
            <strong>${formatStress(summary.averageStress)}</strong>
          </div>
          <div class="metric-row">
            <span>Most pressured</span>
            <strong>${summary.highestStressNode.label}</strong>
          </div>
        </div>
      </section>

      <section class="summary-block">
        <h2>Top Stressed Nodes</h2>
        ${renderTopNodes(summary.topNodes)}
      </section>

      <section class="summary-block">
        <h2>Clusters</h2>
        ${renderClusterSummary(currentStep.nodes, scenarioView?.cluster_stress_summary)}
      </section>

      <section class="event-feed">
        <div class="event-feed-header">
          <h2>Causal Paths</h2>
          <span>${event.label}</span>
        </div>
        <div class="feed-items">
          ${renderEventFeed(
            event,
            currentStep,
            scenarioApplied,
            scenarioView?.event_feed_entries
          )}
        </div>
      </section>

      ${renderExplainabilityPanel(
        event,
        baselineStep.nodes,
        currentStep,
        scenarioApplied,
        scenarioView?.causal_trace
      )}

      ${renderPathSensitivityPanel()}

      <section class="summary-block">
        <h2>Distribution</h2>
        ${renderDistribution(summary.distribution)}
      </section>
    `;
  }

  function calculatePathSensitivityLocal(graph, sourceId, targetId) {
    if (!graph || !graph.nodes || !graph.edges) return null;
    const nodeMap = new Map(graph.nodes.map((n) => [n.id, n]));
    const edgeMap = new Map(graph.edges.map((e) => [`${e.source}->${e.target}`, e]));

    const paths = [];
    function dfs(curr, path) {
      if (path.length > 5) return;
      if (curr === targetId) {
        paths.push([...path]);
        return;
      }
      graph.edges.forEach((e) => {
        if (e.source === curr && !path.includes(e.target)) {
          path.push(e.target);
          dfs(e.target, path);
          path.pop();
        }
      });
    }
    dfs(sourceId, [sourceId]);

    if (!paths.length) {
      return {
        source_node_id: sourceId,
        target_node_id: targetId,
        paths: [],
        dominant_path: null,
        summary_explanation: `No active directed graph path found connecting ${sourceId} to ${targetId}.`
      };
    }

    const pathDetails = paths.map((pathNodes) => {
      let attenuation = 1.0;
      let waveLatency = 0;
      const mults = [];
      const pathEdges = [];

      for (let i = 0; i < pathNodes.length - 1; i++) {
        const key = `${pathNodes[i]}->${pathNodes[i + 1]}`;
        pathEdges.push(key);
        const edge = edgeMap.get(key);
        if (edge) {
          const dirMult = edge.direction === "relief" ? -1.0 : 1.0;
          const eMult = (edge.weight ?? 0.5) * (edge.confidence ?? 1.0) * DEFAULT_PROPAGATION_OPTIONS.sensitivity * dirMult;
          attenuation *= eMult;
          waveLatency += edge.delay ?? 0;
          mults.push({ key, mult: eMult });
        }
      }

      mults.sort((a, b) => Math.abs(a.mult) - Math.abs(b.mult));
      const primaryBottleneck = mults[0]?.key ?? pathNodes[0];
      const primaryAmplifier = mults[mults.length - 1]?.key ?? pathNodes[0];

      const marginalSens = roundScore(attenuation * 1.5);
      const pathLabel = pathNodes.map((id) => nodeMap.get(id)?.label ?? id).join(" -> ");

      return {
        path_nodes: pathNodes,
        path_edges: pathEdges,
        attenuation_factor: roundScore(attenuation),
        marginal_sensitivity: marginalSens,
        wave_latency: waveLatency,
        primary_bottleneck: primaryBottleneck,
        primary_amplifier: primaryAmplifier,
        path_label: pathLabel
      };
    });

    pathDetails.sort((a, b) => Math.abs(b.marginal_sensitivity) - Math.abs(a.marginal_sensitivity));
    const dom = pathDetails[0];

    return {
      source_node_id: sourceId,
      target_node_id: targetId,
      paths: pathDetails,
      dominant_path: dom,
      summary_explanation: `Transmitting stress from ${sourceId} to ${targetId} via ${dom.path_label}. Marginal sensitivity is ${dom.marginal_sensitivity >= 0 ? "+" : ""}${dom.marginal_sensitivity.toFixed(2)} with latency of ${dom.wave_latency} wave(s).`
    };
  }

  function renderPathSensitivityPanel() {
    if (!activeGraph) return "";
    const report = calculatePathSensitivityLocal(activeGraph, pathSensitivitySourceId, pathSensitivityTargetId);
    const dom = report?.dominant_path;

    return `
      <section class="summary-block path-sensitivity-section" aria-label="Path Sensitivity Inspector">
        <h2>Path Sensitivity Inspector</h2>
        <div class="path-sensitivity-controls">
          <label>
            <span>Source</span>
            <select id="sensitivity-source-select">
              ${activeGraph.nodes.map((n) => `<option value="${n.id}" ${n.id === pathSensitivitySourceId ? "selected" : ""}>${n.label}</option>`).join("")}
            </select>
          </label>
          <label>
            <span>Target</span>
            <select id="sensitivity-target-select">
              ${activeGraph.nodes.map((n) => `<option value="${n.id}" ${n.id === pathSensitivityTargetId ? "selected" : ""}>${n.label}</option>`).join("")}
            </select>
          </label>
        </div>
        ${dom ? `
          <p class="trace-note"><strong>${escapeHtml(report.summary_explanation)}</strong></p>
          <div class="sensitivity-metric-grid">
            <div class="sensitivity-metric-card">
              <span>Attenuation Rate</span>
              <strong>${(dom.attenuation_factor * 100).toFixed(1)}%</strong>
            </div>
            <div class="sensitivity-metric-card">
              <span>Marginal Sensitivity</span>
              <strong>${dom.marginal_sensitivity >= 0 ? "+" : ""}${dom.marginal_sensitivity.toFixed(2)}</strong>
            </div>
            <div class="sensitivity-metric-card">
              <span>Wave Latency</span>
              <strong>${dom.wave_latency} wave(s)</strong>
            </div>
          </div>
          <p class="manual-inputs-note">Primary transmission bottleneck: <span class="bottleneck-badge">${escapeHtml(dom.primary_bottleneck)}</span></p>
        ` : `<p class="trace-note">No active directed path connects these nodes.</p>`}
      </section>
    `;
  }

  function renderWorkspaceTabButtons(extraClass) {
    return COCKPIT_WORKSPACES.map(
      (workspace) => `
        <button
          type="button"
          class="${extraClass}${cockpitUiState.activeWorkspace === workspace ? " active" : ""}"
          data-workspace-target="${workspace}"
          data-workspace-tab="${workspace}"
          role="tab"
          aria-selected="${cockpitUiState.activeWorkspace === workspace ? "true" : "false"}"
        >${COCKPIT_WORKSPACE_LABELS[workspace]}</button>
      `
    ).join("");
  }

  function renderRailWorkspaceButtons() {
    return COCKPIT_WORKSPACES.map(
      (workspace) => `
        <button
          type="button"
          class="rail-workspace-button${cockpitUiState.activeWorkspace === workspace ? " active" : ""}"
          data-workspace-target="${workspace}"
          aria-current="${cockpitUiState.activeWorkspace === workspace ? "true" : "false"}"
        >${COCKPIT_WORKSPACE_LABELS[workspace]}</button>
      `
    ).join("");
  }

  function renderTerminalControls(scenarioApplied, stateLabel) {
    const radarChip = formatRadarStatusChip();
    const pluginReport = lastPluginReport || evaluatePluginsLocal();
    const activePluginsCount = pluginReport.active_plugins?.length ?? 0;

    return `
      <div class="terminal-header__controls" aria-label="Terminal controls and research status">
        <p class="terminal-header__context">Private macro stress research view · Ingest → Map → Trace → Export · evidence + uncertainty first · no market-action guidance.</p>
        <div class="terminal-header__status" aria-label="Runtime and scenario state">
          <span
            class="status-chip status-chip--mode runtime-status runtime-status--primary"
            role="status"
            aria-label="Runtime status: ${getRuntimeModeLabel()}"
          ><span class="runtime-status__label">Runtime</span><strong>${getRuntimeModeLabel()}</strong></span>
          ${renderFreshnessStatusChip()}
          <span class="status-chip ${radarChip.className}" id="anomaly-radar-chip" title="${escapeHtml(radarChip.title)}">${escapeHtml(radarChip.label)}</span>
          <span class="status-chip status-chip--plugin" id="plugin-status-chip">🔌 ${activePluginsCount} Plugin${activePluginsCount === 1 ? "" : "s"}</span>
          <span class="status-chip status-chip--desktop" id="desktop-status-chip">🖥️ Desktop Native</span>
          <span class="status-chip status-chip--stress">${stateLabel}</span>
        </div>
        <div class="terminal-header__actions">
          <button class="command-button command-button--primary primary" id="run-scenario" type="button" ${scenarioApplied ? "disabled" : ""}>Run Scenario</button>
          <button class="command-button command-button--quiet" id="reset-baseline" type="button" ${scenarioApplied ? "" : "disabled"}>Reset Baseline</button>
        </div>
      </div>
    `;
  }

  function renderCurrentRunStrip(event, stateLabel, summary, organicMap) {
    const provenance = describeEventProvenance(event);
    return `
      <div class="current-run-strip" aria-label="Current run summary">
        <span>Current event <strong>${escapeHtml(event.label)}</strong></span>
        <span>View state <strong>${stateLabel}</strong></span>
        <span>Provenance <strong class="status-chip status-chip--mode">${escapeHtml(provenance.label)}</strong>${provenance.asOf ? ` <span class="text-tertiary">${escapeHtml(provenance.asOf)}</span>` : ""}</span>
        <span>Average stress <strong>${formatStress(summary.averageStress)}</strong></span>
        <span>Most pressured <strong>${summary.highestStressNode.label}</strong></span>
        <span class="status-chip ${organicMap.materialDownstreamPropagation ? "status-chip--material" : "status-chip--calm"}">${organicMap.materialDownstreamPropagation ? "Material causal paths" : "Calm / low propagation"}</span>
      </div>
    `;
  }

  function describeEventProvenance(event) {
    const list = event?.source_provenance || event?.sourceProvenance || [];
    if (!list.length) {
      return { label: "sample", asOf: null };
    }
    const types = new Set(list.map((item) => item.source_type || item.sourceType || "sample"));
    let label = "sample";
    if (types.has("official") || types.has("market")) label = "live";
    else if (event?.id?.includes("fixture") || event?.origin === "external_signal") label = "fixture";
    if (event?.id === "live-pack-lkg-v0") label = "live";
    if (event?.id === "fixture-pack-v0") label = "fixture";
    const notes = list.map((item) => item.notes || "").join(" ");
    const asOfMatch = notes.match(/as of ([0-9]{4}-[0-9]{2}-[0-9]{2})/i)
      || (event?.summary || "").match(/as of ([0-9]{4}-[0-9]{2}-[0-9]{2})/i);
    return { label, asOf: asOfMatch ? `as of ${asOfMatch[1]}` : null };
  }

  function renderMapWorkspace(baselineGraph, event, stateLabel, currentStep, organicMap, changedSinceSelectedIds) {
    const visibleNodes = currentStep.nodes.filter((node) => isNodeVisibleAtLod(node, currentLodLevel));
    const visibleNodeIds = new Set(visibleNodes.map((n) => n.id));

    return `
      <header class="map-header cockpit-command-bar">
        <div>
          <p class="eyebrow">${stateLabel} Research View</p>
          <h2>${event.summary}</h2>
        </div>
        <div class="lod-control-bar" aria-label="Map detail">
            <button type="button" class="lod-btn${currentLodLevel === 0 ? " active" : ""}" data-lod-level="0">LOD 0: Macro</button>
            <button type="button" class="lod-btn${currentLodLevel === 1 ? " active" : ""}" data-lod-level="1">LOD 1: Sectoral</button>
            <button type="button" class="lod-btn${currentLodLevel === 2 ? " active" : ""}" data-lod-level="2">LOD 2: Full</button>
          </div>
        <div class="mode-chip runtime-status runtime-status--secondary" aria-hidden="true">
          <span class="runtime-status__label">Runtime</span>
          <strong>${getRuntimeModeLabel()}</strong>
        </div>
      </header>
      <section class="graph-canvas organic-stress-map cockpit-map" aria-label="Organic stress map">
          <div class="organic-map-heading">
            <span>Organic Stress Map (${currentLodLevel === 0 ? "Macro" : currentLodLevel === 1 ? "Sectoral" : "Full"})</span>
            <span>${organicMap.materialDownstreamPropagation ? "Material causal paths" : "Calm / low propagation"}</span>
          </div>
          ${renderOrganicRegions(visibleNodes, organicMap)}
          ${renderEdges(baselineGraph, currentStep, organicMap, visibleNodeIds)}
          <div class="node-layer">
            ${visibleNodes.map((node) => renderNodeButton(node, organicMap, changedSinceSelectedIds)).join("")}
          </div>
          <div class="organic-map-legend" aria-label="Organic Stress Map legend">
            <span><i class="legend-root"></i>Root shock</span>
            <span><i class="legend-direct"></i>Direct impact</span>
            <span><i class="legend-downstream"></i>Downstream</span>
            <span><i class="legend-calm"></i>Calm / unaffected</span>
            <span class="organic-map-legend__note">Scores are 0–1 normalized stress exposure, not prices or advice.</span>
          </div>
          <div id="node-hover-popover" role="tooltip"></div>
          <div class="map-tooltip" id="map-tooltip" role="status">Hover or select a stress body or tendril for deterministic trace detail.</div>
      </section>
    `;
  }

  function renderWorkspaceDock(panels) {
    const collapsed = cockpitUiState.workspaceCollapsed;
    return `
      <section class="workspace-dock cockpit-workspace" id="cockpit-workspace" data-workspace-dock ${collapsed ? 'data-collapsed="true"' : ""}>
        <div class="workspace-tabs" role="tablist" aria-label="Research workspace">
          ${renderWorkspaceTabButtons("workspace-tab")}
          <button type="button" class="workspace-collapse-toggle" data-workspace-collapse-toggle aria-expanded="${collapsed ? "false" : "true"}">${collapsed ? "Expand" : "Collapse"}</button>
        </div>
        <div class="workspace-body" ${collapsed ? "hidden" : ""}>
          <section class="workspace-panel" data-workspace="scenario" ${cockpitUiState.activeWorkspace === "scenario" ? "" : "hidden"}>${panels.scenario}</section>
          <section class="workspace-panel" data-workspace="ingest" ${cockpitUiState.activeWorkspace === "ingest" ? "" : "hidden"}>${panels.ingest}</section>
          <section class="workspace-panel" data-workspace="history" ${cockpitUiState.activeWorkspace === "history" ? "" : "hidden"}>${panels.history}</section>
          <section class="workspace-panel" data-workspace="trace" ${cockpitUiState.activeWorkspace === "trace" ? "" : "hidden"}>${panels.trace}</section>
        </div>
      </section>
    `;
  }

  function renderSelectionInspector(telemetryHtml = "") {
    return `
      <aside class="cockpit-inspector selection-inspector" id="selection-inspector" aria-label="Selected node or tendril inspector">
        <section class="inspector-telemetry" aria-label="Current run telemetry">
          ${telemetryHtml}
        </section>
        <section class="inspector-detail" aria-labelledby="inspector-detail-heading">
          <header class="inspector-detail__header">
            <div>
              <p class="eyebrow">Selected item</p>
              <h2 id="inspector-detail-heading">Detail and evidence</h2>
            </div>
            <span>Scroll for full detail</span>
          </header>
          <div id="inspector" tabindex="0" aria-label="Selected item detail; scroll for all metrics and evidence"></div>
        </section>
      </aside>
    `;
  }

  // Terminal header + telemetry rail (mycelium-terminal-ui-bridge-v0.md Phase
  // C start): honest derivations of already-computed run data only -- no
  // fabricated sync/regime/ML numbers. getTelemetryTier reuses the existing
  // 5-band getStressBand() thresholds collapsed to a 3-value calm/elevated/
  // material scale for header and heatmap coloring.
  function getTelemetryTier(stress) {
    const band = getStressBand(stress);
    if (band === "stable" || band === "neutral") return "calm";
    if (band === "elevated") return "elevated";
    return "material";
  }

  let terminalClockStarted = false;
  function startTerminalClock() {
    if (terminalClockStarted) return;
    terminalClockStarted = true;
    const update = () => {
      const el = document.querySelector("#terminal-clock");
      if (el) {
        el.textContent = `${new Date().toISOString().slice(11, 19)} UTC`;
      }
    };
    update();
    // The lightweight DOM harness used by tests/*.test.ts has no timer
    // globals (see the .focus() guard above for the same pattern).
    if (typeof setInterval === "function") {
      setInterval(update, 1000);
    }
  }

  function renderTerminalHeader(summary, organicMap, scenarioApplied, stateLabel) {
    const healthPct = Math.max(0, Math.min(100, Math.round((1 - summary.averageStress) * 100)));
    const tier = getTelemetryTier(summary.averageStress);
    const tierLabel = tier === "calm" ? "Calm" : tier === "elevated" ? "Elevated" : "Material";
    return `
      <header class="terminal-header" aria-label="Terminal header">
        <div class="terminal-header__brand">
          <h1>ECONOMIC MYCELIUM</h1>
          <span>Macro Intelligence Terminal</span>
        </div>
        ${renderTerminalControls(scenarioApplied, stateLabel)}
        <div class="terminal-header__stats">
          <div class="terminal-header__stat">
            <span class="terminal-header__stat-label">System Time (UTC)</span>
            <span class="terminal-header__stat-value" id="terminal-clock">--:--:--</span>
          </div>
          <div class="terminal-header__stat">
            <span class="terminal-header__stat-label">Mycelial Health</span>
            <span class="terminal-header__stat-value ${tier}" title="100 minus the current run's average node stress. Derived from this run only -- not a market or economic forecast.">${healthPct}%</span>
          </div>
          <div class="terminal-header__stat">
            <span class="terminal-header__stat-label">Stress Regime</span>
            <span class="terminal-header__stat-value ${tier}">${tierLabel}</span>
          </div>
          <div class="terminal-header__stat">
            <span class="terminal-header__stat-label">Signal Mode</span>
            <span class="terminal-header__stat-value">Deterministic</span>
          </div>
        </div>
      </header>
    `;
  }

  function renderTelemetryRail(currentNodes, scenarioView, summary, organicMap) {
    const clusters = computeClusterExposure(currentNodes, scenarioView?.stress_summary?.clusters).slice(0, 8);
    const spiTier = getTelemetryTier(summary.averageStress);
    const spiScore = Math.round(summary.averageStress * 100);
    return `
      <div class="telemetry-rail" aria-label="Telemetry rail">
        <section class="telemetry-rail__section" aria-labelledby="telemetry-spi-heading">
          <h2 id="telemetry-spi-heading">Stress Propagation Index</h2>
          <div class="telemetry-spi">
            <span class="telemetry-spi__value ${spiTier}">${spiScore}</span>
            <span class="telemetry-spi__scale">/ 100 &middot; ${organicMap.materialDownstreamPropagation ? "Material causal paths active" : "Calm / low propagation"}</span>
          </div>
          <p class="telemetry-spi__note">Derived from this run's average stress across ${currentNodes.length} graph nodes. Not a market signal.</p>
        </section>
        <section class="telemetry-rail__section" aria-labelledby="sector-exposure-heading">
          <h2 id="sector-exposure-heading">Sector Exposure</h2>
          <div class="telemetry-heatmap">
            ${clusters
              .map(
                (cluster) => {
                  const clusterLabel = escapeHtml(titleCase(cluster.cluster));
                  const clusterSummary = `${clusterLabel}: ${formatStress(cluster.averageStress)} average stress across ${cluster.count} node${cluster.count === 1 ? "" : "s"}`;
                  return `
                    <div
                      class="telemetry-heatmap__cell ${getTelemetryTier(cluster.averageStress)}"
                      tabindex="0"
                      role="group"
                      aria-label="${clusterSummary}"
                      title="${clusterSummary}"
                    >
                      <span>${clusterLabel}</span>
                      <span>${formatStress(cluster.averageStress)}</span>
                    </div>
                  `;
                }
              )
              .join("")}
          </div>
          <p class="telemetry-spi__note">Relative stress exposure per cluster in this run &middot; not investment guidance.</p>
        </section>
        ${renderSpectralTelemetrySection()}
        ${renderPackTelemetrySection()}
      </div>
    `;
  }

  function renderSpectralTelemetrySection() {
    const spec = lastSpectralReport;
    const regimeText = spec ? titleCase(String(spec.regime || "").replace(/_/g, " ")) : "Offline / Local V2";
    const rhoJ = spec ? spec.jacobian_spectral_radius.toFixed(3) : "—";
    const rhoB = spec ? spec.ihara_nonbacktracking_radius.toFixed(3) : "—";
    const kernelText = spec?.backend_engine || (window.EconomicMyceliumDynamicsV2 ? "Local JS V2 Mirror" : "Local Fallback");
    const topCycle = spec?.top_cycle_edges?.[0]
      ? `${spec.top_cycle_edges[0].source} -> ${spec.top_cycle_edges[0].target}`
      : "No active multi-node cycle";
    return `
        <section class="telemetry-rail__section" aria-labelledby="spectral-criticality-heading">
          <h2 id="spectral-criticality-heading">Spectral Criticality &amp; Cycles</h2>
          <div class="telemetry-pack">
            <div class="telemetry-pack__row">
              <span>Jacobian &rho;(J)</span>
              <span>${escapeHtml(rhoJ)} &middot; ${escapeHtml(regimeText)}</span>
            </div>
            <div class="telemetry-pack__row">
              <span>Ihara Non-Backtracking &rho;(B)</span>
              <span>${escapeHtml(rhoB)}</span>
            </div>
            <div class="telemetry-pack__row">
              <span>Top Feedback Edge</span>
              <span>${escapeHtml(topCycle)}</span>
            </div>
          </div>
          <p class="telemetry-spi__note">Kernel: ${escapeHtml(kernelText)} &middot; Network stability diagnostic, not a market forecast.</p>
        </section>
    `;
  }

  function renderPackTelemetrySection() {
    const report = lastFreshnessReport || evaluateFreshnessLocal();
    const groups = summarizePackByProvider(report);
    const packLine = lastPackRefreshReport
      ? `Last refresh: ${lastPackRefreshReport.fetched_count} fetched · ${lastPackRefreshReport.failed_count} failed · ${lastPackRefreshReport.skipped_count} skipped.`
      : "No pack refresh in this session yet.";
    return `
        <section class="telemetry-rail__section" aria-labelledby="pack-status-heading">
          <h2 id="pack-status-heading">Registered Pack</h2>
          <div class="telemetry-pack">
            ${groups
              .map((group) => {
                const summary = `${group.provider}: ${group.fresh}/${group.total} fresh, ${group.unobserved} unobserved, ${group.warning} pending, ${group.critical} stale`;
                return `
                  <div class="telemetry-pack__row" role="group" aria-label="${escapeHtml(summary)}" title="${escapeHtml(summary)}">
                    <span>${escapeHtml(group.provider)}</span>
                    <span>${group.fresh}/${group.total} fresh</span>
                  </div>
                `;
              })
              .join("")}
          </div>
          <p class="telemetry-spi__note">${escapeHtml(packLine)} Observation SLA only &middot; not capital flows or market action.</p>
        </section>
    `;
  }

  function bindCommandRail() {
    bindScenarioControls();
  }

  // Research Cockpit V0 fix (Fable audit, PR #8): every cockpit-navigation
  // re-render below goes through this one path, which (1) pulls in-progress
  // draft input back into state first so it survives the rebuild, (2)
  // performs the presentation-only re-render, then (3) restores keyboard
  // focus to the control equivalent to the one just activated -- otherwise
  // focus silently fell back to <body> on every tab/accordion click.
  function rerenderCockpitNavigation(refocusSelector) {
    syncFormDraftsFromDom();
    if (!lastRenderArgs) return;
    renderShell(...lastRenderArgs, false);
    // Optional chaining only guards a missing element, not a missing method;
    // the lightweight DOM harness used by tests/*.test.ts has no .focus(),
    // so guard the method itself too.
    const target = refocusSelector ? document.querySelector(refocusSelector) : null;
    if (target && typeof target.focus === "function") {
      target.focus();
    }
  }

  function bindWorkspaceDock() {
    document.querySelectorAll("[data-workspace-target]").forEach((button) => {
      button.addEventListener("click", () => {
        const target = button.dataset.workspaceTarget;
        if (!COCKPIT_WORKSPACES.includes(target)) return;
        cockpitUiState.activeWorkspace = target;
        // Selecting a workspace should always bring it into view, even if
        // the dock was left collapsed from a prior session action.
        cockpitUiState.workspaceCollapsed = false;
        // classList isn't present on the lightweight DOM harness used by
        // tests/*.test.ts, only on a real element -- fall back to the
        // dock's tab selector, which always exists once rendered.
        const ownClass = button.classList?.contains("rail-workspace-button")
          ? "rail-workspace-button"
          : "workspace-tab";
        rerenderCockpitNavigation(`.${ownClass}[data-workspace-target="${target}"]`);
      });
    });

    document.querySelector("[data-workspace-collapse-toggle]")?.addEventListener("click", () => {
      cockpitUiState.workspaceCollapsed = !cockpitUiState.workspaceCollapsed;
      rerenderCockpitNavigation("[data-workspace-collapse-toggle]");
    });

    document.querySelectorAll("[data-ingest-tab]").forEach((button) => {
      button.addEventListener("click", () => {
        const tab = button.dataset.ingestTab;
        cockpitUiState.ingestTab = tab;
        rerenderCockpitNavigation(`[data-ingest-tab="${tab}"]`);
      });
    });

    document.querySelectorAll("[data-accordion-toggle]").forEach((button) => {
      button.addEventListener("click", () => {
        const id = button.dataset.accordionToggle;
        cockpitUiState.scenarioAccordion = cockpitUiState.scenarioAccordion === id ? null : id;
        rerenderCockpitNavigation(`[data-accordion-toggle="${id}"]`);
      });
    });
  }

  function renderShell(
    baselineGraph,
    event,
    baselineStep,
    currentStep,
    scenarioApplied,
    scenarioView = null,
    propagationOptions = DEFAULT_PROPAGATION_OPTIONS,
    shouldRecordRun = true
  ) {
    lastRenderArgs = [
      baselineGraph,
      event,
      baselineStep,
      currentStep,
      scenarioApplied,
      scenarioView,
      propagationOptions
    ];
    const summary = getRenderableSummary(currentStep.nodes, scenarioView);
    const stateLabel = scenarioApplied ? "Scenario applied" : "Baseline";
    const organicMap = buildOrganicStressMapModel(
      baselineGraph,
      baselineStep.nodes,
      currentStep,
      event,
      scenarioApplied,
      scenarioView?.causal_trace
    );

    const historyEntryDraft = buildRunHistoryEntry(
      event,
      baselineStep,
      currentStep,
      scenarioApplied,
      scenarioView,
      organicMap,
      summary,
      baselineGraph.edges,
      propagationOptions
    );
    const currentRun = shouldRecordRun
      ? recordRunHistory(historyEntryDraft)
      : { ...(runHistory[0] ?? {}), ...historyEntryDraft };

    const baselineRun =
      baselineRunSnapshot && baselineRunSnapshot.runId !== currentRun.runId
        ? baselineRunSnapshot
        : null;
    const previousRun =
      runHistory.find((run) => run.runId !== currentRun.runId) ?? null;
    const selectedRun = selectedHistoryRunId
      ? runHistory.find((run) => run.runId === selectedHistoryRunId) ?? null
      : null;

    const comparisons = {
      vsBaseline: baselineRun ? buildRunComparison(currentRun, baselineRun) : null,
      vsPrevious: previousRun ? buildRunComparison(currentRun, previousRun) : null,
      vsSelected:
        selectedRun && selectedRun.runId !== currentRun.runId
          ? buildRunComparison(currentRun, selectedRun)
          : null,
      selectedVsBaseline:
        selectedRun && baselineRun && selectedRun.runId !== baselineRun.runId
          ? buildRunComparison(selectedRun, baselineRun)
          : null
    };

    const changedSinceSelectedIds = selectedRun
      ? new Set(
          currentStep.nodes
            .filter(
              (node) =>
                Math.abs(
                  node.stress - (selectedRun.nodeStress?.[node.id] ?? node.stress)
                ) >= NODE_CHANGED_SINCE_THRESHOLD
            )
            .map((node) => node.id)
        )
      : new Set();

    const workspacePanels = {
      scenario: renderScenarioWorkspace(scenarioApplied),
      ingest: renderIngestWorkspace(),
      history: renderHistoryWorkspace(currentRun, comparisons),
      trace: renderTraceWorkspace(event, baselineStep, currentStep, scenarioApplied, scenarioView, summary)
    };

    app.innerHTML = `
      ${renderTerminalHeader(summary, organicMap, scenarioApplied, stateLabel)}
      ${renderWorkspaceDock(workspacePanels)}
      <div class="cockpit-center">
        ${renderMapWorkspace(baselineGraph, event, stateLabel, currentStep, organicMap, changedSinceSelectedIds)}
        ${renderCurrentRunStrip(event, stateLabel, summary, organicMap)}
      </div>
      ${renderSelectionInspector(renderTelemetryRail(currentStep.nodes, scenarioView, summary, organicMap))}
    `;

    startTerminalClock();
    bindCommandRail();
    bindWorkspaceDock();
    bindRunHistoryControls();
    bindLodControls();
    bindHoverPopover(currentStep.nodes, organicMap);

    bindNodeSelection(
      baselineStep.nodes,
      currentStep.nodes,
      currentStep.edgeImpacts,
      event,
      scenarioApplied,
      scenarioView,
      organicMap
    );
    renderInspector(
      baselineStep.nodes,
      currentStep.nodes,
      currentStep.edgeImpacts,
      event,
      scenarioApplied,
      scenarioView,
      organicMap
    );
  }

  function bindLodControls() {
    document.querySelectorAll("[data-lod-level]").forEach((button) => {
      button.addEventListener("click", () => {
        const nextLodLevel = Number(button.dataset.lodLevel);
        if (![0, 1, 2].includes(nextLodLevel) || nextLodLevel === currentLodLevel) return;
        currentLodLevel = nextLodLevel;
        rerenderCockpitNavigation(`[data-lod-level="${nextLodLevel}"]`);
      });
    });
  }

  function bindHoverPopover(nodes, organicMap) {
    const popover = document.querySelector("#node-hover-popover");
    if (!popover) return;

    document.querySelectorAll(".node-button").forEach((btn) => {
      const nodeId = btn.dataset.nodeId;
      if (!nodeId) return;

      btn.addEventListener("mouseenter", () => {
        const node = nodes.find((n) => n.id === nodeId);
        if (!node) return;

        const mapNode = organicMap?.nodes?.get(nodeId);
        const roleLabel = mapNode ? titleCase(mapNode.role) : "Node";
        const stressBand = getStressBand(node.stress);

        popover.innerHTML = `
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
            <strong style="color:#ffffff; font-size:0.85rem;">${escapeHtml(node.label || node.id)}</strong>
            <span class="distress-badge ${getStressBandClass(stressBand)}">${escapeHtml(stressBand)}</span>
          </div>
          <p class="manual-inputs-note" style="margin:2px 0 4px 0;">Cluster: <strong>${escapeHtml(node.cluster || "macro")}</strong> &middot; Role: ${escapeHtml(roleLabel)}</p>
          <div style="font-size:0.8rem; color:#cbd5e1;">Stress Score: <strong style="color:#ffffff;">${formatStress(node.stress)}</strong></div>
          ${node.description ? `<p class="manual-inputs-note" style="margin-top:4px; font-size:0.72rem;">${escapeHtml(node.description)}</p>` : ""}
        `;

        const rect = btn.getBoundingClientRect();
        const containerRect = document.querySelector(".cockpit-map")?.getBoundingClientRect() || { left: 0, top: 0 };
        popover.style.left = `${Math.max(10, rect.left - containerRect.left + rect.width / 2 - 120)}px`;
        popover.style.top = `${Math.max(10, rect.top - containerRect.top - 80)}px`;
        popover.classList.add("visible");
      });

      btn.addEventListener("mouseleave", () => {
        popover.classList.remove("visible");
      });
    });
  }

  function getStressBandClass(band) {
    if (band === "extreme" || band === "high") return "fragility-distress";
    if (band === "elevated") return "fragility-elevated";
    return "fragility-safe";
  }

  function getRuntimeModeLabel() {
    return activeRuntimeMode === BACKEND_MODE
      ? "Backend mode"
      : "Local fallback mode";
  }

  function renderScenarioPresetControl(scenarioApplied) {
    return `
      <div class="scenario-preset" aria-label="Scenario preset">
        <label>
          <span>Scenario preset</span>
          <select id="scenario-preset" ${scenarioApplied ? "disabled" : ""}>
            ${SCENARIO_PRESETS.map(
              (preset) => `<option value="${preset.id}" ${preset.id === selectedEventId ? "selected" : ""}>${preset.label}</option>`
            ).join("")}
          </select>
        </label>
        <p class="manual-inputs-note">Manual inputs below override the selected preset when any are nonzero.</p>
      </div>
    `;
  }

  function renderScenarioLaboratory(scenarioApplied) {
    const scenarios = window.EconomicMyceliumScenarioLibrary?.scenarios ?? [];
    const loaded = getLoadedLibraryScenario();
    if (!scenarios.length) return "";
    return `
      <div class="scenario-laboratory" aria-label="Scenario Laboratory">
        <p class="manual-inputs-title">Scenario Laboratory <span>deterministic test scenarios</span></p>
        <label><span>Scenario library</span><select id="scenario-library-select" ${scenarioApplied ? "disabled" : ""}>${scenarios.map((scenario) => `<option value="${escapeHtml(scenario.id)}" ${scenario.id === loadedLibraryScenarioId ? "selected" : ""}>${escapeHtml(scenario.name)}</option>`).join("")}</select></label>
        <button class="command-button" id="load-library-scenario" type="button" ${scenarioApplied ? "disabled" : ""}>Load Scenario</button>
        ${loaded ? `<p class="trace-note"><strong>${escapeHtml(loaded.name)}</strong> · ${escapeHtml(loaded.category)} · ${escapeHtml(loaded.description)}</p><div class="trace-counts">${loaded.tags.map((tag) => `<span>${escapeHtml(tag)}</span>`).join("")}</div><p class="manual-inputs-note">Loaded library inputs override the manual fields. Run History and reports preserve this scenario identity.</p>` : `<p class="manual-inputs-note">Load a predefined deterministic test scenario. These are not predictions.</p>`}
      </div>
    `;
  }

  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function renderEventInputControl() {
    return `
      <div class="event-input" aria-label="Manual event ingestion">
        <label for="event-text-input">Describe an event</label>
        <textarea id="event-text-input" rows="2" placeholder="e.g. Port strike hits West Coast shipping.">${escapeHtml(eventInputText)}</textarea>
        <button class="command-button" id="map-run-event" type="button">Map &amp; Run Event</button>
        <p class="manual-inputs-note">Deterministic keyword mapping only. Not live news, not AI analysis, not investment guidance.</p>
      </div>
    `;
  }

  function renderEventMappingPanel() {
    if (!lastEventMapping) {
      return "";
    }

    const mapping = lastEventMapping;
    const mappedShocks = MANUAL_INPUT_DEFINITIONS.filter(([name]) => mapping.mapped_inputs[name] > 0).map(
      ([name, label]) => `<span>${label}: ${formatStress(mapping.mapped_inputs[name])}</span>`
    );

    return `
      <section class="summary-block event-mapping-panel" aria-label="Event mapping">
        <h2>Event Mapping</h2>
        <p class="trace-note">${escapeHtml(mapping.interpreted_event)}</p>
        <div class="trace-counts">
          <span>Confidence ${formatStress(mapping.mapping_confidence)}</span>
          ${mapping.suggested_preset_id ? `<span>Preset suggestion: ${escapeHtml(mapping.suggested_preset_id)}</span>` : ""}
        </div>
        ${mappedShocks.length ? `<div class="event-mapping-shocks">${mappedShocks.join("")}</div>` : ""}
        ${
          mapping.mapping_reasons.length
            ? `<ul class="event-mapping-reasons">${mapping.mapping_reasons.map((reason) => `<li>${escapeHtml(reason)}</li>`).join("")}</ul>`
            : ""
        }
        ${
          !mapping.matched
            ? `<p class="trace-note">${escapeHtml(UNKNOWN_EVENT_NOTICE)}${mapping.unsupported_terms.length ? ` Unsupported terms: ${mapping.unsupported_terms.map(escapeHtml).join(", ")}.` : ""}</p>`
            : ""
        }
      </section>
    `;
  }

  function renderExternalSignalControl() {
    const liveAvailable = activeRuntimeMode === BACKEND_MODE;
    return `
      <div class="external-signal-input" aria-label="Load external signal">
        <p class="manual-inputs-title">External Signal <span>static fixtures + optional live FRED fetch</span></p>
        <label>
          <span>Fixture signal</span>
          <select id="fixture-signal-select">
            ${LOCAL_EXTERNAL_SIGNALS.map(
              (signal, index) =>
                `<option value="${index}" ${index === selectedFixtureSignalIndex ? "selected" : ""}>${escapeHtml(signal.series_id)} (${escapeHtml(signal.source)}, ${escapeHtml(signal.as_of_date)})</option>`
            ).join("")}
          </select>
        </label>
        <button class="command-button" id="load-fixture-signal" type="button">Load Fixture Signal</button>
        <label>
          <span>Live series_id</span>
          <input id="live-series-id-input" type="text" value="${escapeHtml(liveSeriesIdInput)}" ${liveAvailable ? "" : "disabled"} />
        </label>
        <button class="command-button" id="fetch-live-signal" type="button" ${liveAvailable ? "" : "disabled"}>Fetch Live (FRED)</button>
        <p class="manual-inputs-note">
          ${
            liveAvailable
              ? "Live fetch requires the local backend to have FRED_API_KEY set; it returns a calm message otherwise. No key is ever sent to or stored in the browser."
              : "Live fetch requires the local backend running with FRED_API_KEY set. Not available in local fallback mode — the static fixture signals above still work fully offline."
          }
        </p>
        ${lastSignalFetchError ? `<p class="trace-note signal-fetch-error">${escapeHtml(lastSignalFetchError)}</p>` : ""}
      </div>
    `;
  }

  function renderExternalSignalResultPanel() {
    if (!lastSignalResult) {
      return "";
    }

    const normalization = lastSignalResult;
    const shocks = normalization.event.shocks ?? [];

    return `
      <section class="summary-block event-mapping-panel" aria-label="External signal result">
        <h2>External Signal Result</h2>
        <div class="trace-counts">
          <span>${lastSignalIsLive ? "Live FRED reading" : "Static fixture"}</span>
        </div>
        <p class="trace-note">${escapeHtml(normalization.interpreted_signal)}</p>
        <div class="trace-counts">
          <span>Confidence ${formatStress(normalization.normalization_confidence)}</span>
        </div>
        ${
          shocks.length
            ? `<div class="event-mapping-shocks">${shocks
                .map((shock) => `<span>${escapeHtml(shock.nodeId)}: ${formatStress(shock.shock)}</span>`)
                .join("")}</div>`
            : ""
        }
        ${
          !normalization.matched
            ? `<p class="trace-note">${escapeHtml(UNMAPPED_SIGNAL_NOTICE)} (series_id: ${escapeHtml(normalization.unmapped_series_id ?? "")})</p>`
            : ""
        }
      </section>
    `;
  }

  const KEYWORD_NODE_MAP_LOCAL = [
    { keywords: ["rate", "rates", "fed", "fomc", "yield", "tightening", "hike", "interest"], nodeId: "rates", label: "Rates", baseMag: 0.60, sentiment: "HAWKISH" },
    { keywords: ["inflation", "cpi", "ppi", "price index", "cost of living"], nodeId: "inflation", label: "Inflation", baseMag: 0.55, sentiment: "HAWKISH" },
    { keywords: ["credit", "spread", "default", "yield curve", "banking", "deposit"], nodeId: "credit", label: "Credit", baseMag: 0.50, sentiment: "RISK_OFF" },
    { keywords: ["oil", "gas", "energy", "petroleum", "crude", "opec"], nodeId: "energy", label: "Energy", baseMag: 0.65, sentiment: "SUPPLY_CRUNCH" },
    { keywords: ["port", "strike", "shipping", "freight", "suez", "panama", "container"], nodeId: "freight_container_index", label: "Freight Container Index", baseMag: 0.70, sentiment: "SUPPLY_CRUNCH" },
    { keywords: ["housing", "home", "mortgage", "construction", "real estate", "reit"], nodeId: "housing", label: "Housing", baseMag: 0.45, sentiment: "RISK_OFF" },
    { keywords: ["chip", "semiconductor", "wafer", "fab", "foundry", "supply chain"], nodeId: "semiconductor_supply_chain", label: "Semiconductor Supply Chain", baseMag: 0.75, sentiment: "SUPPLY_CRUNCH" },
    { keywords: ["job", "labor", "unemployment", "wage", "payroll"], nodeId: "labor", label: "Labor", baseMag: 0.40, sentiment: "NEUTRAL" },
    { keywords: ["war", "conflict", "sanction", "geopolitical", "risk off", "vix"], nodeId: "market_sentiment", label: "Market Sentiment", baseMag: 0.65, sentiment: "RISK_OFF" }
  ];

  function synthesizeNewsLocal(text, strategy = "general_macro") {
    const textLower = String(text || "").toLowerCase();
    const words = new Set(textLower.replace(/[,.]/g, " ").split(/\s+/));

    const shocks = [];
    let sentiment = "NEUTRAL";
    const entities = [];

    KEYWORD_NODE_MAP_LOCAL.forEach((rule) => {
      const hits = rule.keywords.filter((kw) => words.has(kw));
      if (hits.length) {
        shocks.push({
          node_id: rule.nodeId,
          node_label: rule.label,
          shock_magnitude: rule.baseMag,
          wave_delay: shocks.length === 0 ? 0 : 1,
          duration: 2,
          reasoning: `Matched macro key terms: [${hits.join(", ")}]`
        });
        entities.push(...hits);
        sentiment = rule.sentiment;
      }
    });

    if (!shocks.length) {
      shocks.push({
        node_id: "market_sentiment",
        node_label: "Market Sentiment",
        shock_magnitude: 0.30,
        wave_delay: 0,
        duration: 2,
        reasoning: "General macro baseline shock"
      });
    }

    const confidence = Math.min(0.90, 0.40 + 0.15 * shocks.length);
    const strategyName = titleCase(strategy.replace(/_/g, " "));

    return {
      headline: `Synthesized ${strategyName}`,
      summary: `Parsed text with ${shocks.length} shock vector(s) identified across graph nodes.`,
      overall_sentiment: sentiment,
      confidence,
      extracted_shocks: shocks,
      extracted_entities: [...new Set(entities)],
      is_local_llm: false,
      boundary_notice: "Private research tool; LLM extractions are stylized interpretations and do not constitute investment advice."
    };
  }

  function renderLlmSynthesizerControl() {
    const isLive = activeRuntimeMode === BACKEND_MODE;
    return `
      <div class="news-synthesizer-input" aria-label="Local LLM News Synthesizer">
        <p class="manual-inputs-title">LLM News Synthesizer <span>100% offline local AI or fallback</span></p>
        <label for="news-text-input">Raw Macro News / Speech / Report Text</label>
        <textarea id="news-text-input" rows="4" placeholder="Paste unstructured news, FOMC statement, or earnings call transcript here...">${escapeHtml(newsSynthesizerText)}</textarea>

        <div class="news-synthesizer-controls" style="margin-top: 8px;">
          <label>
            <span>Prompt Strategy</span>
            <select id="news-prompt-strategy">
              <option value="general_macro" ${newsPromptStrategy === "general_macro" ? "selected" : ""}>General Macro Report</option>
              <option value="fomc_statement" ${newsPromptStrategy === "fomc_statement" ? "selected" : ""}>FOMC Central Bank Statement</option>
              <option value="earnings_call" ${newsPromptStrategy === "earnings_call" ? "selected" : ""}>Corporate Earnings Call</option>
              <option value="geopolitical_news" ${newsPromptStrategy === "geopolitical_news" ? "selected" : ""}>Geopolitical News</option>
              <option value="supply_chain_report" ${newsPromptStrategy === "supply_chain_report" ? "selected" : ""}>Supply Chain / Freight Report</option>
            </select>
          </label>
          <button class="command-button command-button--primary" id="synthesize-news-btn" type="button" ${isSynthesizingNews ? "disabled" : ""} style="margin-top: 6px;">
            ${isSynthesizingNews ? "Synthesizing..." : "Synthesize Macro Text"}
          </button>
        </div>
        <p class="manual-inputs-note">
          ${isLive ? "Uses local Ollama endpoint (http://localhost:11434) if active, or falls back to local deterministic keyword extraction rules." : "Local fallback mode: runs deterministic NLP keyword extraction across all 42 macro, sector, and shipping nodes."}
        </p>
      </div>
    `;
  }

  function renderLlmSynthesizerResultPanel() {
    if (!lastNewsSynthesis) return "";
    const syn = lastNewsSynthesis;
    const shocks = syn.extracted_shocks ?? [];
    const sentimentClass = syn.overall_sentiment === "HAWKISH" || syn.overall_sentiment === "RISK_OFF" || syn.overall_sentiment === "SUPPLY_CRUNCH" ? "fragility-distress" : "fragility-safe";

    return `
      <section class="summary-block news-synthesis-result-panel" aria-label="News synthesis results" style="margin-top: 10px;">
        <div class="fragility-score-header">
          <div>
            <h2>${escapeHtml(syn.headline)}</h2>
            <span class="trace-note">${syn.is_local_llm ? "🤖 Local LLM Engine" : "⚡ Local Fallback Engine"}</span>
          </div>
          <span class="distress-badge ${sentimentClass}">${escapeHtml(syn.overall_sentiment)}</span>
        </div>
        <p class="node-description">${escapeHtml(syn.summary)}</p>

        <div class="trace-counts" style="margin-top: 8px;">
          <span>Confidence ${formatStress(syn.confidence)}</span>
          <span>${shocks.length} shock vector(s)</span>
        </div>

        ${shocks.length ? `
          <div class="event-mapping-shocks" style="margin-top: 10px;">
            ${shocks.map((s) => `
              <div class="synthesized-shock-chip" style="margin-bottom: 6px; padding: 6px; border: 1px solid rgba(255,255,255,0.1); border-radius: 4px;">
                <strong>${escapeHtml(s.node_label)} (${escapeHtml(s.node_id)})</strong>: +${formatStress(s.shock_magnitude)} (Wave ${s.wave_delay}, Dur ${s.duration}w)
                <p class="manual-inputs-note">${escapeHtml(s.reasoning)}</p>
              </div>
            `).join("")}
          </div>
          <button class="command-button" id="apply-synthesized-shocks" type="button" style="margin-top: 10px;">Apply Synthesized Shock Matrix</button>
        ` : ""}
      </section>
    `;
  }

  const REGIONAL_NODES_LOCAL = {
    reg_us: { id: "reg_us", name: "United States", currency_code: "USD", base_sovereign_yield_bps: 420.0, fx_peg_type: "FLOATING", trade_openness_pct: 27.5, lambda_fx: 0.0, beta_sentiment: 0.2, gamma_spread: 2.0, theta_export: 1.5 },
    reg_eu: { id: "reg_eu", name: "Eurozone", currency_code: "EUR", base_sovereign_yield_bps: 240.0, fx_peg_type: "FLOATING", trade_openness_pct: 52.0, lambda_fx: 0.8, beta_sentiment: 0.5, gamma_spread: 4.5, theta_export: 2.5 },
    reg_cn: { id: "reg_cn", name: "China", currency_code: "CNY", base_sovereign_yield_bps: 220.0, fx_peg_type: "MANAGED_FLOAT", trade_openness_pct: 38.0, lambda_fx: 0.4, beta_sentiment: 0.6, gamma_spread: 3.0, theta_export: 3.5 },
    reg_jp: { id: "reg_jp", name: "Japan", currency_code: "JPY", base_sovereign_yield_bps: 110.0, fx_peg_type: "FLOATING", trade_openness_pct: 31.0, lambda_fx: 1.2, beta_sentiment: 0.4, gamma_spread: 2.5, theta_export: 2.0 },
    reg_uk: { id: "reg_uk", name: "United Kingdom", currency_code: "GBP", base_sovereign_yield_bps: 410.0, fx_peg_type: "FLOATING", trade_openness_pct: 64.0, lambda_fx: 0.9, beta_sentiment: 0.5, gamma_spread: 5.0, theta_export: 2.8 },
    reg_em: { id: "reg_em", name: "Emerging Markets", currency_code: "EMFX", base_sovereign_yield_bps: 680.0, fx_peg_type: "MANAGED_FLOAT", trade_openness_pct: 58.0, lambda_fx: 1.8, beta_sentiment: 0.9, gamma_spread: 8.5, theta_export: 4.2 }
  };

  const TRADE_SPILLOVER_MATRIX_LOCAL = {
    reg_us: { reg_eu: 0.18, reg_cn: 0.22, reg_jp: 0.12, reg_uk: 0.08, reg_em: 0.25 },
    reg_eu: { reg_us: 0.22, reg_cn: 0.25, reg_jp: 0.08, reg_uk: 0.15, reg_em: 0.20 },
    reg_cn: { reg_us: 0.28, reg_eu: 0.24, reg_jp: 0.14, reg_uk: 0.06, reg_em: 0.22 },
    reg_jp: { reg_us: 0.26, reg_eu: 0.14, reg_cn: 0.28, reg_uk: 0.04, reg_em: 0.20 },
    reg_uk: { reg_us: 0.20, reg_eu: 0.42, reg_cn: 0.10, reg_jp: 0.05, reg_em: 0.15 },
    reg_em: { reg_us: 0.32, reg_eu: 0.22, reg_cn: 0.28, reg_jp: 0.10, reg_uk: 0.05 }
  };

  function simulateRegionalContagionLocal(req = null, activeStress = 0.0) {
    const usRateShock = Math.max(req?.us_rate_shock_bps ?? 0, activeStress * 300.0);
    const tradeShock = Math.max(req?.global_trade_shock_pct ?? 0, activeStress * 40.0);
    const sentiment = Math.max(req?.risk_off_sentiment ?? 0, activeStress);

    const metricsMap = {};
    const stressScores = [];

    Object.entries(REGIONAL_NODES_LOCAL).forEach(([regId, info]) => {
      const openness = info.trade_openness_pct;
      const tradeSpilloverSum = Object.keys(REGIONAL_NODES_LOCAL)
        .filter((id) => id !== regId)
        .reduce((sum, otherId) => sum + (TRADE_SPILLOVER_MATRIX_LOCAL[otherId]?.[regId] ?? 0.0), 0.0);

      const tradeContraction = Math.min(100.0, roundScore(tradeShock * (openness / 50.0) + tradeSpilloverSum * sentiment * 25.0));
      const fxVol = Math.min(50.0, roundScore(info.lambda_fx * (usRateShock / 100.0) + info.beta_sentiment * sentiment * 15.0 + tradeContraction * 0.15));
      const spreadWidening = Math.min(2000.0, roundScore(info.gamma_spread * fxVol * 12.0 + info.theta_export * tradeContraction * 8.0 + sentiment * 150.0));
      const totalSpread = roundScore(info.base_sovereign_yield_bps + spreadWidening);

      const rawScore = 0.40 * (tradeContraction / 50.0) + 0.35 * (spreadWidening / 500.0) + 0.25 * (fxVol / 25.0);
      const score = roundScore(Math.max(0.0, Math.min(1.0, rawScore)));
      stressScores.push(score);

      let riskLevel = "CALM";
      if (score >= 0.75) riskLevel = "SOVEREIGN_CRISIS";
      else if (score >= 0.50) riskLevel = "HIGH_CONTAGION";
      else if (score >= 0.25) riskLevel = "MODERATE_SPILLOVER";

      metricsMap[regId] = {
        region_id: regId,
        region_name: info.name,
        sovereign_spread_bps: totalSpread,
        fx_volatility_pct: fxVol,
        trade_contraction_pct: tradeContraction,
        contagion_stress_score: score,
        risk_level: riskLevel
      };
    });

    const csi = stressScores.length ? roundScore(stressScores.reduce((a, b) => a + b, 0) / stressScores.length) : 0.0;
    const sorted = Object.keys(metricsMap).sort((a, b) => metricsMap[b].contagion_stress_score - metricsMap[a].contagion_stress_score);
    const topVulnerable = sorted.filter((r) => metricsMap[r].contagion_stress_score > 0.3).slice(0, 3);

    return {
      scenario_id: "v3.3-regional-contagion-sim",
      contagion_spillover_index: csi,
      regional_metrics: metricsMap,
      top_vulnerable_regions: topVulnerable.length ? topVulnerable : [sorted[0]],
      trade_spillover_matrix: TRADE_SPILLOVER_MATRIX_LOCAL,
      boundary_notice: "Private research view; cross-border simulations are stylized models for macro research and do not constitute investment or financial advice."
    };
  }

  function renderRegionalContagionControl() {
    return `
      <div class="regional-contagion-input" aria-label="Regional Contagion Simulator">
        <p class="manual-inputs-title">Regional Contagion Simulator <span>Cross-border sovereign &amp; trade spillover</span></p>
        <div class="regional-contagion-controls" style="margin-top: 8px;">
          <label>
            <span>US Rate Shock (bps)</span>
            <input id="contagion-us-rate-input" type="number" min="-500" max="1000" step="25" value="${regionalSimRequest.us_rate_shock_bps}" />
          </label>
          <label>
            <span>Global Trade Shock (%)</span>
            <input id="contagion-trade-shock-input" type="number" min="0" max="100" step="5" value="${regionalSimRequest.global_trade_shock_pct}" />
          </label>
          <label>
            <span>Risk-off Sentiment (0..1)</span>
            <input id="contagion-sentiment-input" type="number" min="0" max="1" step="0.05" value="${regionalSimRequest.risk_off_sentiment}" />
          </label>
          <button class="command-button command-button--primary" id="simulate-contagion-btn" type="button" ${isSimulatingRegional ? "disabled" : ""} style="margin-top: 6px;">
            ${isSimulatingRegional ? "Simulating..." : "Simulate Regional Contagion"}
          </button>
        </div>
        <p class="manual-inputs-note">Models spillover across sovereign debt yields, FX exchange volatility, and bilateral trade flows.</p>
      </div>
    `;
  }

  function renderRegionalContagionResultPanel() {
    if (!lastRegionalReport) return "";
    const rep = lastRegionalReport;
    const metrics = rep.regional_metrics || {};
    const regKeys = Object.keys(metrics);

    const getRiskClass = (level) => {
      if (level === "SOVEREIGN_CRISIS") return "contagion-risk-crisis";
      if (level === "HIGH_CONTAGION") return "contagion-risk-high";
      if (level === "MODERATE_SPILLOVER") return "contagion-risk-moderate";
      return "contagion-risk-calm";
    };

    return `
      <section class="summary-block regional-contagion-result-panel" aria-label="Regional contagion results" style="margin-top: 10px;">
        <div class="csi-gauge-meter">
          <div>
            <h2>Contagion Spillover Index (CSI)</h2>
            <span class="trace-note">Systemic regional contagion intensity</span>
          </div>
          <span class="csi-score-value">${formatStress(rep.contagion_spillover_index)}</span>
        </div>

        <div class="sovereign-grid">
          ${regKeys.map((regId) => {
            const m = metrics[regId];
            return `
              <div class="sovereign-card">
                <div class="sovereign-card-header">
                  <span class="sovereign-card-title">${escapeHtml(m.region_name)}</span>
                  <span class="distress-badge ${getRiskClass(m.risk_level)}">${escapeHtml(m.risk_level.replace(/_/g, " "))}</span>
                </div>
                <div class="metric-stack">
                  <div class="metric-row"><span>Sovereign Yield</span><strong>${m.sovereign_spread_bps.toFixed(0)} bps</strong></div>
                  <div class="metric-row"><span>FX Volatility</span><strong>${m.fx_volatility_pct.toFixed(1)}%</strong></div>
                  <div class="metric-row"><span>Trade Contraction</span><strong>${m.trade_contraction_pct.toFixed(1)}%</strong></div>
                  <div class="metric-row"><span>Stress Score</span><strong>${formatStress(m.contagion_stress_score)}</strong></div>
                </div>
              </div>
            `;
          }).join("")}
        </div>

        <h3 style="margin-top: 12px; font-size: 0.8rem;">Bilateral Trade Spillover Matrix</h3>
        <p class="manual-inputs-note">Export dependency weight matrix (T_A &rarr; B) across economic hubs.</p>
        <div style="overflow-x: auto;">
          <table class="trade-spillover-table">
            <thead>
              <tr>
                <th>From \\ To</th>
                ${regKeys.map((r) => `<th>${r.replace("reg_", "").toUpperCase()}</th>`).join("")}
              </tr>
            </thead>
            <tbody>
              ${regKeys.map((fromReg) => `
                <tr>
                  <td><strong>${fromReg.replace("reg_", "").toUpperCase()}</strong></td>
                  ${regKeys.map((toReg) => {
                    const weight = TRADE_SPILLOVER_MATRIX_LOCAL[fromReg]?.[toReg] ?? 0;
                    return `<td>${fromReg === toReg ? "-" : weight.toFixed(2)}</td>`;
                  }).join("")}
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </section>
    `;
  }

  const ANOMALY_SERIES_STATS_LOCAL = {
    FEDFUNDS: { mean: 2.50, std: 1.20, unit: "pct_points", nodeId: "rates" },
    DCOILWTICO: { mean: 65.0, std: 12.0, unit: "USD/barrel", nodeId: "energy" },
    MORTGAGE30US: { mean: 5.20, std: 1.10, unit: "pct_points", nodeId: "housing" },
    T10Y2Y: { mean: 0.40, std: 0.75, unit: "pct_points", nodeId: "credit" },
    CPIAUCSL: { mean: 3.00, std: 1.40, unit: "pct_points", nodeId: "inflation" },
    UNRATE: { mean: 4.10, std: 0.95, unit: "pct_points", nodeId: "labor" },
    BAMLH0A0HYM2: { mean: 4.20, std: 1.60, unit: "pct_points", nodeId: "market_sentiment" },
    GDP: { mean: 2.10, std: 1.40, unit: "pct_points", nodeId: "consumer" },
    PCE: { mean: 2.60, std: 1.10, unit: "pct_points", nodeId: "inflation" },
    PPIACO: { mean: 210.0, std: 18.0, unit: "index_points", nodeId: "commodities" },
    ECI: { mean: 3.20, std: 0.75, unit: "pct_points", nodeId: "labor" },
    CES0000000001: { mean: 175.0, std: 75.0, unit: "thousands", nodeId: "labor" }
  };

  function evaluateAnomalyRadarLocal(customSignals = null) {
    const signals = customSignals || LOCAL_EXTERNAL_SIGNALS;
    const alerts = [];
    let highestSeverity = "CALM";

    signals.forEach((sig) => {
      const seriesId = sig.series_id;
      if (!seriesId || !(seriesId in ANOMALY_SERIES_STATS_LOCAL)) return;

      const stats = ANOMALY_SERIES_STATS_LOCAL[seriesId];
      const valChange = Number(sig.value_change) || 0;
      const zScore = stats.std > 0 ? roundScore((Math.abs(valChange) - stats.mean) / stats.std) : 0;
      const absZ = Math.abs(zScore);

      let anomalyType = null;
      let severity = null;
      let summary = "";

      if (absZ >= 3.0 || Math.abs(valChange) >= 5.0) {
        anomalyType = "VOLATILITY_SPIKE";
        severity = "CRITICAL";
        summary = `Critical statistical anomaly in ${seriesId}: value change ${valChange >= 0 ? "+" : ""}${valChange.toFixed(2)} (${stats.unit}) reflects Z-score ${zScore >= 0 ? "+" : ""}${zScore.toFixed(2)}.`;
      } else if (absZ >= 2.0 || Math.abs(valChange) >= 2.5) {
        anomalyType = Math.abs(valChange) >= 3.0 ? "REGIME_SHIFT" : "VOLATILITY_SPIKE";
        severity = "WARNING";
        summary = `Elevated volatility in ${seriesId}: value change ${valChange >= 0 ? "+" : ""}${valChange.toFixed(2)} (${stats.unit}) exceeds 2-sigma threshold (Z-score ${zScore >= 0 ? "+" : ""}${zScore.toFixed(2)}).`;
      } else if (absZ >= 1.2 || Math.abs(valChange) >= 1.0) {
        anomalyType = "THRESHOLD_BREACH";
        severity = "INFO";
        summary = `Moderate shift in ${seriesId}: value change ${valChange >= 0 ? "+" : ""}${valChange.toFixed(2)} (${stats.unit}) registered (Z-score ${zScore >= 0 ? "+" : ""}${zScore.toFixed(2)}).`;
      }

      if (severity) {
        alerts.push({
          alert_id: `alert-${seriesId.toLowerCase()}-${alerts.length + 1}`,
          series_id: seriesId,
          node_id: stats.nodeId,
          anomaly_type: anomalyType,
          severity,
          z_score: zScore,
          value_change: valChange,
          unit: stats.unit,
          detected_at: sig.as_of_date || new Date().toISOString().split("T")[0],
          summary
        });

        if (severity === "CRITICAL") highestSeverity = "CRITICAL";
        else if (severity === "WARNING" && highestSeverity !== "CRITICAL") highestSeverity = "WARNING";
        else if (severity === "INFO" && highestSeverity !== "CRITICAL" && highestSeverity !== "WARNING") highestSeverity = "INFO";
      }
    });

    return {
      timestamp: new Date().toISOString(),
      contagion_risk_flag: highestSeverity === "WARNING" || highestSeverity === "CRITICAL",
      monitored_series_count: Object.keys(ANOMALY_SERIES_STATS_LOCAL).length,
      highest_severity: highestSeverity,
      active_alerts: alerts,
      boundary_notice: "Private research view; background anomaly detection relies on local statistical models and does not constitute financial advice."
    };
  }

  function renderAnomalyRadarControl() {
    return `
      <div class="anomaly-radar-input" aria-label="Autonomous Anomaly Radar">
        <p class="manual-inputs-title">Autonomous Background Telemetry &amp; Anomaly Radar <span>Local statistical Z-score monitor</span></p>
        <p class="manual-inputs-note">Monitors 12 registered macro series for Z-score statistical outliers (|Z| &gt; 2.0), volatility spikes, and regime shifts.</p>
        <button class="command-button command-button--primary" id="trigger-radar-scan-btn" type="button" ${isScanningAnomalyRadar ? "disabled" : ""} style="margin-top: 8px;">
          ${isScanningAnomalyRadar ? "Scanning Telemetry..." : "Trigger Telemetry Scan"}
        </button>
      </div>
    `;
  }

  function renderAnomalyRadarResultPanel() {
    if (!lastAnomalyRadarReport) {
      return `
      <section class="summary-block anomaly-radar-result-panel" aria-label="Anomaly Radar Results" style="margin-top: 10px;">
        <p class="trace-note">No scan this session. Fixture Z-scores are not shown as live alerts. Trigger a scan to evaluate signals; unobserved packs stay labeled as fixture radar.</p>
      </section>
    `;
    }
    const report = lastAnomalyRadarReport;
    const alerts = report.active_alerts || [];
    const getSevBadgeClass = (sev) => {
      if (sev === "CRITICAL") return "fragility-distress";
      if (sev === "WARNING") return "fragility-elevated";
      return "fragility-safe";
    };

    return `
      <section class="summary-block anomaly-radar-result-panel" aria-label="Anomaly Radar Results" style="margin-top: 10px;">
        <div class="fragility-score-header">
          <div>
            <h2>Macro Anomaly Radar</h2>
            <span class="trace-note">${report.monitored_series_count} registered series monitored &middot; 100% local calculation</span>
          </div>
          <span class="distress-badge ${getSevBadgeClass(report.highest_severity)}">${escapeHtml(report.highest_severity)}</span>
        </div>

        ${alerts.length ? `
          <div class="anomaly-alert-list" style="margin-top: 10px; display: grid; gap: 8px;">
            ${alerts.map((al) => `
              <div class="anomaly-alert-card" style="padding: 8px 10px; border-radius: 6px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08);">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
                  <strong>${escapeHtml(al.series_id)} (${escapeHtml(al.node_id)})</strong>
                  <span class="distress-badge ${getSevBadgeClass(al.severity)}">${escapeHtml(al.severity)}</span>
                </div>
                <p class="manual-inputs-note">${escapeHtml(al.summary)}</p>
                <div class="trace-counts" style="margin-top: 4px;">
                  <span>Type: ${escapeHtml(al.anomaly_type.replace(/_/g, " "))}</span>
                  <span>Z-Score: ${al.z_score >= 0 ? "+" : ""}${al.z_score.toFixed(2)}</span>
                  <span>Date: ${escapeHtml(al.detected_at)}</span>
                </div>
              </div>
            `).join("")}
          </div>
          <button class="command-button" id="apply-radar-anomaly-shocks-btn" type="button" style="margin-top: 10px;">Simulate Anomaly Stress Test</button>
        ` : `
          <p class="trace-note" style="margin-top: 8px;">🟢 All 12 monitored macro series are within 2-sigma baseline boundaries. No active anomalies detected.</p>
        `}
      </section>
    `;
  }

  function evaluatePluginsLocal() {
    return {
      active_plugins: [
        {
          plugin_id: "cre_exposure",
          plugin_name: "Commercial Real Estate & Private Credit Risk Plugin",
          version: "1.0.0",
          author: "Economic Mycelium Core",
          description: "Injects Commercial Real Estate (CRE) debt stress nodes and non-bank private credit risk tendrils.",
          is_active: true,
          custom_nodes_count: 1,
          custom_edges_count: 2
        }
      ],
      total_custom_nodes: 1,
      total_custom_edges: 2,
      boundary_notice: "Private research view; plugins run 100% locally with zero external network transmission."
    };
  }

  function renderPluginControl() {
    return `
      <div class="plugin-manager-input" aria-label="Plug-and-Play Private Plugin System">
        <p class="manual-inputs-title">Plug-and-Play Private API &amp; Plugin Manager <span>Extensible local architecture</span></p>
        <p class="manual-inputs-note">Scans plugins/ for local Python modules extending the graph with custom nodes, edges, and data connectors.</p>
        <button class="command-button command-button--primary" id="reload-plugins-btn" type="button" ${isReloadingPlugins ? "disabled" : ""} style="margin-top: 8px;">
          ${isReloadingPlugins ? "Scanning Plugins..." : "Reload Plugins"}
        </button>
      </div>
    `;
  }

  function renderPluginResultPanel() {
    const report = lastPluginReport || evaluatePluginsLocal();
    const plugins = report.active_plugins || [];

    return `
      <section class="summary-block plugin-manager-panel" aria-label="Plugin Registry Results" style="margin-top: 10px;">
        <div class="fragility-score-header">
          <div>
            <h2>Private Plugin Registry</h2>
            <span class="trace-note">${report.total_custom_nodes} custom node(s) &middot; ${report.total_custom_edges} custom edge(s) &middot; 100% local processing</span>
          </div>
          <span class="status-chip status-chip--mode">${plugins.length} Plugin${plugins.length === 1 ? "" : "s"} Active</span>
        </div>

        <div class="plugin-list" style="margin-top: 10px; display: grid; gap: 8px;">
          ${plugins.map((p) => `
            <div class="plugin-card" style="padding: 10px 12px; border-radius: 6px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08);">
              <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
                <strong>🔌 ${escapeHtml(p.plugin_name)} (v${escapeHtml(p.version)})</strong>
                <span class="distress-badge fragility-safe">&check; Active</span>
              </div>
              <p class="manual-inputs-note">${escapeHtml(p.description)}</p>
              <div class="trace-counts" style="margin-top: 6px;">
                <span>Author: ${escapeHtml(p.author)}</span>
                <span>Custom Nodes: ${p.custom_nodes_count}</span>
                <span>Custom Edges: ${p.custom_edges_count}</span>
              </div>
            </div>
          `).join("")}
        </div>
      </section>
    `;
  }

  function renderManualInputControls(scenarioApplied) {
    const libraryLoaded = Boolean(getLoadedLibraryScenario());
    return `
      <div class="manual-inputs" aria-label="Manual scenario inputs">
        <p class="manual-inputs-title">Manual inputs <span>0.00 to 1.00</span></p>
        ${MANUAL_INPUT_DEFINITIONS.map(
          ([name, label]) => `
            <label>
              <span>${label}</span>
              <input data-manual-input="${name}" type="number" min="0" max="1" step="0.01" value="${manualInputs[name]}" ${(scenarioApplied || libraryLoaded) ? "disabled" : ""} />
            </label>
          `
        ).join("")}
        <p class="manual-inputs-note">${libraryLoaded ? "Library scenario inputs are active; reset baseline to return to manual inputs." : "Leave all values at 0 to run the default deterministic scenario."}</p>
      </div>
    `;
  }

  function getRenderableSummary(nodes, scenarioView) {
    if (!scenarioView) {
      return summarizeStress(nodes);
    }

    return {
      averageStress: scenarioView.stress_summary.average_stress,
      highestStressNode: scenarioView.stress_summary.highest_stress_node,
      distribution: scenarioView.stress_summary.distribution,
      topNodes: scenarioView.top_stressed_nodes
    };
  }

  function renderTopNodes(nodes) {
    return `
      <div class="ranked-list">
        ${nodes
          .map(
            (node, index) => `
              <div class="ranked-row">
                <span>${index + 1}</span>
                <strong>${node.label}</strong>
                <em>${formatStress(node.stress)}</em>
              </div>
            `
          )
          .join("")}
      </div>
    `;
  }

  function computeClusterExposure(nodes, backendClusters = null) {
    const clusters = backendClusters?.length
      ? backendClusters.map((cluster) => ({
          cluster: cluster.cluster,
          count: cluster.count,
          averageStress: cluster.average_stress
        }))
      : [...nodes.reduce((groups, node) => {
          const current = groups.get(node.cluster) ?? {
            cluster: node.cluster,
            count: 0,
            stressTotal: 0
          };
          current.count += 1;
          current.stressTotal += node.stress;
          groups.set(node.cluster, current);
          return groups;
        }, new Map()).values()]
          .map((cluster) => ({
            ...cluster,
            averageStress: roundScore(cluster.stressTotal / cluster.count)
          }));

    return clusters.sort((a, b) => b.averageStress - a.averageStress);
  }

  function renderClusterSummary(nodes, backendClusters = null) {
    const clusters = computeClusterExposure(nodes, backendClusters);

    return `
      <div class="cluster-list">
        ${clusters
          .map(
            (cluster) => `
              <div class="cluster-row">
                <span>${titleCase(cluster.cluster)}</span>
                <strong>${formatStress(cluster.averageStress)}</strong>
                <em>${cluster.count} node${cluster.count === 1 ? "" : "s"}</em>
              </div>
            `
          )
          .join("")}
      </div>
    `;
  }

  function renderExplainabilityPanel(
    event,
    baselineNodes,
    currentStep,
    scenarioApplied,
    causalTrace = null
  ) {
    if (causalTrace) {
      return renderBackendExplainabilityPanel(causalTrace, scenarioApplied);
    }

    if (!scenarioApplied) {
      return `
        <section class="summary-block explainability-panel" aria-label="Scenario explainability">
          <h2>Explainability</h2>
          <p class="trace-note">Baseline state is active. Run the local sample scenario to trace its root shocks and transmission paths.</p>
        </section>
      `;
    }

    const directNodeIds = new Set(event.shocks.map((shock) => shock.nodeId));
    const nodeById = new Map(currentStep.nodes.map((node) => [node.id, node]));
    const counterfactual = runStressPropagation(activeGraph, {
      ...event,
      shocks: []
    });
    const counterfactualById = new Map(
      counterfactual.finalGraph.nodes.map((node) => [node.id, node])
    );
    const attributableChanges = new Map(
      currentStep.nodes.map((node) => [
        node.id,
        roundScore(node.stress - (counterfactualById.get(node.id)?.stress ?? node.stress))
      ])
    );
    const downstreamIds = [
      ...new Set(
        currentStep.edgeImpacts
          .filter(
            (impact) =>
              impact.active &&
              Math.abs(impact.contribution) >= TRACE_MATERIAL_THRESHOLD &&
              Math.abs(attributableChanges.get(impact.source) ?? 0) >= TRACE_MATERIAL_THRESHOLD &&
              Math.abs(attributableChanges.get(impact.target) ?? 0) >= TRACE_MATERIAL_THRESHOLD
          )
          .map((impact) => impact.target)
          .filter((nodeId) => !directNodeIds.has(nodeId))
      )
    ];
    const leadingEdges = currentStep.edgeImpacts
      .filter(
        (impact) =>
          impact.active &&
          Math.abs(impact.contribution) >= TRACE_MATERIAL_THRESHOLD &&
          Math.abs(attributableChanges.get(impact.source) ?? 0) >= TRACE_MATERIAL_THRESHOLD &&
          Math.abs(attributableChanges.get(impact.target) ?? 0) >= TRACE_MATERIAL_THRESHOLD
      )
      .sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution))
      .slice(0, 2);
    const clusterChanges = getLocalClusterChanges(baselineNodes, currentStep.nodes)
      .filter((cluster) => Math.abs(cluster.change) >= 0.01)
      .slice(0, 2);

    return `
      <section class="summary-block explainability-panel" aria-label="Scenario explainability">
        <h2>Explainability</h2>
        <p class="trace-note">Local fallback derives this trace from the same deterministic sample rules.</p>
        <div class="trace-counts">
          <span>${directNodeIds.size} direct</span>
          <span>${downstreamIds.length} downstream</span>
        </div>
        <div class="trace-list">
          ${event.shocks
            .slice(0, 2)
            .map((shock) => `<p><strong>Root: ${nodeById.get(shock.nodeId)?.label ?? shock.nodeId}</strong>${shock.note}</p>`)
            .join("")}
          ${leadingEdges
            .map((impact) => `<p data-trace-edge="${impact.source}->${impact.target}"><strong>${nodeById.get(impact.source)?.label ?? impact.source} to ${nodeById.get(impact.target)?.label ?? impact.target}</strong>${impact.explanation} (${formatSignedStress(impact.contribution)})</p>`)
            .join("")}
          ${clusterChanges
            .map((cluster) => `<p><strong>${titleCase(cluster.cluster)} ${cluster.response}</strong>${cluster.reason}</p>`)
            .join("")}
        </div>
        ${
          downstreamIds.length
            ? renderLocalTraceComparison(baselineNodes, currentStep.nodes, event, leadingEdges)
            : '<p class="trace-note">No material downstream propagation detected from this input.</p>'
        }
        ${renderEdgeContributionTable(
          currentStep.edgeImpacts
            .filter(
              (impact) =>
                impact.active && Math.abs(impact.contribution) >= TRACE_MATERIAL_THRESHOLD
            )
            .map((impact) => ({
              source: impact.source,
              target: impact.target,
              sourceLabel: nodeById.get(impact.source)?.label ?? impact.source,
              targetLabel: nodeById.get(impact.target)?.label ?? impact.target,
              contribution: impact.contribution,
              confidence: impact.confidence
            }))
        )}
      </section>
    `;
  }

  function renderBackendExplainabilityPanel(trace, scenarioApplied) {
    if (!scenarioApplied || trace.state === "baseline") {
      return `
        <section class="summary-block explainability-panel" aria-label="Scenario explainability">
          <h2>Explainability</h2>
          <p class="trace-note">${trace.node_changes?.[0]?.reason ?? "Baseline state: no scenario shock or transmission wave was applied."}</p>
        </section>
      `;
    }

    const rootShocks = trace.root_shocks.slice(0, 2);
    const leadingEdges = trace.edge_impacts
      .filter((impact) => impact.active && impact.root_shock_ids.length > 0)
      .sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution))
      .slice(0, 2);
    const responsiveClusters = trace.clusters
      .filter((cluster) => cluster.response !== "stable" && cluster.response !== "baseline")
      .sort((a, b) => Math.abs(b.change) - Math.abs(a.change))
      .slice(0, 2);
    const traceNodes = new Map(
      trace.node_changes.map((node) => [node.node_id, node.node_label])
    );

    return `
      <section class="summary-block explainability-panel" aria-label="Scenario explainability">
        <h2>Explainability</h2>
        <div class="trace-counts">
          <span>${trace.direct_node_ids.length} direct</span>
          <span>${trace.downstream_node_ids.length} downstream</span>
        </div>
        <div class="trace-list">
          ${rootShocks
            .map((root) => `<p><strong>Root: ${root.node_label} · wave ${root.wave}</strong>${root.reason} Confidence ${formatStress(root.confidence)}.</p>`)
            .join("")}
          ${leadingEdges
            .map((impact) => `<p data-trace-edge="${impact.source}->${impact.target}"><strong>${traceNodes.get(impact.source) ?? impact.source} to ${traceNodes.get(impact.target) ?? impact.target}</strong>${impact.reason} Confidence ${formatStress(impact.confidence)}.</p>`)
            .join("")}
          ${responsiveClusters
            .map((cluster) => `<p><strong>${titleCase(cluster.cluster)} ${cluster.response}</strong>${cluster.reason} Confidence ${formatStress(cluster.confidence)}.</p>`)
            .join("")}
        </div>
        ${
          trace.propagation_notice
            ? `<p class="trace-note">${trace.propagation_notice}</p>`
            : ""
        }
        ${renderBackendTraceComparison(trace)}
        ${renderEdgeContributionTable(
          trace.edge_impacts
            .filter((impact) => impact.active && impact.root_shock_ids.length > 0)
            .map((impact) => ({
              source: impact.source,
              target: impact.target,
              sourceLabel: traceNodes.get(impact.source) ?? impact.source,
              targetLabel: traceNodes.get(impact.target) ?? impact.target,
              contribution: impact.contribution,
              confidence: impact.confidence
            }))
        )}
      </section>
    `;
  }

  function renderBackendTraceComparison(trace) {
    const pathsByNode = new Map(
      trace.paths.map((path) => [path.node_ids[path.node_ids.length - 1], path])
    );
    const rows = trace.node_changes
      .filter((node) => node.classification === "direct" || node.classification === "downstream")
      .sort((a, b) => Math.abs(b.change) - Math.abs(a.change))
      .slice(0, 4)
      .map((node) => ({
        label: node.node_label,
        baseline: node.baseline_stress,
        current: node.current_stress,
        change: node.change,
        path: pathsByNode.get(node.node_id)?.node_ids.join(" to ") ?? "Direct input",
        confidence: node.confidence,
        reason: node.reason,
        nodeId: node.node_id
      }));
    return renderTraceComparison(rows);
  }

  function renderLocalTraceComparison(baselineNodes, currentNodes, event, leadingEdges) {
    const baselineById = new Map(baselineNodes.map((node) => [node.id, node]));
    const nodeById = new Map(currentNodes.map((node) => [node.id, node]));
    const directIds = new Set(event.shocks.map((shock) => shock.nodeId));
    const candidateIds = [
      ...directIds,
      ...leadingEdges.map((impact) => impact.target)
    ];
    const rows = [...new Set(candidateIds)]
      .map((nodeId) => {
        const node = nodeById.get(nodeId);
        const baseline = baselineById.get(nodeId);
        const incoming = leadingEdges.find((impact) => impact.target === nodeId);
        if (!node || !baseline) return null;
        return {
          label: node.label,
          baseline: baseline.stress,
          current: node.stress,
          change: roundScore(node.stress - baseline.stress),
          path: incoming ? `${incoming.source} to ${incoming.target}` : "Direct input",
          confidence: incoming?.confidence ?? event.confidence ?? 1,
          reason: incoming?.explanation ?? event.shocks.find((shock) => shock.nodeId === nodeId)?.note ?? "Deterministic local scenario input.",
          nodeId
        };
      })
      .filter(Boolean)
      .slice(0, 4);
    return renderTraceComparison(rows);
  }

  function renderEdgeContributionTable(edges) {
    if (!edges.length) return "";
    const rows = [...edges]
      .sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution))
      .slice(0, 8);
    const truncated = edges.length > rows.length;

    return `
      <div class="edge-contribution-table" aria-label="Edge contribution table">
        <h3>Edge contributions</h3>
        <div class="edge-contribution-row edge-contribution-head">
          <span>Branch</span>
          <span>Contribution</span>
          <span>Confidence</span>
        </div>
        ${rows
          .map(
            (row) => `
              <div class="edge-contribution-row" data-trace-edge="${row.source}->${row.target}">
                <span>${row.sourceLabel} to ${row.targetLabel}</span>
                <span>${formatSignedStress(row.contribution)}</span>
                <span>${formatStress(row.confidence)}</span>
              </div>
            `
          )
          .join("")}
        ${truncated ? `<p class="trace-note">Showing the ${rows.length} largest of ${edges.length} active material branches.</p>` : ""}
      </div>
    `;
  }

  function renderTraceComparison(rows) {
    if (!rows.length) return "";
    return `
      <div class="trace-comparison">
        <h3>Trace comparison</h3>
        ${rows
          .map(
            (row) => `
              <div class="trace-comparison-row" data-trace-node="${row.nodeId ?? ""}">
                <strong>${row.label}</strong>
                <span>Baseline ${formatStress(row.baseline)} · Scenario ${formatStress(row.current)} · Delta ${formatSignedStress(row.change)}</span>
                <span>Path ${row.path} · Confidence ${formatStress(row.confidence)}</span>
                <p>${row.reason}</p>
              </div>
            `
          )
          .join("")}
      </div>
    `;
  }

  function getLocalClusterChanges(baselineNodes, currentNodes) {
    const baselineById = new Map(baselineNodes.map((node) => [node.id, node]));
    const groups = currentNodes.reduce((result, node) => {
      const group = result.get(node.cluster) ?? { cluster: node.cluster, baseline: 0, current: 0, count: 0 };
      group.baseline += baselineById.get(node.id)?.stress ?? node.stress;
      group.current += node.stress;
      group.count += 1;
      result.set(node.cluster, group);
      return result;
    }, new Map());

    return [...groups.values()]
      .map((group) => {
        const change = roundScore(group.current / group.count - group.baseline / group.count);
        const response = change >= 0.05 ? "amplified" : change > 0 ? "absorbed" : "dampened";
        return {
          ...group,
          change,
          response,
          reason: `Average stress moved by ${formatSignedStress(change)} under the local deterministic scenario.`
        };
      })
      .sort((a, b) => Math.abs(b.change) - Math.abs(a.change));
  }

  function renderDistribution(distribution) {
    const bands = ["stable", "neutral", "elevated", "high", "extreme"];

    return `
      <div class="distribution">
        ${bands
          .map(
            (band) => `
              <div class="distribution-row">
                <span class="band-dot ${band}"></span>
                <span>${titleCase(band)}</span>
                <strong>${distribution[band] ?? 0}</strong>
              </div>
            `
          )
          .join("")}
      </div>
    `;
  }

  function buildOrganicStressMapModel(
    graph,
    baselineNodes,
    currentStep,
    event,
    scenarioApplied,
    causalTrace = null
  ) {
    const baselineById = new Map(baselineNodes.map((node) => [node.id, node]));
    const nodeById = new Map(currentStep.nodes.map((node) => [node.id, node]));
    const rootByNodeId = new Map(
      (causalTrace?.root_shocks ?? []).map((root) => [root.node_id, root])
    );
    const directIds = new Set(
      causalTrace?.direct_node_ids ?? event.shocks.map((shock) => shock.nodeId)
    );
    const downstreamIds = new Set(causalTrace?.downstream_node_ids ?? []);
    const traceNodeById = new Map(
      (causalTrace?.node_changes ?? []).map((node) => [node.node_id, node])
    );
    const traceEdgeByKey = new Map(
      (causalTrace?.edge_impacts ?? []).map((edge) => [
        `${edge.source}->${edge.target}`,
        edge
      ])
    );
    const impactByKey = new Map(
      currentStep.edgeImpacts.map((impact) => [
        `${impact.source}->${impact.target}`,
        impact
      ])
    );

    if (!causalTrace && scenarioApplied) {
      const counterfactual = runStressPropagation(graph, { ...event, shocks: [] });
      const counterfactualById = new Map(
        counterfactual.finalGraph.nodes.map((node) => [node.id, node])
      );
      const attributableChanges = new Map(
        currentStep.nodes.map((node) => [
          node.id,
          roundScore(node.stress - (counterfactualById.get(node.id)?.stress ?? node.stress))
        ])
      );
      currentStep.edgeImpacts
        .filter(
          (impact) =>
            impact.active &&
            Math.abs(impact.contribution) >= TRACE_MATERIAL_THRESHOLD &&
            Math.abs(attributableChanges.get(impact.source) ?? 0) >= TRACE_MATERIAL_THRESHOLD &&
            Math.abs(attributableChanges.get(impact.target) ?? 0) >= TRACE_MATERIAL_THRESHOLD
        )
        .forEach((impact) => {
          const key = `${impact.source}->${impact.target}`;
          traceEdgeByKey.set(key, {
            ...impact,
            root_shock_ids: [],
            reason: impact.explanation
          });
          if (!directIds.has(impact.target)) downstreamIds.add(impact.target);
        });
    }

    const materialDownstreamPropagation =
      causalTrace?.material_downstream_propagation ?? downstreamIds.size > 0;
    const nodes = new Map(
      currentStep.nodes.map((node) => {
        const traceNode = traceNodeById.get(node.id);
        const root = rootByNodeId.get(node.id);
        const role = !scenarioApplied
          ? "baseline"
          : root
            ? "root"
            : directIds.has(node.id)
              ? "direct"
              : downstreamIds.has(node.id) && materialDownstreamPropagation
                ? "downstream"
                : "unaffected";
        const baseline = baselineById.get(node.id)?.stress ?? node.stress;
        const reason = traceNode?.reason ??
          root?.reason ??
          event.shocks.find((shock) => shock.nodeId === node.id)?.note ??
          (role === "downstream"
            ? "Material deterministic transmission reached this stress body."
            : role === "unaffected" && scenarioApplied
              ? "No material input-attributable downstream propagation reached this stress body."
              : "Baseline state before scenario propagation.");

        return [
          node.id,
          {
            node,
            baseline,
            delta: traceNode?.change ?? roundScore(node.stress - baseline),
            role,
            reason,
            confidence: traceNode?.confidence ?? root?.confidence ?? event.confidence ?? 1
          }
        ];
      })
    );

    const edges = new Map(
      graph.edges.map((edge) => {
        const key = `${edge.source}->${edge.target}`;
        const impact = impactByKey.get(key);
        const traceEdge = traceEdgeByKey.get(key);
        const source = nodeById.get(edge.source);
        const target = nodeById.get(edge.target);
        const traced = Boolean(traceEdge) && materialDownstreamPropagation;
        return [
          key,
          {
            edge,
            impact,
            role: traced ? "traced" : "quiet",
            contribution: traceEdge?.contribution ?? impact?.contribution ?? 0,
            reason: traceEdge?.reason ?? edge.explanation ?? "No material traced transmission in this view.",
            confidence: traceEdge?.confidence ?? impact?.confidence ?? edge.confidence ?? 0,
            source,
            target
          }
        ];
      })
    );

    return {
      nodes,
      edges,
      materialDownstreamPropagation,
      propagationNotice:
        causalTrace?.propagation_notice ??
        (scenarioApplied && !materialDownstreamPropagation
          ? "No material downstream propagation detected from this input."
          : null),
      clusterResponses: new Map(
        (causalTrace?.clusters ?? []).map((cluster) => [cluster.cluster, cluster])
      )
    };
  }

  function renderOrganicRegions(nodes, organicMap) {
    const clusters = [...nodes.reduce((groups, node) => {
      const position = getNodePosition(node.id, nodes);
      const group = groups.get(node.cluster) ?? { cluster: node.cluster, nodes: [], x: 0, y: 0 };
      group.nodes.push(node);
      group.x += position.x;
      group.y += position.y;
      groups.set(node.cluster, group);
      return groups;
    }, new Map()).values()];

    return `
      <div class="organic-region-layer" aria-hidden="true">
        ${clusters.map((cluster) => {
          const average = cluster.nodes.reduce((total, node) => total + node.stress, 0) / cluster.nodes.length;
          const response = organicMap.clusterResponses.get(cluster.cluster);
          const regionState = response?.response ?? (average >= 0.6 ? "amplified" : "stable");
          const x = cluster.x / cluster.nodes.length;
          const y = cluster.y / cluster.nodes.length;
          const width = Math.min(38, 18 + cluster.nodes.length * 7);
          return `<div class="organic-region ${regionState}" style="left:${x}%; top:${y}%; width:${width}%; height:${Math.max(24, width * 0.7)}%"><span>${titleCase(cluster.cluster)}</span></div>`;
        }).join("")}
      </div>
    `;
  }

  function renderEdges(graph, currentStep, organicMap, visibleNodeIds = null) {
    const impactByKey = new Map(
      currentStep.edgeImpacts.map((impact) => [
        `${impact.source}->${impact.target}`,
        impact
      ])
    );

    return `
      <svg class="edge-layer" viewBox="0 0 100 100" preserveAspectRatio="none">
        ${graph.edges
          .map((edge) => {
            if (visibleNodeIds && (!visibleNodeIds.has(edge.source) || !visibleNodeIds.has(edge.target))) {
              return "";
            }
            const source = getNodePosition(edge.source, graph.nodes);
            const target = getNodePosition(edge.target, graph.nodes);
            const impact = impactByKey.get(`${edge.source}->${edge.target}`);

            if (!source || !target) {
              return "";
            }

            const mapEdge = organicMap.edges.get(`${edge.source}->${edge.target}`);
            const contribution = Math.max(0, mapEdge?.contribution ?? impact?.contribution ?? 0);
            const width = Math.min(4.8, 0.8 + contribution * 18);
            const opacity = mapEdge?.role === "traced"
              ? Math.min(0.92, 0.28 + contribution * 3)
              : currentLodLevel === 0
                ? 0.08
                : impact?.active
                  ? Math.min(0.92, 0.28 + contribution * 3)
                  : 0.12;
            const path = getCurvedPath(source, target);
            const stressClass = mapEdge?.role === "traced"
              ? "traced"
              : contribution >= 0.12
                ? "hot"
                : contribution >= 0.06
                  ? "warm"
                  : "quiet";
            const key = `${edge.source}->${edge.target}`;
            const selected = key === selectedEdgeKey ? " selected" : "";

            return `<path class="edge ${stressClass}${selected}" data-edge-key="${key}" d="${path}" style="stroke-width:${width}; opacity:${opacity}" role="button" tabindex="0" aria-label="${mapEdge?.source?.label ?? edge.source} to ${mapEdge?.target?.label ?? edge.target}, ${mapEdge?.role === "traced" ? "traced transmission" : "no material traced transmission"}"></path>`;
          })
          .join("")}
      </svg>
    `;
  }

  function renderNodeButton(node, organicMap, changedSinceSelectedIds = new Set()) {
    const position = getNodePosition(node.id, activeGraph?.nodes ?? []);
    const band = getStressBand(node.stress);
    const pressed = node.id === selectedNodeId ? "true" : "false";
    const mapNode = organicMap.nodes.get(node.id);
    const changedSinceSelected = changedSinceSelectedIds.has(node.id);

    return `
      <button
        class="node-button ${band} role-${mapNode?.role ?? "unaffected"}${changedSinceSelected ? " changed-since-selected" : ""}${currentLodLevel === 2 ? " node-button--compact" : ""}"
        data-node-id="${node.id}"
        style="left:${position.x}%; top:${position.y}%"
        aria-pressed="${pressed}"
      >
        <i class="node-role-marker" aria-hidden="true"></i>
        <span>${node.label}</span>
        <strong>${formatStress(node.stress)}</strong>
        ${changedSinceSelected ? '<i class="changed-since-marker" aria-hidden="true" title="Changed since selected run">Δ</i>' : ""}
      </button>
    `;
  }

  function renderEventFeed(
    event,
    currentStep,
    scenarioApplied,
    backendEntries = null
  ) {
    if (backendEntries?.length) {
      return renderBackendEventFeed(backendEntries);
    }

    const shockItems = event.shocks
      .map((shock) => {
        const node = currentStep.nodes.find(
          (candidate) => candidate.id === shock.nodeId
        );
        const wave = shock.delay + 1;

        return `
          <article class="feed-item">
            <span class="feed-wave">Wave ${wave}</span>
            <div>
              <strong>${node?.label ?? shock.nodeId}</strong>
              <p>${shock.note}</p>
            </div>
            <span class="feed-stress">+${formatStress(shock.shock)}</span>
          </article>
        `;
      })
      .join("");

    const branchItems = currentStep.edgeImpacts
      .filter((impact) => impact.active && impact.contribution >= 0.06)
      .sort((a, b) => b.contribution - a.contribution)
      .slice(0, 4)
      .map((impact) => {
        const source = currentStep.nodes.find((node) => node.id === impact.source);
        const target = currentStep.nodes.find((node) => node.id === impact.target);

        return `
          <article class="feed-item branch">
            <span class="feed-wave">Causal path</span>
            <div>
              <strong>${source?.label ?? impact.source} to ${target?.label ?? impact.target}</strong>
              <p>${impact.explanation}</p>
            </div>
            <span class="feed-stress">${formatSignedStress(impact.contribution)}</span>
          </article>
        `;
      })
      .join("");

    if (!scenarioApplied) {
      return `
        <article class="feed-item">
          <span class="feed-wave">Baseline</span>
          <div>
            <strong>No scenario wave applied</strong>
            <p>Node values show the local sample graph before event propagation.</p>
          </div>
          <span class="feed-stress">0.00</span>
        </article>
      ` + shockItems;
    }

    return shockItems + branchItems;
  }

  function renderBackendEventFeed(entries) {
    return entries
      .map((entry) => {
        const branchClass = entry.kind === "causal_path" ? " branch" : "";
        const stressLabel =
          entry.kind === "shock"
            ? `+${formatStress(entry.stress_delta)}`
            : formatSignedStress(entry.stress_delta);

        return `
          <article class="feed-item${branchClass}">
            <span class="feed-wave">${entry.wave_label}</span>
            <div>
              <strong>${entry.title}</strong>
              <p>${entry.body}</p>
            </div>
            <span class="feed-stress">${stressLabel}</span>
          </article>
        `;
      })
      .join("");
  }

  function bindScenarioControls() {
    document.querySelector("#run-scenario")?.addEventListener("click", () => {
      renderScenario(true).catch((error) => {
        renderError(error instanceof Error ? error.message : "Failed to run scenario");
      });
    });

    document.querySelector("#reset-baseline")?.addEventListener("click", () => {
      renderScenario(false).catch((error) => {
        renderError(error instanceof Error ? error.message : "Failed to reset scenario");
      });
    });

    document.querySelector("#map-run-event")?.addEventListener("click", () => {
      runEventIngestion().catch((error) => {
        renderError(error instanceof Error ? error.message : "Failed to map and run event");
      });
    });

    document.querySelector("#load-fixture-signal")?.addEventListener("click", () => {
      runFixtureSignalIngestion().catch((error) => {
        renderError(error instanceof Error ? error.message : "Failed to load external signal");
      });
    });

    document.querySelector("#fetch-live-signal")?.addEventListener("click", () => {
      runLiveSignalFetch().catch((error) => {
        renderError(error instanceof Error ? error.message : "Failed to fetch live signal");
      });
    });

    document.querySelector("#refresh-registered-pack")?.addEventListener("click", () => {
      runRefreshRegisteredPack().catch((error) => {
        lastFreshnessFetchError = error instanceof Error ? error.message : "Pack refresh failed";
        cockpitUiState.activeWorkspace = "ingest";
        cockpitUiState.ingestTab = "freshness";
        rerenderCockpitNavigation("#refresh-registered-pack");
      });
    });

    document.querySelector("#run-from-lkg")?.addEventListener("click", () => {
      runFromLkgOrFixturePack().catch((error) => {
        lastFreshnessFetchError = error instanceof Error ? error.message : "LKG run failed";
        cockpitUiState.activeWorkspace = "ingest";
        cockpitUiState.ingestTab = "freshness";
        rerenderCockpitNavigation("#run-from-lkg");
      });
    });

    document.querySelector("#run-calibration-2008")?.addEventListener("click", () => {
      runHistoricalCalibration2008();
    });

    document.querySelector("#load-library-scenario")?.addEventListener("click", () => {
      const id = document.querySelector("#scenario-library-select")?.value;
      const scenario = window.EconomicMyceliumScenarioLibrary?.getScenario(id);
      if (!scenario) return;
      loadedLibraryScenarioId = scenario.id;
      selectedEventId = scenario.inputs.event_id;
      manualInputs = window.EconomicMyceliumScenarioLibrary.cloneInputs(scenario.inputs).manual_inputs;
      if (lastRenderArgs) renderShell(...lastRenderArgs, false);
    });

    document.querySelector("#add-matrix-shock-row")?.addEventListener("click", () => {
      syncFormDraftsFromDom();
      shockMatrixRows.push({ nodeId: "rates", magnitude: 0.50, waveDelay: 0, duration: 2 });
      cockpitUiState.activeWorkspace = "scenario";
      cockpitUiState.scenarioAccordion = "matrix";
      rerenderCockpitNavigation("#add-matrix-shock-row");
    });

    document.querySelectorAll(".remove-matrix-shock-row[data-remove-row]").forEach((btn) => {
      btn.addEventListener("click", () => {
        syncFormDraftsFromDom();
        const rowIndex = Number(btn.dataset.removeRow);
        if (Number.isInteger(rowIndex) && rowIndex >= 0 && rowIndex < shockMatrixRows.length) {
          shockMatrixRows.splice(rowIndex, 1);
        }
        cockpitUiState.activeWorkspace = "scenario";
        cockpitUiState.scenarioAccordion = "matrix";
        rerenderCockpitNavigation("#add-matrix-shock-row");
      });
    });

    document.querySelectorAll('[data-matrix-field="magnitude"]').forEach((input) => {
      input.addEventListener("input", () => {
        const rowIdx = input.dataset.row;
        const valEl = document.querySelector(`[data-matrix-val="${rowIdx}"]`);
        if (valEl) {
          valEl.textContent = parseFloat(input.value).toFixed(2);
        }
      });
    });

    document.querySelector("#execute-shock-matrix")?.addEventListener("click", () => {
      executeShockMatrix().catch((error) => {
        renderError(error instanceof Error ? error.message : "Failed to execute shock matrix");
      });
    });

    document.querySelector("#sensitivity-source-select")?.addEventListener("change", (e) => {
      pathSensitivitySourceId = e.target.value;
      cockpitUiState.activeWorkspace = "trace";
      rerenderCockpitNavigation("#sensitivity-source-select");
    });

    document.querySelector("#sensitivity-target-select")?.addEventListener("change", (e) => {
      pathSensitivityTargetId = e.target.value;
      cockpitUiState.activeWorkspace = "trace";
      rerenderCockpitNavigation("#sensitivity-target-select");
    });

    document.querySelector("#synthesize-news-btn")?.addEventListener("click", () => {
      runNewsSynthesis().catch((error) => {
        renderError(error instanceof Error ? error.message : "Failed to synthesize news");
      });
    });

    document.querySelector("#apply-synthesized-shocks")?.addEventListener("click", () => {
      if (!lastNewsSynthesis?.extracted_shocks?.length) return;
      syncFormDraftsFromDom();
      shockMatrixRows = lastNewsSynthesis.extracted_shocks.map((s) => ({
        nodeId: s.node_id,
        magnitude: s.shock_magnitude,
        waveDelay: s.wave_delay,
        duration: s.duration
      }));
      cockpitUiState.activeWorkspace = "scenario";
      cockpitUiState.scenarioAccordion = "matrix";
      rerenderCockpitNavigation("#execute-shock-matrix");
    });

    document.querySelector("#simulate-contagion-btn")?.addEventListener("click", () => {
      runRegionalContagionSimulation().catch((error) => {
        renderError(error instanceof Error ? error.message : "Failed to simulate regional contagion");
      });
    });

    document.querySelector("#trigger-radar-scan-btn")?.addEventListener("click", () => {
      runAnomalyRadarScan().catch((error) => {
        renderError(error instanceof Error ? error.message : "Failed to run anomaly radar scan");
      });
    });

    document.querySelector("#apply-radar-anomaly-shocks-btn")?.addEventListener("click", () => {
      const report = lastAnomalyRadarReport || evaluateAnomalyRadarLocal();
      if (!report.active_alerts?.length) return;
      syncFormDraftsFromDom();
      shockMatrixRows = report.active_alerts.map((a) => ({
        nodeId: a.node_id,
        magnitude: roundScore(Math.min(1.0, Math.abs(a.z_score) * 0.15 + 0.20)),
        waveDelay: 0,
        duration: 2
      }));
      cockpitUiState.activeWorkspace = "scenario";
      cockpitUiState.scenarioAccordion = "matrix";
      rerenderCockpitNavigation("#execute-shock-matrix");
    });

    document.querySelector("#run-monte-carlo-btn")?.addEventListener("click", () => {
      runMonteCarloSimulation().catch((error) => {
        renderError(error instanceof Error ? error.message : "Failed to run Monte Carlo simulation");
      });
    });

    document.querySelector("#mc-iterations-slider")?.addEventListener("input", (e) => {
      monteCarloIterations = parseInt(e.target.value, 10) || 500;
      const display = document.querySelector("#mc-iterations-val");
      if (display) display.textContent = String(monteCarloIterations);
    });

    document.querySelector("#mc-variance-slider")?.addEventListener("input", (e) => {
      monteCarloVariance = parseFloat(e.target.value) || 0.15;
      const display = document.querySelector("#mc-variance-val");
      if (display) display.textContent = `${(monteCarloVariance * 100).toFixed(0)}%`;
    });

    document.querySelector("#dynamics-engine-select")?.addEventListener("change", (e) => {
      activeDynamicsEngine = e.target.value === "v1_legacy" ? "v1_legacy" : "v2_coupled";
    });

    document.querySelector("#global-pack-id-select")?.addEventListener("change", (e) => {
      selectedGlobalPackId = e.target.value || "global-oecd-icio";
      lastGlobalPackSim = null;
      cockpitUiState.activeWorkspace = "scenario";
      cockpitUiState.scenarioAccordion = "globalpack";
      rerenderCockpitNavigation("#global-pack-id-select");
    });

    document.querySelector("#global-pack-node-select")?.addEventListener("change", (e) => {
      selectedGlobalPackNode = e.target.value || "corridor_hormuz";
    });

    document.querySelector("#global-pack-mag-slider")?.addEventListener("input", (e) => {
      globalPackShockMag = parseFloat(e.target.value) || 0.80;
      const display = document.querySelector("#global-pack-mag-val");
      if (display) display.textContent = globalPackShockMag.toFixed(2);
    });

    document.querySelector("#run-global-pack-btn")?.addEventListener("click", () => {
      runGlobalPackSimulation().catch((error) => {
        renderError(error instanceof Error ? error.message : "Failed to run Global I-O Pack simulation");
      });
    });

    document.querySelector("#reload-plugins-btn")?.addEventListener("click", () => {
      runPluginReload().catch((error) => {
        renderError(error instanceof Error ? error.message : "Failed to reload plugins");
      });
    });
  }

  async function runPluginReload() {
    isReloadingPlugins = true;
    rerenderCockpitNavigation("#reload-plugins-btn");

    try {
      if (activeRuntimeMode === BACKEND_MODE) {
        const response = await fetch("/plugins/reload", { method: "POST" });
        if (response.ok) {
          lastPluginReport = await response.json();
        } else {
          lastPluginReport = evaluatePluginsLocal();
        }
      } else {
        lastPluginReport = evaluatePluginsLocal();
      }
    } catch (err) {
      lastPluginReport = evaluatePluginsLocal();
    } finally {
      isReloadingPlugins = false;
      cockpitUiState.activeWorkspace = "ingest";
      cockpitUiState.ingestTab = "plugins";
      rerenderCockpitNavigation("#reload-plugins-btn");
    }
  }

  async function runMonteCarloSimulation() {
    syncFormDraftsFromDom();
    isRunningMonteCarlo = true;
    rerenderCockpitNavigation("#run-monte-carlo-btn");

    try {
      if (activeRuntimeMode === BACKEND_MODE) {
        const response = await fetch("/simulation/monte-carlo", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            iterations: monteCarloIterations,
            shock_variance: monteCarloVariance,
            confidence_level: 0.95,
            manual_inputs: manualInputs
          })
        });
        if (response.ok) {
          lastMonteCarloReport = await response.json();
        } else {
          lastMonteCarloReport = runMonteCarloSimulationLocal(monteCarloIterations, monteCarloVariance);
        }
      } else {
        lastMonteCarloReport = runMonteCarloSimulationLocal(monteCarloIterations, monteCarloVariance);
      }
    } catch (err) {
      lastMonteCarloReport = runMonteCarloSimulationLocal(monteCarloIterations, monteCarloVariance);
    } finally {
      isRunningMonteCarlo = false;
      cockpitUiState.activeWorkspace = "scenario";
      cockpitUiState.scenarioAccordion = "montecarlo";
      rerenderCockpitNavigation("#run-monte-carlo-btn");
    }
  }

  async function runGlobalPackSimulation() {
    isRunningGlobalPack = true;
    rerenderCockpitNavigation("#run-global-pack-btn");
    try {
      if (activeRuntimeMode === BACKEND_MODE) {
        const packRoute = selectedGlobalPackId === "global-oecd-icio"
          ? "/packs/global-oecd-icio/simulate"
          : `/packs/${encodeURIComponent(selectedGlobalPackId)}/simulate`;
        lastGlobalPackSim = await fetchBackendJson(packRoute, {
          method: "POST",
          body: JSON.stringify({
            shock_node_id: selectedGlobalPackNode,
            shock_magnitude: globalPackShockMag,
            steps: 4
          })
        });
        if (lastGlobalPackSim?.spectral) {
          lastSpectralReport = {
            ...lastGlobalPackSim.spectral,
            backend_engine: lastGlobalPackSim.backend_engine
          };
        }
        if (lastGlobalPackSim?.scenario_result) {
          activePackGraphMode = true;
          selectedNodeId = selectedGlobalPackNode;
          activeGraph = normalizeGraph(lastGlobalPackSim.scenario_result.graph);
          activeEvent = normalizeEvent(lastGlobalPackSim.scenario_result.event);
          cockpitUiState.activeWorkspace = "scenario";
          cockpitUiState.scenarioAccordion = "globalpack";
          renderScenarioResult(lastGlobalPackSim.scenario_result);
          return;
        }
      } else {
        lastGlobalPackSim = {
          pack_id: "global-oecd-icio",
          backend_engine: "Local Fallback (Backend offline)",
          spectral: { jacobian_spectral_radius: "offline", ihara_nonbacktracking_radius: "offline" },
          nodes: [
            { node_id: selectedGlobalPackNode, stress: globalPackShockMag, delta: globalPackShockMag, stressed_icr: 2.8 }
          ]
        };
      }
    } finally {
      isRunningGlobalPack = false;
      cockpitUiState.activeWorkspace = "scenario";
      cockpitUiState.scenarioAccordion = "globalpack";
      rerenderCockpitNavigation("#run-global-pack-btn");
    }
  }

  async function runAnomalyRadarScan() {
    isScanningAnomalyRadar = true;
    rerenderCockpitNavigation("#trigger-radar-scan-btn");

    try {
      if (activeRuntimeMode === BACKEND_MODE) {
        try {
          lastAnomalyRadarReport = await fetchBackendJson("/telemetry/radar");
        } catch {
          lastAnomalyRadarReport = evaluateAnomalyRadarLocal();
        }
      } else {
        lastAnomalyRadarReport = evaluateAnomalyRadarLocal();
      }
    } catch (err) {
      lastAnomalyRadarReport = evaluateAnomalyRadarLocal();
    } finally {
      isScanningAnomalyRadar = false;
      cockpitUiState.activeWorkspace = "ingest";
      cockpitUiState.ingestTab = "radar";
      rerenderCockpitNavigation("#trigger-radar-scan-btn");
    }
  }

  function syncFormDraftsFromDom() {
    const presetEl = document.querySelector("#scenario-preset");
    if (presetEl) selectedEventId = presetEl.value;
    const fixtureEl = document.querySelector("#fixture-signal-select");
    if (fixtureEl) selectedFixtureSignalIndex = Number(fixtureEl.value);
    const liveSeriesEl = document.querySelector("#live-series-id-input");
    if (liveSeriesEl) liveSeriesIdInput = liveSeriesEl.value;
    const newsTextEl = document.querySelector("#news-text-input");
    if (newsTextEl) newsSynthesizerText = newsTextEl.value;
    const strategyEl = document.querySelector("#news-prompt-strategy");
    if (strategyEl) newsPromptStrategy = strategyEl.value;
    const eventTextEl = document.querySelector("#event-text-input");
    if (eventTextEl) eventInputText = eventTextEl.value;

    const usRateEl = document.querySelector("#contagion-us-rate-input");
    if (usRateEl) regionalSimRequest.us_rate_shock_bps = parseFloat(usRateEl.value) || 0;
    const tradeEl = document.querySelector("#contagion-trade-shock-input");
    if (tradeEl) regionalSimRequest.global_trade_shock_pct = parseFloat(tradeEl.value) || 0;
    const sentimentEl = document.querySelector("#contagion-sentiment-input");
    if (sentimentEl) regionalSimRequest.risk_off_sentiment = parseFloat(sentimentEl.value) || 0;

    document.querySelectorAll("[data-manual-input]").forEach((input) => {
      const name = input.dataset.manualInput;
      if (name in manualInputs) {
        manualInputs[name] = Math.max(0, Math.min(1, parseFloat(input.value) || 0));
      }
    });
  }

  async function runRegionalContagionSimulation() {
    syncFormDraftsFromDom();
    isSimulatingRegional = true;
    rerenderCockpitNavigation("#simulate-contagion-btn");

    try {
      if (activeRuntimeMode === BACKEND_MODE) {
        const response = await fetch("/contagion/simulate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(regionalSimRequest)
        });
        if (response.ok) {
          lastRegionalReport = await response.json();
        } else {
          lastRegionalReport = simulateRegionalContagionLocal(regionalSimRequest);
        }
      } else {
        lastRegionalReport = simulateRegionalContagionLocal(regionalSimRequest);
      }
    } catch (err) {
      lastRegionalReport = simulateRegionalContagionLocal(regionalSimRequest);
    } finally {
      isSimulatingRegional = false;
      cockpitUiState.activeWorkspace = "ingest";
      cockpitUiState.ingestTab = "contagion";
      rerenderCockpitNavigation("#simulate-contagion-btn");
    }
  }

  async function runNewsSynthesis() {
    syncFormDraftsFromDom();
    if (!newsSynthesizerText.trim()) return;

    isSynthesizingNews = true;
    rerenderCockpitNavigation("#synthesize-news-btn");

    try {
      if (activeRuntimeMode === BACKEND_MODE) {
        const response = await fetch("/synthesis/synthesize", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            text: newsSynthesizerText,
            prompt_strategy: newsPromptStrategy,
            ollama_model: "llama3"
          })
        });
        if (response.ok) {
          lastNewsSynthesis = await response.json();
        } else {
          lastNewsSynthesis = synthesizeNewsLocal(newsSynthesizerText, newsPromptStrategy);
        }
      } else {
        lastNewsSynthesis = synthesizeNewsLocal(newsSynthesizerText, newsPromptStrategy);
      }
    } catch (err) {
      lastNewsSynthesis = synthesizeNewsLocal(newsSynthesizerText, newsPromptStrategy);
    } finally {
      isSynthesizingNews = false;
      cockpitUiState.activeWorkspace = "ingest";
      cockpitUiState.ingestTab = "synthesizer";
      rerenderCockpitNavigation("#synthesize-news-btn");
    }
  }

  function bindRunHistoryControls() {
    document.querySelectorAll(".run-history-row[data-run-id]").forEach((button) => {
      button.addEventListener("click", () => {
        const runId = button.dataset.runId;
        selectedHistoryRunId = selectedHistoryRunId === runId ? null : runId;
        // Cockpit workspace behavior rule: selecting a history run remains
        // in the History workspace.
        cockpitUiState.activeWorkspace = "history";
        rerenderCockpitNavigation(`.run-history-row[data-run-id="${runId}"]`);
      });
    });

    document.querySelectorAll("[data-export-run-id]").forEach((button) => {
      button.addEventListener("click", () => {
        exportRunReport(button.dataset.exportRunId);
      });
    });

    runHistory.forEach((run) => {
      document.querySelector(`#compare-run-${run.runId}`)?.addEventListener("change", () => {
        toggleScenarioMatrixSelection(run.runId);
        cockpitUiState.activeWorkspace = "history";
        rerenderCockpitNavigation(`#compare-run-${run.runId}`);
      });
    });

    document.querySelector("#build-scenario-matrix")?.addEventListener("click", () => {
      buildScenarioMatrixFromSelection();
      // Cockpit workspace behavior rule: building a matrix remains in the
      // History workspace.
      cockpitUiState.activeWorkspace = "history";
      rerenderCockpitNavigation("#build-scenario-matrix");
    });
  }

  function toggleScenarioMatrixSelection(runId) {
    if (comparisonMatrixSelection.has(runId)) {
      comparisonMatrixSelection.delete(runId);
      return;
    }
    if (comparisonMatrixSelection.size >= SCENARIO_MATRIX_MAX_RUNS) {
      scenarioMatrixMessage = `You can select at most ${SCENARIO_MATRIX_MAX_RUNS} runs to compare.`;
      return;
    }
    comparisonMatrixSelection.add(runId);
  }

  function buildScenarioMatrixFromSelection() {
    const selectedIds = [...comparisonMatrixSelection];
    if (selectedIds.length < SCENARIO_MATRIX_MIN_RUNS) {
      scenarioMatrixMessage = `Select at least ${SCENARIO_MATRIX_MIN_RUNS} runs to compare.`;
      scenarioMatrixRunIds = null;
      return;
    }
    if (selectedIds.length > SCENARIO_MATRIX_MAX_RUNS) {
      scenarioMatrixMessage = `Select at most ${SCENARIO_MATRIX_MAX_RUNS} runs to compare.`;
      scenarioMatrixRunIds = null;
      return;
    }
    scenarioMatrixRunIds = selectedIds;
    scenarioMatrixMessage = null;
  }

  // Exportable Scenario Report V0: read-only export of a stored run. This
  // never reruns a scenario, never mutates run history, and never triggers
  // a full re-render of the application shell.
  function exportRunReport(runId) {
    const statusEl = document.querySelector("#export-status");
    const run = runHistory.find((candidate) => candidate.runId === runId);

    if (!run) {
      if (statusEl) statusEl.textContent = "Export failed: run not found in history.";
      return;
    }

    const result = window.EconomicMyceliumReport?.downloadScenarioReport(run) ?? {
      ok: false,
      error: "Report export module is unavailable."
    };

    if (statusEl) {
      statusEl.textContent = result.ok
        ? `Exported ${result.filename}`
        : `Export failed: ${result.error}`;
    }
  }

  function bindNodeSelection(
    baselineNodes,
    currentNodes,
    edgeImpacts,
    event,
    scenarioApplied,
    scenarioView = null,
    organicMap = null
  ) {
    document.querySelectorAll(".node-button").forEach((button) => {
      button.addEventListener("click", () => {
        selectedNodeId = button.dataset.nodeId ?? selectedNodeId;
        selectedEdgeKey = null;
        document.querySelectorAll(".node-button").forEach((nodeButton) => {
          nodeButton.setAttribute(
            "aria-pressed",
            String(nodeButton.dataset.nodeId === selectedNodeId)
          );
        });
        renderInspector(
          baselineNodes,
          currentNodes,
          edgeImpacts,
          event,
          scenarioApplied,
          scenarioView,
          organicMap
        );
        updateTraceSelection(selectedNodeId);
      });
      button.addEventListener("mouseenter", () => {
        showMapNodeTooltip(organicMap?.nodes.get(button.dataset.nodeId));
      });
      button.addEventListener("focus", () => {
        showMapNodeTooltip(organicMap?.nodes.get(button.dataset.nodeId));
      });
    });

    document.querySelectorAll(".edge[data-edge-key]").forEach((edgeElement) => {
      const selectEdge = () => {
        selectedEdgeKey = edgeElement.dataset.edgeKey ?? null;
        renderInspector(
          baselineNodes,
          currentNodes,
          edgeImpacts,
          event,
          scenarioApplied,
          scenarioView,
          organicMap
        );
        updateTraceSelection(selectedEdgeKey);
      };
      edgeElement.addEventListener("click", selectEdge);
      edgeElement.addEventListener("keydown", (keyboardEvent) => {
        if (keyboardEvent.key === "Enter" || keyboardEvent.key === " ") {
          keyboardEvent.preventDefault();
          selectEdge();
        }
      });
      edgeElement.addEventListener("mouseenter", () => {
        showMapEdgeTooltip(organicMap?.edges.get(edgeElement.dataset.edgeKey));
      });
      edgeElement.addEventListener("focus", () => {
        showMapEdgeTooltip(organicMap?.edges.get(edgeElement.dataset.edgeKey));
      });
    });
  }

  function renderInspector(
    baselineNodes,
    currentNodes,
    edgeImpacts,
    event,
    scenarioApplied,
    scenarioView = null,
    organicMap = null
  ) {
    const inspector = document.querySelector("#inspector");
    const selectedEdge = selectedEdgeKey ? organicMap?.edges.get(selectedEdgeKey) : null;

    if (inspector && selectedEdge) {
      inspector.innerHTML = renderOrganicEdgeInspector(selectedEdge);
      return;
    }
    const node =
      currentNodes.find((candidate) => candidate.id === selectedNodeId) ??
      currentNodes[0];
    const baselineNode =
      baselineNodes.find((candidate) => candidate.id === node?.id) ?? node;
    const backendChange = scenarioView?.baseline_changes?.find(
      (change) => change.node_id === node.id
    );

    if (!inspector || !node || !baselineNode) {
      return;
    }

    const band = getStressBand(node.stress);
    const isSector = Boolean(node.gics_code || node.gics_sector);
    const isCorridor = Boolean(node.throughput_capacity_pct !== undefined && node.throughput_capacity_pct !== null);

    const metrics = [
      ["Stress signal", formatStress(node.stress)],
      ["Baseline stress", formatStress(baselineNode.stress)],
      [
        "Macro pressure change",
        formatSignedStress(backendChange?.change ?? node.stress - baselineNode.stress)
      ],
      ["Liquidity", formatStress(node.liquidity)],
      ["Inflation heat", formatStress(node.inflation_heat)],
      ["Credit stress", formatStress(node.credit_stress)],
      ["Volatility", formatStress(node.volatility)],
      ["Growth pressure", formatStress(node.growth_pressure)]
    ];

    if (isSector) {
      metrics.push(
        ["GICS Code", node.gics_code ?? "—"],
        ["GICS Sector", node.gics_sector ?? "—"],
        ["Leverage Ratio", node.leverage_ratio ? `${node.leverage_ratio}x` : "—"],
        ["Beta Sensitivity", node.beta_sensitivity ? `${node.beta_sensitivity}` : "—"],
        ["Parent Cluster", node.parent_cluster ? titleCase(node.parent_cluster) : "—"]
      );
    } else if (isCorridor) {
      metrics.push(
        ["Throughput Cap", node.throughput_capacity_pct !== undefined && node.throughput_capacity_pct !== null ? `${Math.round(node.throughput_capacity_pct * 100)}%` : "—"],
        ["Transit Delay", node.transit_delay_days ? `${node.transit_delay_days} days` : "0 days"],
        ["Freight Multiplier", node.freight_rate_multiplier ? `${node.freight_rate_multiplier}x` : "1.0x"],
        ["Chokepoint Type", node.chokepoint_type ? titleCase(node.chokepoint_type) : "Corridor Hub"]
      );
    }

    inspector.innerHTML = `
      <div class="inspector-heading">
        <p class="eyebrow">${isSector ? "GICS Sector Node" : isCorridor ? "Supply Chain Corridor" : "Selected Node"}</p>
        <h2>${node.label}</h2>
        <span class="stress-pill ${band}">${titleCase(band)} stress</span>
        <span class="${isSector ? "gics-chip" : isCorridor ? "corridor-chip" : "cluster-pill"}">${isSector ? escapeHtml(node.gics_sector ?? "Sector") : isCorridor ? "Supply Chain Corridor" : titleCase(node.cluster)}</span>
      </div>

      <p class="node-description">${node.description}</p>

      <div class="metric-grid">
        ${metrics
          .map(
            ([label, value]) => `
              <div class="metric-tile">
                <span>${label}</span>
                <strong>${value}</strong>
              </div>
            `
          )
          .join("")}
      </div>

      <section class="evidence-block">
        <h3>Causal Path</h3>
        ${renderCausalPath(
          node,
          currentNodes,
          edgeImpacts,
          event,
          scenarioApplied,
          scenarioView
        )}
      </section>

      <section class="evidence-block">
        <h3>Evidence</h3>
        <ul>
          ${node.evidence.map((item) => `<li>${item}</li>`).join("")}
        </ul>
      </section>

      ${renderPathSensitivityInspectorCard(node.id)}
      ${renderFinancialFragilityCard(node)}
    `;
  }

  const SECTOR_DEBT_PROFILES_LOCAL = {
    gics_software: { short1y: 0.15, med3y: 0.35, long5y: 0.50, coupon: 4.2, icrBase: 8.5 },
    gics_hardware_semi: { short1y: 0.20, med3y: 0.40, long5y: 0.40, coupon: 4.5, icrBase: 6.2 },
    gics_it_services: { short1y: 0.25, med3y: 0.45, long5y: 0.30, coupon: 4.8, icrBase: 5.4 },
    gics_banks: { short1y: 0.40, med3y: 0.35, long5y: 0.25, coupon: 3.8, icrBase: 3.8 },
    gics_diversified_financials: { short1y: 0.35, med3y: 0.40, long5y: 0.25, coupon: 5.1, icrBase: 4.1 },
    gics_insurance: { short1y: 0.15, med3y: 0.30, long5y: 0.55, coupon: 4.6, icrBase: 5.8 },
    gics_oil_gas_exploration: { short1y: 0.30, med3y: 0.45, long5y: 0.25, coupon: 6.5, icrBase: 3.2 },
    gics_oil_gas_equipment: { short1y: 0.35, med3y: 0.45, long5y: 0.20, coupon: 7.2, icrBase: 2.6 },
    gics_renewable_energy: { short1y: 0.28, med3y: 0.42, long5y: 0.30, coupon: 5.8, icrBase: 3.4 },
    gics_aerospace_defense: { short1y: 0.12, med3y: 0.28, long5y: 0.60, coupon: 4.0, icrBase: 6.5 },
    gics_building_products: { short1y: 0.32, med3y: 0.48, long5y: 0.20, coupon: 5.9, icrBase: 2.9 },
    gics_transportation: { short1y: 0.25, med3y: 0.45, long5y: 0.30, coupon: 5.4, icrBase: 3.6 },
    gics_automotive: { short1y: 0.35, med3y: 0.40, long5y: 0.25, coupon: 6.2, icrBase: 2.5 },
    gics_retail: { short1y: 0.38, med3y: 0.42, long5y: 0.20, coupon: 6.0, icrBase: 2.8 },
    gics_hotels_leisure: { short1y: 0.40, med3y: 0.40, long5y: 0.20, coupon: 6.8, icrBase: 2.2 },
    gics_food_beverage: { short1y: 0.15, med3y: 0.35, long5y: 0.50, coupon: 4.1, icrBase: 7.2 },
    gics_household_products: { short1y: 0.12, med3y: 0.38, long5y: 0.50, coupon: 4.3, icrBase: 7.8 },
    gics_pharmaceuticals: { short1y: 0.10, med3y: 0.30, long5y: 0.60, coupon: 3.9, icrBase: 8.0 },
    gics_biotechnology: { short1y: 0.22, med3y: 0.38, long5y: 0.40, coupon: 5.5, icrBase: 4.5 },
    gics_healthcare_equipment: { short1y: 0.14, med3y: 0.36, long5y: 0.50, coupon: 4.2, icrBase: 6.8 },
    gics_metals_mining: { short1y: 0.30, med3y: 0.45, long5y: 0.25, coupon: 5.8, icrBase: 3.1 },
    gics_chemicals: { short1y: 0.26, med3y: 0.44, long5y: 0.30, coupon: 5.2, icrBase: 3.7 },
    gics_utilities: { short1y: 0.20, med3y: 0.35, long5y: 0.45, coupon: 4.4, icrBase: 3.0 },
    gics_reits: { short1y: 0.42, med3y: 0.38, long5y: 0.20, coupon: 5.6, icrBase: 1.9 }
  };

  function renderFinancialFragilityCard(node) {
    if (!node.gics_code && !node.gics_sector) return "";
    const profile = SECTOR_DEBT_PROFILES_LOCAL[node.id] || { short1y: 0.25, med3y: 0.45, long5y: 0.30, coupon: 5.0, icrBase: 3.5 };
    const leverage = node.leverage_ratio || 2.5;
    const stress = node.stress || 0.0;
    const rateShockBps = 150.0;

    const refiSpreadBps = rateShockBps * (0.8 + 0.4 * (leverage / 3.0));
    const ebitdaDecay = Math.max(0.05, 1.0 - (0.5 * stress));
    const interestMultiplier = 1.0 + (profile.short1y * (refiSpreadBps / 10000.0) / (profile.coupon / 100.0));
    const icrStressed = Math.max(0.1, (profile.icrBase * ebitdaDecay) / interestMultiplier).toFixed(2);

    const levComp = Math.min(1.0, leverage / 5.0) * 0.35;
    const icrComp = Math.max(0.0, Math.min(1.0, (2.5 - parseFloat(icrStressed)) / 2.5)) * 0.45;
    const refiComp = Math.min(1.0, profile.short1y * (stress + 0.2)) * 0.20;
    const fragilityScore = Math.min(1.0, Math.max(0.0, levComp + icrComp + refiComp)).toFixed(3);

    let flag = "SAFE";
    let flagClass = "fragility-safe";
    if (parseFloat(icrStressed) < 1.0 || parseFloat(fragilityScore) >= 0.75) {
      flag = "DEBT DISTRESS";
      flagClass = "fragility-distress";
    } else if (parseFloat(icrStressed) < 1.5 || parseFloat(fragilityScore) >= 0.55) {
      flag = "ELEVATED RISK";
      flagClass = "fragility-elevated";
    } else if (parseFloat(icrStressed) < 2.5 || parseFloat(fragilityScore) >= 0.35) {
      flag = "WATCHLIST";
      flagClass = "fragility-watchlist";
    }

    return `
      <section class="evidence-block fragility-inspector-card" aria-label="Financial Fragility & Debt Maturity Card">
        <h3>Corporate Debt & Fragility</h3>
        <div class="fragility-score-header">
          <div>
            <span class="fragility-label">Fragility Score (FFI)</span>
            <strong class="fragility-val">${fragilityScore}</strong>
          </div>
          <span class="distress-badge ${flagClass}">${flag}</span>
        </div>
        <div class="metric-grid">
          <div class="metric-tile">
            <span>Base ICR</span>
            <strong>${profile.icrBase.toFixed(1)}x</strong>
          </div>
          <div class="metric-tile">
            <span>Stressed ICR</span>
            <strong>${icrStressed}x</strong>
          </div>
          <div class="metric-tile">
            <span>Refi Spread</span>
            <strong>+${refiSpreadBps.toFixed(0)} bps</strong>
          </div>
          <div class="metric-tile">
            <span>Avg Coupon</span>
            <strong>${profile.coupon.toFixed(1)}%</strong>
          </div>
        </div>

        <div class="debt-maturity-wall">
          <div class="debt-wall-title">Debt Maturity Wall</div>
          <div class="debt-wall-bar">
            <div class="debt-segment short-term" style="width: ${Math.round(profile.short1y * 100)}%" title="<= 1 Year: ${Math.round(profile.short1y * 100)}%"></div>
            <div class="debt-segment med-term" style="width: ${Math.round(profile.med3y * 100)}%" title="2-3 Years: ${Math.round(profile.med3y * 100)}%"></div>
            <div class="debt-segment long-term" style="width: ${Math.round(profile.long5y * 100)}%" title="> 3 Years: ${Math.round(profile.long5y * 100)}%"></div>
          </div>
          <div class="debt-wall-legend">
            <span><i class="legend-short"></i> &le;1Y (${Math.round(profile.short1y * 100)}%)</span>
            <span><i class="legend-med"></i> 2-3Y (${Math.round(profile.med3y * 100)}%)</span>
            <span><i class="legend-long"></i> &gt;3Y (${Math.round(profile.long5y * 100)}%)</span>
          </div>
        </div>
      </section>
    `;
  }

  function renderPathSensitivityInspectorCard(nodeId) {
    if (!activeGraph) return "";
    const report = calculatePathSensitivityLocal(activeGraph, "rates", nodeId);
    if (!report || !report.dominant_path) return "";
    const dom = report.dominant_path;
    return `
      <div class="path-sensitivity-panel" aria-label="Path Sensitivity Inspector Card">
        <div class="path-sensitivity-title">
          <span>Path Sensitivity (Rates to ${escapeHtml(nodeId)})</span>
        </div>
        <div class="sensitivity-metric-grid">
          <div class="sensitivity-metric-card">
            <span>Attenuation</span>
            <strong>${(dom.attenuation_factor * 100).toFixed(1)}%</strong>
          </div>
          <div class="sensitivity-metric-card">
            <span>Marginal Sens.</span>
            <strong>${dom.marginal_sensitivity >= 0 ? "+" : ""}${dom.marginal_sensitivity.toFixed(2)}</strong>
          </div>
          <div class="sensitivity-metric-card">
            <span>Wave Latency</span>
            <strong>${dom.wave_latency} wave(s)</strong>
          </div>
        </div>
        <p class="manual-inputs-note">Bottleneck: <span class="bottleneck-badge">${escapeHtml(dom.primary_bottleneck)}</span></p>
      </div>
    `;
  }

  function showMapNodeTooltip(mapNode) {
    const tooltip = document.querySelector("#map-tooltip");
    if (!tooltip || !mapNode) return;
    tooltip.innerHTML = `<strong>${mapNode.node.label}</strong><span>${titleCase(mapNode.role)} · Stress ${formatStress(mapNode.node.stress)} · Delta ${formatSignedStress(mapNode.delta)} · Confidence ${formatStress(mapNode.confidence)}</span><p>${mapNode.reason}</p>`;
  }

  function showMapEdgeTooltip(mapEdge) {
    const tooltip = document.querySelector("#map-tooltip");
    if (!tooltip || !mapEdge) return;
    tooltip.innerHTML = `<strong>${mapEdge.source?.label ?? mapEdge.edge.source} to ${mapEdge.target?.label ?? mapEdge.edge.target}</strong><span>${mapEdge.role === "traced" ? "Traced tendril" : "Untraced connection"} · Stress contribution ${formatSignedStress(mapEdge.contribution)} · Confidence ${formatStress(mapEdge.confidence)}</span><p>${mapEdge.reason}</p>`;
  }

  function updateTraceSelection(selectionKey) {
    document.querySelectorAll("[data-trace-node], [data-trace-edge]").forEach((item) => {
      const nodeMatch = item.dataset.traceNode === selectionKey;
      const edgeMatch = item.dataset.traceEdge === selectionKey;
      item.classList.toggle("trace-selected", nodeMatch || edgeMatch);
    });
  }

  function renderOrganicEdgeInspector(mapEdge) {
    const sourceLabel = mapEdge.source?.label ?? mapEdge.edge.source;
    const targetLabel = mapEdge.target?.label ?? mapEdge.edge.target;
    return `
      <div class="inspector-heading">
        <p class="eyebrow">Selected Tendril</p>
        <h2>${sourceLabel} to ${targetLabel}</h2>
        <span class="stress-pill ${mapEdge.role === "traced" ? "elevated" : "neutral"}">${mapEdge.role === "traced" ? "Traced transmission" : "No material trace"}</span>
      </div>
      <div class="metric-grid">
        <div class="metric-tile"><span>Contribution</span><strong>${formatSignedStress(mapEdge.contribution)}</strong></div>
        <div class="metric-tile"><span>Confidence</span><strong>${formatStress(mapEdge.confidence)}</strong></div>
        <div class="metric-tile"><span>Relationship</span><strong>${titleCase(mapEdge.edge.relationship_type)}</strong></div>
        <div class="metric-tile"><span>State</span><strong>${mapEdge.role === "traced" ? "Material path" : "Calm connection"}</strong></div>
      </div>
      <section class="evidence-block"><h3>Deterministic reason</h3><p class="causal-note">${mapEdge.reason}</p></section>
    `;
  }

  function renderCausalPath(
    node,
    currentNodes,
    edgeImpacts,
    event,
    scenarioApplied,
    scenarioView = null
  ) {
    const backendPaths = scenarioView?.causal_paths?.filter(
      (path) => path.node_id === node.id
    );

    if (backendPaths?.length) {
      return renderBackendCausalPath(backendPaths, scenarioApplied);
    }

    if (!scenarioApplied) {
      return `<p class="causal-note">Baseline state before scenario propagation.</p>`;
    }

    const directShocks = event.shocks.filter((shock) => shock.nodeId === node.id);
    const sourceById = new Map(currentNodes.map((candidate) => [candidate.id, candidate]));
    const incomingBranches = edgeImpacts
      .filter((impact) => impact.active && impact.target === node.id)
      .filter((impact) => Math.abs(impact.contribution) >= 0.01)
      .sort((a, b) => Math.abs(b.contribution) - Math.abs(a.contribution))
      .slice(0, 3);

    const directItems = directShocks
      .map(
        (shock) => `
          <li>
            <strong>Direct scenario shock</strong>
            <p>${shock.note}</p>
            <span>+${formatStress(shock.shock)}</span>
          </li>
        `
      )
      .join("");

    const branchItems = incomingBranches
      .map((impact) => {
        const source = sourceById.get(impact.source);

        return `
          <li>
            <strong>${source?.label ?? impact.source} to ${node.label}</strong>
            <p>${impact.explanation} Confidence ${formatStress(impact.confidence)}.</p>
            <span>${formatSignedStress(impact.contribution)}</span>
          </li>
        `;
      })
      .join("");

    if (!directItems && !branchItems) {
      return `<p class="causal-note">No active causal path reached this node in the current scenario wave.</p>`;
    }

    return `<ul class="causal-list">${directItems}${branchItems}</ul>`;
  }

  function renderBackendCausalPath(paths, scenarioApplied) {
    if (!scenarioApplied) {
      const baselinePath = paths.find((path) => path.path_type === "baseline");
      return `<p class="causal-note">${baselinePath?.explanation ?? "Baseline state before scenario propagation."}</p>`;
    }

    const pathItems = paths
      .filter((path) => path.path_type !== "baseline")
      .slice(0, 4)
      .map(
        (path) => `
          <li>
            <strong>${path.title}</strong>
            <p>${path.explanation} Confidence ${formatStress(path.confidence)}.</p>
            <span>${formatSignedStress(path.contribution)}</span>
          </li>
        `
      )
      .join("");

    if (!pathItems) {
      return `<p class="causal-note">No active causal path reached this node in the current scenario wave.</p>`;
    }

    return `<ul class="causal-list">${pathItems}</ul>`;
  }

  function getCurvedPath(source, target) {
    const midX = (source.x + target.x) / 2;
    const midY = (source.y + target.y) / 2;
    const dx = target.x - source.x;
    const dy = target.y - source.y;
    const length = Math.max(1, Math.hypot(dx, dy));
    const normalX = (-dy / length) * 4.5;
    const normalY = (dx / length) * 4.5;

    return `M ${source.x} ${source.y} Q ${midX + normalX} ${midY + normalY} ${target.x} ${target.y}`;
  }

  function titleCase(value) {
    return value.replace(/_/g, " ").replace(/\b\w/g, (match) => match.toUpperCase());
  }

  function formatStress(value) {
    return roundScore(value).toFixed(2);
  }

  function formatSignedStress(value) {
    const rounded = roundScore(value);
    const sign = rounded > 0 ? "+" : "";
    return `${sign}${rounded.toFixed(2)}`;
  }

  function normalizeBoundedScore(value, scale) {
    return roundScore(clampScore(normalizeScore(Number(value), scale)));
  }

  function normalizeScore(value, scale) {
    return value / scale;
  }

  function getNodeScale(nodes) {
    return nodes.some((node) =>
      [
        node.stress,
        node.liquidity,
        node.inflation_heat,
        node.credit_stress,
        node.volatility,
        node.growth_pressure,
        node.resilience
      ].some((value) => value > SCORE_MAX)
    )
      ? LEGACY_PERCENT_SCALE
      : NORMALIZED_SCALE;
  }

  function getEventScale(event) {
    return event.shocks.some((shock) => shock.shock > SCORE_MAX)
      ? LEGACY_PERCENT_SCALE
      : NORMALIZED_SCALE;
  }

  function clampScore(value) {
    return Math.max(SCORE_MIN, Math.min(SCORE_MAX, value));
  }

  function roundScore(value) {
    return Math.round(value * 100) / 100;
  }

  function isNormalizedScore(value) {
    return value >= SCORE_MIN && value <= SCORE_MAX;
  }

  function renderError(message) {
    if (app) {
      app.innerHTML = `<div class="loading error">${message}</div>`;
    }
  }

  try {
    boot().catch((error) => {
      renderError(error instanceof Error ? error.message : "Failed to boot app");
    });
  } catch (error) {
    renderError(error instanceof Error ? error.message : "Failed to boot app");
  }
})();
