# WAITLAB final publication report

**Publication review date:** 2026-09-09  
**Repository:** https://github.com/Aayush-Kadam/WaitLab  
**Live app:** https://ghfupthals7m3sza4lukku.streamlit.app/  
**Research release:** https://github.com/Aayush-Kadam/WaitLab/releases/tag/v1.0.0  
**Immutable research tag:** `v1.0.0` at `ecd6a45723b4835087162d0b6e16ffa125f4294f`
**Professor-package commit:** `4377210266a321c7cb56076a384ae16a2496bb1a`

## Versioning decision

The verified `v1.0.0` tag remains immutable. Final landing-page, public-link, archival-metadata, and publication-report edits are documentation and distribution changes on `main`; they do not alter the verified research engine or warrant rewriting the tag. No `v1.0.1` tag is created unless a later code or packaged-artifact correction requires one.

## Public professor package

- Source paper: `docs/Waiting_for_a_Better_Pool.pdf`
- Computational companion: `docs/WAITLAB_Computational_Companion.pdf`
- Live five-tab exhibit: https://ghfupthals7m3sza4lukku.streamlit.app/
- Demonstration: `artifacts/demo/waitlab_demo.gif`
- Reproducibility record: `REPRODUCIBILITY_REPORT.md`
- Adversarial audit: `AUDIT_REPORT.md`
- Paper-to-code map: `docs/PAPER_TO_CODE.md`
- Outreach and CV copy: `OUTREACH_PACKAGE.md`
- Citation metadata: `CITATION.cff`
- Zenodo deposition metadata: `.zenodo.json`

## Verification record

| Check | Status |
|---|---|
| Original `v1.0.0` commit/tag identity | Pass — `ecd6a45723b4835087162d0b6e16ffa125f4294f` |
| Unit and integration tests | Pass — 29 tests |
| Ruff static checks | Pass |
| Deterministic reproduction pipeline | Pass |
| Notebook execution | Pass |
| Source and wheel builds | Pass |
| Local five-tab AppTest | Pass |
| Public Streamlit initial render | Pass |
| Public five-tab navigation smoke test | Pass — all five tabs selected successfully |
| Public-link audit | Pass after final documentation commit |
| Clean Git status | Pass after final publication commit |

## DOI status

No DOI is claimed in this report or in `CITATION.cff`. Zenodo-ready metadata are present. GitHub authorization was initiated on 9 September 2026, but the Zenodo/CERN service returned HTTP 503 on both the OAuth callback and repository-settings page. A DOI will be added only after the service recovers, a real deposit is created, and the identifier is verified.

## Remaining external step

Retry Zenodo's GitHub settings page after its service recovers, enable `Aayush-Kadam/WaitLab`, and select **Create release** for `v1.0.0`. This is the only remaining optional archival step; the source release and public interactive exhibit are complete without it.
