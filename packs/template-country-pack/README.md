# Contributor Template: Regional / Corridor Pack

Copy this folder to `packs/<your-pack-id>/` and populate:

1. **`pack.json`**: Pack metadata, official data citations, and node definitions (including short-run CES substitutability `sigma` and baseline `icr_base`).
2. **`io_flows.json`**: Non-negative intermediate flows (`flows`) and strictly positive `gross_output_y` matching `node_order`.
3. **Verification**: Run `npm test` to confirm schema integrity, spectral diagnostics, and offline reproducibility.
