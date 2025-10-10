# B2MML Workflow Database Schema Development

This project demonstrates mapping B2MML/BatchML process data into well-structured database schemas. It serves as an educational tool for database teams to understand how hierarchical manufacturing process data can be flattened and organized for relational database storage.

## Project Structure

```
b2mml_workflow/
├── examples/                                    # Generated examples with XML input and CSV/HTML output
│   ├── 01_basic_coffee_simple/                 # Level 1: Minimal complexity - linear process flow
│   ├── 02_intermediate_cake_hierarchical/      # Level 2: Moderate complexity - nested recipe elements
│   ├── 03_advanced_pharmaceutical_complex/     # Level 3: High complexity - deep hierarchical BatchML
│   └── [future examples...]
├── tools/              # Python scripts for data transformation
│   └── b2mml_recipe_to_tables_nested.py  # Main conversion tool
├── schemas/            # Database schema definitions and mappings
├── reference/          # B2MML reference materials
│   └── b2mml/          # Official B2MML-BatchML repository
└── README.md           # This file
```

## Complexity Rating System

Examples are organized by complexity level to support progressive learning:

### Level 1: Basic (01_basic_*)
- **Audience**: Database beginners, initial concept introduction
- **Structure**: Linear process flow, no nested elements
- **Data Volume**: Minimal (1-10 elements, 3-5 steps)
- **Concepts**: Basic recipe structure, simple parameter mapping
- **Example**: `01_basic_coffee_simple` - Simple 4-step coffee making process

### Level 2: Intermediate (02_intermediate_*)
- **Audience**: Database developers with basic B2MML knowledge
- **Structure**: Hierarchical with 1-2 levels of nesting
- **Data Volume**: Moderate (5-20 elements, 10-20 steps)
- **Concepts**: Recipe element hierarchies, equipment requirements, nested workflows
- **Example**: `02_intermediate_cake_hierarchical` - Cake recipe with mixing and baking phases

### Level 3: Advanced (03_advanced_*)
- **Audience**: Experienced database architects and B2MML specialists
- **Structure**: Deep hierarchical nesting (3+ levels), complex relationships
- **Data Volume**: High (50+ elements, 50+ steps, complex transitions)
- **Concepts**: Deep recursion, complex equipment allocation, real-world manufacturing
- **Example**: `03_advanced_pharmaceutical_complex` - Real BatchML pharmaceutical recipe

## Getting Started

### Prerequisites
- Python 3.6+
- Git (for cloning B2MML reference)

### Basic Usage

1. **Create a new example from B2MML files:**
   ```bash
   cd tools
   # From XML (original format)
   python3 b2mml_recipe_to_tables_nested.py --xml path/to/your/recipe.xml --example-name my_example

   # From JSON (recommended - more readable)
   python3 b2mml_recipe_to_tables_nested.py --input path/to/your/recipe.json --example-name my_example
   ```

2. **Convert XML to JSON format:**
   ```bash
   cd tools
   # Generate readable JSON version
   python3 xml_to_json_converter.py path/to/recipe.xml --output recipe.json
   ```

3. **View the examples:**
   ```bash
   cd examples/01_basic_coffee_simple
   ls -la  # Shows all generated files including input.json
   ```

### Generated Files per Example

Each example folder contains:
- **`input.xml`** - Original B2MML/BatchML XML file
- **`input.json`** - JSON version (more human-readable)
- **`recipe_header_formula.csv`** - Recipe metadata and formula parameters
- **`recipe_elements.csv`** - Hierarchical recipe elements (flattened)
- **`recipe_steps.csv`** - Process steps with equipment requirements
- **`recipe_transitions.csv`** - Process flow transitions
- **`recipe_tables.md`** - Combined markdown view of all tables
- **`README.md`** - Example-specific documentation

## Key Database Schema Concepts Illustrated

### 1. Hierarchical Data Flattening
- Nested B2MML RecipeElements are flattened into rows with path/level information
- Parent-child relationships maintained through `recipe_path` and `parent_path` columns

### 2. Process Flow Mapping
- Steps and transitions mapped to show process flow
- Equipment requirements linked to specific process steps
- Transition relationships preserved with path hints

### 3. Parameter Management
- Formula parameters extracted with types and units
- Structured approach to handling process variables
- Clear separation of materials vs. process parameters

### 4. Equipment Resource Mapping
- Equipment requirements associated with specific process steps
- Enables resource planning and scheduling analysis
- Shows equipment utilization patterns

## Tools

### b2mml_recipe_to_tables_nested.py

Main conversion tool that transforms hierarchical B2MML MasterRecipe files (XML or JSON) into relational database tables.

**Features:**
- Handles nested RecipeElements recursively
- Maintains hierarchical relationships in flattened structure
- Extracts equipment requirements and process parameters
- Generates both CSV and markdown output
- Auto-organizes examples in structured folders

**Usage:**
```bash
# XML input (legacy)
python3 b2mml_recipe_to_tables_nested.py --xml input.xml [--example-name name] [--outdir path]

# JSON input (recommended)
python3 b2mml_recipe_to_tables_nested.py --input input.json [--example-name name] [--outdir path]
```

### xml_to_json_converter.py

Utility to convert B2MML XML files to more readable JSON format.

**Usage:**
```bash
python3 xml_to_json_converter.py input.xml --output output.json
```

## Why JSON Format is Recommended

For database team education, **JSON format offers significant advantages** over XML:

### Readability Comparison
```xml
<!-- XML (verbose) -->
<Step>
  <ID>HEAT_WATER</ID>
  <Name>Heat Water</Name>
  <EquipmentRequirement>
    <EquipmentID>KETTLE_001</EquipmentID>
  </EquipmentRequirement>
</Step>
```

```json
// JSON (concise)
{
  "ID": "HEAT_WATER",
  "Name": "Heat Water",
  "EquipmentRequirement": "KETTLE_001"
}
```

### Key Benefits
- **70% less verbose** than XML
- **Familiar syntax** to most developers
- **Better diff tools** for version comparison
- **Easier debugging** and troubleshooting
- **Complete data preservation** (lossless conversion)
- **Native support** in most development tools

### Full Equivalence
Our JSON format maintains **100% data equivalence** with the original XML - you can convert back and forth without any information loss, making it perfect for both learning and production use.

## Educational Value

This project helps database teams understand:
- **Hierarchical to Relational Mapping**: How nested manufacturing process data translates to flat database tables
- **Relationship Preservation**: Techniques for maintaining parent-child relationships in SQL
- **Process Flow Modeling**: Database structures for representing process workflows
- **Equipment Resource Management**: Linking equipment to specific process steps
- **Parameter Management**: Structured storage of process variables and formulas

## B2MML Reference

The `reference/b2mml/` directory contains the official MESA International B2MML-BatchML repository, providing:
- XML Schema definitions (XSD files)
- Documentation on ISA-95 and ISA-88 standards
- Reference implementations and examples

## Contributing

When adding new examples:
1. Place XML files in a descriptive folder under `examples/`
2. Use the conversion tool to generate all output files
3. Ensure each example has educational value for database design
4. Document any special schema considerations in the example README

## Standards Compliance

This project implements parsing for:
- **B2MML**: Business to Manufacturing Markup Language (XML implementation of ISA-95)
- **BatchML**: Batch Markup Language (XML implementation of ISA-88)
- **ISA-95**: Enterprise-Control System Integration standards
- **ISA-88**: Batch Control standards

## License

This project uses B2MML royalty-free, with credit given to MESA International as required.