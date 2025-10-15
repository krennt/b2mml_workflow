#!/usr/bin/env python3
"""
B2MML Recipe Analyzer - Modular Version

Command-line interface for the refactored B2MML analysis tool.
"""

import argparse
import sys
import os
from pathlib import Path

# Add the package to the path
sys.path.insert(0, str(Path(__file__).parent))

from b2mml_analyzer import RecipeAnalyzer


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Analyze B2MML/BatchML recipe files and generate database schema documentation."
    )

    # Input arguments
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument("--input", help="Path to B2MML recipe file (XML or JSON)")
    input_group.add_argument("--xml", help="Path to B2MML XML file (legacy parameter)")

    # Output arguments
    parser.add_argument("--example-name", help="Name for the example (auto-generated if not provided)")
    parser.add_argument("--outdir", help="Output directory (defaults to ../examples/{example_name})")

    # Parse arguments
    args = parser.parse_args()

    # Handle both parameter styles
    input_file = args.input or args.xml

    if not os.path.isfile(input_file):
        print(f"ERROR: Input file not found: {input_file}", file=sys.stderr)
        sys.exit(1)

    try:
        # Create analyzer
        analyzer = RecipeAnalyzer()

        # Analyze the file
        print(f"Analyzing B2MML recipe: {input_file}")
        result = analyzer.analyze_file(
            file_path=input_file,
            example_name=args.example_name,
            output_dir=args.outdir
        )

        # Generate outputs
        print("Generating outputs...")
        result = analyzer.generate_outputs(result)

        # Print summary
        table_counts = result.table_counts
        print(f"Generated example: {result.example_name}")
        print(f"Master Recipe ID: {result.master_recipe_id}")
        print(f"Output files: Header({table_counts['header']}) Elements({table_counts['elements']}) "
              f"ElementParams({table_counts['element_params']}) Steps({table_counts['steps']}) "
              f"Transitions({table_counts['transitions']}) Materials({table_counts['materials']}) "
              f"Properties({table_counts['properties']}) Inputs({table_counts['inputs']}) "
              f"Outputs({table_counts['outputs']})")
        print(f"Example directory: {os.path.abspath(result.output_directory)}")

        # List generated files
        output_files = [
            "input.json", "recipe_header_formula.csv", "recipe_elements.csv",
            "recipe_element_parameters.csv", "recipe_steps.csv", "recipe_transitions.csv",
            "material_definitions.csv", "material_properties.csv", "process_inputs.csv",
            "process_outputs.csv", "recipe_analysis.html", "README.md"
        ]

        print("\nGenerated files:")
        for filename in output_files:
            file_path = Path(result.output_directory) / filename
            if file_path.exists():
                print(f"  - {filename}")

        print(f"\nTo view results:")
        print(f"  HTML Report: open {result.output_directory}/recipe_analysis.html")
        print(f"  Example folder: cd {result.output_directory}")

    except Exception as e:
        print(f"ERROR: Analysis failed: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()