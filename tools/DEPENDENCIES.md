# B2MML Analyzer Dependencies

This document provides detailed information about all dependencies used in the B2MML Analyzer project.

## Core Dependencies

### PyYAML (>=6.0,<8.0)
- **Purpose**: YAML configuration file parsing
- **Usage**: Table and relationship definitions
- **Required**: Yes
- **Alternative**: None (core functionality)

```python
# Used in: b2mml_analyzer/config/loader.py
import yaml
with open(config_file, 'r') as f:
    config_data = yaml.safe_load(f)
```

## Enhanced Features Dependencies

### Jinja2 (>=3.1.0,<4.0)
- **Purpose**: HTML template engine
- **Usage**: Professional HTML report generation
- **Required**: No (fallback to legacy HTML generation)
- **Enables**: Template-based reports, theming, custom layouts

```python
# Used in: b2mml_analyzer/output/template_engine.py
from jinja2 import Environment, FileSystemLoader
```

### Click (>=8.0.0,<9.0)
- **Purpose**: Professional CLI framework
- **Usage**: Enhanced command-line interface
- **Required**: No (fallback to argparse CLI)
- **Enables**: Rich help, command groups, better error handling

```python
# Used in: b2mml_analyzer/cli/main.py
import click

@click.command()
@click.option('--input', required=True)
def analyze(input):
    pass
```

### Rich (>=13.0.0,<15.0)
- **Purpose**: Rich console output and formatting
- **Usage**: Beautiful CLI output, progress bars, tables
- **Required**: No (fallback to plain text)
- **Enables**: Colored output, progress indicators, formatted tables

```python
# Used in: b2mml_analyzer/cli/main.py
from rich.console import Console
from rich.progress import Progress
```

### Pydantic (>=2.0.0,<3.0)
- **Purpose**: Data validation and serialization
- **Usage**: Enhanced type safety, JSON serialization
- **Required**: No (fallback to dataclasses)
- **Enables**: Data validation, JSON export, quality assurance

```python
# Used in: b2mml_analyzer/core/pydantic_models.py
from pydantic import BaseModel, Field, field_validator
```

### typing-extensions (>=4.0.0)
- **Purpose**: Enhanced type hints for older Python versions
- **Usage**: Modern type annotations
- **Required**: No (built into Python 3.10+)
- **Enables**: Better IDE support, type checking

## Development Dependencies

### Testing
- **pytest** (>=7.0.0,<9.0): Test framework
- **pytest-cov** (>=4.0.0): Coverage reporting
- **pytest-mock** (>=3.10.0): Mocking utilities

### Code Quality
- **black** (>=23.0.0): Code formatting
- **flake8** (>=6.0.0): Linting and style checking
- **mypy** (>=1.0.0): Static type checking
- **isort** (>=5.0.0): Import sorting

### Documentation
- **sphinx** (>=6.0.0): Documentation generation
- **sphinx-rtd-theme** (>=1.2.0): Read The Docs theme
- **myst-parser** (>=1.0.0): Markdown support in Sphinx

### Build and Distribution
- **build** (>=0.10.0): Modern Python build tool
- **twine** (>=4.0.0): Package uploading to PyPI

## Version Compatibility Matrix

| Python Version | Core Deps | Enhanced Deps | Status |
|----------------|-----------|---------------|--------|
| 3.8 | ✅ | ✅ | Supported |
| 3.9 | ✅ | ✅ | Supported |
| 3.10 | ✅ | ✅ | Supported |
| 3.11 | ✅ | ✅ | **Recommended** |
| 3.12 | ✅ | ✅ | Supported |

## Operating System Support

| OS | Core | Enhanced | Notes |
|----|------|----------|-------|
| Linux | ✅ | ✅ | Full support |
| macOS | ✅ | ✅ | Full support |
| Windows | ✅ | ✅ | Full support |

## Dependency Groups

### Minimal Installation
```bash
pip install PyYAML>=6.0
```
- Basic B2MML parsing and CSV export only
- ~5MB installed size
- No enhanced features

### Standard Installation
```bash
pip install -r requirements.txt
```
- All user features enabled
- ~25MB installed size
- Recommended for most users

### Development Installation
```bash
pip install -r requirements-dev.txt
```
- All features plus development tools
- ~100MB installed size
- For contributors and developers

## Security Considerations

All dependencies are pinned with upper bounds to prevent breaking changes:

- **Lower bound**: Minimum version with required features
- **Upper bound**: Maximum version tested for compatibility
- **Security updates**: Automatic dependency updates via tools like Dependabot

## Optional Dependencies Detection

The application gracefully degrades when optional dependencies are missing:

```python
try:
    from jinja2 import Environment
    JINJA2_AVAILABLE = True
except ImportError:
    JINJA2_AVAILABLE = False
    # Fall back to legacy HTML generation
```

## Upgrading Dependencies

When upgrading dependencies:

1. **Test thoroughly** with existing functionality
2. **Update version constraints** in requirements files
3. **Check for breaking changes** in dependency changelogs
4. **Update code** if APIs have changed
5. **Run full test suite** before release

## Dependency Conflicts

Common conflicts and solutions:

### Click vs Other CLI Libraries
- **Issue**: Multiple CLI libraries can conflict
- **Solution**: Use virtual environments

### Pydantic v1 vs v2
- **Issue**: Breaking changes between versions
- **Solution**: Pin to v2+ and use new validators

### Rich vs Other Terminal Libraries
- **Issue**: Terminal output conflicts
- **Solution**: Use Rich's Console abstraction

## Contributing

When adding new dependencies:

1. **Justify the addition** - what problem does it solve?
2. **Check license compatibility** - ensure MIT/BSD compatible
3. **Consider alternatives** - is there a lighter option?
4. **Update documentation** - add to this file
5. **Test graceful degradation** - what happens if unavailable?

## Maintenance

Dependency maintenance schedule:

- **Monthly**: Check for security updates
- **Quarterly**: Review for major version updates
- **Annually**: Evaluate if dependencies are still needed
- **As needed**: Fix critical security vulnerabilities

## License Compatibility

All dependencies use permissive licenses compatible with MIT:

- **MIT**: Most JavaScript and Python libraries
- **BSD**: Scientific computing libraries
- **Apache 2.0**: Enterprise-grade libraries
- **PSF**: Python Software Foundation licenses

❌ **Avoided**: GPL, AGPL (copyleft licenses)