# WAITLAB clean-room reproducibility report

**Run date:** 2026-09-08  
**Platform:** Windows, CPython 3.12.10  
**Environment:** fresh virtual environment at a task-local `work/waitlab-cleanroom` path (not part of the release)

**Archived release:** [WAITLAB v1.0.0 on Zenodo](https://doi.org/10.5281/zenodo.22672849)

## Commands executed

```powershell
python -m venv work\waitlab-cleanroom
work\waitlab-cleanroom\Scripts\python.exe -m pip install --upgrade pip
work\waitlab-cleanroom\Scripts\python.exe -m pip install -e ".[dev]"
work\waitlab-cleanroom\Scripts\python.exe -m waitlab.release_check
work\waitlab-cleanroom\Scripts\python.exe -m build
```

## Results

| Gate | Result |
|---|---|
| Fresh dependency resolution | Pass |
| Editable installation | Pass |
| Full test suite | Pass - 29 tests |
| Static analysis | Pass - Ruff |
| Reproduction pipeline | Pass |
| Notebook clean-kernel execution | Pass |
| Five-tab Streamlit AppTest | Pass |
| Source distribution build | Pass |
| Wheel build | Pass |

The notebook emitted normal Windows/Jupyter local-kernel transport warnings; execution completed and wrote the expected notebook artifact.

## Resolved core versions

- Python 3.12.10
- pip 26.2.1
- WAITLAB 0.9.0 release candidate
- NumPy 2.5.3
- SciPy 1.18.1
- pandas 3.0.5
- Matplotlib 3.11.1
- Streamlit 1.63.0
- pytest 9.1.1
- Ruff 0.16.6

## Minimal reproduction path

After installing `.[dev]`, run:

```bash
python -m waitlab.release_check
```

This executes tests, static checks, deterministic artifact generation, clean-kernel notebook execution, and artifact-label validation. The Streamlit app itself is exercised in-process by two AppTest tests covering all five tabs and widget reruns.

## Reproducibility boundary

The clean-room run verifies the repository on Windows/Python 3.12. CI is configured for Python 3.10, 3.11, and 3.12 on Ubuntu, but hosted GitHub Actions results do not exist until the repository is pushed. Dependency ranges are bounded in `pyproject.toml`; the exact successful environment is recorded above. All generated evidence remains synthetic/computational.

The immutable release source is archived by Zenodo under DOI `10.5281/zenodo.22672849`. The archive corresponds to GitHub tag `v1.0.0`; subsequent DOI and landing-page documentation on `main` does not alter that tagged research release.
