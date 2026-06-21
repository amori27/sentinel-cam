# Contributing to SentinelCam

Thank you for your interest in contributing to SentinelCam! We welcome pull requests, bug reports, and suggestions.

## Code of Conduct

By participating in this project, you agree to abide by our [Code of Conduct](CODE_OF_CONDUCT.md).

## How Can I Contribute?

### Reporting Bugs
- Search existing issues to verify the bug has not been reported.
- Open a new issue with a clear title and description, detailing steps to reproduce, expected behavior, and actual behavior. Include relevant log outputs.

### Suggesting Enhancements
- Open a new issue outlining the feature request, why it would be beneficial, and how it might be designed or implemented.

### Pull Requests
1. Fork the repository and create your branch from `main`.
2. Install development dependencies:
   ```bash
   pip install -e .[dev]
   ```
3. If you've added code that should be tested, add tests.
4. Ensure all tests pass:
   ```bash
   python -m unittest discover -s tests
   ```
5. Format your code using `black` and lint with `ruff`.
6. Submit a pull request detailing the changes and linking to any relevant issues.

## Style Guidelines
- Follow standard PEP 8 coding conventions.
- Provide type hints for all public functions, classes, and methods.
- Document classes and modules with descriptive docstrings.
