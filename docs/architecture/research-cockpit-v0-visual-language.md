# Economic Mycelium Research Cockpit V0 — Visual and Interaction Language

Status: visual specification for the approved Research Cockpit V0 architecture. This document does not change the layout structure, product scope, data contracts, or implementation boundary.

Reference mood: the supplied research-terminal image is used only for its hierarchy, restrained density, premium craft, and sense of organic depth. Economic Mycelium must remain a causal macro-stress research instrument, not a trading terminal.

## 1. Visual diagnosis

The current UI feels dense because every capability uses the same visual weight and the same vertical rhythm. A button, a long explanation, a scenario form, a history archive, and a causal result all read as equal-level blocks. The result is a tall control column with no clear distinction between “configure the next run,” “interpret the current run,” and “inspect prior runs.”

The current visual competition comes from:

- repeated bordered boxes around nearly every section;
- uppercase headings and eyebrow labels appearing at too many levels;
- long explanatory notes shown beside controls instead of at the moment of interpretation;
- multiple metric lists, ranked lists, history rows, comparison blocks, and result panels all using similar contrast;
- the map header, event feed, and sidebar headings competing for attention while the map itself is mostly a neutral canvas;
- bright button contrast and status colors appearing more often than the actual stress signal;
- vertical spacing that is consistent but not prioritized, so low-value gaps are as strong as high-value separation.

The map should own the strongest spatial contrast, the largest continuous surface, and the richest motion. Controls, metadata, and explanatory text should become quieter through smaller type, fewer borders, restrained fills, and grouped hierarchy—not through reduced accessibility.

## 2. Design principles

### 1. The map earns the strongest contrast

The Organic Stress Map is the primary storytelling surface. Surrounding surfaces should be legible but visually recede. Use a quiet shell and let stress bodies, material tendrils, selection, and causal emphasis carry the highest chromatic energy.

### 2. Calm density, not empty space

Use compact controls and short labels, but preserve breathing room around the map, inspector heading, active workspace, and primary actions. Dense data should be grouped into rows, chips, or disclosure sections rather than stacked into many independent cards.

### 3. One visual level per job

Persistent command surfaces, workspace navigation, control groups, evidence, and results must each have a recognizable treatment. Avoid giving every section a card, shadow, or accent border. Borders define containment; they do not announce importance.

### 4. Evidence is quiet, explicit, and nearby

Confidence, deterministic reasons, provenance, sample/fixture/live state, and low-propagation notices should remain readable near the result they qualify. Use muted text and compact badges, never ambiguous color alone or decorative “AI” language.

### 5. Organic means irregular signal, disciplined interface

The network may feel biological through clustered glow, uneven tendrils, layered depth, and soft transitions. The surrounding cockpit should stay measured, aligned, and inspectable. Do not make the controls look like a game HUD.

### 6. Status language is persistent and literal

Mode, scenario state, source class, selection, and boundary copy must be instantly identifiable. Use labels such as `Backend mode`, `Local fallback mode`, `Sample data`, `Static fixture`, and `Live external` exactly enough to prevent interpretation drift.

### 7. Motion explains state change

Animate workspace and selection changes with short, low-amplitude transitions. Reserve more expressive motion for propagation and loading feedback. Nothing should pulse continuously unless it represents an active causal state and remains usable with reduced motion.

### 8. Premium comes from restraint

Craft comes from optical alignment, consistent type, subtle surfaces, precise focus states, and well-calibrated color—not from dark gradients, neon accents, glass everywhere, or animated dashboards.

## 3. Light mode direction

Light mode should be the default review and documentation surface: warm-cool paper background, charcoal text, mineral borders, and restrained green/amber/rust stress accents.

### Palette and surfaces

| Role | Direction | Suggested value |
| --- | --- | --- |
| App background | cool mineral paper, not pure white | `#E9EDEB` |
| Center map surround | slightly deeper neutral to frame the map | `#DDE4E1` |
| Primary surface | warm near-white | `#F8FAF8` |
| Raised surface | clean white, used sparingly | `#FFFFFF` |
| Inset surface | pale sage-gray | `#F0F4F1` |
| Primary text | charcoal with a slight green cast | `#1C2524` |
| Secondary text | readable slate | `#5C6966` |
| Tertiary text | only for metadata, never key meaning | `#7A8581` |
| Border | low-contrast mineral line | `#D1DAD5` |
| Strong border/focus | dark desaturated teal | `#2D6D62` |
| Quiet accent | moss | `#4E8A67` |
| Material stress | burnt amber/rust | `#B76835` |
| High stress | restrained red clay | `#A84C43` |
| Calm state | muted blue-green | `#5E8D89` |

Do not use pure black, pure white for all surfaces, or large saturated fills. The map container may use a darker inset field than the rest of light mode, but it must still provide readable node labels and visible focus rings.

### Command rail

The rail is a quiet instrument strip. Use the app background or primary surface, a single vertical divider, compact identity mark, and text labels only when expanded. The active workspace is indicated by a small moss bar or filled capsule, not a large saturated tile. Run is the only filled primary button; Reset is a quiet outlined action.

The research boundary should be a small, persistent line below identity or inside the command context: `Private macro stress research view · sample data may be used · no market-action guidance.` Keep the copy explicit but visually subordinate.

### Map container

Use an inset map surface with a very subtle radial/linear tonal field: mineral teal-gray at the edges and slightly lighter center in light mode. The map should have a thin border, a generous internal margin, and no heavy card shadow. A faint grid, if used at all, must be below the network and nearly invisible.

The map header should be one compact context line: scenario label, current state, and mode/source chips. The map legend should be low-contrast until focus or hover, then remain fully readable.

### Inspector

The inspector uses the primary surface with a slightly stronger left edge or top edge to establish its relationship to the map. The selected node heading, stress band, cluster, and baseline/scenario/delta metrics form a clear top block. Evidence and deterministic reason blocks use inset surfaces or left rules, not separate glossy cards.

### Workspace tabs

Tabs sit on a single quiet baseline. The active tab uses charcoal text plus a 2px moss underline or a low-fill pill; inactive tabs use secondary text. Avoid five individual bordered buttons. Counts, when already available from current state, are compact metadata chips and must not imply new data.

### Status chips

Use a two-part chip: a small dot or rule plus literal text. Examples:

- `Backend mode` — teal outline, no success checkmark.
- `Local fallback mode` — slate/amber outline, explicit fallback wording.
- `Baseline` — neutral gray-green.
- `Scenario applied` — moss/teal.
- `Calm / low propagation` — blue-green.
- `Material causal paths` — amber/rust.
- `Sample data`, `Static fixture`, `Live external` — provenance treatments, not stress colors.

Do not use green to mean both “backend connected” and “low stress.” Source class and stress state are separate axes.

### Buttons and warnings

Buttons have 36–40px minimum height, 8px radius, compact horizontal padding, and visible focus rings. Use one filled primary action per context. Secondary actions are outlined or text-like. Destructive-looking red buttons are not needed for current behavior.

Warnings and fetch errors use a pale clay inset, a rust left rule, and explicit text. Avoid toast-only errors; existing inline error messages must remain in their result context.

## 4. Dark mode direction

Dark mode should feel like an observatory at low light, not a gaming dashboard. The network gets depth from near-black blue-green surfaces and narrow ranges of luminous moss, amber, rust, and cyan.

### Palette and surfaces

| Role | Direction | Suggested value |
| --- | --- | --- |
| App background | blue-black graphite | `#0C1213` |
| Center map surround | deep green-black | `#0A1515` |
| Primary surface | charcoal teal | `#111B1C` |
| Raised surface | slightly lifted charcoal | `#162223` |
| Inset surface | deep desaturated green | `#0F1919` |
| Primary text | soft mineral white | `#E3ECE8` |
| Secondary text | blue-gray sage | `#A2B2AD` |
| Tertiary text | dim slate | `#71817D` |
| Border | translucent mineral line | `#263737` |
| Strong border/focus | softened luminous teal | `#67B7A4` |
| Quiet accent | moss | `#78B97A` |
| Material stress | warm amber | `#D28B4D` |
| High stress | muted coral | `#D56D62` |
| Calm state | desaturated cyan | `#70AAA6` |

### Surface and contrast rules

- Keep most panels within a narrow luminance range; use border, spacing, and typography to separate them.
- Use glow only on map elements, selected state, and active material paths. Panel shadows should be diffuse and nearly invisible.
- Avoid bright green primary buttons. A dark-mode primary button may use deep teal with a mineral text label and a thin luminous edge.
- Keep dark-mode body text at a contrast level suitable for long reading; dim metadata only after the essential label has been established.
- Source chips remain visibly different from stress chips; `Live external` must not look like a high-stress warning.

### Command rail, inspector, workspace, and errors

The command rail should be slightly darker or more opaque than the app surround, with a subtle divider. The inspector should be a stable charcoal surface with a focused edge when a node/tendril is selected. Workspace tabs should use a luminous but narrow underline, never a bright neon block.

Error and unsupported-input states use muted rust text and a dark clay inset. They should remain calm and explicit; no red flashing, shaking, or full-screen alarm treatment.

## 5. Organic Stress Map visual direction

The map is the one place where the interface can be sensorial. It should read as a living dependency field whose visual energy is still governed by deterministic scenario state.

### Stress bodies

- Use irregular, softly lobed bodies rather than perfect circles. Keep the existing node geometry and layout contract; visual treatment can add layered fills, a diffuse halo, and a thin role ring.
- Baseline/unaffected bodies are small, quiet, and low-saturation. Their presence preserves graph context without stealing attention.
- Direct impacts have a clear inner core and a restrained role color. Downstream bodies use a softer halo and lower opacity than roots.
- Root shocks are the most legible nodes, but not the largest by arbitrary decoration. Their prominence should come from role, label, and controlled pulse.
- Stress intensity is encoded primarily by fill/halo scale and role, with the numeric stress value still visible in the inspector or tooltip. Do not rely on glow alone.

### Tendrils and causal paths

- Untraced edges are hairline mineral connections with low opacity.
- Traced tendrils are slightly thicker, warmer/brighter, and may use a slow dash flow or light sweep when a scenario is applied.
- Material transmission should be visually obvious at a glance but never resemble a market price ticker. Use a directional path and a short deterministic reason in the tooltip/inspector.
- Keep arrowheads and edge focus accessible at keyboard focus; do not make SVG strokes so thin that they cannot be selected.
- The causal path hierarchy is root → direct → downstream. Preserve this semantic order in color, halo, and motion.

### Clusters

Cluster regions should be atmospheric boundaries: broad translucent washes or soft contour fields behind nodes, not opaque colored panels. Cluster labels are small and quiet, becoming clearer when a node in that cluster is selected. Do not outline every region with a hard border.

### Selection and hover

- Selected node: crisp role ring, modest outer halo, dark/light label plate with high contrast, and an inspector edge cue.
- Hovered node: temporary lift in brightness and a compact tooltip; do not change layout or trigger a full inspector replacement until selection.
- Selected edge: bright enough to identify source → target, with matching contribution row highlight; keep other traced edges visible but subdued.
- Focused node/edge: use a high-contrast 2px focus ring distinct from stress color so keyboard navigation is obvious.
- Changed-since-selected markers remain a secondary outline/badge, not a competing stress color.

### Map annotation discipline

Show labels for the most important current nodes and the selected node. Avoid persistent annotation boxes for every node. Long descriptions belong in the inspector. The map should tell the propagation story first; details are retrieved by selection.

## 6. Interaction and motion guidance

Motion should be deterministic, short, and state-revealing. All motion must honor `prefers-reduced-motion: reduce` by removing transforms, pulsing, and dash animation while preserving state changes.

| Interaction | Guidance |
| --- | --- |
| Workspace open/close | Lower workspace content fades/slides 6–10px over 160–220ms; the map remains stable. The handle/tab state changes immediately so the interaction never feels blocked. |
| Workspace tab change | Active underline moves or crossfades over 120–160ms; content enters with a small opacity transition, not a large vertical slide. Preserve scroll position per workspace if feasible, otherwise start at its heading. |
| Accordion | Height transition may be used only when it does not cause large page movement; otherwise swap instantly with a 120ms opacity cue. `aria-expanded` updates before animation. |
| Node selection | Selected ring/halo settles over 140–200ms; inspector content changes immediately with a subtle crossfade. Do not zoom or pan the map automatically. |
| Edge selection | Edge emphasis and contribution-row highlight synchronize within one frame/short transition. Inspector heading updates without reflowing the map. |
| Scenario run | Disable the existing Run action while work is pending, show a compact “Applying scenario” state near the command surface, then reveal changed roles/tendrils with one restrained propagation sweep. Never use indefinite spinner motion after a response. |
| Reset baseline | Clear active stress emphasis through a quiet fade; retain history as current behavior requires. Make the return to `Baseline` explicit in the state chip. |
| Event/signal ingestion | Keep the user in Ingest, show “Mapping event” / “Normalizing signal” only while pending, then reveal the existing result inline. Source class remains visible in the result. |
| Loading | Use skeleton lines for text and a low-amplitude map field shimmer only if the map data itself is loading. Avoid full-page spinners that obscure the instrument. |
| Error | Inline, stable, and explicit. Use a small icon/rule plus text; no shake, sound, flash, or modal for current route errors. |

Avoid ambient background animation. The map may have barely perceptible drift or shimmer only when it does not imply new data or live analysis.

## 7. Typography and labeling

### Type system

- Use the existing system sans stack or a single local/system sans family. No dependency or display-font download is needed.
- App identity: 11–13px, medium weight, generous tracking; avoid oversized branding.
- Workspace and map titles: 14–18px, semibold; sentence case preferred.
- Section labels: 10–11px, 700 weight, modest uppercase tracking only for true categories.
- Body/evidence copy: 12–14px with 1.4–1.5 line-height.
- Metadata and provenance: 10–11px, never below a readable contrast threshold.
- Numeric stress values: tabular numerals where supported, medium/semibold, and always paired with a label or role.

### Permanent labels

Keep these literal and visible in the persistent shell or current context:

- `Economic Mycelium`
- `Private macro stress research view`
- `Backend mode` / `Local fallback mode`
- `Sample data` / `Static fixture` / `Live external` when applicable
- `Run Scenario` / `Reset Baseline`
- Current event/scenario label
- `Baseline` / `Scenario applied`
- Active workspace name
- Selected node/tendril identity when selection exists

### Labels that can become compact UI

- `Macro Summary`, `Top Stressed Nodes`, `Clusters`, and `Distribution` can become workspace section headings or accordion labels.
- Confidence, source, and state can become chips only when the label remains explicit in accessible text or tooltip.
- `Calm / low propagation` and `Material causal paths` can be compact state chips, but the explanatory propagation notice remains a sentence in Trace/inspector.
- Export and Compare may use compact action labels with text; icon-only controls are not recommended for V0.

### Copy compression

Shorten repeated instructional notes while preserving meaning:

- `Manual inputs · 0.00–1.00`
- `Nonzero manual inputs override the selected preset.`
- `Deterministic keyword mapping · not live news or AI analysis.`
- `Static fixture · no network call.`
- `Backend-only live fetch · browser never holds the API key.`
- `In-session history · cleared on reload.`

Avoid copy that implies prediction, certainty, trading, or live intelligence where the current behavior does not provide it. Keep the explicit research boundary and unsupported/unmapped notices; those are trust infrastructure, not clutter.

## 8. CSS implementation guidance

This is guidance for the later implementation pass, not the implementation itself.

### Class patterns

Use names that describe role and state, not visual color:

- Structure: `.cockpit-shell`, `.cockpit-rail`, `.cockpit-center`, `.cockpit-inspector`, `.cockpit-map`, `.cockpit-workspace`
- Surface: `.cockpit-surface`, `.cockpit-surface--inset`, `.cockpit-surface--raised`
- Navigation: `.workspace-tabs`, `.workspace-tab`, `.workspace-tab[aria-selected="true"]`
- State: `.status-chip`, `.status-chip--mode`, `.status-chip--source`, `.status-chip--stress`, `.status-chip--calm`, `.status-chip--material`
- Actions: `.command-button`, `.command-button--primary`, `.command-button--quiet`, `.command-button--danger` only if a future approved behavior needs it
- Map: `.organic-map`, `.organic-map__cluster`, `.organic-map__node`, `.organic-map__node--root`, `.organic-map__node--direct`, `.organic-map__node--downstream`, `.organic-map__edge--traced`, `.organic-map__edge--selected`
- Feedback: `.inline-status`, `.inline-status--loading`, `.inline-status--error`, `.inline-status--notice`

Keep existing selectors and IDs as compatibility hooks during the first implementation. New BEM-like names can be additive. Avoid selectors that encode scenario names or source values into CSS.

### Spacing and shape tokens

Use a small token scale rather than one-off margins:

| Token | Value | Use |
| --- | --- | --- |
| `space-1` | 4px | chip gaps, icon/text spacing |
| `space-2` | 8px | control gaps, compact rows |
| `space-3` | 12px | section internals |
| `space-4` | 16px | surface padding, map header gap |
| `space-5` | 20px | workspace/inspector block separation |
| `space-6` | 24px | major shell separation |
| `radius-sm` | 6px | inputs, compact rows |
| `radius-md` | 8px | surfaces, buttons |
| `radius-lg` | 12px | map/inspector outer surfaces only |

Do not use large rounded cards for every block. The map and inspector may have the largest radius; nested content should use spacing and rules.

### Surface, tile, and button guidance

- Surfaces: one background, one border, no default shadow; raised surfaces use a 1px tonal lift rather than a prominent drop shadow.
- Tiles: reserve for compact metrics or evidence; keep them aligned and limit to two or three per row.
- Buttons: one primary fill, quiet secondary outline/text, 36–40px target; `:focus-visible` must be more prominent than hover.
- Chips: 10–12px type, 4–6px vertical padding, pill shape only for true status; do not turn every label into a pill.
- Rules: prefer 1px low-contrast dividers and accent rules over boxed sections.
- Glow: map-only by default; selection and material traces may raise glow one level. Never glow the entire panel system.

### Responsive behavior

Follow the approved cockpit structure from `research-cockpit-v0.md`:

- Wide desktop: rail + map center + inspector + lower workspace.
- Mid-width: compact rail/command strip, map remains central, inspector narrows or becomes a sheet.
- Narrow: top command/workspace bar, map first, inspector sheet, active workspace below. Do not expose all workspaces as a long vertical sequence.
- At 200% zoom, preserve readable labels, focus order, and usable map selection targets. Comparison tables may scroll horizontally inside their own surface.
- Keep the lower workspace independently scrollable and capped; never let it consume the map's dominant area by default.

### Theme strategy

Use custom properties for semantic roles (`--surface`, `--text`, `--border`, `--accent-moss`, `--stress-material`, `--stress-high`, `--state-calm`) and swap values in a dark theme selector or media query. Components should consume semantic tokens rather than hard-coded light/dark colors. Do not add a theme switch as a new product feature in this pass; implement the direction so the existing/default mode can be extended safely later.

## 9. Risks

### Pretty but less usable

- Over-dark surfaces can reduce long-form evidence readability and make the inspector feel hidden.
- Excessive translucency, blur, or glow can create hierarchy ambiguity and expensive rendering.
- Tiny uppercase labels can look premium but become illegible at narrow widths or zoom.
- Removing borders without replacing them with spacing or rules can make workspace boundaries unclear.
- Map motion that changes position, zoom, or label layout can break selection and interpretation.
- Too many chips, badges, and microcharts recreate the density problem in a more fashionable form.
- A lower workspace that opens too tall can make the network secondary again.

### Research boundary risks

- Calling the runtime `Live`, `Adaptive`, `Intelligence`, or `Signal Mode` without the existing source qualifier could imply capabilities the product does not have.
- Giving external/live chips the same color as material stress could confuse data provenance with modeled consequence.
- Using certainty colors or “health” language could imply a forecast or investment signal.
- Animated causal paths must not be presented as verified real-world causation; deterministic trace/reason wording stays explicit.
- Hiding `Sample data`, `Static fixture`, fallback mode, or no-advice copy behind tooltips makes trust context optional when it must be persistent.

### Trading-terminal drift

Avoid ticker strips, P/L-like numbers, candlestick idioms, buy/sell color conventions, watchlists, ranked “winners/losers,” market-clock urgency, and red/green binary action coding. Numeric values should describe stress, delta, confidence, or propagation—not a price target or action. The visual story is event → exposure → causal propagation, not quote → signal → trade.

## 10. Final design-to-implementation prompt

```text
Implement the approved Economic Mycelium Research Cockpit V0 visual language from:
docs/architecture/research-cockpit-v0.md
docs/architecture/research-cockpit-v0-visual-language.md

Treat the visual-language document as a styling and interaction layer on top of the already-approved cockpit structure. Do not redesign the layout structure, add product features, add routes, change data contracts, migrate frameworks, or alter scenario/event/signal/history/report behavior.

Before editing, read CURRENT_STATE.md, WORKLOG.md, PROJECT_DOCTRINE.md, AGENTS.md, the blended research synthesis, and both cockpit documents. Inspect the existing selectors and tests. Preserve existing IDs/data attributes in the first implementation.

Apply a calm, premium, research-instrument visual system:
- the Organic Stress Map receives the strongest contrast, depth, and restrained motion;
- command rail, inspector, and lower workspaces become quieter through semantic surfaces, compact spacing, fewer borders, and clear hierarchy;
- mode, scenario state, selection, workspace, and source provenance remain literal and visible;
- sample, static fixture, local fallback, backend, and live external states stay distinguishable from stress state;
- light mode uses mineral paper/sage surfaces with moss, amber, and clay accents;
- dark mode uses graphite/blue-green surfaces with restrained moss, amber, and coral accents, never gamer neon;
- map roles remain root → direct → downstream → calm, with selected/hover/focus states clearly distinct;
- motion is short, low-amplitude, deterministic, and disabled appropriately for reduced-motion users;
- no visual treatment may imply prediction, verified causation, investment advice, or trading action.

Use semantic CSS custom properties and role/state class names. Add styles and small render-only markup hooks as needed, but do not move or duplicate current behavior. Keep existing map geometry, inspector evidence, controls, event handlers, and backend/local fallback paths intact. Do not add a theme switch or any new workflow.

Implement in checkpoints:
1. Add semantic visual tokens and shell/surface/state classes.
2. Style the persistent rail, map container, inspector, workspace tabs, controls, provenance chips, and inline feedback.
3. Style map bodies, tendrils, roles, clusters, selection, hover, focus, and calm/material states without changing causal logic.
4. Add the specified reduced-motion and responsive visual behavior while preserving the approved layout structure.
5. Run existing JS/backend tests and add only focused UI assertions for stable hooks, accessibility state, and mode/source labeling if required.
6. Manually verify Backend mode, Local fallback mode, direct-open fallback, scenario run/reset, event/signal ingestion, history/comparison, node/tendril selection, keyboard focus, 200% zoom, narrow widths, and console cleanliness.

If a visual improvement appears to require a new feature, data source, backend change, selector rename, or behavior change, stop and report it instead of expanding scope. Update WORKLOG.md and CURRENT_STATE.md with exact verification results when complete.
```
