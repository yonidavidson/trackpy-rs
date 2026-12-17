# Python releases

The version in `Cargo.toml` supplies the native version and the Python package version. Standard CPython 3.10+ uses the stable ABI. Only the native linker and Python API ship in the wheels. The validation reference tree, images, model weights and movie stay out of the source distribution.

## Build and test locally

Use CPython, a stable Rust toolchain and a clean checkout. The commands below use a POSIX shell.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install build twine
python -m build
python -m twine check --strict dist/*
python -m pip install dist/*.whl
python -m pip check
python -I tests/installed.py
python -I -m unittest discover -s tests -v
```

## Promote a build

1. Update the version in Cargo.toml and Cargo.lock together. Run [Build and test Python distributions](https://github.com/yonidavidson/trackpy-rs/actions/workflows/wheels.yml) on a branch whose commit will be an ancestor of main, or dispatch the build directly on main. Pull request test artifacts are excluded from release promotion.
2. Review the five native test results, the Linux Python matrix, the source installation and the Twine checks. Download `verified-distributions` and run `sha256sum -c SHA256SUMS` inside the extracted directory.
3. Commit the reviewed manifest to `releases/vX.Y.Z/SHA256SUMS`, update the hashed download links in `docs/wheels/index.html` and change `releases/current.json` to the new tag and successful workflow run ID. Add release notes to `releases/vX.Y.Z/NOTES.md` and update the installation examples. Pushing that record to main starts [Release verified distributions](https://github.com/yonidavidson/trackpy-rs/actions/workflows/publish.yml). Regular pushes do not publish packages.
4. The workflow checks ancestry and package sources, validates all six hashes, creates a GitHub release, tests the public downloads and requests PyPI publication. The PyPI job alone has OIDC permission. It receives the same files without rebuilding.

## PyPI authorization

[Trackpy-RS on PyPI](https://pypi.org/project/trackpy-rs/) trusts the `publish.yml` workflow in `yonidavidson/trackpy-rs` with the `pypi` environment. [Manage the publisher on PyPI](https://pypi.org/manage/project/trackpy-rs/settings/publishing/). The repository does not require a PyPI password or long-lived token.

If GitHub already has the release but PyPI rejected authorization before any uploads, check the publisher settings and rerun the failed job. Alternatively, run the publish workflow manually from main with the existing release tag. Manual runs check the GitHub release files against the committed hashes. If an upload was interrupted, inspect the files already on PyPI before proceeding. Never replace a published file in place.
