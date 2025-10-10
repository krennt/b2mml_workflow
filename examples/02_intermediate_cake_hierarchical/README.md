# Example: demo_recipe

## Overview
This example demonstrates the conversion of B2MML/BatchML MasterRecipe XML into structured database tables.

**Master Recipe ID:** DEMO_CAKE_001
**Generated:** b2mml_recipe_to_tables_nested.py on 2025-10-09 20:31:22

## Files

### Input
- `input.xml` - Original B2MML/BatchML XML file

### Output Tables (CSV)
- `recipe_header_formula.csv` - Recipe header information and formula parameters (5 rows)
- `recipe_elements.csv` - Hierarchical recipe elements catalog (6 rows)
- `recipe_steps.csv` - Flattened steps with hierarchy information (13 rows)
- `recipe_transitions.csv` - Process transitions with path hints (7 rows)

### Documentation
- `recipe_analysis.html` - Interactive HTML report with all tables and schema insights
- `README.md` - This file

## Usage
This example was generated using:
```bash
cd tools
python b2mml_recipe_to_tables_nested.py --xml path/to/input.xml --example-name demo_recipe
```

## Database Schema Insights
- Demonstrates hierarchical recipe structure flattening
- Shows parent-child relationships through path columns
- Illustrates equipment requirements mapping
- Provides transition flow analysis
