"""Core business logic for analyzing B2MML recipe data."""

import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

# Import the original analysis functions temporarily
# We'll refactor these incrementally
sys.path.append(str(Path(__file__).parent.parent.parent))

try:
    from b2mml_recipe_to_tables_nested import (
        Ctx, parse_header_and_formula, parse_material_definitions,
        parse_master_recipe_hier, write_csv, write_html
    )
    LEGACY_FUNCTIONS_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Could not import legacy functions: {e}")
    LEGACY_FUNCTIONS_AVAILABLE = False

from .models import RecipeData, AnalysisResult, DatabaseSchema
from .parser import XMLParser
from ..database.schema import TableSchemaManager
from ..database.generator import DatabaseExporter
from ..output.html_generator import HTMLGenerator


class RecipeAnalyzer:
    """Main analyzer for B2MML recipe files."""

    def __init__(self):
        self.parser = XMLParser()
        self.schema_manager = TableSchemaManager()
        self.use_legacy_mode = False  # Toggle for gradual migration - using modular system!

    def analyze_file(self, file_path: str, example_name: Optional[str] = None,
                     output_dir: Optional[str] = None) -> AnalysisResult:
        """Analyze a B2MML recipe file and return complete results."""

        # Parse the input file
        recipe_data = self.parser.parse_file(file_path)

        # Set example name if not provided
        if example_name:
            recipe_data.example_name = example_name

        # Set up output directory
        if not output_dir:
            script_dir = Path(__file__).parent.parent.parent.parent
            project_root = script_dir.parent
            output_dir = str(project_root / "examples" / recipe_data.example_name)

        os.makedirs(output_dir, exist_ok=True)

        # Use original analysis logic temporarily
        # TODO: Refactor this to use the new modular structure
        result = self._analyze_with_legacy_code(recipe_data, output_dir)

        return result

    def _analyze_with_legacy_code(self, recipe_data: RecipeData, output_dir: str) -> AnalysisResult:
        """Temporary method using original analysis code."""

        # Create legacy Ctx object
        if not LEGACY_FUNCTIONS_AVAILABLE:
            print("Legacy functions not available, creating empty result")
            database_schema = DatabaseSchema(tables={})
            return AnalysisResult(
                recipe_data=recipe_data,
                database_schema=database_schema,
                example_name=recipe_data.example_name,
                output_directory=output_dir,
                generation_timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            )

        ctx = Ctx()

        # Run original analysis functions
        mr = recipe_data.master_recipe_element
        root = recipe_data.root_element

        if mr and root:
            try:
                parse_header_and_formula(mr, ctx)
                parse_material_definitions(root, ctx)
                parse_master_recipe_hier(mr, ctx)
            except Exception as e:
                # If legacy functions fail, create empty data
                print(f"Warning: Analysis failed with legacy code: {e}")

        # Update recipe_data with parsed results
        recipe_data.header_rows = ctx.header_rows
        recipe_data.element_rows = ctx.element_rows
        recipe_data.element_param_rows = ctx.element_param_rows
        recipe_data.step_rows = ctx.step_rows
        recipe_data.trans_rows = ctx.trans_rows
        recipe_data.material_def_rows = ctx.material_def_rows
        recipe_data.material_property_rows = ctx.material_property_rows
        recipe_data.process_input_rows = ctx.process_input_rows
        recipe_data.process_output_rows = ctx.process_output_rows

        # Create database schema using the schema manager
        database_schema = self.schema_manager.generate_database_schema(recipe_data)

        # Create analysis result
        result = AnalysisResult(
            recipe_data=recipe_data,
            database_schema=database_schema,
            example_name=recipe_data.example_name,
            output_directory=output_dir,
            generation_timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        )

        return result

    def generate_outputs(self, result: AnalysisResult) -> AnalysisResult:
        """Generate all output files (CSV, HTML, etc.)."""

        if self.use_legacy_mode and LEGACY_FUNCTIONS_AVAILABLE:
            return self._generate_outputs_legacy(result)
        else:
            return self._generate_outputs_modular(result)

    def _generate_outputs_modular(self, result: AnalysisResult) -> AnalysisResult:
        """Generate outputs using the new modular system."""
        try:
            # Use the new database exporter
            exporter = DatabaseExporter(result.output_directory)
            export_results = exporter.export_schema(
                result.database_schema,
                result.master_recipe_id,
                result.example_name
            )

            # Generate HTML report using new HTML generator
            html_generator = HTMLGenerator(result.output_directory)
            html_generator.generate_report(result, "input.xml")

            print(f"Generated {export_results['table_count']} tables with {export_results['total_rows']} total rows")

        except Exception as e:
            print(f"Warning: Modular output generation failed: {e}")
            # Fallback to legacy mode
            if LEGACY_FUNCTIONS_AVAILABLE:
                return self._generate_outputs_legacy(result)

        return result

    def _generate_outputs_legacy(self, result: AnalysisResult) -> AnalysisResult:
        """Generate outputs using legacy functions (for compatibility)."""
        if not LEGACY_FUNCTIONS_AVAILABLE:
            print("Legacy functions not available, skipping output generation")
            return result

        try:
            ctx = self._create_legacy_ctx(result.recipe_data)

            # Generate CSV files
            self._write_csv_files(result.output_directory, ctx)

            # Generate README
            self._write_readme(result.output_directory, result.example_name, ctx)

            # Generate HTML report using HTML generator
            html_generator = HTMLGenerator(result.output_directory)
            html_generator.generate_report(result, "input.xml")

        except Exception as e:
            print(f"Warning: Legacy output generation failed: {e}")

        return result

    def _create_legacy_ctx(self, recipe_data: RecipeData):
        """Create a legacy Ctx object from RecipeData."""
        ctx = Ctx()
        ctx.header_rows = recipe_data.header_rows
        ctx.element_rows = recipe_data.element_rows
        ctx.element_param_rows = recipe_data.element_param_rows
        ctx.step_rows = recipe_data.step_rows
        ctx.trans_rows = recipe_data.trans_rows
        ctx.material_def_rows = recipe_data.material_def_rows
        ctx.material_property_rows = recipe_data.material_property_rows
        ctx.process_input_rows = recipe_data.process_input_rows
        ctx.process_output_rows = recipe_data.process_output_rows
        return ctx

    def _write_csv_files(self, output_dir: str, ctx) -> None:
        """Write all CSV files using the original write_csv function."""
        write_csv(os.path.join(output_dir, "recipe_header_formula.csv"), ctx.header_rows)
        write_csv(os.path.join(output_dir, "recipe_elements.csv"), ctx.element_rows)
        write_csv(os.path.join(output_dir, "recipe_element_parameters.csv"), ctx.element_param_rows)
        write_csv(os.path.join(output_dir, "recipe_steps.csv"), ctx.step_rows)
        write_csv(os.path.join(output_dir, "recipe_transitions.csv"), ctx.trans_rows)
        write_csv(os.path.join(output_dir, "material_definitions.csv"), ctx.material_def_rows)
        write_csv(os.path.join(output_dir, "material_properties.csv"), ctx.material_property_rows)
        write_csv(os.path.join(output_dir, "process_inputs.csv"), ctx.process_input_rows)
        write_csv(os.path.join(output_dir, "process_outputs.csv"), ctx.process_output_rows)

    def _write_readme(self, output_dir: str, example_name: str, ctx) -> None:
        """Generate README file for the example."""
        rid = next((r.get("MasterRecipe.ID","") for r in ctx.header_rows if r.get("Section")=="Header"), "(unknown)")
        desc = next((r.get("Description","") for r in ctx.header_rows if r.get("Section")=="Header"), "")

        readme_content = f"""# Example: {example_name}

## Overview
This example demonstrates the conversion of B2MML/BatchML MasterRecipe XML into structured database tables.

**Master Recipe ID:** {rid}
**Purpose:** {desc}
**Generated:** b2mml_recipe_to_tables_nested.py on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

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

### Documentation
- `recipe_analysis.html` - Interactive HTML report with all tables and schema insights
- `README.md` - This file
"""

        readme_path = os.path.join(output_dir, "README.md")
        with open(readme_path, 'w', encoding='utf-8') as f:
            f.write(readme_content)