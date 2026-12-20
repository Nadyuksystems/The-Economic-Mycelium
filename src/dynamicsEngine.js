/**
 * Zero-dependency browser parity mirror of Economic Mycelium V2 coupled 4-state
 * production-financial dynamics (CES bottleneck + Ghosh demand pull + ICR accelerator).
 * Keeps direct-open `file://` Local fallback mode mathematically aligned with backend/dynamics/.
 */
(function (root) {
  function softplus(z, beta) {
    const bz = beta * z;
    if (bz > 30) return z;
    if (bz < -60) return 0;
    return Math.log(1 + Math.exp(bz)) / beta;
  }

  function sigmoid(z) {
    const c = Math.max(-40, Math.min(40, z));
    return 1 / (1 + Math.exp(-c));
  }

  function shockChannelWeights(nodeType) {
    if (nodeType === "corridor" || nodeType === "supply_chain" || nodeType === "commodity") {
      return [0.85, 0.10, 0.05];
    }
    if (nodeType === "policy" || nodeType === "funding" || nodeType === "financial" || nodeType === "sentiment") {
      return [0.10, 0.15, 0.75];
    }
    if (nodeType === "household" || nodeType === "real_asset") {
      return [0.15, 0.65, 0.20];
    }
    return [0.40, 0.35, 0.25];
  }

  function defaultSigma(nodeType) {
    const map = {
      corridor: 0.25,
      supply_chain: 0.25,
      commodity: 0.35,
      sector: 0.45,
      real_asset: 0.55,
      financial: 0.65,
      funding: 0.65,
      policy: 0.75,
      macro: 0.75,
      household: 0.85,
      sentiment: 0.90,
    };
    return map[nodeType] ?? 0.70;
  }

  function runCoupledDynamicsLocal(graph, event, options = {}) {
    const steps = Math.max(0, Number(options.steps ?? 4));
    const nodes = graph.nodes || [];
    const edges = graph.edges || [];
    const n = nodes.length;
    const idxById = new Map(nodes.map((node, i) => [node.id, i]));

    const aRaw = Array.from({ length: n }, () => new Float64Array(n));
    const signMat = Array.from({ length: n }, () => new Float64Array(n).fill(1));
    const delayMat = Array.from({ length: n }, () => new Int32Array(n));

    for (const edge of edges) {
      const k = idxById.get(edge.source);
      const i = idxById.get(edge.target);
      if (k === undefined || i === undefined) continue;
      aRaw[k][i] = Number(edge.weight || 0) * Number(edge.confidence ?? 0.8);
      signMat[k][i] = edge.direction === "relief" ? -1 : 1;
      delayMat[k][i] = Number(edge.delay || 0);
    }

    const aTilde = Array.from({ length: n }, () => new Float64Array(n));
    const gAlloc = Array.from({ length: n }, () => new Float64Array(n));
    for (let i = 0; i < n; i++) {
      let colSum = 0;
      for (let k = 0; k < n; k++) colSum += aRaw[k][i];
      const denom = Math.max(colSum, 1.0);
      if (colSum > 1e-12) {
        for (let k = 0; k < n; k++) aTilde[k][i] = aRaw[k][i] / denom;
      }
    }
    for (let i = 0; i < n; i++) {
      let rowSum = 0;
      for (let k = 0; k < n; k++) rowSum += aRaw[i][k];
      const denom = Math.max(rowSum, 1.0);
      if (rowSum > 1e-12) {
        for (let k = 0; k < n; k++) gAlloc[i][k] = aRaw[i][k] / denom;
      }
    }

    const wSup = 0.55;
    const wDem = 0.45;
    const wFin = 0.55;

    const history = [];
    const x0 = nodes.map((node) => {
      const s0 = Math.max(0, Math.min(0.98, Number(node.stress || 0)));
      const total = Math.atanh(s0);
      const [cs, cd, cf] = shockChannelWeights(node.type);
      const denom = Math.max(1e-6, wSup * cs + wDem * cd + wFin * cf);
      const scale = total / denom;
      const buf = Math.max(0.1, Math.min(0.95, 0.25 + 0.45 * Number(node.liquidity ?? 0.5) + 0.25 * Number(node.resilience ?? 0.1)));
      return [scale * cs, scale * cd, scale * cf, buf];
    });
    history.push(x0);

    const shocks = Array.from({ length: steps + 1 }, () =>
      Array.from({ length: n }, () => [0, 0, 0])
    );
    for (const sh of (event && event.shocks) || []) {
      const idx = idxById.get(sh.nodeId);
      if (idx === undefined) continue;
      const [cs, cd, cf] = shockChannelWeights(nodes[idx].type);
      const first = Number(sh.delay || 0) + 1;
      const last = Math.min(steps, first + Number(sh.duration || 1) - 1);
      for (let t = first; t <= last; t++) {
        if (t >= 1 && t <= steps) {
          const mag = Number(sh.shock || 0) * 1.15;
          shocks[t][idx][0] += mag * cs;
          shocks[t][idx][1] += mag * cd;
          shocks[t][idx][2] += mag * cf;
        }
      }
    }

    for (let t = 0; t < steps; t++) {
      const prev = history[t];
      const next = [];
      let hubFinSum = 0;
      let hubCount = 0;
      let aggFin = 0;
      for (let i = 0; i < n; i++) {
        aggFin += prev[i][2] / Math.max(1, n);
        const nt = nodes[i].type;
        if (nt === "policy" || nt === "funding" || nt === "financial") {
          hubFinSum += prev[i][2];
          hubCount += 1;
        }
      }
      const hubFin = hubCount > 0 ? hubFinSum / hubCount : 0;

      for (let i = 0; i < n; i++) {
        const node = nodes[i];
        const [sSup, sDem, sFin, buf] = prev[i];
        const sigma = defaultSigma(node.type);
        const q = (1 - sigma) / Math.max(sigma, 0.08);
        const nearLinear = Math.abs(sigma - 1) < 0.05;
        const shield = 0.30 * buf;
        const baseSoft = softplus(-shield, 12.0);

        let posWeightSum = 0;
        let phiLinear = 0;
        let phiRelief = 0;
        let incomingLoad = 0;
        let maxLog = 0;
        const scaledLogs = [];
        const posWeights = [];

        for (let k = 0; k < n; k++) {
          const w = aTilde[k][i];
          if (w <= 1e-12) continue;
          const srcT = Math.max(0, t - delayMat[k][i]);
          const supK = history[srcT][k][0];
          incomingLoad += w * Math.max(0, supK);
          const p = Math.max(0, softplus(supK - shield, 12.0) - baseSoft);
          if (signMat[k][i] > 0) {
            posWeightSum += w;
            phiLinear += w * p;
            const sl = Math.max(-40, Math.min(40, q * Math.log(1 + p)));
            if (sl > maxLog) maxLog = sl;
            scaledLogs.push(sl);
            posWeights.push(w);
          } else {
            phiRelief += w * p;
          }
        }

        let phiPos = 0;
        if (posWeightSum > 1e-12) {
          if (nearLinear) {
            phiPos = phiLinear;
          } else {
            let acc = Math.max(0, 1 - posWeightSum) * Math.exp(-maxLog);
            for (let m = 0; m < posWeights.length; m++) {
              acc += posWeights[m] * Math.exp(scaledLogs[m] - maxLog);
            }
            phiPos = Math.exp((maxLog + Math.log(Math.max(acc, 1e-30))) / q) - 1;
          }
        }
        const phiNet = phiPos - 0.5 * phiRelief;

        let psiDem = 0;
        for (let k = 0; k < n; k++) {
          const g = gAlloc[i][k] * signMat[i][k];
          if (Math.abs(g) <= 1e-12) continue;
          const srcT = Math.max(0, t - delayMat[i][k]);
          psiDem += g * (history[srcT][k][1] + 0.25 * history[srcT][k][0]);
        }

        const icrBase = 4.0;
        const ebitda = Math.exp(-0.55 * (sDem + 0.65 * sSup));
        const intMult = 1 + 0.25 * (0.035 * hubFin / 0.048);
        const icrT = Math.max(0.1, (icrBase * ebitda) / intMult);
        const excessHaz = Math.max(0, sigmoid(-2.4 * (icrT - 1.5)) - sigmoid(-2.4 * (icrBase - 1.5)));
        const isHub = node.type === "policy" || node.type === "funding" || node.type === "financial";
        const res = Number(node.resilience ?? 0.15);

        const nextSup = Math.max(0, (1 - Math.min(0.45, 0.10 + 0.22 * res)) * sSup + 0.85 * phiNet + 0.22 * sFin + shocks[t + 1][i][0]);
        const nextDem = Math.max(0, (1 - Math.min(0.45, 0.12 + 0.20 * res)) * sDem + 0.65 * psiDem + shocks[t + 1][i][1]);
        const nextFin = Math.max(0, (1 - Math.min(0.40, 0.08 + 0.18 * res)) * sFin + 0.45 * excessHaz + (isHub ? 0.35 * aggFin : 0) + shocks[t + 1][i][2]);
        const nextBuf = Math.max(0, Math.min(1, buf + Math.min(0.35, 0.08 + 0.18 * res) * (1 - buf) - 0.35 * incomingLoad));

        next.push([nextSup, nextDem, nextFin, nextBuf]);
      }
      history.push(next);
    }

    const finalState = history[steps];
    const finalNodes = nodes.map((node, i) => {
      const [sSup, sDem, sFin, buf] = finalState[i];
      const obs = Math.tanh(Math.max(0, wSup * sSup + wDem * sDem + wFin * sFin));
      return {
        ...node,
        stress: Math.round(obs * 100) / 100,
        liquidity: Math.round(buf * 100) / 100,
        credit_stress: Math.round(Math.tanh(sFin) * 100) / 100,
        growth_pressure: Math.round(Math.tanh(sDem) * 100) / 100,
        inflation_heat: Math.round(Math.tanh(sSup) * 100) / 100,
      };
    });

    return { finalNodes, history };
  }

  const api = { runCoupledDynamicsLocal, shockChannelWeights, defaultSigma };
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  } else {
    root.EconomicMyceliumDynamicsV2 = api;
  }
})(typeof globalThis !== "undefined" ? globalThis : window);
