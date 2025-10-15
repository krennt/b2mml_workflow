# B2MML Analyzer Installation Guide

This guide covers different installation options for the B2MML Analyzer tool.

## Quick Start (Recommended)

For the best experience with all features:

```bash
# Install all features
pip install -r requirements.txt

# Test installation
python b2mml_analyzer_cli.py info
```

## Installation Options

### 1. Full Installation (Recommended)

Includes all features: enhanced CLI, templates, validation, and more.

```bash
pip install -r requirements.txt
```

**Features included:**
- ✅ Professional CLI with Rich formatting
- ✅ Jinja2 HTML templates
- ✅ Pydantic data validation
- ✅ YAML configuration
- ✅ All output formats

### 2. Core Installation (Minimal)

Basic functionality only - smallest footprint.

```bash
pip install -r requirements-core.txt
```

**Features included:**
- ✅ Basic B2MML parsing
- ✅ CSV generation
- ✅ HTML reports (basic)
- ✅ YAML configuration
- ❌ Enhanced CLI
- ❌ Template system
- ❌ Data validation

### 3. Development Installation

For contributors and developers.

```bash
pip install -r requirements-dev.txt
```

**Includes everything plus:**
- ✅ Testing framework (pytest)
- ✅ Code formatting (black, isort)
- ✅ Linting (flake8, mypy)
- ✅ Documentation tools
- ✅ Build tools

### 4. Custom Installation

Mix and match features as needed:

```bash
# Start with core
pip install -r requirements-core.txt

# Add enhanced features selectively
pip install "Jinja2>=3.1.0"  # Template system
pip install "click>=8.0.0" "rich>=13.0.0"  # Enhanced CLI
pip install "pydantic>=2.0.0"  # Data validation
```

## Using pyproject.toml (Modern Python)

If you prefer modern Python packaging:

```bash
# Full installation
pip install ".[enhanced]"

# Development installation
pip install ".[dev]"

# Core only
pip install .
```

## Verification

Test your installation:

```bash
# Check system info
python b2mml_analyzer_cli.py info

# Run example analysis
python b2mml_analyzer_cli.py analyze --input examples/01_basic_coffee_simple/input.xml

# Run tests (if dev dependencies installed)
pytest
```

## Troubleshooting

### Missing Dependencies

If you see import errors, check which features are available:

```bash
python b2mml_analyzer_cli.py info
```

### Version Conflicts

Use virtual environments to avoid conflicts:

```bash
python -m venv b2mml_env
source b2mml_env/bin/activate  # On Windows: b2mml_env\Scripts\activate
pip install -r requirements.txt
```

### Legacy Installation

If the enhanced CLI isn't available, use the legacy interface:

```bash
python b2mml_analyzer_main.py --xml input.xml --example-name "test"
```

## Feature Matrix

| Feature | Core | Enhanced | Dev |
|---------|------|----------|-----|
| B2MML Parsing | ✅ | ✅ | ✅ |
| CSV Export | ✅ | ✅ | ✅ |
| Basic HTML | ✅ | ✅ | ✅ |
| YAML Config | ✅ | ✅ | ✅ |
| Enhanced CLI | ❌ | ✅ | ✅ |
| Rich Templates | ❌ | ✅ | ✅ |
| Data Validation | ❌ | ✅ | ✅ |
| JSON Export | ❌ | ✅ | ✅ |
| Testing Tools | ❌ | ❌ | ✅ |
| Code Quality | ❌ | ❌ | ✅ |

## Requirements

- **Python**: 3.8+ (3.11+ recommended)
- **Operating System**: Windows, macOS, Linux
- **Memory**: 512MB+ (depends on recipe size)
- **Disk Space**: 50MB+ for installation

## Next Steps

After installation:

1. 📖 Read the [User Guide](README.md)
2. 🧪 Try the examples in the `examples/` directory
3. ⚙️ Customize configuration in `b2mml_analyzer/config/`
4. 🎨 Create custom templates in `b2mml_analyzer/templates/`

## Support

- 📚 Documentation: See README.md
- 🐛 Issues: Report bugs or request features
- 💬 Community: Join discussions and get help