# `mycelium-core` (Rust Dynamical Kernel — PyO3 + WebAssembly)

Compiled Rust implementation of the Economic Mycelium V2 coupled 4-state production-financial dynamical solver. One pure-Rust numerical core (`src/solver.rs`) compiles to both:

1. **Native Python extension (`PyO3` + `rayon`)** — releases the GIL across all CPU cores (~28.5× faster than NumPy on 10,000-path Monte Carlo with `< 1e-15` max absolute difference).
2. **Browser WebAssembly (`wasm32-unknown-unknown` + `wasm-bindgen`)** — bit-for-bit identical math for zero-backend browser execution.

## Build & Install for Python (`PyO3`)

```bash
pip install maturin
cd crates/mycelium-core
maturin develop --release
```

## Build for WebAssembly (`wasm32`)

```bash
rustup target add wasm32-unknown-unknown
cargo build --release --target wasm32-unknown-unknown --no-default-features --features wasm
```
