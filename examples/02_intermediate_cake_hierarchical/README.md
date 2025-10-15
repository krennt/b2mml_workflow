# Example: 02_intermediate_cake_hierarchical

## Overview
This example demonstrates the conversion of B2MML/BatchML MasterRecipe XML into structured database tables.

**Master Recipe ID:** DEMO_CAKE_001
**Purpose:** Intermediate Cake Recipe with 2-Level Hierarchy
**Generated:** b2mml_recipe_to_tables_nested.py on 2025-10-13 19:15:59

## Files

### Input
- `input.xml` - Original B2MML/BatchML XML file

### Output Tables (CSV)
- `recipe_header_formula.csv` - **Unified parameters table** with master and element-level parameters (5 rows)
- `recipe_elements.csv` - Hierarchical recipe elements catalog (6 rows)
- `recipe_element_parameters.csv` - Legacy element parameters table (for compatibility) (0 rows)
- `recipe_steps.csv` - Flattened steps with hierarchy information (13 rows)
- `recipe_transitions.csv` - Process transitions with path hints (7 rows)
- `material_definitions.csv` - Material library with properties and storage (0 rows)
- `material_properties.csv` - Detailed material properties catalog (0 rows)
- `process_inputs.csv` - Process inputs with material flow tracking (0 rows)
- `process_outputs.csv` - Process outputs with material flow tracking (0 rows)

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
python b2mml_recipe_to_tables_nested.py --xml path/to/input.xml --example-name 02_intermediate_cake_hierarchical
```

## Database Schema Insights
- Demonstrates hierarchical recipe structure flattening
- Shows parent-child relationships through path columns
- Illustrates equipment requirements mapping
- Provides transition flow analysis
