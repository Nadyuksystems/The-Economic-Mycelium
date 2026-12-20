// Exportable Scenario Report V0
//
// Pure report-model builder + HTML serializer + a thin browser download
// adapter. This module reads only the stored scenario-run snapshot that the
// app already attaches to each run-history entry (see app.js
// buildRunHistoryEntry). It never reruns a scenario, never re-maps an event,
// and never recalculates causal traces — it only formats what was already
// computed and stored at run time.
(() => {
  const REPORT_VERSION_LABEL = "Economic Mycelium Scenario Report V0";
  const STRESSED_BAND_THRESHOLD = 0.4;
  const CLUSTER_UNAVAILABLE = "unavailable";
  const MAX_FILENAME_SLUG_LENGTH = 60;

  const METHOD_AND_LIMITATIONS = [
    "This report reflects a modeled scenario, not a real-world forecast or observation.",
    "Results depend on the current graph, rules, weights, event-to-shock mappings, and user inputs at the time the run was produced.",
    "Manual event ingestion uses deterministic keyword-mapping rules, not natural-language understanding.",
    "Confidence values represent model confidence or mapping confidence, not certainty.",
    "Modeled causal relationships shown in this report are analytical hypotheses, not verified real-world causation.",
    "When provenance is labeled live, shocks were derived from latest-known-good official snapshots available locally at run time; otherwise sample or fixture data was used.",
    "Freshness summaries reflect local SLA audit state at report generation time and do not trigger new network fetches.",
    "This report does not constitute investment, legal, accounting, tax, or policy advice.",
    "This report must not be used as an instruction to buy, sell, or hold a security."
  ];

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function isFiniteNumber(value) {
    return typeof value === "number" && Number.isFinite(value);
  }

  function roundTo(value, decimals) {
    const factor = 10 ** decimals;
    return Math.round(value * factor) / factor;
  }

  function formatNumber(value, decimals = 2) {
    return isFiniteNumber(value) ? value.toFixed(decimals) : "n/a";
  }

  function formatSigned(value, decimals = 2) {
    if (!isFiniteNumber(value)) return "n/a";
    const rounded = roundTo(value, decimals);
    const sign = rounded > 0 ? "+" : "";
    return `${sign}${rounded.toFixed(decimals)}`;
  }

  function formatPercent(value, decimals = 1) {
    return isFiniteNumber(value) ? `${value.toFixed(decimals)}%` : "n/a";
  }

  function getStressBand(stress) {
    if (!isFiniteNumber(stress)) return CLUSTER_UNAVAILABLE;
    if (stress < 0.25) return "stable";
    if (stress < 0.4) return "neutral";
    if (stress < 0.6) return "elevated";
    if (stress < 0.8) return "high";
    return "extreme";
  }

  function sanitizeFileNameSegment(value, fallback) {
    const cleaned = String(value ?? "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "");
    return cleaned || fallback;
  }

  function buildReportFileName(reportModel) {
    const slug = sanitizeFileNameSegment(reportModel?.header?.scenario_name, "unknown-scenario").slice(
      0,
      MAX_FILENAME_SLUG_LENGTH
    );
    const runId = sanitizeFileNameSegment(reportModel?.header?.run_id, "unknown-run").slice(
      0,
      MAX_FILENAME_SLUG_LENGTH
    );
    return `economic-mycelium-scenario-report-${slug}-${runId}.html`;
  }

  function percentChange(baseline, current) {
    if (!isFiniteNumber(baseline) || !isFiniteNumber(current) || baseline === 0) return null;
    return roundTo(((current - baseline) / Math.abs(baseline)) * 100, 2);
  }

  function computeLocalClusterSummary(nodes) {
    const groups = new Map();
    nodes.forEach((node) => {
      const group = groups.get(node.cluster) ?? {
        cluster: node.cluster,
        count: 0,
        baselineTotal: 0,
        currentTotal: 0
      };
      group.count += 1;
      group.baselineTotal += node.baseline_stress;
      group.currentTotal += node.current_stress;
      groups.set(node.cluster, group);
    });

    return [...groups.values()]
      .map((group) => {
        const aggregateStress = roundTo(group.currentTotal / group.count, 4);
        const baselineAverage = roundTo(group.baselineTotal / group.count, 4);
        const change = roundTo(aggregateStress - baselineAverage, 4);
        const status =
          change >= 0.05 ? "amplified" : change > 0 ? "absorbed" : change < 0 ? "dampened" : "stable";
        return {
          cluster: group.cluster,
          node_count: group.count,
          aggregate_stress: aggregateStress,
          baseline_change: change,
          confidence: null,
          status
        };
      })
      .sort(
        (a, b) => Math.abs(b.baseline_change) - Math.abs(a.baseline_change) || a.cluster.localeCompare(b.cluster)
      );
  }

  function buildNodes(run) {
    const baselineNodes = Array.isArray(run.baselineNodes) ? run.baselineNodes : [];
    const currentNodes = Array.isArray(run.currentNodes) ? run.currentNodes : [];
    const baselineById = new Map(baselineNodes.map((node) => [node.id, node]));
    const organicMap = run.organicMap ?? null;

    return currentNodes.map((node) => {
      const baseline = baselineById.get(node.id);
      const baselineStress = isFiniteNumber(baseline?.stress) ? baseline.stress : node.stress;
      const change = roundTo(node.stress - baselineStress, 4);
      const mapNode =
        organicMap?.nodes && typeof organicMap.nodes.get === "function" ? organicMap.nodes.get(node.id) : null;

      return {
        id: node.id,
        label: node.label,
        cluster: node.cluster,
        baseline_stress: baselineStress,
        current_stress: node.stress,
        absolute_change: change,
        percent_change: percentChange(baselineStress, node.stress),
        liquidity: node.liquidity ?? null,
        inflation_heat: node.inflation_heat ?? null,
        credit_stress: node.credit_stress ?? null,
        volatility: node.volatility ?? null,
        growth_pressure: node.growth_pressure ?? null,
        resilience: node.resilience ?? null,
        stress_band: getStressBand(node.stress),
        role: mapNode?.role ?? CLUSTER_UNAVAILABLE,
        confidence: isFiniteNumber(mapNode?.confidence)
          ? mapNode.confidence
          : isFiniteNumber(run.event?.confidence)
            ? run.event.confidence
            : null,
        reason: mapNode?.reason ?? null
      };
    });
  }

  function buildEdges(run, nodeLabelById) {
    const edges = Array.isArray(run.edges) ? run.edges : [];
    const edgeImpacts = Array.isArray(run.edgeImpacts) ? run.edgeImpacts : [];
    const organicMap = run.organicMap ?? null;

    return edges.map((edge) => {
      const key = `${edge.source}->${edge.target}`;
      const mapEdge =
        organicMap?.edges && typeof organicMap.edges.get === "function" ? organicMap.edges.get(key) : null;
      const impact = edgeImpacts.find((entry) => entry.source === edge.source && entry.target === edge.target);

      return {
        source: edge.source,
        source_label: nodeLabelById.get(edge.source) ?? edge.source,
        target: edge.target,
        target_label: nodeLabelById.get(edge.target) ?? edge.target,
        relationship_type: edge.relationship_type ?? null,
        direction: edge.direction ?? null,
        weight: isFiniteNumber(edge.weight) ? edge.weight : null,
        delay: isFiniteNumber(edge.delay) ? edge.delay : null,
        confidence: isFiniteNumber(edge.confidence) ? edge.confidence : null,
        modeled_impact: isFiniteNumber(mapEdge?.contribution)
          ? mapEdge.contribution
          : isFiniteNumber(impact?.contribution)
            ? impact.contribution
            : null,
        traced: mapEdge?.role === "traced",
        explanation: edge.explanation ?? null
      };
    });
  }

  function buildTopStressedNodes(run, nodes) {
    const scenarioView = run.scenarioView ?? null;
    const nodeById = new Map(nodes.map((node) => [node.id, node]));

    if (scenarioView?.top_stressed_nodes?.length) {
      return scenarioView.top_stressed_nodes.map((entry, index) => {
        const nodeRow = nodeById.get(entry.id);
        return {
          rank: index + 1,
          node_id: entry.id,
          label: entry.label,
          cluster: nodeRow?.cluster ?? entry.cluster ?? CLUSTER_UNAVAILABLE,
          stress: entry.stress,
          band: entry.band ?? getStressBand(entry.stress),
          baseline_change: nodeRow?.absolute_change ?? null,
          confidence: nodeRow?.confidence ?? null,
          driver: nodeRow?.reason ?? null
        };
      });
    }

    return [...nodes]
      .sort((a, b) => b.current_stress - a.current_stress || a.id.localeCompare(b.id))
      .slice(0, 10)
      .map((node, index) => ({
        rank: index + 1,
        node_id: node.id,
        label: node.label,
        cluster: node.cluster,
        stress: node.current_stress,
        band: node.stress_band,
        baseline_change: node.absolute_change,
        confidence: node.confidence,
        driver: node.reason
      }));
  }

  function buildClusterSummary(run, nodes) {
    const scenarioView = run.scenarioView ?? null;

    if (scenarioView?.cluster_stress_summary?.length) {
      const traceClusterByName = new Map(
        (scenarioView.causal_trace?.clusters ?? []).map((cluster) => [cluster.cluster, cluster])
      );
      return scenarioView.cluster_stress_summary.map((cluster) => {
        const trace = traceClusterByName.get(cluster.cluster);
        return {
          cluster: cluster.cluster,
          node_count: cluster.count,
          aggregate_stress: cluster.average_stress,
          baseline_change: trace?.change ?? null,
          confidence: trace?.confidence ?? null,
          status: trace?.response ?? CLUSTER_UNAVAILABLE
        };
      });
    }

    return computeLocalClusterSummary(nodes);
  }

  function buildCausalPaths(run, nodeLabelById, edgeRows) {
    const scenarioView = run.scenarioView ?? null;
    const causalTrace = scenarioView?.causal_trace ?? null;

    if (causalTrace?.paths?.length) {
      const traceNodeLabel = new Map(
        (causalTrace.node_changes ?? []).map((node) => [node.node_id, node.node_label])
      );
      return causalTrace.paths.map((path, index) => {
        const sequenceLabels = path.node_ids.map((id) => traceNodeLabel.get(id) ?? nodeLabelById.get(id) ?? id);
        return {
          path_id: path.root_shock_id ? `${path.root_shock_id}-${index + 1}` : `path-${index + 1}`,
          sequence_labels: sequenceLabels,
          origin_label: sequenceLabels[0] ?? CLUSTER_UNAVAILABLE,
          destination_label: sequenceLabels[sequenceLabels.length - 1] ?? CLUSTER_UNAVAILABLE,
          effect_order: path.effect_order ?? null,
          confidence: isFiniteNumber(path.confidence) ? path.confidence : null,
          explanation: path.reason ?? null,
          path_type: "modeled_causal_path"
        };
      });
    }

    return edgeRows
      .filter((edge) => edge.traced)
      .sort(
        (a, b) =>
          Math.abs(b.modeled_impact ?? 0) - Math.abs(a.modeled_impact ?? 0) || a.source.localeCompare(b.source)
      )
      .map((edge, index) => ({
        path_id: `local-path-${index + 1}`,
        sequence_labels: [edge.source_label, edge.target_label],
        origin_label: edge.source_label,
        destination_label: edge.target_label,
        effect_order: 1,
        confidence: edge.confidence,
        explanation: edge.explanation,
        path_type: "modeled_causal_path"
      }));
  }

  function buildEventFeed(run, nodeLabelById, edgeRows) {
    const scenarioView = run.scenarioView ?? null;

    if (scenarioView?.event_feed_entries?.length) {
      return scenarioView.event_feed_entries.map((entry, index) => ({
        sequence: index + 1,
        wave_label: entry.wave_label,
        kind: entry.kind,
        title: entry.title,
        body: entry.body,
        stress_delta: isFiniteNumber(entry.stress_delta) ? entry.stress_delta : null,
        confidence: isFiniteNumber(entry.confidence) ? entry.confidence : null
      }));
    }

    const event = run.event ?? null;
    if (!event) return [];

    const shockEntries = (event.shocks ?? []).map((shock, index) => ({
      sequence: index + 1,
      wave_label: `Wave ${(shock.delay ?? 0) + 1}`,
      kind: "shock",
      title: nodeLabelById.get(shock.nodeId) ?? shock.nodeId,
      body: shock.note ?? null,
      stress_delta: isFiniteNumber(shock.shock) ? shock.shock : null,
      confidence: isFiniteNumber(event.confidence) ? event.confidence : null
    }));

    const branchEntries = edgeRows
      .filter((edge) => edge.traced && Math.abs(edge.modeled_impact ?? 0) >= 0.06)
      .sort((a, b) => Math.abs(b.modeled_impact) - Math.abs(a.modeled_impact))
      .slice(0, 4)
      .map((edge, index) => ({
        sequence: shockEntries.length + index + 1,
        wave_label: "Causal path",
        kind: "causal_path",
        title: `${edge.source_label} to ${edge.target_label}`,
        body: edge.explanation ?? null,
        stress_delta: edge.modeled_impact,
        confidence: edge.confidence
      }));

    if (!run.scenarioApplied) {
      return [
        {
          sequence: 1,
          wave_label: "Baseline",
          kind: "baseline",
          title: "No scenario wave applied",
          body: "Node values show the stored baseline before event propagation.",
          stress_delta: 0,
          confidence: null
        },
        ...shockEntries.map((entry) => ({ ...entry, sequence: entry.sequence + 1 }))
      ];
    }

    return [...shockEntries, ...branchEntries];
  }

  function buildBaselineComparison(run, nodes) {
    const scenarioView = run.scenarioView ?? null;
    const nodeById = new Map(nodes.map((node) => [node.id, node]));

    if (scenarioView?.baseline_changes?.length) {
      return scenarioView.baseline_changes.map((change) => {
        const nodeRow = nodeById.get(change.node_id);
        return {
          node_id: change.node_id,
          label: change.label,
          cluster: nodeRow?.cluster ?? CLUSTER_UNAVAILABLE,
          baseline_stress: change.baseline_stress,
          current_stress: change.current_stress,
          absolute_change: change.change,
          percent_change: percentChange(change.baseline_stress, change.current_stress),
          direction: change.change > 0 ? "up" : change.change < 0 ? "down" : "unchanged",
          confidence: nodeRow?.confidence ?? null
        };
      });
    }

    return nodes
      .filter((node) => Math.abs(node.absolute_change) >= 0.005)
      .map((node) => ({
        node_id: node.id,
        label: node.label,
        cluster: node.cluster,
        baseline_stress: node.baseline_stress,
        current_stress: node.current_stress,
        absolute_change: node.absolute_change,
        percent_change: node.percent_change,
        direction: node.absolute_change > 0 ? "up" : node.absolute_change < 0 ? "down" : "unchanged",
        confidence: node.confidence
      }))
      .sort((a, b) => Math.abs(b.absolute_change) - Math.abs(a.absolute_change) || a.node_id.localeCompare(b.node_id));
  }

  function buildExecutiveSnapshot(nodes, edgeRows, topStressedNodes, clusterSummary, causalPaths, eventFeed) {
    const stressedNodes = nodes.filter((node) => node.current_stress >= STRESSED_BAND_THRESHOLD);
    const affectedClusters = new Set(stressedNodes.map((node) => node.cluster));
    const highestStressCluster = [...clusterSummary].sort((a, b) => b.aggregate_stress - a.aggregate_stress)[0] ?? null;

    return {
      total_nodes: nodes.length,
      total_edges: edgeRows.length,
      stressed_node_count: stressedNodes.length,
      affected_cluster_count: affectedClusters.size,
      highest_stress_node: topStressedNodes[0]
        ? { label: topStressedNodes[0].label, stress: topStressedNodes[0].stress }
        : null,
      highest_stress_cluster: highestStressCluster
        ? { cluster: highestStressCluster.cluster, aggregate_stress: highestStressCluster.aggregate_stress }
        : null,
      causal_path_count: causalPaths.length,
      event_feed_count: eventFeed.length,
      overall_confidence: null
    };
  }

  function buildScenarioInputs(run, nodeLabelById) {
    const event = run.event ?? null;
    return {
      raw_user_input: run.eventText ?? null,
      manual_inputs: run.manualInputs ?? null,
      mapped_event_inputs: run.mappedEventInputs ?? null,
      scenario_library: run.scenarioMetadata ?? null,
      selected_preset_id: run.selectedPresetId ?? null,
      final_event: event
        ? {
            id: event.id ?? run.eventId ?? null,
            label: event.label ?? run.eventLabel ?? null,
            summary: event.summary ?? null,
            confidence: isFiniteNumber(event.confidence) ? event.confidence : null,
            shocks: (event.shocks ?? []).map((shock) => ({
              node_id: shock.nodeId,
              node_label: nodeLabelById.get(shock.nodeId) ?? shock.nodeId,
              shock: shock.shock,
              delay: shock.delay,
              duration: shock.duration,
              note: shock.note
            }))
          }
        : null,
      propagation_options: run.propagationOptions ?? null,
      baseline_or_reset_note: run.scenarioApplied
        ? null
        : "This run represents the baseline / reset state, prior to any scenario shock."
    };
  }

  function buildAppendixSnapshot(run) {
    return {
      run_id: run.runId ?? null,
      run_source: run.runSource ?? null,
      label: run.label ?? null,
      scenario_applied: run.scenarioApplied ?? null,
      execution_mode: run.executionMode ?? null,
      timestamp: run.timestamp ?? null,
      confidence: isFiniteNumber(run.confidence) ? run.confidence : null,
      event_id: run.eventId ?? null,
      event_label: run.eventLabel ?? null,
      event_text: run.eventText ?? null,
      selected_preset_id: run.selectedPresetId ?? null,
      manual_inputs: run.manualInputs ?? null,
      mapped_event_inputs: run.mappedEventInputs ?? null,
      scenario_metadata: run.scenarioMetadata ?? null,
      event: run.event ?? null,
      baseline_nodes: run.baselineNodes ?? null,
      current_nodes: run.currentNodes ?? null,
      edges: run.edges ?? null,
      edge_impacts: run.edgeImpacts ?? null,
      scenario_view: run.scenarioView ?? null,
      propagation_options: run.propagationOptions ?? null
    };
  }

  function buildScenarioReportModel(run, branding = {}, generatedAt = new Date().toISOString()) {
    if (!run || typeof run !== "object") {
      throw new Error("A stored scenario run is required to build a report.");
    }

    if (typeof branding === "string") {
      generatedAt = branding;
      branding = {};
    }

    const nodes = buildNodes(run);
    const nodeLabelById = new Map(nodes.map((node) => [node.id, node.label]));
    const edgeRows = buildEdges(run, nodeLabelById);
    const topStressedNodes = buildTopStressedNodes(run, nodes);
    const clusterSummary = buildClusterSummary(run, nodes);
    const causalPaths = buildCausalPaths(run, nodeLabelById, edgeRows);
    const eventFeed = buildEventFeed(run, nodeLabelById, edgeRows);
    const baselineComparison = buildBaselineComparison(run, nodes);
    const executiveSnapshot = buildExecutiveSnapshot(
      nodes,
      edgeRows,
      topStressedNodes,
      clusterSummary,
      causalPaths,
      eventFeed
    );

    return {
      header: {
        scenario_name: run.label ?? "Untitled scenario run",
        run_id: run.runId ?? null,
        execution_mode:
          run.executionMode === "backend" ? "Backend" : run.executionMode === "local_fallback" ? "Local fallback" : null,
        run_timestamp: run.timestamp ?? null,
        generated_at: generatedAt,
        version_label: REPORT_VERSION_LABEL,
        provenance_label: run.provenanceLabel
          ?? (Array.isArray(run.event?.source_provenance) && run.event.source_provenance.length
            ? "evidence-backed"
            : "sample"),
        freshness_summary: run.freshnessSnapshot
          ? `${run.freshnessSnapshot.fresh_count ?? 0}/${run.freshnessSnapshot.total_sources ?? 0} fresh · health ${run.freshnessSnapshot.overall_health ?? "n/a"}`
          : "Freshness not captured for this run",
        research_boundary: "Not investment, trading, or market-action advice."
      },
      branding: {
        institution_title: branding?.institution_title || "The Economic Mycelium",
        analyst_notes: branding?.analyst_notes || null,
        classification_label: branding?.classification_label || "UNCLASSIFIED",
        brand_color: branding?.brand_color || "#1e3a8a"
      },
      executiveSnapshot,
      scenarioInputs: buildScenarioInputs(run, nodeLabelById),
      nodes,
      edges: edgeRows,
      topStressedNodes,
      clusterSummary,
      causalPaths,
      eventFeed,
      baselineComparison,
      methodAndLimitations: METHOD_AND_LIMITATIONS,
      appendix: buildAppendixSnapshot(run)
    };
  }

  function renderMetaRow(label, value) {
    return `<div class="report-meta-row"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value ?? "Not available")}</strong></div>`;
  }

  function renderHeaderSection(header, branding = {}) {
    const title = branding.institution_title || "The Economic Mycelium";
    const classification = branding.classification_label || "UNCLASSIFIED";
    const notes = branding.analyst_notes;
    const classBadgeSlug = classification.toLowerCase().replace(/ /g, "-");

    return `
      <header class="report-header">
        <div class="report-banner-line">
          <p class="report-eyebrow">${escapeHtml(title)}</p>
          <span class="classification-stamp badge-${classBadgeSlug}">${escapeHtml(classification)}</span>
        </div>
        <h1>Scenario Report V0</h1>
        <h2>A. Report Header</h2>
        <h3>${escapeHtml(header.scenario_name)}</h3>
        ${notes ? `<div class="analyst-notes-block"><strong>Analyst Commentary:</strong><p>${escapeHtml(notes)}</p></div>` : ""}
        <div class="report-meta-grid">
          ${renderMetaRow("Run identifier", header.run_id)}
          ${renderMetaRow("Execution mode", header.execution_mode)}
          ${renderMetaRow("Provenance", header.provenance_label)}
          ${renderMetaRow("Freshness at generation", header.freshness_summary)}
          ${renderMetaRow("Research boundary", header.research_boundary)}
          ${renderMetaRow("Run timestamp", header.run_timestamp)}
          ${renderMetaRow("Report generated at", header.generated_at)}
          ${renderMetaRow("Version", header.version_label)}
        </div>
      </header>
    `;
  }

  function renderExecutiveSnapshotSection(snapshot) {
    const rows = [
      ["Total modeled nodes", snapshot.total_nodes],
      ["Total modeled edges", snapshot.total_edges],
      ["Stressed nodes", snapshot.stressed_node_count],
      ["Affected clusters", snapshot.affected_cluster_count],
      [
        "Highest-stress node",
        snapshot.highest_stress_node
          ? `${snapshot.highest_stress_node.label} (${formatNumber(snapshot.highest_stress_node.stress)})`
          : "Not available"
      ],
      [
        "Highest-stress cluster",
        snapshot.highest_stress_cluster
          ? `${snapshot.highest_stress_cluster.cluster} (${formatNumber(snapshot.highest_stress_cluster.aggregate_stress)})`
          : "Not available"
      ],
      ["Causal paths", snapshot.causal_path_count],
      ["Event-feed entries", snapshot.event_feed_count],
      ["Overall confidence", isFiniteNumber(snapshot.overall_confidence) ? formatNumber(snapshot.overall_confidence) : "Not computed by this system"]
    ];

    return `
      <section class="report-section">
        <h2>B. Executive Snapshot</h2>
        <div class="metric-grid">
          ${rows
            .map(
              ([label, value]) =>
                `<div class="metric-tile"><span>${escapeHtml(label)}</span><strong>${escapeHtml(String(value))}</strong></div>`
            )
            .join("")}
        </div>
      </section>
    `;
  }

  function renderScenarioInputsSection(inputs) {
    const manualRows = inputs.manual_inputs
      ? Object.entries(inputs.manual_inputs)
          .map(([key, value]) => `<li><strong>${escapeHtml(key)}</strong>: ${escapeHtml(formatNumber(value))}</li>`)
          .join("")
      : "";
    const mappedRows = inputs.mapped_event_inputs
      ? Object.entries(inputs.mapped_event_inputs)
          .map(([key, value]) => `<li><strong>${escapeHtml(key)}</strong>: ${escapeHtml(formatNumber(value))}</li>`)
          .join("")
      : "";
    const shockRows = (inputs.final_event?.shocks ?? [])
      .map(
        (shock) =>
          `<tr><td>${escapeHtml(shock.node_label)}</td><td>${escapeHtml(formatNumber(shock.shock))}</td><td>${escapeHtml(
            String(shock.delay ?? "n/a")
          )}</td><td>${escapeHtml(String(shock.duration ?? "n/a"))}</td><td>${escapeHtml(shock.note)}</td></tr>`
      )
      .join("");

    return `
      <section class="report-section">
        <h2>C. Scenario Inputs</h2>
        <div class="report-subgrid">
          <div>
            <h3>User-provided raw input</h3>
            <p>${inputs.raw_user_input ? escapeHtml(inputs.raw_user_input) : "Not available for this run."}</p>
          </div>
          <div>
            <h3>Manual scenario inputs</h3>
            ${manualRows ? `<ul>${manualRows}</ul>` : "<p>None recorded for this run.</p>"}
          </div>
          <div>
            <h3>System-mapped event inputs</h3>
            ${mappedRows ? `<ul>${mappedRows}</ul>` : "<p>None recorded for this run.</p>"}
          </div>
          <div>
            <h3>Selected preset</h3>
            <p>${inputs.selected_preset_id ? escapeHtml(inputs.selected_preset_id) : "Not applicable."}</p>
          </div>
          <div>
            <h3>Scenario Library</h3>
            ${inputs.scenario_library ? `<p>This run originated from Scenario Library.</p><p>${escapeHtml(inputs.scenario_library.name)} · ${escapeHtml(inputs.scenario_library.version)} · ${escapeHtml(inputs.scenario_library.category)}</p><p>${inputs.scenario_library.tags.map(escapeHtml).join(", ")}</p>` : "<p>Scenario metadata unavailable.</p>"}
          </div>
        </div>
        <h3>Final scenario parameters</h3>
        ${
          shockRows
            ? `<table class="report-table"><thead><tr><th>Node</th><th>Shock</th><th>Delay</th><th>Duration</th><th>Note</th></tr></thead><tbody>${shockRows}</tbody></table>`
            : "<p>No shocks recorded for this run.</p>"
        }
        ${
          inputs.baseline_or_reset_note
            ? `<p class="report-note">${escapeHtml(inputs.baseline_or_reset_note)}</p>`
            : ""
        }
      </section>
    `;
  }

  function renderModeledNetworkStateSection(nodes, edges) {
    const nodeRows = nodes
      .map(
        (node) => `
          <tr>
            <td>${escapeHtml(node.label)}</td>
            <td>${escapeHtml(node.id)}</td>
            <td>${escapeHtml(node.cluster)}</td>
            <td>${formatNumber(node.baseline_stress)}</td>
            <td>${formatNumber(node.current_stress)}</td>
            <td>${formatSigned(node.absolute_change)}</td>
            <td>${node.percent_change === null ? "n/a" : formatPercent(node.percent_change)}</td>
            <td><span class="badge badge-${escapeHtml(node.stress_band)}">${escapeHtml(node.stress_band)}</span></td>
            <td>${node.confidence === null ? "n/a" : formatNumber(node.confidence)}</td>
          </tr>
        `
      )
      .join("");

    const edgeRows = edges
      .map(
        (edge) => `
          <tr>
            <td>${escapeHtml(edge.source_label)}</td>
            <td>${escapeHtml(edge.target_label)}</td>
            <td>${escapeHtml(edge.relationship_type ?? "n/a")}</td>
            <td>${escapeHtml(edge.direction ?? "n/a")}</td>
            <td>${edge.weight === null ? "n/a" : formatNumber(edge.weight)}</td>
            <td>${edge.modeled_impact === null ? "n/a" : formatSigned(edge.modeled_impact)}</td>
            <td>${edge.confidence === null ? "n/a" : formatNumber(edge.confidence)}</td>
          </tr>
        `
      )
      .join("");

    return `
      <section class="report-section page-break">
        <h2>D. Modeled Network State</h2>
        <h3>Nodes</h3>
        <div class="table-scroll">
          <table class="report-table">
            <thead><tr><th>Node</th><th>ID</th><th>Cluster</th><th>Baseline</th><th>Current</th><th>Change</th><th>% Change</th><th>Band</th><th>Confidence</th></tr></thead>
            <tbody>${nodeRows}</tbody>
          </table>
        </div>
        <h3>Edges</h3>
        <div class="table-scroll">
          <table class="report-table">
            <thead><tr><th>Source</th><th>Target</th><th>Relationship</th><th>Direction</th><th>Weight</th><th>Modeled impact</th><th>Confidence</th></tr></thead>
            <tbody>${edgeRows}</tbody>
          </table>
        </div>
      </section>
    `;
  }

  function renderTopStressedNodesSection(topStressedNodes) {
    const rows = topStressedNodes
      .map(
        (node) => `
          <tr>
            <td>${node.rank}</td>
            <td>${escapeHtml(node.label)}</td>
            <td>${escapeHtml(node.cluster)}</td>
            <td>${formatNumber(node.stress)}</td>
            <td>${node.baseline_change === null ? "n/a" : formatSigned(node.baseline_change)}</td>
            <td>${node.confidence === null ? "n/a" : formatNumber(node.confidence)}</td>
            <td>${node.driver ? escapeHtml(node.driver) : "n/a"}</td>
          </tr>
        `
      )
      .join("");

    return `
      <section class="report-section">
        <h2>E. Top Stressed Nodes</h2>
        <div class="table-scroll">
          <table class="report-table">
            <thead><tr><th>Rank</th><th>Node</th><th>Cluster</th><th>Stress</th><th>Baseline change</th><th>Confidence</th><th>Driver</th></tr></thead>
            <tbody>${rows || `<tr><td colspan="7">No stressed nodes recorded.</td></tr>`}</tbody>
          </table>
        </div>
      </section>
    `;
  }

  function renderClusterSummarySection(clusterSummary) {
    const rows = clusterSummary
      .map(
        (cluster) => `
          <tr>
            <td>${escapeHtml(cluster.cluster)}</td>
            <td>${formatNumber(cluster.aggregate_stress)}</td>
            <td>${cluster.node_count}</td>
            <td>${cluster.baseline_change === null ? "n/a" : formatSigned(cluster.baseline_change)}</td>
            <td>${cluster.confidence === null ? "n/a" : formatNumber(cluster.confidence)}</td>
            <td><span class="badge">${escapeHtml(cluster.status)}</span></td>
          </tr>
        `
      )
      .join("");

    return `
      <section class="report-section">
        <h2>F. Cluster Summary</h2>
        <div class="table-scroll">
          <table class="report-table">
            <thead><tr><th>Cluster</th><th>Aggregate stress</th><th>Nodes</th><th>Baseline change</th><th>Confidence</th><th>Status</th></tr></thead>
            <tbody>${rows || `<tr><td colspan="6">No clusters recorded.</td></tr>`}</tbody>
          </table>
        </div>
      </section>
    `;
  }

  function renderCausalTraceSection(causalPaths) {
    const rows = causalPaths
      .map(
        (path) => `
          <tr>
            <td>${escapeHtml(path.sequence_labels.join(" &rarr; "))}</td>
            <td>${path.effect_order === null ? "n/a" : path.effect_order}</td>
            <td>${path.confidence === null ? "n/a" : formatNumber(path.confidence)}</td>
            <td>${path.explanation ? escapeHtml(path.explanation) : "n/a"}</td>
          </tr>
        `
      )
      .join("");

    return `
      <section class="report-section page-break">
        <h2>G. Causal Trace</h2>
        <p class="report-note">Each row is a modeled causal path, not established real-world causation.</p>
        <div class="table-scroll">
          <table class="report-table">
            <thead><tr><th>Modeled causal path</th><th>Effect order</th><th>Confidence</th><th>Explanation</th></tr></thead>
            <tbody>${rows || `<tr><td colspan="4">No material causal paths recorded for this run.</td></tr>`}</tbody>
          </table>
        </div>
      </section>
    `;
  }

  function renderEventFeedSection(eventFeed) {
    const rows = eventFeed
      .map(
        (entry) => `
          <tr>
            <td>${entry.sequence}</td>
            <td>${escapeHtml(entry.wave_label ?? "n/a")}</td>
            <td>${escapeHtml(entry.title ?? "n/a")}</td>
            <td>${entry.body ? escapeHtml(entry.body) : "n/a"}</td>
            <td>${entry.stress_delta === null ? "n/a" : formatSigned(entry.stress_delta)}</td>
            <td>${entry.confidence === null ? "n/a" : formatNumber(entry.confidence)}</td>
          </tr>
        `
      )
      .join("");

    return `
      <section class="report-section">
        <h2>H. Event Feed</h2>
        <div class="table-scroll">
          <table class="report-table">
            <thead><tr><th>#</th><th>Wave</th><th>Event</th><th>Modeled effect</th><th>Stress delta</th><th>Confidence</th></tr></thead>
            <tbody>${rows || `<tr><td colspan="6">No event-feed entries recorded for this run.</td></tr>`}</tbody>
          </table>
        </div>
      </section>
    `;
  }

  function renderBaselineComparisonSection(baselineComparison) {
    const rows = baselineComparison
      .map(
        (change) => `
          <tr>
            <td>${escapeHtml(change.label)}</td>
            <td>${escapeHtml(change.cluster)}</td>
            <td>${formatNumber(change.baseline_stress)}</td>
            <td>${formatNumber(change.current_stress)}</td>
            <td>${formatSigned(change.absolute_change)}</td>
            <td>${change.percent_change === null ? "n/a" : formatPercent(change.percent_change)}</td>
            <td>${escapeHtml(change.direction)}</td>
            <td>${change.confidence === null ? "n/a" : formatNumber(change.confidence)}</td>
          </tr>
        `
      )
      .join("");

    return `
      <section class="report-section page-break">
        <h2>I. Baseline Comparison</h2>
        <p class="report-note">This section compares the selected run against its own baseline, not against another run.</p>
        <div class="table-scroll">
          <table class="report-table">
            <thead><tr><th>Node</th><th>Cluster</th><th>Baseline</th><th>Current</th><th>Change</th><th>% Change</th><th>Direction</th><th>Confidence</th></tr></thead>
            <tbody>${rows || `<tr><td colspan="8">No baseline-relative changes recorded for this run.</td></tr>`}</tbody>
          </table>
        </div>
      </section>
    `;
  }

  function renderMethodAndLimitationsSection(items) {
    return `
      <section class="report-section">
        <h2>J. Method and Limitations</h2>
        <ul class="report-limitations">
          ${items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}
        </ul>
      </section>
    `;
  }

  function renderAppendixSection(appendix) {
    const json = JSON.stringify(appendix, null, 2);
    return `
      <section class="report-section page-break">
        <h2>K. Machine-Readable Appendix</h2>
        <p class="report-note">Exact stored scenario-run snapshot, embedded for auditability and future ingestion.</p>
        <pre class="report-json">${escapeHtml(json)}</pre>
      </section>
    `;
  }

  const REPORT_STYLES = `
    :root { color-scheme: light dark; }
    * { box-sizing: border-box; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
      margin: 0;
      padding: 24px;
      background: #ffffff;
      color: #1a1d1f;
      line-height: 1.45;
    }
    h1, h2, h3 { font-family: inherit; margin: 0 0 8px; }
    h1 { font-size: 1.5rem; }
    h2 { font-size: 1.15rem; margin-top: 0; border-bottom: 1px solid #d7dbde; padding-bottom: 6px; }
    h3 { font-size: 0.95rem; margin-top: 16px; }
    .report-header { margin-bottom: 24px; }
    .report-eyebrow { text-transform: uppercase; letter-spacing: 0.08em; font-size: 0.72rem; color: #5b6470; margin: 0; }
    .report-meta-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 8px; margin-top: 12px; }
    .report-meta-row { display: flex; justify-content: space-between; gap: 8px; border: 1px solid #dfe3e6; border-radius: 6px; padding: 6px 10px; background: #f7f8f9; }
    .report-meta-row span { color: #5b6470; font-size: 0.78rem; }
    .report-section { margin: 28px 0; }
    .report-subgrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; }
    .metric-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; }
    .metric-tile { border: 1px solid #dfe3e6; border-radius: 6px; padding: 10px 12px; background: #f7f8f9; }
    .metric-tile span { display: block; font-size: 0.72rem; color: #5b6470; text-transform: uppercase; letter-spacing: 0.05em; }
    .metric-tile strong { font-size: 1rem; }
    .table-scroll { overflow-x: auto; max-width: 100%; }
    table.report-table { border-collapse: collapse; width: 100%; font-size: 0.82rem; }
    table.report-table th, table.report-table td { border: 1px solid #dfe3e6; padding: 6px 8px; text-align: left; vertical-align: top; }
    table.report-table thead th { background: #f0f2f3; position: sticky; top: 0; }
    .badge { display: inline-block; border: 1px solid #c7cdd1; border-radius: 999px; padding: 2px 8px; font-size: 0.72rem; background: #eef0f1; }
    .badge-stable { background: #e7f3ea; border-color: #b7dcc0; }
    .badge-neutral { background: #f0f2f3; }
    .badge-elevated { background: #fdf1dc; border-color: #eac98b; }
    .badge-high { background: #fbe3d7; border-color: #e3a482; }
    .badge-extreme { background: #f8d7da; border-color: #e3a4ac; }
    .report-banner-line { display: flex; justify-content: space-between; align-items: center; }
    .classification-stamp { display: inline-block; padding: 3px 10px; font-weight: 800; font-size: 0.72rem; letter-spacing: 0.08em; border-radius: 4px; border: 1px solid #c7cdd1; text-transform: uppercase; }
    .classification-stamp.badge-unclassified { background: #eef0f1; color: #495057; }
    .classification-stamp.badge-internal-use-only { background: #e7f5ff; color: #1c7ed6; border-color: #a5d8ff; }
    .classification-stamp.badge-confidential { background: #fff9db; color: #f59f00; border-color: #ffe066; }
    .classification-stamp.badge-restricted { background: #ffe3e3; color: #e03131; border-color: #ffa8a8; }
    .analyst-notes-block { margin: 12px 0; padding: 10px 14px; background: #f8f9fa; border-left: 4px solid #1e3a8a; border-radius: 4px; font-size: 0.85rem; line-height: 1.5; }
    .report-note { font-size: 0.8rem; color: #5b6470; }
    .report-limitations li { margin-bottom: 6px; }
    .report-json { white-space: pre-wrap; word-break: break-word; background: #f7f8f9; border: 1px solid #dfe3e6; border-radius: 6px; padding: 12px; font-size: 0.74rem; max-height: 640px; overflow: auto; }
    .page-break { page-break-before: always; }
    @media print {
      body { padding: 0; }
      .page-break { page-break-before: always; }
      table.report-table thead { display: table-header-group; }
      a { color: inherit; text-decoration: none; }
    }
    @media (prefers-color-scheme: dark) {
      body { background: #14171a; color: #e7e9eb; }
      h2 { border-bottom-color: #33383d; }
      .report-meta-row, .metric-tile, table.report-table thead th, .report-json { background: #1d2226; border-color: #33383d; }
      .report-eyebrow, .report-note, .metric-tile span, .report-meta-row span { color: #9aa3ab; }
      table.report-table th, table.report-table td { border-color: #33383d; }
    }
  `;

  function renderScenarioReportHtml(reportModel) {
    const title = `Scenario Report V0 - ${reportModel.header.scenario_name}`;
    const branding = reportModel.branding || {};
    return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${escapeHtml(title)}</title>
<style>${REPORT_STYLES}</style>
</head>
<body>
${renderHeaderSection(reportModel.header, branding)}
${renderExecutiveSnapshotSection(reportModel.executiveSnapshot)}
${renderScenarioInputsSection(reportModel.scenarioInputs)}
${renderModeledNetworkStateSection(reportModel.nodes, reportModel.edges)}
${renderTopStressedNodesSection(reportModel.topStressedNodes)}
${renderClusterSummarySection(reportModel.clusterSummary)}
${renderCausalTraceSection(reportModel.causalPaths)}
${renderEventFeedSection(reportModel.eventFeed)}
${renderBaselineComparisonSection(reportModel.baselineComparison)}
${renderMethodAndLimitationsSection(reportModel.methodAndLimitations)}
${renderAppendixSection(reportModel.appendix)}
</body>
</html>
`;
  }

  function downloadScenarioReport(run, options = {}) {
    try {
      const reportModel = buildScenarioReportModel(run, options.branding || options, options.generatedAt);
      const html = renderScenarioReportHtml(reportModel);
      const filename = buildReportFileName(reportModel);
      const blob = new Blob([html], { type: "text/html" });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = filename;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
      return { ok: true, filename };
    } catch (error) {
      return { ok: false, error: error instanceof Error ? error.message : "Unknown export error" };
    }
  }

  function triggerPrintPdfReport(run, options = {}) {
    try {
      const reportModel = buildScenarioReportModel(run, options.branding || options, options.generatedAt);
      const html = renderScenarioReportHtml(reportModel);
      if (typeof window !== "undefined" && typeof window.open === "function") {
        const printWin = window.open("", "_blank");
        if (printWin) {
          printWin.document.write(html);
          printWin.document.close();
          printWin.focus();
          setTimeout(() => {
            if (typeof printWin.print === "function") printWin.print();
          }, 250);
          return { ok: true };
        }
      }
      return { ok: false, error: "Window opening unavailable" };
    } catch (error) {
      return { ok: false, error: error instanceof Error ? error.message : "Unknown print error" };
    }
  }

  const api = {
    escapeHtml,
    formatNumber,
    formatSigned,
    formatPercent,
    buildScenarioReportModel,
    renderScenarioReportHtml,
    buildReportFileName,
    downloadScenarioReport,
    triggerPrintPdfReport
  };

  if (typeof window !== "undefined") {
    window.EconomicMyceliumReport = api;
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
})();
