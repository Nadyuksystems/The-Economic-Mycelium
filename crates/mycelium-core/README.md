# `mycelium-core` (Rust Dynamical Kernel)

Compiled Rust + `rayon` multi-threaded implementation of the Economic Mycelium V2 coupled 4-state production-financial dynamical solver.

## Build & Install Locally (PyO3)

```bash
pip install maturin
cd crates/mycelium-core
maturin develop --release
```

Once installed, `backend/dynamics/solver.py` automatically detects `_mycelium_core` and dispatches multi-trajectory Monte Carlo batches through compiled Rust (releasing the Python GIL across all CPU cores), falling back transparently to vectorized NumPy if the extension is not built.
