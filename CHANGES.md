# Changes against upstream

This repository is a modified copy of
[nussfuellung/paradigma-homeassistant](https://github.com/nussfuellung/paradigma-homeassistant).
As required by GPL-3.0 section 5(a), the modifications are listed here.

Base: upstream `main` at commit `3cb967e` (version 2.6.4).

## 2026-12-14 — repository setup

- `hacs.json`: removed `zip_release` and `filename`. Upstream ships a `paradigma.zip`
  release asset built by `.github/workflows/release.yml`; this copy publishes no GitHub
  releases, so HACS has to install the current state of the `main` branch instead.
- `custom_components/paradigma/manifest.json`:
  - `version` set to `2.6.4+local.1` to make the running build identifiable in Home Assistant.
  - `documentation`, `issue_tracker` and `codeowners` point at this copy.
- `README.md`: notice that this is a modified GPL-3.0 copy, badges repointed, and the
  marketplace install steps replaced with custom-repository instructions.
