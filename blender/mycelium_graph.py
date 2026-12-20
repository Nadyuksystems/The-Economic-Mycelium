"""Typed economic graph used to drive the Blender mycelium visualisation.

Pure Python: no bpy imports, so it can be unit-tested or reused headless.

The graph is deliberately small and *typed*. Every node carries a domain and a
node type; every edge carries a transmission kind and a weight. Colour in the
render encodes stress, filament radius encodes transmission weight, and the
propagation animation is driven by BFS hop distance from the shock origin.

This is event-to-exposure structure only. Nothing here is market guidance.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

SEED = 20250521
SHOCK_ORIGIN = "FED_FUNDS"

# --------------------------------------------------------------------------
# types
# --------------------------------------------------------------------------

DOMAINS = (
    "MONETARY",
    "CREDIT",
    "HOUSING",
    "FINANCIALS",
    "MARKETS",
    "REAL_ECONOMY",
    "EXTERNAL",
    "SENTIMENT",
)

NODE_TYPES = (
    "POLICY",
    "MARKET_RATE",
    "INDEX",
    "INDICATOR",
    "SECTOR",
    "ISSUER",
    "INSTRUMENT",
)

EDGE_KINDS = (
    "POLICY_PASSTHROUGH",
    "PRICING",
    "FUNDING",
    "DEMAND",
    "SUBSTITUTION",
    "SENTIMENT",
    "COMPOSITION",
)


@dataclass
class Node:
    id: str
    label: str
    domain: str
    ntype: str
    importance: float  # 0..1 -> node radius
    stress: float      # 0..100 -> colour + emission
    pos: tuple = (0.0, 0.0, 0.0)
    hop: int = -1


@dataclass
class Edge:
    src: str
    dst: str
    kind: str
    weight: float  # 0..1 -> filament radius + emission


@dataclass
class Graph:
    nodes: dict = field(default_factory=dict)
    edges: list = field(default_factory=list)

    def add(self, *args):
        n = Node(*args)
        self.nodes[n.id] = n
        return n

    def link(self, src, dst, kind, weight):
        self.edges.append(Edge(src, dst, kind, weight))


# --------------------------------------------------------------------------
# graph definition
# --------------------------------------------------------------------------

def build_graph() -> Graph:
    g = Graph()
    N = g.add

    # --- monetary -----------------------------------------------------
    N("FED_FUNDS",   "Fed Funds",            "MONETARY", "POLICY",      1.00, 86)
    N("QT_RUNOFF",   "Balance Sheet Runoff", "MONETARY", "POLICY",      0.62, 61)
    N("UST2Y",       "2Y UST",               "MONETARY", "MARKET_RATE", 0.72, 70)
    N("UST10Y",      "10Y UST",              "MONETARY", "MARKET_RATE", 0.82, 74)
    N("UST30Y",      "30Y UST",              "MONETARY", "MARKET_RATE", 0.58, 66)
    N("REAL_YIELD",  "10Y Real Yield",       "MONETARY", "MARKET_RATE", 0.86, 78)
    N("CURVE_2S10S", "2s10s Curve",          "MONETARY", "INDICATOR",   0.66, 72)
    N("BREAKEVEN",   "5y5y Breakeven",       "MONETARY", "INDICATOR",   0.48, 58)
    N("TLT",         "TLT",                  "MONETARY", "INSTRUMENT",  0.40, 63)

    # --- credit -------------------------------------------------------
    N("IG_OAS",      "IG OAS",               "CREDIT", "MARKET_RATE", 0.78, 68)
    N("HY_OAS",      "HY OAS",               "CREDIT", "MARKET_RATE", 0.84, 74)
    N("LOAN_STD",    "Bank Lending Standards", "CREDIT", "INDICATOR", 0.76, 79)
    N("CDX_IG",      "CDX IG",               "CREDIT", "INSTRUMENT",  0.44, 64)
    N("LEV_LOAN",    "Leveraged Loans",      "CREDIT", "INSTRUMENT",  0.56, 71)
    N("CRE_BOOK",    "CRE Loan Book",        "CREDIT", "SECTOR",      0.70, 82)

    # --- housing ------------------------------------------------------
    N("MORTGAGE30",  "30Y Mortgage",         "HOUSING", "MARKET_RATE", 0.92, 81)
    N("MBS_SPREAD",  "MBS Spread",           "HOUSING", "MARKET_RATE", 0.74, 77)
    N("AFFORD",      "Affordability Index",  "HOUSING", "INDICATOR",   0.76, 84)
    N("CASE_SHILL",  "Case-Shiller",         "HOUSING", "INDICATOR",   0.68, 62)
    N("STARTS",      "Housing Starts",       "HOUSING", "INDICATOR",   0.64, 72)
    N("NAHB",        "NAHB Sentiment",       "HOUSING", "INDICATOR",   0.52, 75)
    N("HOMEBUILD",   "Homebuilders",         "HOUSING", "SECTOR",      0.80, 78)
    N("DHI",         "DHI",                  "HOUSING", "ISSUER",      0.32, 79)
    N("LEN",         "LEN",                  "HOUSING", "ISSUER",      0.32, 77)
    N("PHM",         "PHM",                  "HOUSING", "ISSUER",      0.28, 80)
    N("NVR",         "NVR",                  "HOUSING", "ISSUER",      0.26, 74)
    N("BLDG_MATS",   "Building Materials",   "HOUSING", "SECTOR",      0.58, 65)
    N("SHW",         "SHW",                  "HOUSING", "ISSUER",      0.24, 63)
    N("VMC",         "VMC",                  "HOUSING", "ISSUER",      0.24, 66)
    N("MAS",         "MAS",                  "HOUSING", "ISSUER",      0.22, 68)
    N("MREITS",      "Mortgage REITs",       "HOUSING", "SECTOR",      0.54, 81)
    N("AGNC",        "AGNC",                 "HOUSING", "ISSUER",      0.22, 83)
    N("NLY",         "NLY",                  "HOUSING", "ISSUER",      0.22, 80)
    N("TITLE_INS",   "Title Insurers",       "HOUSING", "SECTOR",      0.40, 69)

    # --- financials ---------------------------------------------------
    N("REG_BANKS",   "Regional Banks",       "FINANCIALS", "SECTOR",    0.76, 76)
    N("JPM",         "JPM",                  "FINANCIALS", "ISSUER",    0.34, 46)
    N("BAC",         "BAC",                  "FINANCIALS", "ISSUER",    0.32, 52)
    N("WFC",         "WFC",                  "FINANCIALS", "ISSUER",    0.30, 58)
    N("NIM",         "Net Interest Margin",  "FINANCIALS", "INDICATOR", 0.60, 58)
    N("DEP_BETA",    "Deposit Beta",         "FINANCIALS", "INDICATOR", 0.54, 66)

    # --- markets ------------------------------------------------------
    N("SPX",         "S&P 500",              "MARKETS", "INDEX",     0.90, 44)
    N("NDX",         "Nasdaq 100",           "MARKETS", "INDEX",     0.70, 41)
    N("RUT",         "Russell 2000",         "MARKETS", "INDEX",     0.54, 58)
    N("VIX",         "VIX",                  "MARKETS", "INDICATOR", 0.58, 52)

    # --- real economy -------------------------------------------------
    N("PAYROLLS",    "Payrolls",             "REAL_ECONOMY", "INDICATOR", 0.74, 48)
    N("CONSUMER",    "Consumer Spending",    "REAL_ECONOMY", "SECTOR",    0.70, 55)
    N("CAPEX",       "Private Capex",        "REAL_ECONOMY", "INDICATOR", 0.58, 57)
    N("AUTOS",       "Autos",                "REAL_ECONOMY", "SECTOR",    0.48, 66)
    N("RETAIL",      "Retail",               "REAL_ECONOMY", "SECTOR",    0.48, 54)

    # --- external -----------------------------------------------------
    N("DXY",         "DXY",                  "EXTERNAL", "INDEX", 0.64, 47)
    N("WTI",         "WTI Crude",            "EXTERNAL", "INDEX", 0.58, 51)
    N("EM_FX",       "EM FX",                "EXTERNAL", "INDEX", 0.44, 59)
    N("GOLD",        "Gold",                 "EXTERNAL", "INDEX", 0.38, 38)

    # --- sentiment ----------------------------------------------------
    N("RISK_APP",    "Risk Appetite",        "SENTIMENT", "INDICATOR", 0.60, 56)
    N("CREDIT_SENT", "Credit Sentiment",     "SENTIMENT", "INDICATOR", 0.50, 63)
    N("HOUSE_SENT",  "Housing Sentiment",    "SENTIMENT", "INDICATOR", 0.50, 74)

    L = g.link
    P, PR, FU, DE, SU, SE, CO = EDGE_KINDS

    # policy pass-through spine
    L("FED_FUNDS", "UST2Y",       P,  1.00)
    L("FED_FUNDS", "QT_RUNOFF",   P,  0.55)
    L("FED_FUNDS", "LOAN_STD",    P,  0.72)
    L("FED_FUNDS", "DEP_BETA",    P,  0.66)
    L("UST2Y",     "UST10Y",      PR, 0.92)
    L("UST2Y",     "CURVE_2S10S", PR, 0.70)
    L("UST10Y",    "CURVE_2S10S", PR, 0.70)
    L("UST10Y",    "UST30Y",      PR, 0.66)
    L("UST10Y",    "REAL_YIELD",  PR, 0.94)
    L("UST10Y",    "BREAKEVEN",   PR, 0.52)
    L("REAL_YIELD","BREAKEVEN",   PR, 0.46)
    L("UST30Y",    "TLT",         CO, 0.52)
    L("UST10Y",    "TLT",         CO, 0.60)
    L("QT_RUNOFF", "MBS_SPREAD",  PR, 0.74)
    L("QT_RUNOFF", "UST10Y",      PR, 0.48)

    # rates -> housing (the hot corridor)
    L("UST10Y",     "MORTGAGE30", PR, 0.96)
    L("MBS_SPREAD", "MORTGAGE30", PR, 0.90)
    L("REAL_YIELD", "MBS_SPREAD", PR, 0.62)
    L("MORTGAGE30", "AFFORD",     DE, 0.94)
    L("AFFORD",     "STARTS",     DE, 0.82)
    L("AFFORD",     "CASE_SHILL", DE, 0.76)
    L("AFFORD",     "NAHB",       SE, 0.64)
    L("NAHB",       "HOUSE_SENT", SE, 0.70)
    L("STARTS",     "HOMEBUILD",  DE, 0.88)
    L("CASE_SHILL", "HOMEBUILD",  DE, 0.58)
    L("HOUSE_SENT", "HOMEBUILD",  SE, 0.52)
    L("HOMEBUILD",  "DHI",        CO, 0.60)
    L("HOMEBUILD",  "LEN",        CO, 0.60)
    L("HOMEBUILD",  "PHM",        CO, 0.55)
    L("HOMEBUILD",  "NVR",        CO, 0.52)
    L("STARTS",     "BLDG_MATS",  DE, 0.70)
    L("BLDG_MATS",  "SHW",        CO, 0.46)
    L("BLDG_MATS",  "VMC",        CO, 0.46)
    L("BLDG_MATS",  "MAS",        CO, 0.44)
    L("MBS_SPREAD", "MREITS",     FU, 0.80)
    L("MREITS",     "AGNC",       CO, 0.44)
    L("MREITS",     "NLY",        CO, 0.44)
    L("STARTS",     "TITLE_INS",  DE, 0.50)
    L("CASE_SHILL", "TITLE_INS",  DE, 0.44)

    # credit channel
    L("LOAN_STD",   "IG_OAS",     PR, 0.72)
    L("LOAN_STD",   "HY_OAS",     PR, 0.84)
    L("LOAN_STD",   "CRE_BOOK",   FU, 0.86)
    L("LOAN_STD",   "LEV_LOAN",   FU, 0.72)
    L("IG_OAS",     "HY_OAS",     PR, 0.70)
    L("IG_OAS",     "CDX_IG",     CO, 0.52)
    L("HY_OAS",     "LEV_LOAN",   PR, 0.62)
    L("HY_OAS",     "CREDIT_SENT",SE, 0.66)
    L("CRE_BOOK",   "REG_BANKS",  FU, 0.90)
    L("REAL_YIELD", "IG_OAS",     PR, 0.58)

    # bank channel
    L("DEP_BETA",   "NIM",        FU, 0.82)
    L("NIM",        "REG_BANKS",  FU, 0.84)
    L("CURVE_2S10S","NIM",        PR, 0.72)
    L("REG_BANKS",  "JPM",        CO, 0.40)
    L("REG_BANKS",  "BAC",        CO, 0.40)
    L("REG_BANKS",  "WFC",        CO, 0.44)
    L("REG_BANKS",  "LOAN_STD",   FU, 0.62)
    L("MREITS",     "REG_BANKS",  FU, 0.40)

    # real economy
    L("MORTGAGE30", "CONSUMER",   DE, 0.62)
    L("LOAN_STD",   "CAPEX",      DE, 0.70)
    L("HOMEBUILD",  "PAYROLLS",   DE, 0.58)
    L("CONSUMER",   "RETAIL",     CO, 0.60)
    L("CONSUMER",   "AUTOS",      CO, 0.56)
    L("UST2Y",      "AUTOS",      DE, 0.50)
    L("PAYROLLS",   "CONSUMER",   DE, 0.74)
    L("PAYROLLS",   "FED_FUNDS",  SE, 0.44)   # reaction function feedback
    L("CAPEX",      "PAYROLLS",   DE, 0.48)

    # markets
    L("REAL_YIELD", "SPX",        PR, 0.80)
    L("REAL_YIELD", "NDX",        PR, 0.76)
    L("HY_OAS",     "SPX",        PR, 0.62)
    L("REG_BANKS",  "RUT",        CO, 0.58)
    L("HOMEBUILD",  "RUT",        CO, 0.50)
    L("SPX",        "VIX",        PR, 0.72)
    L("VIX",        "RISK_APP",   SE, 0.78)
    L("RISK_APP",   "HY_OAS",     SE, 0.60)
    L("RISK_APP",   "SPX",        SE, 0.50)
    L("CREDIT_SENT","RISK_APP",   SE, 0.56)
    L("SPX",        "NDX",        CO, 0.62)

    # external
    L("UST2Y",      "DXY",        PR, 0.74)
    L("REAL_YIELD", "GOLD",       SU, 0.60)
    L("DXY",        "EM_FX",      PR, 0.72)
    L("DXY",        "WTI",        PR, 0.54)
    L("WTI",        "BREAKEVEN",  PR, 0.58)
    L("WTI",        "CONSUMER",   DE, 0.48)
    L("EM_FX",      "RISK_APP",   SE, 0.44)
    L("GOLD",       "RISK_APP",   SE, 0.36)

    return g


# --------------------------------------------------------------------------
# derived structure
# --------------------------------------------------------------------------

def adjacency(g: Graph) -> dict:
    adj = {k: [] for k in g.nodes}
    for e in g.edges:
        adj[e.src].append(e.dst)
        adj[e.dst].append(e.src)
    return adj


def assign_hops(g: Graph, origin: str = SHOCK_ORIGIN) -> int:
    """BFS hop distance from the shock origin. Drives the propagation wave."""
    adj = adjacency(g)
    for n in g.nodes.values():
        n.hop = -1
    g.nodes[origin].hop = 0
    frontier = [origin]
    while frontier:
        nxt = []
        for k in frontier:
            for m in adj[k]:
                if g.nodes[m].hop < 0:
                    g.nodes[m].hop = g.nodes[k].hop + 1
                    nxt.append(m)
        frontier = nxt
    return max(n.hop for n in g.nodes.values())


def bottleneck(g: Graph, top: int = 4):
    """Highest-stress confluence: node where the most high-weight, high-stress
    paths meet. Returns (node_id, converging_edge_count)."""
    score = {k: 0.0 for k in g.nodes}
    cnt = {k: 0 for k in g.nodes}
    for e in g.edges:
        s = e.weight * (g.nodes[e.src].stress + g.nodes[e.dst].stress) / 200.0
        if s > 0.55:
            score[e.dst] += s
            cnt[e.dst] += 1
            score[e.src] += s * 0.5
    best = max(score, key=score.get)
    return best, cnt[best]


# --------------------------------------------------------------------------
# 3D layout
# --------------------------------------------------------------------------

DOMAIN_ANCHORS = {
    "MONETARY":     (0.30,  0.10,  0.62),
    "CREDIT":       (0.88,  0.18,  0.02),
    "HOUSING":      (-0.78, -0.20, -0.42),
    "FINANCIALS":   (1.00,  0.42, -0.30),
    "MARKETS":      (-0.50,  0.34,  0.70),
    "REAL_ECONOMY": (-0.18, -0.52, -0.72),
    "EXTERNAL":     (0.02,  0.82,  0.30),
    "SENTIMENT":    (-1.00, -0.28,  0.24),
}
DOMAIN_RADIUS = {
    "MONETARY": 2.1, "CREDIT": 3.6, "HOUSING": 3.4, "FINANCIALS": 4.6,
    "MARKETS": 4.2, "REAL_ECONOMY": 4.4, "EXTERNAL": 4.8, "SENTIMENT": 4.4,
}


def _norm(v):
    m = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / m for c in v)


def layout(g: Graph, iterations: int = 420, z_squash: float = 0.78) -> None:
    """Force-directed 3D layout with domain anchors and a stress-driven pull
    toward the core, so the hot corridor sits at the centre of frame."""
    rng = random.Random(SEED)
    ids = list(g.nodes)
    pos = {}
    for k in ids:
        n = g.nodes[k]
        a = _norm(DOMAIN_ANCHORS[n.domain])
        r = DOMAIN_RADIUS[n.domain] * (1.35 - 0.55 * n.importance)
        pos[k] = [
            a[0] * r + rng.uniform(-1.1, 1.1),
            a[1] * r + rng.uniform(-1.1, 1.1),
            a[2] * r + rng.uniform(-1.1, 1.1),
        ]
    pos[SHOCK_ORIGIN] = [0.0, 0.0, 0.0]

    ideal = {}
    for e in g.edges:
        ideal[(e.src, e.dst)] = 1.05 + 1.5 * (1.0 - e.weight)

    k_rep = 2.6
    temp = 1.4
    for it in range(iterations):
        disp = {k: [0.0, 0.0, 0.0] for k in ids}

        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                dx = pos[a][0] - pos[b][0]
                dy = pos[a][1] - pos[b][1]
                dz = pos[a][2] - pos[b][2]
                d2 = dx * dx + dy * dy + dz * dz + 1e-4
                d = math.sqrt(d2)
                f = k_rep / d2
                ux, uy, uz = dx / d, dy / d, dz / d
                disp[a][0] += ux * f; disp[a][1] += uy * f; disp[a][2] += uz * f
                disp[b][0] -= ux * f; disp[b][1] -= uy * f; disp[b][2] -= uz * f

        for e in g.edges:
            a, b = e.src, e.dst
            dx = pos[b][0] - pos[a][0]
            dy = pos[b][1] - pos[a][1]
            dz = pos[b][2] - pos[a][2]
            d = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-6
            f = (d - ideal[(a, b)]) * 0.34 * (0.45 + e.weight)
            ux, uy, uz = dx / d, dy / d, dz / d
            disp[a][0] += ux * f; disp[a][1] += uy * f; disp[a][2] += uz * f
            disp[b][0] -= ux * f; disp[b][1] -= uy * f; disp[b][2] -= uz * f

        for k in ids:
            n = g.nodes[k]
            a = _norm(DOMAIN_ANCHORS[n.domain])
            tgt_r = DOMAIN_RADIUS[n.domain] * (1.25 - 0.60 * (n.stress / 100.0))
            tx, ty, tz = a[0] * tgt_r, a[1] * tgt_r, a[2] * tgt_r
            disp[k][0] += (tx - pos[k][0]) * 0.030
            disp[k][1] += (ty - pos[k][1]) * 0.030
            disp[k][2] += (tz - pos[k][2]) * 0.030

        t = temp * (1.0 - it / iterations) ** 1.5 + 0.012
        for k in ids:
            d = disp[k]
            m = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2) or 1.0
            s = min(m, t) / m
            pos[k][0] += d[0] * s
            pos[k][1] += d[1] * s
            pos[k][2] += d[2] * s
        pos[SHOCK_ORIGIN] = [0.0, 0.0, 0.0]

    cx = sum(p[0] for p in pos.values()) / len(pos)
    cy = sum(p[1] for p in pos.values()) / len(pos)
    cz = sum(p[2] for p in pos.values()) / len(pos)
    for k in ids:
        p = pos[k]
        g.nodes[k].pos = (p[0] - cx, p[1] - cy, (p[2] - cz) * z_squash)


# --------------------------------------------------------------------------
# capillaries: the fine mycelium web that fills negative space
# --------------------------------------------------------------------------

def capillaries(g: Graph, per_node: int = 11, max_len: float = 2.7):
    """Short tapering hyphae radiating off each node, plus faint proximity
    threads between nearby unlinked nodes. Pure decoration with a data leash:
    count and length scale with node importance."""
    rng = random.Random(SEED + 7)
    out = []
    linked = {(e.src, e.dst) for e in g.edges} | {(e.dst, e.src) for e in g.edges}

    for n in g.nodes.values():
        cnt = int(2 + per_node * n.importance)
        for _ in range(cnt):
            d = _norm((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1) * 0.6))
            ln = max_len * rng.uniform(0.35, 1.0) * (0.55 + n.importance)
            end = (n.pos[0] + d[0] * ln, n.pos[1] + d[1] * ln, n.pos[2] + d[2] * ln)
            out.append((n.pos, end, n.stress, n.stress * 0.75, 0.16 + 0.2 * rng.random(), n.hop))

    # long wandering hyphae off the hub nodes: these give the sweeping,
    # organic reach that separates a mycelium from a plain node-link diagram
    for n in g.nodes.values():
        if n.importance < 0.55:
            continue
        for _ in range(2 + int(3 * n.importance)):
            d = _norm((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1) * 0.5))
            ln = rng.uniform(2.6, 5.6) * (0.6 + n.importance)
            end = (n.pos[0] + d[0] * ln, n.pos[1] + d[1] * ln, n.pos[2] + d[2] * ln)
            out.append((n.pos, end, n.stress, n.stress * 0.45,
                        0.10 + 0.12 * rng.random(), n.hop))

    ids = list(g.nodes)
    for i, a in enumerate(ids):
        na = g.nodes[a]
        for b in ids[i + 1:]:
            if (a, b) in linked:
                continue
            nb = g.nodes[b]
            dx = na.pos[0] - nb.pos[0]
            dy = na.pos[1] - nb.pos[1]
            dz = na.pos[2] - nb.pos[2]
            d = math.sqrt(dx * dx + dy * dy + dz * dz)
            if d < 2.7 and rng.random() < 0.72:
                out.append((na.pos, nb.pos, na.stress, nb.stress,
                            0.13 + 0.12 * rng.random(), min(na.hop, nb.hop)))
    return out


# --------------------------------------------------------------------------
# palette
# --------------------------------------------------------------------------

_STOPS = [
    (0.00, (0.015, 0.26, 0.44)),
    (0.35, (0.04, 0.80, 0.88)),
    (0.55, (0.06, 0.90, 0.78)),
    (0.68, (1.00, 0.76, 0.16)),
    (0.80, (1.00, 0.44, 0.06)),
    (0.90, (0.99, 0.16, 0.04)),
    (1.00, (1.00, 0.05, 0.02)),
]


def _s2l(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def stress_color(stress: float, linear: bool = True):
    """0..100 stress -> RGB. Teal (calm) through gold to red (hot)."""
    t = max(0.0, min(1.0, stress / 100.0))
    for i in range(len(_STOPS) - 1):
        a, ca = _STOPS[i]
        b, cb = _STOPS[i + 1]
        if a <= t <= b:
            f = (t - a) / (b - a) if b > a else 0.0
            rgb = tuple(ca[j] + (cb[j] - ca[j]) * f for j in range(3))
            break
    else:
        rgb = _STOPS[-1][1]
    return tuple(_s2l(c) for c in rgb) if linear else rgb


def build() -> Graph:
    g = build_graph()
    assign_hops(g)
    layout(g)
    return g


if __name__ == "__main__":
    G = build()
    mh = max(n.hop for n in G.nodes.values())
    bn, conv = bottleneck(G)
    print(f"nodes={len(G.nodes)} edges={len(G.edges)} max_hop={mh}")
    print(f"capillaries={len(capillaries(G))}")
    print(f"bottleneck={bn} converging={conv}")
