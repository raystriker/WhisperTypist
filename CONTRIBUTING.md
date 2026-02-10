# Contributing to WhisperTypist

Thank you for your interest in contributing to WhisperTypist! This document provides guidelines and instructions for contributing.

## Code of Conduct

By participating in this project, you agree to maintain a respectful and inclusive environment for all contributors.

## How to Contribute

### Reporting Bugs

Before creating a bug report:
- Check the existing issues to avoid duplicates
- Collect information about the bug (OS, Python version, error messages, etc.)

Create a detailed bug report including:
- Clear, descriptive title
- Steps to reproduce
- Expected vs actual behavior
- Error messages and stack traces
- System information

### Suggesting Enhancements

Enhancement suggestions are tracked as GitHub issues. Provide:
- Clear, descriptive title
- Detailed description of the proposed feature
- Rationale for why this enhancement would be useful
- Examples of how it would be used

### Pull Requests

1. **Fork the repository** and create your branch from `main`
   ```bash
   git checkout -b feature/my-new-feature
   ```

2. **Set up development environment**
   ```bash
   pip install -e ".[dev]"
   pre-commit install
   ```

3. **Make your changes**
   - Write clear, self-documenting code
   - Add type hints to all functions
   - Follow existing code style

4. **Add tests**
   - Write tests for new functionality
   - Ensure all tests pass
   - Maintain or improve code coverage

5. **Run quality checks**
   ```bash
   # Format code
   black .
   isort .

   # Lint
   flake8 .
   pylint *.py

   # Type check
   mypy .

   # Run tests
   pytest
   ```

6. **Commit your changes**
   - Use clear, descriptive commit messages
   - Follow conventional commits format:
     ```
     feat: add new feature
     fix: resolve bug in component
     docs: update documentation
     test: add missing tests
     refactor: restructure code
     ```

7. **Push and create PR**
   ```bash
   git push origin feature/my-new-feature
   ```
   - Provide a clear description of your changes
   - Link related issues
   - Request review from maintainers

## Development Guidelines

### Code Style

- **Python**: Follow PEP 8 (enforced by Black)
- **Line length**: 100 characters max
- **Imports**: Organized with isort
- **Type hints**: Required for all functions
- **Docstrings**: Google style for all public functions

### Type Hints

All functions must have type hints:

```python
def process_audio(file_path: Path, sample_rate: int = 44100) -> str:
    """
    Process audio file and return transcription.

    Args:
        file_path: Path to audio file
        sample_rate: Audio sample rate in Hz

    Returns:
        Transcribed text

    Raises:
        FileNotFoundError: If audio file doesn't exist
    """
    ...
```

### Testing

- Write unit tests for all new functions
- Use pytest fixtures for common setup
- Mock external dependencies
- Aim for >80% code coverage

Example:
```python
import pytest
from unittest.mock import patch, MagicMock

def test_transcribe_success(mock_audio_file):
    """Test successful transcription."""
    with patch('audio_transcriber.pipeline') as mock_pipeline:
        mock_pipeline.return_value = MagicMock(
            return_value={'text': 'test'}
        )
        result = transcribe(mock_audio_file)
        assert result == 'test'
```

### Documentation

- Update README.md for user-facing changes
- Add docstrings to all public functions
- Include code examples for new features
- Update configuration documentation

### Commit Messages

Follow conventional commits:

```
<type>(<scope>): <subject>

<body>

<footer>
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `test`: Test updates
- `refactor`: Code restructuring
- `perf`: Performance improvements
- `chore`: Maintenance tasks

Example:
```
feat(transcription): add support for whisper-large model

Added configuration option to select whisper-large model for
improved transcription accuracy. Updated documentation and tests.

Closes #123
```

## Project Structure

```
whispertypist/
├── main.py                  # Application entry point
├── audio_transcriber.py     # Transcription logic
├── keyboard_typer.py        # Keyboard automation
├── config.py                # Configuration management
├── pyproject.toml           # Package configuration
├── tests/                   # Test suite
├── .github/workflows/       # CI/CD pipelines
└── docs/                    # Documentation
```

## Release Process

Maintainers follow this process for releases:

1. Update version in `pyproject.toml`
2. Update CHANGELOG.md
3. Create release branch
4. Run full test suite
5. Create GitHub release
6. Publish to PyPI

## Questions?

- Open a [GitHub Discussion](https://github.com/yourusername/whispertypist/discussions)
- Check existing issues and documentation
- Reach out to maintainers

## Recognition

Contributors will be recognized in:
- GitHub contributors page
- Release notes
- README acknowledgments

Thank you for contributing to WhisperTypist!
