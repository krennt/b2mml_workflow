"""Tests for the core analyzer."""

import pytest
from pathlib import Path
import tempfile
import shutil

from b2mml_analyzer.core.analyzer import RecipeAnalyzer
from b2mml_analyzer.core.models import AnalysisResult


class TestRecipeAnalyzer:
    """Test cases for RecipeAnalyzer class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.analyzer = RecipeAnalyzer()

    def test_analyzer_initialization(self):
        """Test analyzer initializes correctly."""
        assert self.analyzer.parser is not None

    def test_analyze_simple_xml(self):
        """Test analyzing a simple B2MML XML file."""
        xml_content = '''<?xml version="1.0"?>
        <BatchML>
            <MasterRecipe>
                <ID>TEST_001</ID>
                <Description>Test Recipe</Description>
                <Formula>
                    <Parameter>
                        <ID>PARAM1</ID>
                        <Description>Test Parameter</Description>
                        <ParameterType>Material</ParameterType>
                        <Value>
                            <QuantityString>100</QuantityString>
                            <UnitOfMeasure>g</UnitOfMeasure>
                        </Value>
                    </Parameter>
                </Formula>
            </MasterRecipe>
        </BatchML>'''

        with tempfile.NamedTemporaryFile(suffix='.xml', mode='w', delete=False) as f:
            f.write(xml_content)
            f.flush()

            with tempfile.TemporaryDirectory() as temp_dir:
                try:
                    result = self.analyzer.analyze_file(
                        file_path=f.name,
                        example_name="test_example",
                        output_dir=temp_dir
                    )

                    assert isinstance(result, AnalysisResult)
                    assert result.master_recipe_id == "TEST_001"
                    assert result.example_name == "test_example"
                    assert result.output_directory == temp_dir

                    # Check that some data was parsed
                    assert len(result.recipe_data.header_rows) > 0

                finally:
                    Path(f.name).unlink()

    def test_generate_outputs(self):
        """Test output generation."""
        xml_content = '''<?xml version="1.0"?>
        <BatchML>
            <MasterRecipe>
                <ID>TEST_001</ID>
                <Description>Test Recipe</Description>
            </MasterRecipe>
        </BatchML>'''

        with tempfile.NamedTemporaryFile(suffix='.xml', mode='w', delete=False) as f:
            f.write(xml_content)
            f.flush()

            with tempfile.TemporaryDirectory() as temp_dir:
                try:
                    # Analyze file
                    result = self.analyzer.analyze_file(
                        file_path=f.name,
                        example_name="test_outputs",
                        output_dir=temp_dir
                    )

                    # Generate outputs
                    result = self.analyzer.generate_outputs(result)

                    # Check that output files were created
                    output_path = Path(temp_dir)
                    expected_files = [
                        "recipe_header_formula.csv",
                        "recipe_elements.csv",
                        "README.md"
                    ]

                    for filename in expected_files:
                        file_path = output_path / filename
                        assert file_path.exists(), f"Expected file {filename} not found"

                finally:
                    Path(f.name).unlink()

    def test_analyze_file_with_auto_generated_name(self):
        """Test analyzing a file with auto-generated example name."""
        xml_content = '''<?xml version="1.0"?>
        <BatchML>
            <MasterRecipe>
                <ID>AUTO_001</ID>
                <Description>Auto Named Recipe</Description>
            </MasterRecipe>
        </BatchML>'''

        with tempfile.NamedTemporaryFile(suffix='.xml', mode='w', delete=False) as f:
            f.write(xml_content)
            f.flush()

            with tempfile.TemporaryDirectory() as temp_dir:
                try:
                    result = self.analyzer.analyze_file(
                        file_path=f.name,
                        output_dir=temp_dir
                    )

                    # Should use the file stem as the example name
                    expected_name = Path(f.name).stem
                    assert result.example_name == expected_name

                finally:
                    Path(f.name).unlink()