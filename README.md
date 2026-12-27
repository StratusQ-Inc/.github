# StratusQ-Inc/.github

This repository holds GitHub configuration that is shared across the StratusQ-Inc organization. Most of our product repositories are private. This one is public so that every StratusQ repository can call the shared workflows without extra access settings, and so that anyone can see how we check our dependencies.

Nothing here is secret. The workflows contain no credentials; a repository that calls them supplies its own through GitHub's OIDC login.

## What's here

| Path | What it is |
|---|---|
| [`.github/workflows/rust-supply-chain.yaml`](.github/workflows/rust-supply-chain.yaml) | A reusable workflow that checks a Rust repository's dependencies |
| [`supply-chain/deny.toml`](supply-chain/deny.toml) | The baseline [cargo-deny](https://github.com/EmbarkStudios/cargo-deny) policy our Rust repositories start from |
| [`supply-chain/check_deny_config.py`](supply-chain/check_deny_config.py) | A check that runs before cargo-deny: the policy file must exist, and every accepted advisory must state why |
| [`.github/workflows/self-test.yaml`](.github/workflows/self-test.yaml) | Tests for all of the above, run on every pull request |
| [`tests/fixture-crate`](tests/fixture-crate) | A tiny crate the self-test runs the workflow against |

## The Rust supply-chain workflow

Every StratusQ Rust repository calls this workflow on its pull requests and on pushes to `main`. It fails the build when:

| Job | Fails when |
|---|---|
| `cargo-deny` | the repository has no `deny.toml`, or an accepted advisory has no reason; a dependency's licence is outside the allow list; a dependency is banned, uses a wildcard version or is yanked; a known vulnerability affects a dependency; a direct dependency is unmaintained; or a crate comes from anywhere other than crates.io and our private registry |
| `cargo-audit` | a [RustSec](https://rustsec.org/) advisory affects `Cargo.lock` and is not accepted in `deny.toml` |
| `dependency-review` | on pull requests only: a newly added dependency has a high or critical advisory, or a licence outside the allow list |

**Allowed licences:** MIT, Apache-2.0, BSD-3-Clause, ISC and Unicode-3.0. Any other licence is accepted only for a named crate, with a comment explaining why. The baseline has two such exceptions: `foldhash` (Zlib) and `ar_archive_writer` (Apache-2.0 WITH LLVM-exception).

**Accepting an advisory:** when no fixed version exists, a repository can accept the advisory, but only with a reason and a reference to the work item that tracks removing it:

```toml
[advisories]
ignore = [
    { id = "RUSTSEC-2024-0001", reason = "No fixed version yet; the affected function is not used. AB#1234" },
]
```

A bare `"RUSTSEC-..."` entry fails the check. `cargo-audit` accepts the same exceptions, so the policy lives in one place.

### Calling it from a StratusQ repository

1. Copy [`supply-chain/deny.toml`](supply-chain/deny.toml) to the repository root.
2. If the repository publishes a library crate to our private registry, add `publish = ["pmagents"]` to that crate's `Cargo.toml`. Our own crates are proprietary: the baseline names that registry under `[licenses.private] registries`, so cargo-deny does not check the licence of a crate that publishes only there.
3. Add a job to the repository's CI:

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
       dependency-review: false
   ```

`dependency-review` uses GitHub's dependency graph. On a private repository that needs GitHub Code Security, so our private repositories turn it off; cargo-deny still enforces the same licence and advisory rules. Public repositories, this one included, leave it on.

### Using it outside StratusQ

The workflow and the checker are MIT-licensed (see [LICENSE](LICENSE)), so you are welcome to copy them. Bear in mind they are built for our repositories:
- The baseline `deny.toml` allows our private Cargo registry as a source, and treats crates published only to it (`pmagents`) as private. Replace both with your own registry, or remove them.
- Leave the `cargo-registry` and Azure inputs empty if you only use crates.io.

## Changing this repository

Open a pull request. The self-test runs on every pull request and must pass before merging:
- the checker's unit tests (`python3 -m unittest discover -s supply-chain`);
- [actionlint](https://github.com/rhysd/actionlint) on every workflow;
- the supply-chain workflow against `tests/fixture-crate`.

The fixture's `deny.toml` must stay identical to the baseline; a unit test checks it.

A change here affects every StratusQ repository that calls `@main` on its next run. Test a change to the policy against a real repository before merging it.
