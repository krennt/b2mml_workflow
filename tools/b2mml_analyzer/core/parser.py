"""XML/JSON parsing logic for B2MML recipe files."""

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Union

from .models import RecipeData


class XMLParser:
    """Parser for B2MML/BatchML XML and JSON files."""

    def __init__(self):
        pass

    def parse_file(self, file_path: str) -> RecipeData:
        """Parse a B2MML file (XML or JSON) into structured recipe data."""
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"Input file not found: {file_path}")

        # Detect file format and parse accordingly
        if file_path.suffix.lower() == '.json':
            root = self._load_json_file(file_path)
        else:
            root = self._load_xml_file(file_path)

        # Parse the recipe data
        recipe_data = RecipeData(root_element=root)
        recipe_data.example_name = file_path.stem

        # Find master recipe element
        master_recipe = self._find_first(root, "MasterRecipe")
        if master_recipe is None:
            raise ValueError("No <MasterRecipe> found in input file")

        recipe_data.master_recipe_element = master_recipe

        # Extract master recipe ID
        recipe_id_elem = self._find_first(master_recipe, "ID")
        if recipe_id_elem is not None and recipe_id_elem.text:
            recipe_data.master_recipe_id = recipe_id_elem.text

        return recipe_data

    def _load_xml_file(self, file_path: Path) -> ET.Element:
        """Load and parse an XML file."""
        tree = ET.parse(file_path)
        root = tree.getroot()
        self._strip_namespace(root)
        return root

    def _load_json_file(self, file_path: Path) -> ET.Element:
        """Load a JSON file and convert to XML-like structure."""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Convert JSON back to XML-like structure
        root = self._json_to_xml_element(data, 'BatchML')
        self._strip_namespace(root)
        return root

    def _json_to_xml_element(self, data: Union[Dict, List, str], tag_name: str = "root") -> ET.Element:
        """Convert JSON data to XML Element structure."""
        elem = ET.Element(tag_name)

        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, (dict, list)):
                    # Recursive case: create child element
                    child = self._json_to_xml_element(value, key)
                    elem.append(child)
                else:
                    # Leaf case: set as text or attribute
                    if key.startswith('@'):
                        # Attribute (JSON convention)
                        elem.set(key[1:], str(value))
                    elif key == '#text':
                        # Text content (JSON convention)
                        elem.text = str(value)
                    else:
                        # Create child element with text
                        child = ET.Element(key)
                        child.text = str(value) if value is not None else ""
                        elem.append(child)

        elif isinstance(data, list):
            # For lists, create multiple child elements with the same tag
            for item in data:
                if isinstance(item, dict):
                    # Try to find a natural tag name from the dict
                    item_tag = tag_name.rstrip('s')  # Remove plural 's'
                    child = self._json_to_xml_element(item, item_tag)
                    elem.append(child)
                else:
                    child = ET.Element(tag_name.rstrip('s'))
                    child.text = str(item) if item is not None else ""
                    elem.append(child)
        else:
            # Scalar value
            elem.text = str(data) if data is not None else ""

        return elem

    def _strip_namespace(self, elem: ET.Element) -> None:
        """Remove XML namespaces from element and all children."""
        if '}' in elem.tag:
            elem.tag = elem.tag.split('}', 1)[1]

        for k in list(elem.attrib.keys()):
            if '}' in k:
                v = elem.attrib[k]
                del elem.attrib[k]
                elem.attrib[k.split('}', 1)[1]] = v

        for child in elem:
            self._strip_namespace(child)

    def _find_first(self, root: ET.Element, tag_name: str) -> Optional[ET.Element]:
        """Find the first element with the given tag name in the tree."""
        if root.tag == tag_name:
            return root

        for elem in root.iter(tag_name):
            return elem

        return None

    def detect_file_format(self, file_path: str) -> str:
        """Detect whether the input file is JSON or XML."""
        file_path = Path(file_path)

        if file_path.suffix.lower() == '.json':
            return 'json'

        # Try to detect by content for files without clear extensions
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                first_char = f.read(1)
                if first_char == '{' or first_char == '[':
                    return 'json'
                elif first_char == '<':
                    return 'xml'
        except Exception:
            pass

        # Default to XML for B2MML files
        return 'xml'