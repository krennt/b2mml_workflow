"""Tests for the XML/JSON parser."""

import pytest
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

from b2mml_analyzer.core.parser import XMLParser
from b2mml_analyzer.core.models import RecipeData


class TestXMLParser:
    """Test cases for XMLParser class."""

    def setup_method(self):
        """Set up test fixtures."""
        self.parser = XMLParser()

    def test_detect_xml_format(self):
        """Test XML format detection."""
        with tempfile.NamedTemporaryFile(suffix='.xml', mode='w', delete=False) as f:
            f.write('<?xml version="1.0"?><BatchML><MasterRecipe><ID>TEST_001</ID></MasterRecipe></BatchML>')
            f.flush()

            format_detected = self.parser.detect_file_format(f.name)
            assert format_detected == 'xml'

            Path(f.name).unlink()

    def test_detect_json_format(self):
        """Test JSON format detection."""
        with tempfile.NamedTemporaryFile(suffix='.json', mode='w', delete=False) as f:
            f.write('{"BatchML": {"MasterRecipe": {"ID": "TEST_001"}}}')
            f.flush()

            format_detected = self.parser.detect_file_format(f.name)
            assert format_detected == 'json'

            Path(f.name).unlink()

    def test_parse_simple_xml(self):
        """Test parsing a simple XML file."""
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

            try:
                result = self.parser.parse_file(f.name)

                assert isinstance(result, RecipeData)
                assert result.master_recipe_id == "TEST_001"
                assert result.example_name == Path(f.name).stem

            finally:
                Path(f.name).unlink()

    def test_parse_file_not_found(self):
        """Test error handling for missing files."""
        with pytest.raises(FileNotFoundError):
            self.parser.parse_file("nonexistent_file.xml")

    def test_parse_file_no_master_recipe(self):
        """Test error handling for XML without MasterRecipe."""
        xml_content = '''<?xml version="1.0"?>
        <BatchML>
            <SomeOtherElement>
                <ID>TEST_001</ID>
            </SomeOtherElement>
        </BatchML>'''

        with tempfile.NamedTemporaryFile(suffix='.xml', mode='w', delete=False) as f:
            f.write(xml_content)
            f.flush()

            try:
                with pytest.raises(ValueError, match="No <MasterRecipe> found"):
                    self.parser.parse_file(f.name)

            finally:
                Path(f.name).unlink()

    def test_strip_namespace(self):
        """Test namespace stripping functionality."""
        # Create an element with namespace
        elem = ET.Element("{http://example.com}TestElement")
        elem.set("{http://example.com}attr", "value")
        child = ET.SubElement(elem, "{http://example.com}Child")
        child.text = "test"

        # Strip namespaces
        self.parser._strip_namespace(elem)

        # Verify namespaces are removed
        assert elem.tag == "TestElement"
        assert "attr" in elem.attrib
        assert elem.attrib["attr"] == "value"
        assert child.tag == "Child"
        assert child.text == "test"