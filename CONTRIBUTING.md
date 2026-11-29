# Contributing to BOA Engine

Thank you for your interest in contributing to BOA Engine!

## Getting Started

1. Fork the repository.
2. Clone your fork.
3. Create a new branch.
4. Create a Python virtual environment.
5. Install the project using `pip install -e ".[metrics]"`.

## Development Guidelines

- Maintain compatibility with Python 3.10 and newer.
- Follow PEP 8 coding conventions.
- Use descriptive variable and function names.
- Add type hints where appropriate.
- Avoid unnecessary dependencies.
- Maintain compatibility with the public API.
- Document new features and significant changes.

## Testing

Run the test suite before submitting a pull request:

`python -m unittest discover -s tests -v`

All existing tests should pass.

## Pull Requests

- Describe the changes clearly.
- Reference related issues.
- Include tests for new functionality.
- Keep unrelated changes in separate pull requests.

## Licensing

Contributions are submitted under the GNU General Public License v3.0 (GPL-3.0-only).

Contributors must have the necessary rights to submit their contributions.