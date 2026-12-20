# .github

Shared GitHub configuration for StratusQ-Inc.

## Rust supply chain

[`.github/workflows/rust-supply-chain.yaml`](.github/workflows/rust-supply-chain.yaml) is a reusable workflow for every StratusQ Rust repo. It runs:

| Job | What fails it |
|---|---|
| `cargo-deny` | A missing `deny.toml`, an advisory exception without a reason, a licence outside the allow list, a banned or wildcard dependency, a yanked or vulnerable crate, an unmaintained direct dependency, or a crate from a source other than crates.io and the PM agents' private registry |
| `cargo-audit` | A RustSec vulnerability in `Cargo.lock` not accepted in `deny.toml` |
| `dependency-review` | On pull requests: a new dependency with a high or critical advisory, or with a licence outside the allow list |

Allowed licences: MIT, Apache-2.0, BSD-3-Clause, ISC and Unicode-3.0, plus the per-crate exceptions in the baseline.

### Adopting it in a repo

1. Copy [`supply-chain/deny.toml`](supply-chain/deny.toml) to the repo root.
2. A library crate published to the private registry declares `publish = ["pmagents"]` in its `Cargo.toml`, so its own proprietary licence is not checked.
3. Add a job to the repo's CI that runs on pull requests and pushes to main:

   ```yaml
   supply-chain:
     permissions:
       contents: read
       id-token: write
       pull-requests: write
     uses: StratusQ-Inc/.github/.github/workflows/rust-supply-chain.yaml@main
     with:
       cargo-registry: ${{ vars.PM_AGENTS_CARGO_REGISTRY }}
       azure-client-id: ${{ vars.AZURE_CLIENT_ID }}
       azure-tenant-id: ${{ vars.AZURE_TENANT_ID }}
       azure-subscription-id: ${{ vars.AZURE_SUBSCRIPTION_ID }}
   ```

4. Fix what the first run finds, or accept it in `deny.toml` with a reason and an ADO reference:

   ```toml
   [advisories]
   ignore = [
       { id = "RUSTSEC-2024-0001", reason = "No fixed version; not reachable from our code. AB#1234" },
   ]
   ```

   A bare `"RUSTSEC-..."` string fails the check. `cargo-audit` accepts the same reasoned exceptions.

Dependency review uses GitHub's dependency graph API. On a private repo it needs GitHub Code Security; where that is not enabled, pass `dependency-review: false`.

### Changing it

`.github/workflows/self-test.yaml` runs on every pull request: the checker's unit tests (`python3 -m unittest discover -s supply-chain`), actionlint, and the reusable workflow against `tests/fixture-crate`, whose `deny.toml` must stay identical to the baseline.
