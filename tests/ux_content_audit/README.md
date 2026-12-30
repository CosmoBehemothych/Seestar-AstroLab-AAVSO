# Independent UI migration and content audit

The inventory and runtime comparison verify that original teaching material, links, controls and approved new functionality remain available. A static result does not prove a control is visible or scientifically eligible in every state. The browser test blocks all external services and needs a working Chromium executable. Actual integrations and raw-frame science have separate tests.

```bash
python inventory.py BASE_REPO --out baseline.json
python inventory.py CANDIDATE_REPO --out candidate.json --compare baseline.json
python runtime_content_audit.py BASE_REPO CANDIDATE_REPO --out runtime_report.json
```

The baseline records historic control IDs and checksums, including controls deliberately removed for scientific export safety. The runtime gate verifies their absence, preserves approved instructional text and checks actual screenshot file hashes. Legacy controls or labels in test evidence do not imply a feature is available in production.

## Portable reference fixtures

The historical baseline is data-only; no historical executable source or diagnostic generator is needed for public CI. The original structural inventory is pinned by its exact checksum. The approved geometry/mode-order fixture records seven control-row and twelve text-hash-row changes resulting from the original reviewed six geometry substitutions and one exact tab reorder; original rows and file identity are checked before applying. The eight original runtime baseline records were extracted without modification from a successful actual Chromium content audit (21 beginner + 8 graph lessons per locale, zero baseline errors). They are gzip-compressed for storage and their decompressed SHA-256 is independently pinned in the test. The candidate itself still runs in real Chromium in all eight locales; all comparison rules, approved exceptions, control visibility checks, and required tutorial tests remain active. Altered or missing fixtures fail closed.

```bash
python tests/ux_content_audit/inventory.py . --compare tests/ux_content_audit/baseline.json --require-approved-new-locales --approved-a9-mode-order --approved-geometry-fixture tests/ux_content_audit/approved_geometry_inventory.json --out ux-content-inventory.json
python tests/ux_content_audit/runtime_content_audit.py tests/ux_content_audit/runtime_baseline . --frozen-baseline --require-v-transform-gate --require-upper-limit-labels --approved-guide-revision --out ux-content-runtime-report.json
```
