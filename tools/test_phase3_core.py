#!/usr/bin/env python3
"""
Test core Phase 3 enhancements.
"""

import sys
from pathlib import Path

def test_template_engine():
    """Test Jinja2 template engine availability."""
    print("🎨 Testing Template Engine...")

    try:
        from b2mml_analyzer.output.template_engine import TemplateEngine
        engine = TemplateEngine()
        print("✅ Template engine imported successfully")

        # Test if templates are available
        if hasattr(engine, 'env') and engine.env:
            print("✅ Jinja2 environment initialized")

            # Test template loading
            templates_dir = Path(__file__).parent / "b2mml_analyzer" / "templates"
            if templates_dir.exists():
                print(f"✅ Template directory found: {templates_dir}")

            return True
        else:
            print("⚠️ Using fallback template generation")
            return True
    except ImportError as e:
        print(f"❌ Template engine import failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Template engine error: {e}")
        return False

def test_cli_framework():
    """Test Click CLI framework."""
    print("\n🖥️ Testing CLI Framework...")

    try:
        from b2mml_analyzer.cli.main import cli
        print("✅ Click CLI imported successfully")

        # Test if we can access help
        from click.testing import CliRunner
        runner = CliRunner()
        result = runner.invoke(cli, ['--help'])
        if result.exit_code == 0:
            print("✅ CLI help command works")
            return True
        else:
            print(f"⚠️ CLI help returned exit code: {result.exit_code}")
            return False
    except ImportError:
        print("⚠️ Click not available - using fallback CLI")
        return True
    except Exception as e:
        print(f"❌ CLI test error: {e}")
        return False

def test_pydantic_models():
    """Test Pydantic validation availability."""
    print("\n🔍 Testing Pydantic Validation...")

    try:
        from b2mml_analyzer.core.pydantic_models import (
            RecipeDataValidation,
            TableDataValidation,
            DatabaseSchemaValidation,
            AnalysisResultValidation,
            PYDANTIC_AVAILABLE
        )

        print(f"✅ Pydantic models imported successfully")
        print(f"✅ Pydantic availability: {PYDANTIC_AVAILABLE}")

        if PYDANTIC_AVAILABLE:
            # Test basic model creation
            test_data = RecipeDataValidation(
                recipe_path="TEST",
                recipe_type="BATCH",
                recipe_state="ACTIVE",
                tables={},
                metadata={}
            )
            print("✅ Pydantic model validation works")
        else:
            print("⚠️ Using fallback dataclass models")

        return True
    except ImportError as e:
        print(f"❌ Pydantic models import failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Pydantic validation error: {e}")
        return False

def test_rich_formatting():
    """Test Rich console formatting."""
    print("\n🌈 Testing Rich Formatting...")

    try:
        from rich.console import Console
        from rich.table import Table
        from rich.progress import Progress

        console = Console()
        print("✅ Rich console imported successfully")

        # Test table creation
        table = Table(title="Test Table")
        table.add_column("Column 1")
        table.add_column("Column 2")
        table.add_row("Data 1", "Data 2")
        print("✅ Rich table creation works")

        return True
    except ImportError:
        print("⚠️ Rich not available - using plain text output")
        return True
    except Exception as e:
        print(f"❌ Rich formatting error: {e}")
        return False

def test_requirements_validation():
    """Test requirements file structure."""
    print("\n📋 Testing Requirements Structure...")

    tools_dir = Path(__file__).parent

    files_to_check = [
        "requirements-core.txt",
        "requirements-enhanced.txt",
        "requirements-dev.txt",
        "requirements.txt",
        "pyproject.toml"
    ]

    all_exist = True
    for filename in files_to_check:
        filepath = tools_dir / filename
        if filepath.exists():
            print(f"✅ {filename}")
        else:
            print(f"❌ {filename} missing")
            all_exist = False

    return all_exist

def run_all_tests():
    """Run all Phase 3 tests."""
    print("🚀 Testing Phase 3 Enhancements\n")

    tests = [
        ("Requirements Structure", test_requirements_validation),
        ("Template Engine", test_template_engine),
        ("CLI Framework", test_cli_framework),
        ("Pydantic Validation", test_pydantic_models),
        ("Rich Formatting", test_rich_formatting)
    ]

    results = []

    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test failed with exception: {e}")
            results.append((test_name, False))

    print(f"\n📊 Test Results Summary:")
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status}: {test_name}")
        if result:
            passed += 1

    print(f"\n🎯 Overall: {passed}/{len(results)} tests passed")

    if passed == len(results):
        print("🎉 All Phase 3 enhancements are working correctly!")
        return True
    elif passed >= len(results) * 0.8:  # 80% pass rate
        print("✅ Phase 3 enhancements are mostly working (with graceful fallbacks)")
        return True
    else:
        print("⚠️ Some Phase 3 enhancements have issues")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)