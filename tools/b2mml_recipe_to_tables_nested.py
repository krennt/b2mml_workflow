#!/usr/bin/env python3
"""
b2mml_recipe_to_tables_nested.py

Parses a BatchML/B2MML MasterRecipe with nested RecipeElements and emits
flattened, hierarchy-aware tables:
  1) Header & Formula
  2) RecipeElements catalog (every nested element)
  3) Steps (flattened, with level, parent/recipe path, equipment)
  4) Transitions (flattened, with resolved From/To paths)

References:
- ISA-88 procedural model (hierarchical recipes)
- BatchML: Steps reference elements described in enclosed RecipeElement, which
  can itself contain ProcedureLogic (recursive). See Siemens BatchML guide. 
"""

import argparse, csv, os, sys, json
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Tuple, Union

# ---------------- Input parsing utilities ----------------

def json_to_xml_element(data: Union[Dict, List, str], tag_name: str = "root") -> ET.Element:
    """Convert JSON data back to XML Element structure for compatibility with existing code"""
    elem = ET.Element(tag_name)

    if isinstance(data, str):
        elem.text = data
        return elem
    elif isinstance(data, list):
        # For lists, create multiple child elements with the same tag
        parent = ET.Element(tag_name)
        for item in data:
            if isinstance(item, dict) and len(item) == 1:
                # Single key-value, use key as tag name
                key, value = next(iter(item.items()))
                child = json_to_xml_element(value, key)
                parent.append(child)
            else:
                # Use parent tag name for each item
                child = json_to_xml_element(item, tag_name.rstrip('s'))  # Simple singularization
                parent.append(child)
        return parent
    elif isinstance(data, dict):
        for key, value in data.items():
            if key.startswith('@'):  # Attributes
                elem.set(key[1:], str(value))
            elif key == '#text':  # Text content
                elem.text = str(value)
            elif isinstance(value, list):
                # Multiple elements with same name
                for item in value:
                    child = json_to_xml_element(item, key.rstrip('s') if key.endswith('s') and len(key) > 1 else key)
                    elem.append(child)
            else:
                # Single child element
                child = json_to_xml_element(value, key)
                elem.append(child)
        return elem
    else:
        elem.text = str(data)
        return elem

def detect_input_format(file_path: str) -> str:
    """Detect if input file is XML or JSON"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read(100).strip()  # Read first 100 chars
            if content.startswith('{') or content.startswith('['):
                return 'json'
            elif content.startswith('<?xml') or content.startswith('<'):
                return 'xml'
            else:
                # Try parsing as JSON first, then XML
                f.seek(0)
                try:
                    json.load(f)
                    return 'json'
                except:
                    return 'xml'  # Default fallback
    except:
        return 'xml'  # Default fallback

def load_recipe_data(file_path: str) -> ET.Element:
    """Load recipe data from either XML or JSON format"""
    file_format = detect_input_format(file_path)

    if file_format == 'json':
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Convert JSON back to XML-like structure
        root = json_to_xml_element(data, 'BatchML')
        strip_namespace(root)
        return root
    else:
        # Original XML parsing
        tree = ET.parse(file_path)
        root = tree.getroot()
        strip_namespace(root)
        return root

# ---------------- XML utilities ----------------

def strip_namespace(elem: ET.Element) -> None:
    if '}' in elem.tag:
        elem.tag = elem.tag.split('}', 1)[1]
    for k in list(elem.attrib.keys()):
        if '}' in k:
            elem.attrib[k.split('}',1)[1]] = elem.attrib.pop(k)
    for c in list(elem):
        strip_namespace(c)

def find_first(root: ET.Element, tag: str) -> Optional[ET.Element]:
    for e in root.iter():
        if e.tag == tag:
            return e
    return None

def find_all(root: ET.Element, tag: str) -> List[ET.Element]:
    return [e for e in root.iter() if e.tag == tag]

def text(e: Optional[ET.Element]) -> str:
    return (e.text or "").strip() if (e is not None and e.text) else ""

# ---------------- Parsing model ----------------

class Ctx:
    def __init__(self):
        self.header_rows: List[Dict[str,str]] = []
        self.element_rows: List[Dict[str,str]] = []
        self.step_rows: List[Dict[str,str]] = []
        self.trans_rows: List[Dict[str,str]] = []

def parse_header_and_formula(mr: ET.Element, ctx: Ctx):
    rid = text(find_first(mr, "ID")) or ""
    desc = text(find_first(mr, "Description")) or ""
    ctx.header_rows.append({
        "Section": "Header",
        "MasterRecipe.ID": rid,
        "Description": desc,
        "Parameter.ID": "",
        "Parameter.Description": "",
        "Parameter.Type": "",
        "Parameter.QuantityString": "",
        "Parameter.UnitOfMeasure": ""
    })
    formula = find_first(mr, "Formula")
    if formula:
        for p in find_all(formula, "Parameter"):
            pid   = text(find_first(p, "ID"))
            pdesc = text(find_first(p, "Description"))
            ptype = text(find_first(p, "ParameterType"))
            val   = find_first(p, "Value")
            qty   = text(find_first(val, "QuantityString")) if val is not None else ""
            uom   = text(find_first(val, "UnitOfMeasure")) if val is not None else ""
            ctx.header_rows.append({
                "Section": "Formula.Parameter",
                "MasterRecipe.ID": rid,
                "Description": desc,
                "Parameter.ID": pid,
                "Parameter.Description": pdesc,
                "Parameter.Type": ptype,
                "Parameter.QuantityString": qty,
                "Parameter.UnitOfMeasure": uom
            })
    return rid, desc

def get_equipment_ids(step: ET.Element) -> List[str]:
    ids = []
    for er in find_all(step, "EquipmentRequirement"):
        eid = text(find_first(er, "EquipmentID"))
        if eid:
            ids.append(eid)
    return ids or [""]

def ensure_element_id(elem: ET.Element) -> str:
    eid = text(find_first(elem, "ID"))
    if eid:
        return eid
    # fallback: some content uses Name
    nm = text(find_first(elem, "Name"))
    return nm or "(unnamed)"

def index_recipe_elements(container: ET.Element) -> Dict[str, ET.Element]:
    """
    Collect direct children <RecipeElement> under the given container.
    Return a dict by RecipeElement.ID to element node.
    """
    idx = {}
    for relem in container.findall("RecipeElement"):
        rid = ensure_element_id(relem)
        idx[rid] = relem
    return idx

def walk_recipe_element(relem: ET.Element, ctx: Ctx, recipe_path: str, level: int):
    """
    Record this RecipeElement, then walk its ProcedureLogic (Steps/Transitions).
    Each Step may reference another RecipeElement (by RecipeElementID) *inside the same container*.
    """
    re_id  = ensure_element_id(relem)
    re_name = text(find_first(relem, "Name"))
    re_desc = text(find_first(relem, "Description"))
    path = f"{recipe_path}/{re_id}" if recipe_path else re_id

    # record element catalog row
    ctx.element_rows.append({
        "recipe_path": path,
        "level": str(level),
        "RecipeElement.ID": re_id,
        "RecipeElement.Name": re_name,
        "RecipeElement.Description": re_desc
    })

    # Build local index of any nested RecipeElements defined within THIS relem
    local_index = index_recipe_elements(relem)

    # Steps
    proc = relem.find("ProcedureLogic")
    if proc:
        # First pass: emit steps
        for step in [e for e in proc if e.tag == "Step"]:
            sid   = text(find_first(step, "ID")) or text(find_first(step, "Name")) or "(unnamed-step)"
            sname = text(find_first(step, "Name"))
            ridref = text(find_first(step, "RecipeElementID"))
            eqs = get_equipment_ids(step)
            for eq in eqs:
                ctx.step_rows.append({
                    "recipe_path": path,
                    "parent_path": recipe_path or "",
                    "level": str(level),
                    "Step.ID": sid,
                    "Step.Name": sname,
                    "Step.RecipeElementID.ref": ridref,
                    "EquipmentRequirement.EquipmentID": eq
                })

        # Second pass: emit transitions with hierarchical path
        for t in [e for e in proc if e.tag == "Transition"]:
            tid  = text(find_first(t, "ID"))
            frm  = text(find_first(t, "FromID"))
            to   = text(find_first(t, "ToID"))
            ctx.trans_rows.append({
                "recipe_path": path,
                "level": str(level),
                "Transition.ID": tid,
                "FromID": frm,
                "ToID": to,
                "From.path_hint": f"{path}/{frm}" if frm else "",
                "To.path_hint": f"{path}/{to}" if to else ""
            })

        # Third pass: follow nested references recursively
        for step in [e for e in proc if e.tag == "Step"]:
            ridref = text(find_first(step, "RecipeElementID"))
            if ridref and ridref in local_index:
                # recurse into the referenced nested RecipeElement
                walk_recipe_element(local_index[ridref], ctx, path, level+1)

def parse_master_recipe_hier(mr: ET.Element, ctx: Ctx):
    """
    Entry point: a MasterRecipe can have its own ProcedureLogic (with Steps referencing
    RecipeElements defined directly under MasterRecipe). Each nested RecipeElement can
    contain ProcedureLogic and its own nested RecipeElements, recursively.
    """
    # Pseudo "root" RecipeElement synthesized from MasterRecipe header
    pseudo = ET.Element("RecipeElement")
    id_el  = ET.SubElement(pseudo, "ID");  id_el.text = text(find_first(mr, "ID")) or "MasterRecipe"
    nm_el  = ET.SubElement(pseudo, "Name"); nm_el.text = "MasterRecipeRoot"
    ds_el  = ET.SubElement(pseudo, "Description"); ds_el.text = text(find_first(mr, "Description"))

    # Attach any RecipeElements that are defined at MasterRecipe level
    for child in list(mr):
        if child.tag == "RecipeElement":
            pseudo.append(child)

    # Attach ProcedureLogic from MasterRecipe (if any)
    proc = mr.find("ProcedureLogic")
    if proc is not None:
        pseudo.append(proc)

    walk_recipe_element(pseudo, ctx, recipe_path="", level=0)

# ---------------- Output helpers ----------------

def write_csv(path: str, rows: List[Dict[str,str]]):
    if not rows:
        open(path, "w").close()
        return
    headers = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=headers)
        w.writeheader()
        w.writerows(rows)

def html_table(rows: List[Dict[str,str]], title: str, table_id: str) -> str:
    if not rows:
        return f"""
        <div class="table-section">
            <h3 id="{table_id}">{title}</h3>
            <p class="no-data">No data available</p>
        </div>
        """

    headers = list(rows[0].keys())
    header_cells = "".join(f"<th>{h}</th>" for h in headers)

    data_rows = ""
    for i, r in enumerate(rows):
        row_class = "even" if i % 2 == 0 else "odd"
        cells = "".join(f"<td>{r.get(h, '') or ''}</td>" for h in headers)
        data_rows += f'        <tr class="{row_class}">{cells}</tr>\n'

    return f"""
    <div class="table-section">
        <h3 id="{table_id}">{title}</h3>
        <p class="table-summary">Rows: {len(rows)} | Columns: {len(headers)}</p>
        <div class="table-container">
            <table class="data-table">
                <thead>
                    <tr>{header_cells}</tr>
                </thead>
                <tbody>
{data_rows}                </tbody>
            </table>
        </div>
    </div>
    """

def write_html(path: str, ctx: Ctx, example_name: str, xml_filename: str):
    import datetime
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # Get recipe ID for title
    rid = next((r.get("MasterRecipe.ID","") for r in ctx.header_rows if r.get("Section")=="Header"), "(unknown)")

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>B2MML Recipe Analysis: {rid}</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }}

        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }}

        .header h1 {{
            margin: 0 0 10px 0;
            font-size: 2.5em;
        }}

        .header .subtitle {{
            font-size: 1.2em;
            opacity: 0.9;
            margin: 0;
        }}

        .meta-info {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 30px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}

        .meta-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-top: 15px;
        }}

        .meta-item {{
            padding: 10px;
            background: #f8f9fa;
            border-left: 4px solid #667eea;
            border-radius: 4px;
        }}

        .meta-item strong {{
            display: block;
            color: #495057;
            font-size: 0.9em;
            margin-bottom: 5px;
        }}

        .meta-item span {{
            font-size: 1.1em;
            color: #212529;
        }}

        .nav-section {{
            background: white;
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 30px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}

        .nav-links {{
            display: flex;
            flex-wrap: wrap;
            gap: 15px;
        }}

        .nav-links a {{
            color: #667eea;
            text-decoration: none;
            padding: 8px 16px;
            border: 1px solid #667eea;
            border-radius: 20px;
            transition: all 0.3s ease;
        }}

        .nav-links a:hover {{
            background: #667eea;
            color: white;
        }}

        .table-section {{
            background: white;
            margin-bottom: 30px;
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}

        .table-section h3 {{
            margin: 0;
            padding: 20px 25px 10px 25px;
            color: #2c3e50;
            font-size: 1.4em;
            border-bottom: 2px solid #ecf0f1;
        }}

        .table-summary {{
            padding: 0 25px 15px 25px;
            margin: 0;
            color: #6c757d;
            font-size: 0.9em;
        }}

        .table-container {{
            overflow-x: auto;
            padding: 0 25px 25px 25px;
        }}

        .data-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.9em;
        }}

        .data-table th {{
            background: #34495e;
            color: white;
            padding: 12px 8px;
            text-align: left;
            font-weight: 600;
            white-space: nowrap;
        }}

        .data-table td {{
            padding: 8px;
            border-bottom: 1px solid #ecf0f1;
            vertical-align: top;
        }}

        .data-table tr.even {{
            background: #f8f9fa;
        }}

        .data-table tr:hover {{
            background: #e3f2fd;
        }}

        .no-data {{
            text-align: center;
            color: #6c757d;
            font-style: italic;
            padding: 20px;
        }}

        .schema-insights {{
            background: white;
            padding: 25px;
            border-radius: 8px;
            margin-bottom: 30px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}

        .schema-insights h2 {{
            color: #2c3e50;
            margin-top: 0;
        }}

        .insight-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-top: 20px;
        }}

        .insight-card {{
            background: #f8f9fa;
            padding: 15px;
            border-radius: 6px;
            border-left: 4px solid #28a745;
        }}

        .insight-card h4 {{
            margin: 0 0 10px 0;
            color: #495057;
        }}

        .insight-card p {{
            margin: 0;
            color: #6c757d;
            font-size: 0.9em;
        }}

        .footer {{
            text-align: center;
            padding: 20px;
            color: #6c757d;
            font-size: 0.9em;
            border-top: 1px solid #ecf0f1;
            margin-top: 30px;
        }}

        @media (max-width: 768px) {{
            body {{
                padding: 10px;
            }}

            .header h1 {{
                font-size: 2em;
            }}

            .nav-links {{
                flex-direction: column;
            }}

            .meta-grid {{
                grid-template-columns: 1fr;
            }}
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>B2MML Recipe Analysis</h1>
        <p class="subtitle">Database Schema Development Example: {example_name}</p>
    </div>

    <div class="meta-info">
        <h2>Analysis Overview</h2>
        <div class="meta-grid">
            <div class="meta-item">
                <strong>Recipe ID</strong>
                <span>{rid}</span>
            </div>
            <div class="meta-item">
                <strong>Source XML</strong>
                <span>{xml_filename}</span>
            </div>
            <div class="meta-item">
                <strong>Generated</strong>
                <span>{timestamp}</span>
            </div>
            <div class="meta-item">
                <strong>Tool Version</strong>
                <span>b2mml_recipe_to_tables_nested.py</span>
            </div>
            <div class="meta-item">
                <strong>Header Rows</strong>
                <span>{len(ctx.header_rows)}</span>
            </div>
            <div class="meta-item">
                <strong>Elements</strong>
                <span>{len(ctx.element_rows)}</span>
            </div>
            <div class="meta-item">
                <strong>Process Steps</strong>
                <span>{len(ctx.step_rows)}</span>
            </div>
            <div class="meta-item">
                <strong>Transitions</strong>
                <span>{len(ctx.trans_rows)}</span>
            </div>
        </div>
    </div>

    <div class="nav-section">
        <h3>Quick Navigation</h3>
        <div class="nav-links">
            <a href="#header">Header & Formula</a>
            <a href="#elements">Recipe Elements</a>
            <a href="#steps">Process Steps</a>
            <a href="#transitions">Transitions</a>
            <a href="#insights">Schema Insights</a>
        </div>
    </div>

    {html_table(ctx.header_rows, "Header & Formula", "header")}
    {html_table(ctx.element_rows, "Recipe Elements Catalog (Hierarchical)", "elements")}
    {html_table(ctx.step_rows, "Process Steps (with Equipment Requirements)", "steps")}
    {html_table(ctx.trans_rows, "Process Transitions (with Path Hints)", "transitions")}

    <div class="schema-insights" id="insights">
        <h2>Database Schema Insights</h2>
        <p>This example demonstrates key concepts for mapping hierarchical B2MML process data into relational database structures.</p>

        <div class="insight-grid">
            <div class="insight-card">
                <h4>Hierarchical Flattening</h4>
                <p>Nested RecipeElements are flattened into rows with path and level information, maintaining parent-child relationships through structured columns.</p>
            </div>

            <div class="insight-card">
                <h4>Process Flow Mapping</h4>
                <p>Steps and transitions preserve process workflow information, enabling database-driven process execution and monitoring.</p>
            </div>

            <div class="insight-card">
                <h4>Equipment Integration</h4>
                <p>Equipment requirements are linked to specific process steps, supporting resource planning and scheduling operations.</p>
            </div>

            <div class="insight-card">
                <h4>Parameter Management</h4>
                <p>Formula parameters are extracted with full type information and units, enabling structured process variable management.</p>
            </div>

            <div class="insight-card">
                <h4>Standards Compliance</h4>
                <p>Schema design follows ISA-95 and ISA-88 standards as implemented in B2MML/BatchML specifications.</p>
            </div>

            <div class="insight-card">
                <h4>Scalability Design</h4>
                <p>Table structures support large-scale manufacturing operations with indexed relationships and normalized data.</p>
            </div>
        </div>

        <h3>Key Database Design Patterns</h3>
        <ul>
            <li><strong>Path-based Hierarchies:</strong> Using recipe_path columns to maintain tree structures in flat tables</li>
            <li><strong>Level Indicators:</strong> Numeric level fields enable depth-based queries and hierarchy traversal</li>
            <li><strong>Reference Preservation:</strong> Original XML references maintained for traceability and debugging</li>
            <li><strong>Equipment Normalization:</strong> Separate equipment tables prevent data duplication and support reuse</li>
            <li><strong>Transition Modeling:</strong> From/To relationships enable process flow analysis and validation</li>
        </ul>

        <h3>Recommended Database Schema</h3>
        <p>Based on this analysis, consider implementing the following table structure:</p>
        <ul>
            <li><strong>recipes:</strong> Master recipe metadata (header information)</li>
            <li><strong>recipe_parameters:</strong> Formula parameters with types and units</li>
            <li><strong>recipe_elements:</strong> Hierarchical element definitions with path/level</li>
            <li><strong>process_steps:</strong> Individual steps with equipment assignments</li>
            <li><strong>process_transitions:</strong> Flow control between steps</li>
            <li><strong>equipment_catalog:</strong> Equipment definitions and capabilities</li>
        </ul>
    </div>

    <div class="footer">
        <p>Generated by B2MML Recipe Analysis Tool |
           Based on MESA International B2MML Standards |
           <a href="../README.md" style="color: #667eea;">View Project Documentation</a>
        </p>
    </div>
</body>
</html>"""

    with open(path, "w", encoding="utf-8") as f:
        f.write(html_content)

# ---------------- Main ----------------

def main():
    ap = argparse.ArgumentParser(description="Convert hierarchical BatchML/B2MML MasterRecipe to CSV/HTML tables.")

    # Support both new and legacy parameter names
    input_group = ap.add_mutually_exclusive_group(required=True)
    input_group.add_argument("--input", help="Path to MasterRecipe file (XML or JSON)")
    input_group.add_argument("--xml", help="Path to MasterRecipe XML file (legacy parameter)")

    ap.add_argument("--example-name", help="Name for the example (auto-generated if not provided)")
    ap.add_argument("--outdir", help="Output directory (defaults to ../examples/{example_name})")
    args = ap.parse_args()

    # Handle both parameter styles
    input_file = args.input or args.xml

    if not os.path.isfile(input_file):
        print(f"ERROR: Input file not found: {input_file}", file=sys.stderr)
        sys.exit(1)

    # Auto-generate example name from input filename if not provided
    if not args.example_name:
        input_basename = os.path.splitext(os.path.basename(input_file))[0]
        args.example_name = input_basename.lower().replace(' ', '_').replace('-', '_')

    # Set default output directory to ../examples/{example_name}
    if not args.outdir:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(script_dir)
        args.outdir = os.path.join(project_root, "examples", args.example_name)

    os.makedirs(args.outdir, exist_ok=True)

    # Copy input file to the example folder for reference
    input_format = detect_input_format(input_file)
    if input_format == 'json':
        input_dest = os.path.join(args.outdir, "input.json")
        # Also copy the original XML if it exists
        xml_path = input_file.replace('.json', '.xml')
        if os.path.exists(xml_path):
            xml_dest = os.path.join(args.outdir, "input.xml")
            if os.path.abspath(xml_path) != os.path.abspath(xml_dest):
                import shutil
                shutil.copy2(xml_path, xml_dest)
    else:
        input_dest = os.path.join(args.outdir, "input.xml")

    if os.path.abspath(input_file) != os.path.abspath(input_dest):
        import shutil
        shutil.copy2(input_file, input_dest)
        print(f"Copied input {input_format.upper()} to: {input_dest}")

    # Load data using new unified loader
    root = load_recipe_data(input_file)

    mr = find_first(root, "MasterRecipe")
    if mr is None:
        print("ERROR: No <MasterRecipe> found.", file=sys.stderr); sys.exit(2)

    ctx = Ctx()
    parse_header_and_formula(mr, ctx)
    parse_master_recipe_hier(mr, ctx)

    # Write output files
    write_csv(os.path.join(args.outdir, "recipe_header_formula.csv"), ctx.header_rows)
    write_csv(os.path.join(args.outdir, "recipe_elements.csv"),          ctx.element_rows)
    write_csv(os.path.join(args.outdir, "recipe_steps.csv"),             ctx.step_rows)
    write_csv(os.path.join(args.outdir, "recipe_transitions.csv"),       ctx.trans_rows)
    write_html(os.path.join(args.outdir, "recipe_analysis.html"), ctx, args.example_name, os.path.basename(input_file))

    # Create a README for this example
    rid = next((r.get("MasterRecipe.ID","") for r in ctx.header_rows if r.get("Section")=="Header"), "(unknown)")
    readme_content = f"""# Example: {args.example_name}

## Overview
This example demonstrates the conversion of B2MML/BatchML MasterRecipe XML into structured database tables.

**Master Recipe ID:** {rid}
**Generated:** {os.path.basename(__file__)} on {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Files

### Input
- `input.xml` - Original B2MML/BatchML XML file

### Output Tables (CSV)
- `recipe_header_formula.csv` - Recipe header information and formula parameters ({len(ctx.header_rows)} rows)
- `recipe_elements.csv` - Hierarchical recipe elements catalog ({len(ctx.element_rows)} rows)
- `recipe_steps.csv` - Flattened steps with hierarchy information ({len(ctx.step_rows)} rows)
- `recipe_transitions.csv` - Process transitions with path hints ({len(ctx.trans_rows)} rows)

### Documentation
- `recipe_analysis.html` - Interactive HTML report with all tables and schema insights
- `README.md` - This file

## Usage
This example was generated using:
```bash
cd tools
python b2mml_recipe_to_tables_nested.py --xml path/to/input.xml --example-name {args.example_name}
```

## Database Schema Insights
- Demonstrates hierarchical recipe structure flattening
- Shows parent-child relationships through path columns
- Illustrates equipment requirements mapping
- Provides transition flow analysis
"""

    with open(os.path.join(args.outdir, "README.md"), "w", encoding="utf-8") as f:
        f.write(readme_content)

    print(f"Generated example: {args.example_name}")
    print(f"Master Recipe ID: {rid}")
    print(f"Output files: Header({len(ctx.header_rows)}) Elements({len(ctx.element_rows)}) Steps({len(ctx.step_rows)}) Transitions({len(ctx.trans_rows)})")
    print(f"Example directory: {os.path.abspath(args.outdir)}")
    print("\nGenerated files:")
    for filename in ["input.xml", "recipe_header_formula.csv", "recipe_elements.csv",
                     "recipe_steps.csv", "recipe_transitions.csv", "recipe_analysis.html", "README.md"]:
        filepath = os.path.join(args.outdir, filename)
        if os.path.exists(filepath):
            print(f"  - {filename}")
    print(f"\nTo view results:")
    print(f"  HTML Report: open {os.path.join(os.path.relpath(args.outdir), 'recipe_analysis.html')}")
    print(f"  Example folder: cd {os.path.relpath(args.outdir)}")

if __name__ == "__main__":
    main()
