# WhisperTypist

> Modern audio transcription and keyboard typing automation powered by OpenAI's Whisper

[![CI/CD](https://github.com/yourusername/whispertypist/workflows/CI/badge.svg)](https://github.com/yourusername/whispertypist/actions)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Type checked: mypy](https://img.shields.io/badge/type%20checked-mypy-blue.svg)](https://github.com/python/mypy)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Overview

WhisperTypist is a professional-grade application that bridges the gap between speech and text input. It records audio, transcribes it using state-of-the-art AI models, and automatically types the result—perfect for environments where native speech-to-text is unavailable.

### Key Features

- 🎙️ **High-Quality Audio Recording** - Professional audio capture with configurable parameters
- 🤖 **AI-Powered Transcription** - Uses OpenAI's Whisper models for accurate speech recognition
- ⌨️ **Automated Typing** - Seamlessly types transcribed text using system-level input simulation
- 🎨 **Modern GUI** - Clean, intuitive interface built with Kivy
- 🔒 **Security First** - No shell injection vulnerabilities, proper input validation
- ⚙️ **Highly Configurable** - YAML and environment variable configuration support
- 🧪 **Well Tested** - Comprehensive test suite with pytest
- 📊 **Type Safe** - Full type hints and mypy validation
- 🚀 **CI/CD Ready** - GitHub Actions integration for automated testing

## Installation

### Prerequisites

- **Python 3.11 or higher**
- **PortAudio** (for audio capture)
- **ydotool** (for keyboard simulation)
- **CUDA-capable GPU** (optional, for faster transcription)

### System Dependencies

#### Ubuntu/Debian
```bash
sudo apt-get update
sudo apt-get install -y portaudio19-dev python3-dev
```

#### macOS
```bash
brew install portaudio
```

#### ydotool Installation

WhisperTypist requires `ydotool` for keyboard input simulation. Install it:

```bash
# Ubuntu/Debian
sudo apt-get install -y ydotool

# Or build from source
git clone https://github.com/ReimuNotMoe/ydotool.git
cd ydotool
mkdir build && cd build
cmake ..
make
sudo make install
```

**Important Security Configuration:**

For security, configure sudo to allow ydotool without a password:

```bash
sudo visudo
# Add this line (replace 'yourusername' with your username):
yourusername ALL=(ALL) NOPASSWD: /usr/bin/ydotool
```

### Python Package Installation

#### Option 1: pip install (recommended)

```bash
# Clone the repository
git clone https://github.com/yourusername/whispertypist.git
cd whispertypist

# Install the package with dependencies
pip install -e .

# Install development dependencies (optional)
pip install -e ".[dev]"

# For CUDA support
pip install -e ".[cuda]"
```

#### Option 2: Install from requirements.txt

```bash
pip install -r requirements.txt
```

### Configuration

#### Quick Start

Copy the example configuration and customize:

```bash
cp config.example.yaml config.yaml
# Edit config.yaml with your preferred settings
```

#### Configuration Options

WhisperTypist can be configured via:

1. **YAML file** (`config.yaml`) - Recommended
2. **Environment variables** - Prefix with `WHISPERTYPIST_`
3. **Default values** - Built-in sensible defaults

Example environment variables:
```bash
export WHISPERTYPIST_TRANSCRIPTION_MODEL_NAME="openai/whisper-large"
export WHISPERTYPIST_LOGGING_LEVEL="DEBUG"
export WHISPERTYPIST_AUDIO_SAMPLE_RATE="48000"
```

## Usage

### Basic Usage

```bash
# Run the application
python main.py

# Or if installed as a package
whispertypist
```

### GUI Controls

1. **Start Recording** - Click to begin audio capture
2. **Stop Recording** - Click to stop, transcribe, and type the result

The application will:
1. Record your speech
2. Transcribe it using Whisper AI
3. Automatically type the transcribed text at your cursor position

### Programmatic Usage

```python
from pathlib import Path
from audio_transcriber import transcribe
from keyboard_typer import type_text
from config import WhisperTypistConfig

# Load configuration
config = WhisperTypistConfig.load()

# Transcribe an audio file
text = transcribe(
    wav_file=Path("recording.wav"),
    model_name=config.transcription.model_name
)

# Type the transcribed text
type_text(text, ydotool_path=config.typing.ydotool_path)
```

## Development

### Setup Development Environment

```bash
# Clone and install with dev dependencies
git clone https://github.com/yourusername/whispertypist.git
cd whispertypist
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install
```

### Code Quality

This project maintains high code quality standards:

```bash
# Format code with Black
black .

# Sort imports with isort
isort .

# Lint with flake8
flake8 .

# Type check with mypy
mypy .

# Run all pre-commit hooks
pre-commit run --all-files
```

### Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_audio_transcriber.py

# Run with verbose output
pytest -v
```

### Project Structure

```
whispertypist/
├── main.py                    # Main application entry point
├── audio_transcriber.py       # Speech-to-text transcription
├── keyboard_typer.py          # Keyboard input simulation
├── config.py                  # Configuration management
├── pyproject.toml            # Modern Python packaging
├── config.example.yaml       # Example configuration
├── tests/                    # Test suite
│   ├── __init__.py
│   ├── conftest.py          # Pytest fixtures
│   ├── test_audio_transcriber.py
│   └── test_keyboard_typer.py
├── .github/
│   └── workflows/
│       └── ci.yml           # GitHub Actions CI/CD
└── README.md
```

## Architecture

### Component Overview

```
┌─────────────────────────────────────────┐
│            User Interface               │
│              (Kivy GUI)                 │
└───────────────┬─────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────┐
│         Audio Recording                 │
│           (PyAudio)                     │
└───────────────┬─────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────┐
│    Speech Transcription                 │
│   (OpenAI Whisper via HF)              │
└───────────────┬─────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────┐
│      Keyboard Automation                │
│          (ydotool)                      │
└─────────────────────────────────────────┘
```

### Security Features

- ✅ No shell injection vulnerabilities
- ✅ Proper subprocess argument handling
- ✅ Input validation and sanitization
- ✅ Type safety with mypy
- ✅ Comprehensive error handling
- ✅ Secure configuration management

## Performance

### Model Selection

WhisperTypist supports multiple Whisper models with different speed/accuracy tradeoffs:

| Model | Size | VRAM | Speed | Accuracy |
|-------|------|------|-------|----------|
| whisper-tiny | 39M | ~1GB | Fastest | Basic |
| whisper-base | 74M | ~1GB | Fast | Good |
| whisper-small | 244M | ~2GB | Medium | Better |
| whisper-medium | 769M | ~5GB | Slow | Great |
| whisper-large | 1550M | ~10GB | Slowest | Best |

Configure in `config.yaml`:
```yaml
transcription:
  model_name: openai/whisper-medium
```

### Hardware Acceleration

- **CUDA** (NVIDIA GPUs) - Automatic detection
- **MPS** (Apple Silicon) - Automatic detection
- **CPU** - Fallback for systems without GPU

## Troubleshooting

### Common Issues

#### ydotool Permission Denied

```bash
# Configure sudoers as shown in Installation section
sudo visudo
```

#### PyAudio Installation Error

```bash
# Install PortAudio development files
sudo apt-get install portaudio19-dev python3-dev
```

#### CUDA Out of Memory

```yaml
# Reduce batch size in config.yaml
transcription:
  batch_size: 8
```

#### Model Download Fails

```bash
# Set HuggingFace cache directory
export HF_HOME=/path/to/cache
```

## Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Run tests and linters (`pytest && black . && mypy .`)
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

### Code Standards

- Follow PEP 8 style guide (enforced by Black)
- Add type hints to all functions
- Write tests for new features
- Update documentation as needed
- Maintain test coverage above 80%

## Roadmap

- [ ] Replace PyAudio with sounddevice
- [ ] Web interface (FastAPI + React)
- [ ] Real-time streaming transcription
- [ ] Multiple transcription backend support
- [ ] macOS and Windows native keyboard support
- [ ] Docker containerization
- [ ] Model fine-tuning support
- [ ] Multi-language support

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- [OpenAI Whisper](https://github.com/openai/whisper) - Speech recognition model
- [HuggingFace Transformers](https://github.com/huggingface/transformers) - Model inference
- [ydotool](https://github.com/ReimuNotMoe/ydotool) - Keyboard input simulation
- [Kivy](https://kivy.org/) - GUI framework

## Support

- 📧 Email: support@example.com
- 🐛 Issues: [GitHub Issues](https://github.com/yourusername/whispertypist/issues)
- 💬 Discussions: [GitHub Discussions](https://github.com/yourusername/whispertypist/discussions)

---

**Made with ❤️ for the accessibility and productivity community**
