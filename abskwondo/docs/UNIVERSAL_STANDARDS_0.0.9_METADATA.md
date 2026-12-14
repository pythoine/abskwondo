# Absqonte 0.0.9 — Identity and licence metadata corrective

**Baseline:** exact user-uploaded `Absqonte-0.0.8-source.zip`, SHA-256
`80a4c76b61cc4a057bff4f7bd3f28181ed1561fb5b861850dbfddfa44021495e`.

**User-confirmed identity:** Application `Absqonte`; publisher `brunonlinespace`;
repository `https://github.com/suite-pythoine/absqonte`; GNU GPL version 3.
The organisation `suite-pythoine` hosts the repository but is **not** the publisher.
The repository location is user-provided and not independently tested for reachability.

## Scope

- Advance version 0.0.8 → 0.0.9 in source identity and version probes.
- Declare canonical repository in Suite component manifest and PEP 621 metadata.
- Declare application-wide GPLv3 in both manifest and Python build metadata.
  Use `GPL-3.0-only` as the conservative SPDX expression for the explicitly
  supplied GPLv3 designation; no GPLv3-or-later permission is presumed.
- Bundle complete original GPLv3 licence text under `absqonte/LICENSE` and
  include it in the installed wheel. The command icon licence and provenance
  notice are retained unchanged.
- Extend existing source QA to assert repository/publisher/licence coherence;
  regenerate full-tree source manifest.

All shared cleaning logic, queue model, Qt/GTK interface implementation,
appearance rules and artwork are unchanged byte-for-byte. All prior audit
records, including `UNIVERSAL_STANDARDS_0.0.8_AUDIT.md`, remain historical.

## Outstanding acceptance gates

Source metadata conformity does not constitute full Universal X compliance.
Actual Qt and GTK GUI launches on Fedora, generic native AppImage/Windows/Flatpak
builds and runs, native desktop/AppStream validation, and actual Suite Pythoine
integration remain unverified. Factory-side corrective audits remain separate.
