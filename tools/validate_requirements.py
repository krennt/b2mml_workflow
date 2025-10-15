#!/usr/bin/env python3
"""
Validate requirements file structure and dependencies.
"""

from pathlib import Path
import sys
import os

def parse_requirements(file_path):
    """Parse a requirements file and return dependencies."""
    if not file_path.exists():
        return []

    with open(file_path, 'r') as f:
        lines = f.readlines()

    requirements = []
    for line in lines:
        line = line.strip()
        if line and not line.startswith('#') and not line.startswith('-r'):
            requirements.append(line)

    return requirements

def validate_requirements_structure():
    """Validate the requirements file structure."""
    base_path = Path(__file__).parent

    # Check core requirements
    core_file = base_path / "requirements-core.txt"
    enhanced_file = base_path / "requirements-enhanced.txt"
    dev_file = base_path / "requirements-dev.txt"
    main_file = base_path / "requirements.txt"

    print("🔍 Validating requirements structure...")
    print(f"Working directory: {base_path}")

    # Parse all requirements
    core_reqs = parse_requirements(core_file)
    enhanced_reqs = parse_requirements(enhanced_file)
    dev_reqs = parse_requirements(dev_file)

    print(f"\n📋 Core requirements ({len(core_reqs)} items):")
    for req in core_reqs:
        print(f"  ✓ {req}")

    print(f"\n🚀 Enhanced requirements ({len(enhanced_reqs)} items):")
    for req in enhanced_reqs:
        print(f"  ✓ {req}")

    print(f"\n🛠️ Development requirements file exists: {dev_file.exists()}")
    if dev_file.exists():
        print(f"  Contains {len(dev_reqs)} direct dependencies (plus references)")

    print(f"\n📦 Main requirements file exists: {main_file.exists()}")

    # Validate pyproject.toml
    pyproject_file = base_path / "pyproject.toml"
    if pyproject_file.exists():
        print(f"✅ pyproject.toml exists for modern packaging")

    # Test import availability
    print(f"\n🧪 Testing optional dependency availability...")

    test_imports = [
        ("yaml", "PyYAML", "Core YAML parsing"),
        ("jinja2", "Jinja2", "Template engine"),
        ("click", "Click", "CLI framework"),
        ("rich", "Rich", "Console formatting"),
        ("pydantic", "Pydantic", "Data validation"),
    ]

    available_features = []
    for module_name, package_name, description in test_imports:
        try:
            __import__(module_name)
            print(f"  ✅ {package_name}: {description}")
            available_features.append(package_name)
        except ImportError:
            print(f"  ❌ {package_name}: {description} (not available)")

    print(f"\n📊 Summary:")
    print(f"  Core dependencies: {len(core_reqs)}")
    print(f"  Enhanced dependencies: {len(enhanced_reqs)}")
    print(f"  Available features: {len(available_features)}/5")
    print(f"  Modern packaging: {'✅' if pyproject_file.exists() else '❌'}")

    return len(available_features) >= 1  # At least core dependency should be available

if __name__ == "__main__":
    success = validate_requirements_structure()
    sys.exit(0 if success else 1)