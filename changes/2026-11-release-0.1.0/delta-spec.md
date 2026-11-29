# Delta spec — release 0.1.0

## MODIFIED

| ID | Priority | Phase | Requirement |
| --- | --- | --- | --- |
| REQ-PKG-006 | MUST | 0 | THE SYSTEM SHALL provide CI workflows for lint, types, fast tests and slow tests on Linux, and a release workflow using PyPI Trusted Publishing that runs only on a `v*` tag, builds both `framedown` and `framedown-kokoro`, and publishes nothing when the tag differs from either package version. |

## ADDED

| ID | Priority | Phase | Requirement |
| --- | --- | --- | --- |
| REQ-PKG-007 | MUST | 7 | THE SYSTEM SHALL keep `framedown` and `framedown-kokoro` at the same version, SHALL make the plugin require a `framedown` version not above it, and SHALL have a `CHANGELOG.md` section for that version. |
