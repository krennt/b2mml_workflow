#!/usr/bin/env python3
"""
XML to JSON Converter for B2MML/BatchML files

Converts B2MML XML files to various formats for readability comparison.
Supports JSON, YAML, and compact representations.
"""

import json
import xml.etree.ElementTree as ET
import argparse
import os
from typing import Dict, Any, List, Union


def xml_to_dict(element: ET.Element) -> Dict[str, Any]:
    """Convert XML element to dictionary, preserving structure"""
    result = {}

    # Add attributes with @ prefix (JSON-XML convention)
    if element.attrib:
        for key, value in element.attrib.items():
            # Remove namespace prefixes for readability
            clean_key = key.split('}')[-1] if '}' in key else key
            result[f"@{clean_key}"] = value

    # Handle text content
    if element.text and element.text.strip():
        if len(element) == 0:  # Leaf node with text
            return element.text.strip()
        else:  # Mixed content
            result["#text"] = element.text.strip()

    # Handle child elements
    children = {}
    for child in element:
        # Remove namespace prefixes for readability
        tag = child.tag.split('}')[-1] if '}' in child.tag else child.tag
        child_data = xml_to_dict(child)

        if tag in children:
            # Convert to list if multiple children with same tag
            if not isinstance(children[tag], list):
                children[tag] = [children[tag]]
            children[tag].append(child_data)
        else:
            children[tag] = child_data

    result.update(children)
    return result


def create_compact_json(data: Dict[str, Any]) -> Dict[str, Any]:
    """Create a more compact, human-readable version"""
    def simplify_structure(obj):
        if isinstance(obj, dict):
            # Simplify single-child objects
            if len(obj) == 1 and not any(k.startswith('@') for k in obj.keys()):
                key, value = next(iter(obj.items()))
                if isinstance(value, str):
                    return value

            # Process recursively
            result = {}
            for key, value in obj.items():
                if key.startswith('@'):  # Keep attributes
                    result[key] = value
                elif key == "#text":  # Simplify text nodes
                    result["_text"] = value
                else:
                    result[key] = simplify_structure(value)
            return result
        elif isinstance(obj, list):
            return [simplify_structure(item) for item in obj]
        else:
            return obj

    return simplify_structure(data)


def create_yaml_style(data: Dict[str, Any]) -> str:
    """Create YAML-style representation"""
    try:
        import yaml
        return yaml.dump(data, default_flow_style=False, allow_unicode=True, width=80)
    except ImportError:
        # Fallback to manual YAML-like formatting
        return json.dumps(data, indent=2, ensure_ascii=False)


def create_summary_format(xml_file: str) -> Dict[str, Any]:
    """Create a high-level summary format focusing on key information"""
    tree = ET.parse(xml_file)
    root = tree.getroot()

    # Remove namespaces for easier processing
    for elem in root.iter():
        if '}' in elem.tag:
            elem.tag = elem.tag.split('}', 1)[1]

    summary = {}

    # Find MasterRecipe
    master_recipe = root.find('.//MasterRecipe')
    if master_recipe is not None:
        recipe_id = master_recipe.find('ID')
        description = master_recipe.find('Description')

        summary['recipe'] = {
            'id': recipe_id.text if recipe_id is not None else 'unknown',
            'description': description.text if description is not None else 'no description'
        }

        # Extract parameters
        parameters = []
        for param in master_recipe.findall('.//Parameter'):
            param_id = param.find('ID')
            param_desc = param.find('Description')
            param_type = param.find('ParameterType')
            value_elem = param.find('Value')

            param_data = {
                'id': param_id.text if param_id is not None else 'unknown',
                'description': param_desc.text if param_desc is not None else '',
                'type': param_type.text if param_type is not None else 'unknown'
            }

            if value_elem is not None:
                quantity = value_elem.find('QuantityString')
                unit = value_elem.find('UnitOfMeasure')
                if quantity is not None:
                    param_data['quantity'] = quantity.text
                if unit is not None:
                    param_data['unit'] = unit.text

            parameters.append(param_data)

        if parameters:
            summary['parameters'] = parameters

        # Extract steps
        steps = []
        for step in master_recipe.findall('.//Step'):
            step_id = step.find('ID')
            step_name = step.find('Name')
            equipment = step.find('.//EquipmentID')

            step_data = {
                'id': step_id.text if step_id is not None else 'unknown',
                'name': step_name.text if step_name is not None else ''
            }

            if equipment is not None:
                step_data['equipment'] = equipment.text

            steps.append(step_data)

        if steps:
            summary['steps'] = steps

        # Extract transitions
        transitions = []
        for transition in master_recipe.findall('.//Transition'):
            trans_id = transition.find('ID')
            from_id = transition.find('FromID')
            to_id = transition.find('ToID')

            trans_data = {
                'id': trans_id.text if trans_id is not None else 'unknown',
                'from': from_id.text if from_id is not None else '',
                'to': to_id.text if to_id is not None else ''
            }

            transitions.append(trans_data)

        if transitions:
            summary['transitions'] = transitions

    return summary


def main():
    parser = argparse.ArgumentParser(description='Convert B2MML XML to various readable formats')
    parser.add_argument('xml_file', help='Input XML file')
    parser.add_argument('--format', choices=['json', 'compact-json', 'yaml', 'summary'],
                        default='compact-json', help='Output format (default: compact-json for best readability/completeness balance)')
    parser.add_argument('--output', help='Output file (default: stdout)')
    parser.add_argument('--indent', type=int, default=2, help='JSON indentation')

    args = parser.parse_args()

    if not os.path.exists(args.xml_file):
        print(f"Error: File {args.xml_file} not found")
        return 1

    try:
        if args.format == 'summary':
            result = create_summary_format(args.xml_file)
            output = json.dumps(result, indent=args.indent, ensure_ascii=False)
        else:
            tree = ET.parse(args.xml_file)
            root = tree.getroot()

            # Remove namespaces for readability
            for elem in root.iter():
                if '}' in elem.tag:
                    elem.tag = elem.tag.split('}', 1)[1]
                # Clean up attributes too
                for attr in list(elem.attrib.keys()):
                    if '}' in attr:
                        new_attr = attr.split('}', 1)[1]
                        elem.attrib[new_attr] = elem.attrib.pop(attr)

            data = xml_to_dict(root)

            if args.format == 'json':
                output = json.dumps(data, indent=args.indent, ensure_ascii=False)
            elif args.format == 'compact-json':
                compact_data = create_compact_json(data)
                output = json.dumps(compact_data, indent=args.indent, ensure_ascii=False)
            elif args.format == 'yaml':
                output = create_yaml_style(data)

        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f"Output written to {args.output}")
        else:
            print(output)

    except Exception as e:
        print(f"Error processing file: {e}")
        return 1

    return 0


if __name__ == '__main__':
    exit(main())