# RC1 verification

1. Create a clean virtual environment and install the wheel with pip (including dependencies).
2. From outside the source tree, import boa_engine, resolve every public export and check nested core class identity.
3. Run examples/minimal_game.py and exit with Escape or the close button.
4. From the source root run `python -m unittest discover -s tests -v`.
5. Repeat Alpha 3 runtime checks and same-PID HUD benchmark.
6. Validate supported Python versions and OS/SDL configurations; verify dependency compatibility.
7. Confirm distribution name availability, ownership, license, and repository metadata.
8. Build with `python -m build`; validate artifacts with `python -m twine check dist/*`.
9. After owner approval, upload to TestPyPI, verify installation, then approve RC1. No upload is performed by this package.
