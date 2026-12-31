# Changelog

## v1.6.2 (release candidate)

- Updated the bundled TLS certificate authority store to certifi 2026.11.20, addressing [CVE-2026-144304](https://github.com/advisories/GHSA-6q48-6c7w-9gw2). This addresses a certificate-trust risk; there is no evidence here of a compromise or credential leak. Keep Windows and its trusted root certificate store up to date; some verified HTTPS paths also use the system trust store.
- Updated the image-processing library to [Pillow 13.0.0](https://pypi.org/project/pillow/13.0.0/), including security fixes. The remaining published [ImageMath advisory (CVE-2026-137940)](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) has no fixed release as of this patch. AstroLab does not call ImageMath; FITS previews are constructed from NumPy arrays and encoded as JPEG.
- No changes to the photometric formulas, quality criteria or observation workflow are intended in this dependency-only patch.

## v1.6.1 (2026-12-31)

- At the Target step, PRO: FITS Photometry is listed first; the former Export to AAVSO mode is named CSV photometry and listed second. Report export remains the fifth step.
- Wi-Fi FITS/CSV imports now show actual transfer progress: scanning, file/byte counts, and local-copy verification. FITS processing reports attempted/total frames for local and network folders and reanalysis; unknown-total stages remain indeterminate. Measured/eligible counts remain separate scientific outcomes.
- Folder selection now shows Windows waiting states, prevents overlapping native dialogs and analyses, and discards stale selections. The local picker starts in a checked local profile or system-drive root; lifecycle diagnostics omit paths.
- Synchronized archive reads with writes to prevent a Windows file-sharing race; prevented stale automatic panel closure after returning to Target.


## v1.6.0

- Redesigned workspace: Home, Target Radar, the five-step observation workflow, Light Curve Lab, PRO FITS, archive, learning and settings.
- Scientific validation of original sources, catalogue identity, independent comparison/check stars and individual FITS frames. Unsuitable measurements remain blocked for scientific export.
- FITS and CSV folder selection, local Wi-Fi access, source-specific catalogue diagnostics and observing conditions.
- Separate series and passbands, frame-level rejection and exact-frame review, chart-linked selection, visual stabilization and check-star chart improvements.
- Confirmed current-session reset from Target; observer profile and history are retained. Local preparation is not AAVSO submission.
- Eight interface languages, revised illustrated learning, and seasonal winter artwork with reduced-motion support.

Earlier published versions: [v1.5.0](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.5.0), [v1.4.0](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/tag/v1.4.0), [all releases](https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases).
