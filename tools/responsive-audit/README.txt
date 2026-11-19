RUSHD AI - RESPONSIVE AUDIT SYSTEM V1

200 unique desktop and laptop viewport profiles.
Two application directions: RTL and LTR.
Expected viewport audits: 400.

Run from the frontend directory:

.\node_modules\.bin\playwright.cmd test --config ..\tools\responsive-audit\playwright.config.cjs

Open HTML report:

.\node_modules\.bin\playwright.cmd show-report ..\tools\responsive-audit\artifacts\html-report

Main custom report:

tools\responsive-audit\artifacts\responsive-audit.json

Screenshots:

tools\responsive-audit\artifacts\screenshots

The audit checks horizontal page overflow, visible elements escaping
the viewport, overlaps between selected layout siblings, and the
quarterly chart internal scrolling state.

The audit does not automatically determine visual aesthetics,
content correctness, or whether every text truncation is acceptable.
These require additional visual and semantic review.