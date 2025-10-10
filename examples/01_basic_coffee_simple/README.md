# Example: 01_basic_coffee_simple

## Overview
This example demonstrates the conversion of B2MML/BatchML MasterRecipe XML into structured database tables.

**Master Recipe ID:** COFFEE_BASIC_001
**Generated:** b2mml_recipe_to_tables_nested.py on 2025-10-09 20:54:09

## Files

### Input
- `input.xml` - Original B2MML/BatchML XML file

### Output Tables (CSV)
- `recipe_header_formula.csv` - Recipe header information and formula parameters (4 rows)
- `recipe_elements.csv` - Hierarchical recipe elements catalog (1 rows)
- `recipe_steps.csv` - Flattened steps with hierarchy information (4 rows)
- `recipe_transitions.csv` - Process transitions with path hints (3 rows)

### Documentation
- `recipe_analysis.html` - Interactive HTML report with all tables and schema insights
- `README.md` - This file

## Usage
This example was generated using:
```bash
cd tools
python b2mml_recipe_to_tables_nested.py --xml path/to/input.xml --example-name 01_basic_coffee_simple
```

## Database Schema Insights
- Demonstrates hierarchical recipe structure flattening
- Shows parent-child relationships through path columns
- Illustrates equipment requirements mapping
- Provides transition flow analysis
