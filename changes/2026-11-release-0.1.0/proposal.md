# Proposal — first release (0.1.0) of framedown and framedown-kokoro

**Status:** approved by the owner in chat on 2026-11-29 ("Si está lista la fase 7, empecemos el
proceso de hacer commit, push de la rama, crear el PR y si el CI pasa mergear y aprobar a develop
el PR, luego hacer todo el proceso para publicar en main y publicar en PyPI tanto framedown como
el plugin de kokoro de framedown").

## Why
All phases (0–7) are implemented. The constitution (Art. 8, stack table) asks for a SemVer
version and a `CHANGELOG.md` entry on every release, and for publication through GitHub Actions
Trusted Publishing once the implementation is approved. Today both packages say `0.0.1`, the
plugin requires `framedown>=0.3` (a version that will never exist on PyPI before it), and the
release workflow builds only `framedown`.

## What changes
- Both packages are released as **0.1.0** (first public, pre-1.0 release).
- `framedown-kokoro` requires `framedown>=0.1.0`.
- `CHANGELOG.md` (Keep a Changelog) with the 0.1.0 entry, including the behavior change of
  REQ-EXP-005 (imported Marp slides with notes get `duration: auto`).
- The release workflow, still triggered only by a `v*` tag, builds **both** distributions and
  publishes them in one Trusted Publishing step (environment `pypi`); it refuses to publish when
  the tag does not match both package versions.

## Out of scope
Independent release cadence for the plugin (one tag releases both for now).
