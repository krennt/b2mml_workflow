"""Setup script for B2MML Analyzer."""

from setuptools import setup, find_packages
from pathlib import Path

# Read core requirements (only essential dependencies)
requirements_file = Path(__file__).parent / "requirements-core.txt"
with open(requirements_file, 'r') as f:
    requirements = [line.strip() for line in f if line.strip() and not line.startswith('#') and not line.startswith('-r')]

# Optional enhanced features
enhanced_requirements = []
enhanced_file = Path(__file__).parent / "requirements-enhanced.txt"
if enhanced_file.exists():
    with open(enhanced_file, 'r') as f:
        enhanced_requirements = [line.strip() for line in f if line.strip() and not line.startswith('#') and not line.startswith('-r')]

# Development requirements
dev_requirements = []
dev_file = Path(__file__).parent / "requirements-dev.txt"
if dev_file.exists():
    with open(dev_file, 'r') as f:
        dev_requirements = [line.strip() for line in f if line.strip() and not line.startswith('#') and not line.startswith('-r')]

# Read README if available
readme_file = Path(__file__).parent / "README.md"
long_description = ""
if readme_file.exists():
    with open(readme_file, 'r', encoding='utf-8') as f:
        long_description = f.read()

setup(
    name="b2mml-analyzer",
    version="2.0.0",
    author="B2MML Analyzer Team",
    author_email="contact@example.com",
    description="Professional B2MML/BatchML recipe analysis and database generation tool",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(),
    install_requires=requirements,
    extras_require={
        'enhanced': enhanced_requirements,
        'dev': dev_requirements,
        'all': enhanced_requirements + dev_requirements,
    },
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "b2mml-analyzer=b2mml_analyzer.cli.main:cli",
            "b2mml-analyzer-legacy=b2mml_analyzer_main:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Manufacturing",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Scientific/Engineering",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Utilities",
    ],
    keywords="b2mml batchml manufacturing recipe analysis database",
    include_package_data=True,
    package_data={
        "b2mml_analyzer": [
            "templates/**/*.html",
            "config/*.yaml",
        ],
    },
)