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
        self.element_param_rows: List[Dict[str,str]] = []
        self.material_def_rows: List[Dict[str,str]] = []
        self.material_property_rows: List[Dict[str,str]] = []
        self.process_input_rows: List[Dict[str,str]] = []
        self.process_output_rows: List[Dict[str,str]] = []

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
        "Parameter.UnitOfMeasure": "",
        "Parameter.Scope": "",
        "Parameter.ElementPath": "",
        "Parameter.ElementID": ""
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
                "Parameter.UnitOfMeasure": uom,
                "Parameter.Scope": "Master",
                "Parameter.ElementPath": rid,
                "Parameter.ElementID": rid
            })
    return rid, desc

def parse_material_definitions(root: ET.Element, ctx: Ctx):
    """Extract MaterialDefinitions if present."""
    material_defs = root.find("MaterialDefinitions")
    if material_defs is None:
        return

    for mat_def in material_defs.findall("MaterialDefinition"):
        mat_id = text(find_first(mat_def, "ID"))
        mat_name = text(find_first(mat_def, "Name"))
        mat_desc = text(find_first(mat_def, "Description"))
        mat_type = text(find_first(mat_def, "MaterialType"))

        # Storage requirements
        storage = mat_def.find("StorageRequirements")
        storage_temp = text(find_first(storage, "Temperature")) if storage is not None else ""
        storage_humidity = text(find_first(storage, "Humidity")) if storage is not None else ""
        storage_container = text(find_first(storage, "Container")) if storage is not None else ""

        ctx.material_def_rows.append({
            "MaterialDefinition.ID": mat_id,
            "MaterialDefinition.Name": mat_name,
            "MaterialDefinition.Description": mat_desc,
            "MaterialDefinition.Type": mat_type,
            "StorageRequirements.Temperature": storage_temp,
            "StorageRequirements.Humidity": storage_humidity,
            "StorageRequirements.Container": storage_container
        })

        # Extract properties
        properties = mat_def.find("Properties")
        if properties is not None:
            for prop in properties.findall("Property"):
                prop_id = text(find_first(prop, "ID"))
                prop_desc = text(find_first(prop, "Description"))
                prop_value = text(find_first(prop, "Value"))
                prop_uom = text(find_first(prop, "UnitOfMeasure"))
                prop_datatype = text(find_first(prop, "DataType"))

                ctx.material_property_rows.append({
                    "MaterialDefinition.ID": mat_id,
                    "Property.ID": prop_id,
                    "Property.Description": prop_desc,
                    "Property.Value": prop_value,
                    "Property.UnitOfMeasure": prop_uom,
                    "Property.DataType": prop_datatype
                })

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

def walk_recipe_element(relem: ET.Element, ctx: Ctx, recipe_path: str, level: int, master_recipe_id: str = ""):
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

    # Extract Formula parameters from this RecipeElement and add to header_rows
    formula = relem.find("Formula")
    if formula:
        for p in formula.findall("Parameter"):
            pid   = text(find_first(p, "ID"))
            pdesc = text(find_first(p, "Description"))
            ptype = text(find_first(p, "ParameterType"))
            val   = find_first(p, "Value")
            qty   = text(find_first(val, "QuantityString")) if val is not None else ""
            uom   = text(find_first(val, "UnitOfMeasure")) if val is not None else ""

            # Add to header_rows with scope information
            ctx.header_rows.append({
                "Section": "Formula.Parameter",
                "MasterRecipe.ID": master_recipe_id,
                "Description": f"{re_name} ({path})",  # Element context
                "Parameter.ID": pid,
                "Parameter.Description": pdesc,
                "Parameter.Type": ptype,
                "Parameter.QuantityString": qty,
                "Parameter.UnitOfMeasure": uom,
                "Parameter.Scope": f"Element.Level{level}",
                "Parameter.ElementPath": path,
                "Parameter.ElementID": re_id
            })

            # Also keep in element_param_rows for compatibility
            ctx.element_param_rows.append({
                "recipe_path": path,
                "level": str(level),
                "RecipeElement.ID": re_id,
                "RecipeElement.Name": re_name,
                "Parameter.ID": pid,
                "Parameter.Description": pdesc,
                "Parameter.Type": ptype,
                "Parameter.QuantityString": qty,
                "Parameter.UnitOfMeasure": uom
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

            # Extract ProcessInputs
            process_inputs = step.find("ProcessInputs")
            if process_inputs is not None:
                for proc_input in process_inputs.findall("ProcessInput"):
                    mat_def_id = text(find_first(proc_input, "MaterialDefinitionID"))
                    quantity = text(find_first(proc_input, "Quantity"))
                    uom = text(find_first(proc_input, "UnitOfMeasure"))
                    note = text(find_first(proc_input, "Note"))

                    ctx.process_input_rows.append({
                        "recipe_path": path,
                        "level": str(level),
                        "Step.ID": sid,
                        "Step.Name": sname,
                        "MaterialDefinition.ID": mat_def_id,
                        "Quantity": quantity,
                        "UnitOfMeasure": uom,
                        "Note": note
                    })

            # Extract ProcessOutputs
            process_outputs = step.find("ProcessOutputs")
            if process_outputs is not None:
                for proc_output in process_outputs.findall("ProcessOutput"):
                    mat_def_id = text(find_first(proc_output, "MaterialDefinitionID"))
                    quantity = text(find_first(proc_output, "Quantity"))
                    uom = text(find_first(proc_output, "UnitOfMeasure"))
                    note = text(find_first(proc_output, "Note"))

                    ctx.process_output_rows.append({
                        "recipe_path": path,
                        "level": str(level),
                        "Step.ID": sid,
                        "Step.Name": sname,
                        "MaterialDefinition.ID": mat_def_id,
                        "Quantity": quantity,
                        "UnitOfMeasure": uom,
                        "Note": note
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
                walk_recipe_element(local_index[ridref], ctx, path, level+1, master_recipe_id)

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

    master_id = text(find_first(mr, "ID")) or ""
    walk_recipe_element(pseudo, ctx, recipe_path="", level=0, master_recipe_id=master_id)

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

def get_plain_english_explanation(example_name: str, ctx: Ctx) -> str:
    """Generate plain English structure explanation based on example complexity."""

    # Calculate complexity metrics
    num_levels = max((int(r.get('level', 0)) for r in ctx.element_rows), default=0) + 1
    num_elements = len(ctx.element_rows)
    num_steps = len(ctx.step_rows)
    num_master_params = len([r for r in ctx.header_rows if r.get('Section') == 'Formula.Parameter'])
    num_element_params = len(ctx.element_param_rows)
    num_params = num_master_params + num_element_params

    # Pattern recognition (order matters - check most specific first)
    if 'complex' in example_name.lower() and 'cake' in example_name.lower():
        return f"""
        <div class="structure-explanation">
            <h3>🔍 Structure Analysis: Deep Nesting with Substep Parameters</h3>
            <p><strong>Plain English:</strong> This is a complex recipe with {num_levels} levels of nesting.
            Major phases break down into processes, which break down into operations, which have their own
            detailed substeps. Each level can have its own specific parameters and settings.</p>

            <div class="complexity-metrics">
                <div class="metric"><strong>Hierarchy Levels:</strong> {num_levels} levels deep</div>
                <div class="metric"><strong>Process Elements:</strong> {num_elements}</div>
                <div class="metric"><strong>Process Steps:</strong> {num_steps}</div>
                <div class="metric"><strong>Total Parameters:</strong> {num_params} ({num_master_params} master + {num_element_params} distributed)</div>
            </div>

            <div class="parameter-breakdown">
                <h4>📊 Parameter Distribution Across Levels:</h4>
                <p>This example perfectly demonstrates <strong>distributed parameters</strong> - different settings
                that apply at specific levels of the manufacturing hierarchy:</p>
                <ul>
                    <li><strong>Master Level ({num_master_params} params):</strong> Global materials (flour, sugar, eggs, etc.)</li>
                    <li><strong>Process Level:</strong> Phase-specific settings (OVEN_TEMP, CREAMING_SPEED, etc.)</li>
                    <li><strong>Operation Level:</strong> Detailed controls (INITIAL_SPEED, TEST_CRITERIA, etc.)</li>
                </ul>
                <p>Key insight: <code>OVEN_TEMP</code> belongs to <code>BAKING_PHASE</code>, not the master recipe!</p>
            </div>

            <div class="learning-focus">
                <h4>Database Learning Focus:</h4>
                <ul>
                    <li><strong>Deep recursive structures</strong> - elements containing elements</li>
                    <li><strong>Distributed parameters</strong> - settings at every level of detail</li>
                    <li><strong>Path-based relationships</strong> - tracking complex hierarchies</li>
                    <li><strong>Parameter inheritance</strong> - how settings flow down levels</li>
                    <li><strong>Complex querying</strong> - finding data across multiple levels</li>
                </ul>
            </div>
        </div>
        """

    elif 'basic' in example_name.lower() or 'coffee' in example_name.lower():
        return f"""
        <div class="structure-explanation">
            <h3>🔍 Structure Analysis: Basic Linear Process</h3>
            <p><strong>Plain English:</strong> This is a simple, step-by-step recipe with no nesting.
            Think of it like following a basic cooking recipe - do step 1, then step 2, then step 3, in order.</p>

            <div class="complexity-metrics">
                <div class="metric"><strong>Hierarchy Levels:</strong> {num_levels} (single level)</div>
                <div class="metric"><strong>Process Elements:</strong> {num_elements}</div>
                <div class="metric"><strong>Process Steps:</strong> {num_steps}</div>
                <div class="metric"><strong>Parameters:</strong> {num_params}</div>
            </div>

            <div class="learning-focus">
                <h4>Database Learning Focus:</h4>
                <ul>
                    <li><strong>Linear sequences</strong> - simple step ordering</li>
                    <li><strong>Basic parameter storage</strong> - materials and quantities</li>
                    <li><strong>Equipment assignment</strong> - which tools are needed for each step</li>
                </ul>
            </div>
        </div>
        """

    elif 'intermediate' in example_name.lower() or 'cake' in example_name.lower():
        return f"""
        <div class="structure-explanation">
            <h3>🔍 Structure Analysis: Hierarchical Phases</h3>
            <p><strong>Plain English:</strong> This recipe has major phases (like "mixing" and "baking"),
            with each phase containing its own detailed steps. It's like organizing a complex project
            into main sections, where each section has its own checklist.</p>

            <div class="complexity-metrics">
                <div class="metric"><strong>Hierarchy Levels:</strong> {num_levels} levels deep</div>
                <div class="metric"><strong>Process Elements:</strong> {num_elements}</div>
                <div class="metric"><strong>Process Steps:</strong> {num_steps}</div>
                <div class="metric"><strong>Parameters:</strong> {num_params}</div>
            </div>

            <div class="learning-focus">
                <h4>Database Learning Focus:</h4>
                <ul>
                    <li><strong>Parent-child relationships</strong> - phases contain steps</li>
                    <li><strong>Hierarchical parameters</strong> - different settings for different phases</li>
                    <li><strong>Process grouping</strong> - logical organization of related activities</li>
                    <li><strong>Multi-level querying</strong> - finding steps within specific phases</li>
                </ul>
            </div>
        </div>
        """

    elif 'complex' in example_name.lower() and 'cake' in example_name.lower():
        return f"""
        <div class="structure-explanation">
            <h3>🔍 Structure Analysis: Deep Nesting with Substep Parameters</h3>
            <p><strong>Plain English:</strong> This is a complex recipe with {num_levels} levels of nesting.
            Major phases break down into processes, which break down into operations, which have their own
            detailed substeps. Each level can have its own specific parameters and settings.</p>

            <div class="complexity-metrics">
                <div class="metric"><strong>Hierarchy Levels:</strong> {num_levels} levels deep</div>
                <div class="metric"><strong>Process Elements:</strong> {num_elements}</div>
                <div class="metric"><strong>Process Steps:</strong> {num_steps}</div>
                <div class="metric"><strong>Total Parameters:</strong> {num_params} ({num_master_params} master + {num_element_params} distributed)</div>
            </div>

            <div class="parameter-breakdown">
                <h4>📊 Parameter Distribution Across Levels:</h4>
                <p>This example perfectly demonstrates <strong>distributed parameters</strong> - different settings
                that apply at specific levels of the manufacturing hierarchy:</p>
                <ul>
                    <li><strong>Master Level ({num_master_params} params):</strong> Global materials (flour, sugar, eggs, etc.)</li>
                    <li><strong>Process Level:</strong> Phase-specific settings (OVEN_TEMP, CREAMING_SPEED, etc.)</li>
                    <li><strong>Operation Level:</strong> Detailed controls (INITIAL_SPEED, TEST_CRITERIA, etc.)</li>
                </ul>
                <p>Key insight: <code>OVEN_TEMP</code> belongs to <code>BAKING_PHASE</code>, not the master recipe!</p>
            </div>

            <div class="learning-focus">
                <h4>Database Learning Focus:</h4>
                <ul>
                    <li><strong>Deep recursive structures</strong> - elements containing elements</li>
                    <li><strong>Distributed parameters</strong> - settings at every level of detail</li>
                    <li><strong>Path-based relationships</strong> - tracking complex hierarchies</li>
                    <li><strong>Parameter inheritance</strong> - how settings flow down levels</li>
                    <li><strong>Complex querying</strong> - finding data across multiple levels</li>
                </ul>
            </div>
        </div>
        """

    elif 'pharmaceutical' in example_name.lower() or 'advanced' in example_name.lower():
        return f"""
        <div class="structure-explanation">
            <h3>🔍 Structure Analysis: Recursive Manufacturing Process (Real-World)</h3>
            <p><strong>Plain English:</strong> This is a real pharmaceutical manufacturing recipe with
            {num_levels} levels of nesting, like Russian nesting dolls. Each RecipeElement is actually
            a complete mini-recipe with its own header, workflow steps, and nested sub-recipes.
            This follows ISA-88 standards: Procedure → Unit Procedure → Operation → Phase.</p>

            <div class="complexity-metrics">
                <div class="metric"><strong>Hierarchy Levels:</strong> {num_levels} levels deep</div>
                <div class="metric"><strong>Process Elements:</strong> {num_elements} (recursive elements)</div>
                <div class="metric"><strong>Process Steps:</strong> {num_steps}</div>
                <div class="metric"><strong>Parameters:</strong> {num_params}</div>
            </div>

            <div class="learning-focus">
                <h4>Database Learning Focus:</h4>
                <ul>
                    <li><strong>Recursive data structures</strong> - elements that contain complete sub-recipes</li>
                    <li><strong>Manufacturing standards</strong> - ISA-88 Procedure/Unit Procedure/Operation/Phase hierarchy</li>
                    <li><strong>Version control at every level</strong> - each element has independent versioning</li>
                    <li><strong>Complex process flows</strong> - real manufacturing workflow patterns</li>
                    <li><strong>Industrial scalability</strong> - handling large, complex production processes</li>
                </ul>
            </div>

            <div class="recursive-insight">
                <h4>🔄 The Recursive Nature:</h4>
                <p>Each RecipeElement has the <strong>same structure</strong> as the MasterRecipe:</p>
                <ul>
                    <li>✅ <strong>Header</strong> (version, author, modification history)</li>
                    <li>✅ <strong>ProcedureLogic</strong> (its own steps and transitions)</li>
                    <li>✅ <strong>Formula</strong> (parameters specific to this element)</li>
                    <li>✅ <strong>Nested RecipeElements</strong> (children following the same pattern)</li>
                </ul>
                <p>This is why database design for manufacturing is so challenging - you're storing
                <strong>a tree of complete recipe specifications</strong> where each node could
                theoretically be executed independently.</p>
            </div>
        </div>
        """

    else:
        # Generic explanation
        return f"""
        <div class="structure-explanation">
            <h3>🔍 Structure Analysis: BatchML Process Recipe</h3>
            <p><strong>Plain English:</strong> This recipe demonstrates BatchML's hierarchical structure
            with {num_levels} levels of nesting and {num_elements} process elements.</p>

            <div class="complexity-metrics">
                <div class="metric"><strong>Hierarchy Levels:</strong> {num_levels}</div>
                <div class="metric"><strong>Process Elements:</strong> {num_elements}</div>
                <div class="metric"><strong>Process Steps:</strong> {num_steps}</div>
                <div class="metric"><strong>Parameters:</strong> {num_params}</div>
            </div>
        </div>
        """

def calculate_table_layout(tables: dict, relationships: list) -> dict:
    """Calculate optimal positions for tables using a force-directed layout approach."""
    import math
    import random

    # Initialize positions randomly
    positions = {}
    table_keys = list(tables.keys())

    # Start with a circular arrangement as base
    center_x, center_y = 400, 300
    radius = 150

    for i, table_key in enumerate(table_keys):
        angle = (2 * math.pi * i) / len(table_keys)
        x = center_x + radius * math.cos(angle)
        y = center_y + radius * math.sin(angle)
        positions[table_key] = [x, y]

    # Force-directed layout iterations
    for iteration in range(50):
        forces = {table: [0, 0] for table in table_keys}

        # Repulsive forces between all tables
        for i, table1 in enumerate(table_keys):
            for j, table2 in enumerate(table_keys):
                if i != j:
                    dx = positions[table1][0] - positions[table2][0]
                    dy = positions[table1][1] - positions[table2][1]
                    distance = math.sqrt(dx*dx + dy*dy)
                    if distance > 0:
                        # Repulsive force (inversely proportional to distance)
                        force = 5000 / (distance * distance)
                        forces[table1][0] += force * dx / distance
                        forces[table1][1] += force * dy / distance

        # Attractive forces for connected tables
        for from_table, to_table, _ in relationships:
            if from_table in positions and to_table in positions:
                dx = positions[to_table][0] - positions[from_table][0]
                dy = positions[to_table][1] - positions[from_table][1]
                distance = math.sqrt(dx*dx + dy*dy)
                if distance > 0:
                    # Attractive force (proportional to distance)
                    force = distance * 0.1
                    forces[from_table][0] += force * dx / distance
                    forces[from_table][1] += force * dy / distance
                    forces[to_table][0] -= force * dx / distance
                    forces[to_table][1] -= force * dy / distance

        # Apply forces with damping
        damping = 0.8
        for table in table_keys:
            positions[table][0] += forces[table][0] * damping
            positions[table][1] += forces[table][1] * damping

            # Keep within bounds
            positions[table][0] = max(120, min(680, positions[table][0]))
            positions[table][1] = max(80, min(520, positions[table][1]))

    return {table: tuple(pos) for table, pos in positions.items()}

def draw_connection_line(from_pos, to_pos, from_size, to_size, field_name):
    """Draw a clean connection line between two tables with proper routing."""
    from_x, from_y = from_pos
    to_x, to_y = to_pos
    table_width, table_height = from_size[0], from_size[1]

    # Calculate connection points on the edges of rectangles
    # Determine which edges to connect based on relative positions
    dx = to_x - from_x
    dy = to_y - from_y

    # From table connection point
    if abs(dx) > abs(dy):  # Connect horizontally
        if dx > 0:  # Connect from right edge
            from_point = (from_x + table_width, from_y + table_height // 2)
            to_point = (to_x, to_y + table_height // 2)
        else:  # Connect from left edge
            from_point = (from_x, from_y + table_height // 2)
            to_point = (to_x + table_width, to_y + table_height // 2)
    else:  # Connect vertically
        if dy > 0:  # Connect from bottom edge
            from_point = (from_x + table_width // 2, from_y + table_height)
            to_point = (to_x + table_width // 2, to_y)
        else:  # Connect from top edge
            from_point = (from_x + table_width // 2, from_y)
            to_point = (to_x + table_width // 2, to_y + table_height)

    # Create a path with rounded corners
    mid_x = (from_point[0] + to_point[0]) / 2
    mid_y = (from_point[1] + to_point[1]) / 2

    # Add some curve to avoid overlapping
    control_offset = 20
    if abs(dx) > abs(dy):  # Horizontal connection
        control1_x = from_point[0] + control_offset * (1 if dx > 0 else -1)
        control1_y = from_point[1]
        control2_x = to_point[0] + control_offset * (-1 if dx > 0 else 1)
        control2_y = to_point[1]
    else:  # Vertical connection
        control1_x = from_point[0]
        control1_y = from_point[1] + control_offset * (1 if dy > 0 else -1)
        control2_x = to_point[0]
        control2_y = to_point[1] + control_offset * (-1 if dy > 0 else 1)

    # SVG path for curved line
    path = f"M {from_point[0]},{from_point[1]} C {control1_x},{control1_y} {control2_x},{control2_y} {to_point[0]},{to_point[1]}"

    return f"""
        <path d="{path}" stroke="#4a5568" stroke-width="2" fill="none"
              marker-end="url(#arrowhead)" opacity="0.8"/>
        <text x="{mid_x}" y="{mid_y - 8}" text-anchor="middle"
              font-size="9" fill="#4a5568" font-weight="500">{field_name}</text>
        <circle cx="{from_point[0]}" cy="{from_point[1]}" r="3" fill="#667eea"/>
        <circle cx="{to_point[0]}" cy="{to_point[1]}" r="3" fill="#667eea"/>
    """

def generate_database_diagram(ctx: Ctx) -> str:
    """Generate a professional Mermaid ERD diagram from database schema."""

    # Define tables and their key fields
    tables = {
        "recipe_header_formula": {
            "name": "RecipeHeaderFormula",
            "display_name": "Recipe Header & Formula",
            "fields": ["MasterRecipe_ID", "Parameter_ID", "Parameter_Scope", "Parameter_ElementPath", "Parameter_ElementID"],
            "keys": {"MasterRecipe_ID": "PK", "Parameter_ElementID": "FK"},
            "has_data": len(ctx.header_rows) > 0
        },
        "recipe_elements": {
            "name": "RecipeElements",
            "display_name": "Recipe Elements",
            "fields": ["recipe_path", "RecipeElement_ID", "level", "RecipeElement_Name"],
            "keys": {"recipe_path": "PK"},
            "has_data": len(ctx.element_rows) > 0
        },
        "recipe_element_parameters": {
            "name": "RecipeElementParameters",
            "display_name": "Recipe Element Parameters",
            "fields": ["recipe_path", "RecipeElement_ID", "Parameter_ID", "Parameter_Type"],
            "keys": {"recipe_path": "FK", "RecipeElement_ID": "FK"},
            "has_data": len(ctx.element_param_rows) > 0
        },
        "recipe_steps": {
            "name": "ProcessSteps",
            "display_name": "Process Steps",
            "fields": ["recipe_path", "Step_ID", "Step_Name", "Equipment_ID"],
            "keys": {"Step_ID": "PK", "recipe_path": "FK"},
            "has_data": len(ctx.step_rows) > 0
        },
        "recipe_transitions": {
            "name": "ProcessTransitions",
            "display_name": "Process Transitions",
            "fields": ["recipe_path", "Transition_ID", "FromID", "ToID"],
            "keys": {"Transition_ID": "PK", "FromID": "FK", "ToID": "FK"},
            "has_data": len(ctx.trans_rows) > 0
        },
        "material_definitions": {
            "name": "MaterialDefinitions",
            "display_name": "Material Definitions",
            "fields": ["MaterialDefinition_ID", "Name", "Type", "StorageRequirements"],
            "keys": {"MaterialDefinition_ID": "PK"},
            "has_data": len(ctx.material_def_rows) > 0
        },
        "material_properties": {
            "name": "MaterialProperties",
            "display_name": "Material Properties",
            "fields": ["MaterialDefinition_ID", "Property_ID", "Value", "UnitOfMeasure"],
            "keys": {"MaterialDefinition_ID": "FK"},
            "has_data": len(ctx.material_property_rows) > 0
        },
        "process_inputs": {
            "name": "ProcessInputs",
            "display_name": "Process Inputs",
            "fields": ["Step_ID", "MaterialDefinition_ID", "Quantity", "UnitOfMeasure"],
            "keys": {"Step_ID": "FK", "MaterialDefinition_ID": "FK"},
            "has_data": len(ctx.process_input_rows) > 0
        },
        "process_outputs": {
            "name": "ProcessOutputs",
            "display_name": "Process Outputs",
            "fields": ["Step_ID", "MaterialDefinition_ID", "Quantity", "UnitOfMeasure"],
            "keys": {"Step_ID": "FK", "MaterialDefinition_ID": "FK"},
            "has_data": len(ctx.process_output_rows) > 0
        }
    }

    # Filter to only tables with data
    active_tables = {k: v for k, v in tables.items() if v["has_data"]}

    if not active_tables:
        return '<div class="database-diagram" id="database-diagram"><p>No database tables to diagram.</p></div>'

    # Define relationships
    relationships = []

    # Recipe structure relationships
    if 'recipe_elements' in active_tables and 'recipe_header_formula' in active_tables:
        relationships.append(('RecipeElements', 'RecipeHeaderFormula', '||--o{', 'defines'))

    if 'recipe_elements' in active_tables and 'recipe_element_parameters' in active_tables:
        relationships.append(('RecipeElements', 'RecipeElementParameters', '||--o{', 'contains'))

    if 'recipe_elements' in active_tables and 'recipe_steps' in active_tables:
        relationships.append(('RecipeElements', 'ProcessSteps', '||--o{', 'includes'))

    # Process flow relationships
    if 'recipe_steps' in active_tables and 'recipe_transitions' in active_tables:
        relationships.append(('ProcessSteps', 'ProcessTransitions', '||--o{', 'flows_to'))

    # Material relationships
    if 'material_definitions' in active_tables and 'material_properties' in active_tables:
        relationships.append(('MaterialDefinitions', 'MaterialProperties', '||--o{', 'has'))

    if 'material_definitions' in active_tables and 'process_inputs' in active_tables:
        relationships.append(('MaterialDefinitions', 'ProcessInputs', '||--o{', 'supplies'))

    if 'material_definitions' in active_tables and 'process_outputs' in active_tables:
        relationships.append(('MaterialDefinitions', 'ProcessOutputs', '||--o{', 'produces'))

    if 'recipe_steps' in active_tables and 'process_inputs' in active_tables:
        relationships.append(('ProcessSteps', 'ProcessInputs', '||--o{', 'consumes'))

    if 'recipe_steps' in active_tables and 'process_outputs' in active_tables:
        relationships.append(('ProcessSteps', 'ProcessOutputs', '||--o{', 'generates'))

    # Generate Mermaid ERD syntax
    mermaid_content = "erDiagram\n"

    # Add entities with attributes
    for table_key, table_info in active_tables.items():
        entity_name = table_info['name']
        mermaid_content += f"\n    {entity_name} {{\n"

        for field in table_info['fields']:
            # Clean field name and determine type
            clean_field = field.replace('.', '_').replace(' ', '_')
            field_type = "string"

            key_annotation = ""
            if field in table_info['keys']:
                key_type = table_info['keys'][field]
                if key_type == "PK":
                    key_annotation = " PK"
                elif key_type == "FK":
                    key_annotation = " FK"

            mermaid_content += f"        {field_type} {clean_field}{key_annotation}\n"

        mermaid_content += "    }\n"

    # Add relationships
    for from_entity, to_entity, relationship_type, label in relationships:
        mermaid_content += f"\n    {from_entity} {relationship_type} {to_entity} : {label}\n"

    # Create HTML content with Mermaid integration
    html_content = f'''
    <div class="database-diagram" id="database-diagram">
        <h2>📊 Database Relationship Diagram</h2>
        <p>Entity-Relationship Diagram showing the normalized database schema generated from this B2MML recipe.</p>

        <div class="diagram-controls">
            <div class="legend-compact">
                <span><span class="legend-dot recipe"></span>Recipe Structure</span>
                <span><span class="legend-dot process"></span>Process Flow</span>
                <span><span class="legend-dot material"></span>Materials</span>
                <span><span class="legend-dot flow"></span>Material Flow</span>
            </div>
        </div>

        <div class="mermaid-container">
            <div class="mermaid" id="database-erd">
{mermaid_content}
            </div>
        </div>

        <div class="diagram-insights">
            <div class="insight-item">
                <strong>Schema Relationships:</strong> Foreign key relationships show how tables connect to maintain data integrity.
            </div>
            <div class="insight-item">
                <strong>Entity Design:</strong> Each table is normalized to eliminate redundancy and improve data consistency.
            </div>
            <div class="insight-item">
                <strong>Process Flow:</strong> Material definitions flow through process steps to create inputs and outputs.
            </div>
        </div>
    </div>
    '''

    return html_content

def write_html(path: str, ctx: Ctx, example_name: str, xml_filename: str):
    import datetime
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # Get recipe ID for title
    rid = next((r.get("MasterRecipe.ID","") for r in ctx.header_rows if r.get("Section")=="Header"), "(unknown)")

    # Get plain English explanation
    structure_explanation = get_plain_english_explanation(example_name, ctx)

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

        .structure-explanation {{
            background: white;
            padding: 25px;
            border-radius: 8px;
            margin-bottom: 30px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            border-left: 5px solid #28a745;
        }}

        .structure-explanation h3 {{
            color: #2c3e50;
            margin-top: 0;
            margin-bottom: 15px;
        }}

        .structure-explanation p {{
            margin-bottom: 20px;
            line-height: 1.7;
        }}

        .complexity-metrics {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }}

        .metric {{
            background: #f8f9fa;
            padding: 12px;
            border-radius: 6px;
            border-left: 3px solid #667eea;
        }}

        .learning-focus {{
            margin-top: 25px;
        }}

        .learning-focus h4 {{
            color: #495057;
            margin-bottom: 10px;
        }}

        .learning-focus ul {{
            margin: 10px 0;
            padding-left: 20px;
        }}

        .learning-focus li {{
            margin-bottom: 8px;
            line-height: 1.5;
        }}

        .parameter-breakdown {{
            background: #f8f9fa;
            padding: 20px;
            border-radius: 6px;
            margin: 20px 0;
            border-left: 4px solid #ffc107;
        }}

        .parameter-breakdown h4 {{
            color: #495057;
            margin-top: 0;
            margin-bottom: 15px;
        }}

        .parameter-breakdown code {{
            background: #e9ecef;
            padding: 2px 6px;
            border-radius: 3px;
            font-family: 'Consolas', 'Monaco', monospace;
            font-size: 0.9em;
            color: #495057;
        }}

        .recursive-insight {{
            background: #e8f4fd;
            padding: 20px;
            border-radius: 6px;
            margin-top: 25px;
            border-left: 4px solid #17a2b8;
        }}

        .recursive-insight h4 {{
            color: #0c5460;
            margin-top: 0;
            margin-bottom: 15px;
        }}

        .recursive-insight ul {{
            margin: 15px 0;
            padding-left: 20px;
        }}

        .recursive-insight li {{
            margin-bottom: 8px;
            line-height: 1.5;
        }}

        .database-diagram {{
            background: white;
            margin: 30px 0;
            padding: 25px;
            border-radius: 10px;
            box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        }}
        .database-diagram h2 {{
            color: #667eea;
            margin-top: 0;
        }}
        .database-diagram svg {{
            width: 100%;
            max-width: 100%;
            height: auto;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            background: white;
        }}
        .diagram-legend {{
            margin-top: 20px;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 8px;
            border-left: 4px solid #667eea;
        }}
        .diagram-legend h4 {{
            margin-top: 0;
            color: #667eea;
        }}
        .diagram-legend ul {{
            margin: 10px 0 0 0;
        }}
        .diagram-legend li {{
            margin: 5px 0;
            font-size: 0.9em;
        }}

        .diagram-controls {{
            margin: 20px 0;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 8px;
            border-left: 4px solid #667eea;
        }}

        .legend-compact {{
            display: flex;
            flex-wrap: wrap;
            gap: 20px;
            align-items: center;
        }}

        .legend-compact span {{
            display: flex;
            align-items: center;
            font-size: 0.9em;
            font-weight: 500;
        }}

        .legend-dot {{
            width: 12px;
            height: 12px;
            border-radius: 2px;
            margin-right: 8px;
            display: inline-block;
        }}

        .legend-dot.recipe {{ background: #667eea; }}
        .legend-dot.process {{ background: #ed8936; }}
        .legend-dot.material {{ background: #38b2ac; }}
        .legend-dot.flow {{ background: #f56565; }}

        .diagram-insights {{
            margin-top: 25px;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
        }}

        .insight-item {{
            padding: 15px;
            background: white;
            border-radius: 8px;
            border-left: 4px solid #667eea;
            box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
            font-size: 0.9em;
            line-height: 1.5;
        }}

        .table-group:hover rect {{
            stroke-width: 3px !important;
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
        /* Mermaid ERD Diagram Styles */
        .mermaid-container {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin: 20px 0;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            overflow-x: auto;
        }}

        .mermaid {{
            text-align: center;
            font-family: 'Segoe UI', sans-serif;
        }}

        .diagram-controls {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
            flex-wrap: wrap;
            gap: 15px;
        }}

        .legend-compact {{
            display: flex;
            gap: 20px;
            flex-wrap: wrap;
        }}

        .legend-compact span {{
            display: flex;
            align-items: center;
            gap: 5px;
            font-size: 0.9em;
            color: #666;
        }}

        .legend-dot {{
            width: 12px;
            height: 12px;
            border-radius: 50%;
            display: inline-block;
        }}

        .legend-dot.recipe {{ background-color: #4CAF50; }}
        .legend-dot.process {{ background-color: #2196F3; }}
        .legend-dot.material {{ background-color: #FF9800; }}
        .legend-dot.flow {{ background-color: #9C27B0; }}

        .diagram-insights {{
            margin-top: 20px;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
        }}

        .insight-item {{
            background: #f8f9fa;
            padding: 15px;
            border-radius: 6px;
            border-left: 4px solid #667eea;
        }}

        .insight-item strong {{
            color: #495057;
            display: block;
            margin-bottom: 8px;
        }}
    </style>
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10.6.1/dist/mermaid.min.js"></script>
    <script>
        mermaid.initialize({{
            startOnLoad: true,
            theme: 'base',
            themeVariables: {{
                primaryColor: '#4CAF50',
                primaryTextColor: '#333',
                primaryBorderColor: '#667eea',
                lineColor: '#667eea',
                secondaryColor: '#f8f9fa',
                tertiaryColor: '#e3f2fd'
            }}
        }});
    </script>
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
            <div class="meta-item">
                <strong>Materials</strong>
                <span>{len(ctx.material_def_rows)}</span>
            </div>
            <div class="meta-item">
                <strong>Properties</strong>
                <span>{len(ctx.material_property_rows)}</span>
            </div>
            <div class="meta-item">
                <strong>Process Inputs</strong>
                <span>{len(ctx.process_input_rows)}</span>
            </div>
            <div class="meta-item">
                <strong>Process Outputs</strong>
                <span>{len(ctx.process_output_rows)}</span>
            </div>
        </div>
    </div>

    <div class="nav-section">
        <h3>Quick Navigation</h3>
        <div class="nav-links">
            <a href="#header">Header & Formula (Unified Parameters)</a>
            <a href="#elements">Recipe Elements</a>
            <a href="#steps">Process Steps</a>
            <a href="#transitions">Transitions</a>
            <a href="#insights">Schema Insights</a>
            <a href="#database-diagram">Database Diagram</a>
        </div>
    </div>

    {structure_explanation}

    {html_table(ctx.header_rows, "Header & Formula (Unified Parameters)", "header")}
    {html_table(ctx.element_rows, "Recipe Elements Catalog (Hierarchical)", "elements")}
    {html_table(ctx.step_rows, "Process Steps (with Equipment Requirements)", "steps")}
    {html_table(ctx.trans_rows, "Process Transitions (with Path Hints)", "transitions")}
    {html_table(ctx.material_def_rows, "Material Definition Library", "materials")}
    {html_table(ctx.material_property_rows, "Material Properties Catalog", "properties")}
    {html_table(ctx.process_input_rows, "Process Inputs (Material Flows)", "inputs")}
    {html_table(ctx.process_output_rows, "Process Outputs (Material Flows)", "outputs")}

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
                <h4>Unified Parameter Management</h4>
                <p>All parameters (master and element-level) are stored in one table with scope indicators, enabling comprehensive parameter queries across hierarchy levels.</p>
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

    {generate_database_diagram(ctx)}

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
    parse_material_definitions(root, ctx)
    parse_master_recipe_hier(mr, ctx)

    # Write output files
    write_csv(os.path.join(args.outdir, "recipe_header_formula.csv"), ctx.header_rows)
    write_csv(os.path.join(args.outdir, "recipe_elements.csv"),          ctx.element_rows)
    write_csv(os.path.join(args.outdir, "recipe_element_parameters.csv"), ctx.element_param_rows)
    write_csv(os.path.join(args.outdir, "recipe_steps.csv"),             ctx.step_rows)
    write_csv(os.path.join(args.outdir, "recipe_transitions.csv"),       ctx.trans_rows)
    write_csv(os.path.join(args.outdir, "material_definitions.csv"),     ctx.material_def_rows)
    write_csv(os.path.join(args.outdir, "material_properties.csv"),      ctx.material_property_rows)
    write_csv(os.path.join(args.outdir, "process_inputs.csv"),           ctx.process_input_rows)
    write_csv(os.path.join(args.outdir, "process_outputs.csv"),          ctx.process_output_rows)
    write_html(os.path.join(args.outdir, "recipe_analysis.html"), ctx, args.example_name, os.path.basename(input_file))

    # Create a README for this example
    rid = next((r.get("MasterRecipe.ID","") for r in ctx.header_rows if r.get("Section")=="Header"), "(unknown)")
    desc = next((r.get("Description","") for r in ctx.header_rows if r.get("Section")=="Header"), "")
    readme_content = f"""# Example: {args.example_name}

## Overview
This example demonstrates the conversion of B2MML/BatchML MasterRecipe XML into structured database tables.

**Master Recipe ID:** {rid}
**Purpose:** {desc}
**Generated:** {os.path.basename(__file__)} on {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Files

### Input
- `input.xml` - Original B2MML/BatchML XML file

### Output Tables (CSV)
- `recipe_header_formula.csv` - **Unified parameters table** with master and element-level parameters ({len(ctx.header_rows)} rows)
- `recipe_elements.csv` - Hierarchical recipe elements catalog ({len(ctx.element_rows)} rows)
- `recipe_element_parameters.csv` - Legacy element parameters table (for compatibility) ({len(ctx.element_param_rows)} rows)
- `recipe_steps.csv` - Flattened steps with hierarchy information ({len(ctx.step_rows)} rows)
- `recipe_transitions.csv` - Process transitions with path hints ({len(ctx.trans_rows)} rows)
- `material_definitions.csv` - Material library with properties and storage ({len(ctx.material_def_rows)} rows)
- `material_properties.csv` - Detailed material properties catalog ({len(ctx.material_property_rows)} rows)
- `process_inputs.csv` - Process inputs with material flow tracking ({len(ctx.process_input_rows)} rows)
- `process_outputs.csv` - Process outputs with material flow tracking ({len(ctx.process_output_rows)} rows)

### Key Database Design Features

#### 1. Unified Parameters Schema
The `recipe_header_formula.csv` demonstrates a unified approach to parameter storage with:
- **Parameter.Scope**: Distinguishes "Master" vs "Element.Level1/2/3" parameters
- **Parameter.ElementPath**: Full hierarchy path for element-scoped parameters
- **Parameter.ElementID**: Direct reference to the owning RecipeElement
- **Complete traceability**: All parameters in one queryable table structure

#### 2. Material Definition Library
The material tables demonstrate proper normalization with:
- **MaterialDefinitions**: Central catalog of all materials with properties and storage requirements
- **MaterialProperties**: Detailed properties (physical, chemical, operational) for each material
- **MaterialReference**: Parameters reference materials by ID instead of embedding data
- **Process Flow Tracking**: Clear input/output material flows for each process step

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
    print(f"Output files: Header({len(ctx.header_rows)}) Elements({len(ctx.element_rows)}) ElementParams({len(ctx.element_param_rows)}) Steps({len(ctx.step_rows)}) Transitions({len(ctx.trans_rows)}) Materials({len(ctx.material_def_rows)}) Properties({len(ctx.material_property_rows)}) Inputs({len(ctx.process_input_rows)}) Outputs({len(ctx.process_output_rows)})")
    print(f"Example directory: {os.path.abspath(args.outdir)}")
    print("\nGenerated files:")
    for filename in ["input.json", "recipe_header_formula.csv", "recipe_elements.csv", "recipe_element_parameters.csv",
                     "recipe_steps.csv", "recipe_transitions.csv", "material_definitions.csv", "material_properties.csv",
                     "process_inputs.csv", "process_outputs.csv", "recipe_analysis.html", "README.md"]:
        filepath = os.path.join(args.outdir, filename)
        if os.path.exists(filepath):
            print(f"  - {filename}")
    print(f"\nTo view results:")
    print(f"  HTML Report: open {os.path.join(os.path.relpath(args.outdir), 'recipe_analysis.html')}")
    print(f"  Example folder: cd {os.path.relpath(args.outdir)}")

if __name__ == "__main__":
    main()
