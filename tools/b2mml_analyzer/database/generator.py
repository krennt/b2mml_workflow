"""CSV and database output generation."""

import csv
from pathlib import Path
from typing import Dict, List, Any

from ..core.models import DatabaseSchema, TableData


class CSVGenerator:
    """Generates CSV files from database schema and table data."""

    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def write_csv_files(self, database_schema: DatabaseSchema) -> List[Path]:
        """Write CSV files for all tables in the schema."""
        written_files = []

        for table_name, table_data in database_schema.tables.items():
            if table_data.has_data:
                csv_path = self.output_dir / f"{table_name}.csv"
                self._write_table_csv(table_data, csv_path)
                written_files.append(csv_path)

        return written_files

    def _write_table_csv(self, table_data: TableData, file_path: Path) -> None:
        """Write a single table's data to CSV file."""
        if not table_data.rows:
            return

        with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=table_data.columns)
            writer.writeheader()

            for row in table_data.rows:
                # Ensure all columns are present in each row
                cleaned_row = {}
                for col in table_data.columns:
                    cleaned_row[col] = row.get(col, '')
                writer.writerow(cleaned_row)

    def generate_readme(self, database_schema: DatabaseSchema,
                       master_recipe_id: str, example_name: str) -> Path:
        """Generate README.md file with table information."""
        readme_path = self.output_dir / "README.md"

        with open(readme_path, 'w', encoding='utf-8') as f:
            f.write(f"# {example_name}\n\n")
            f.write(f"**Recipe ID**: {master_recipe_id}\n\n")
            f.write("## Tables Generated\n\n")

            active_tables = database_schema.active_tables
            if active_tables:
                for table_name, table_data in active_tables.items():
                    f.write(f"### {table_data.display_name}\n")
                    f.write(f"- **File**: `{table_name}.csv`\n")
                    f.write(f"- **Rows**: {table_data.row_count:,}\n")
                    f.write(f"- **Columns**: {table_data.column_count}\n")

                    if table_data.primary_keys:
                        f.write(f"- **Primary Keys**: {', '.join(table_data.primary_keys)}\n")
                    if table_data.foreign_keys:
                        f.write(f"- **Foreign Keys**: {', '.join(table_data.foreign_keys)}\n")

                    f.write("\n")
            else:
                f.write("No tables with data were generated.\n\n")

            f.write("## Data Structure Overview\n\n")
            f.write("This dataset represents a B2MML (Batch Markup Language) recipe ")
            f.write("parsed into relational tables for analysis. Each table captures ")
            f.write("different aspects of the manufacturing recipe:\n\n")

            table_descriptions = {
                "recipe_header_formula": "Master recipe parameters and formula definitions",
                "recipe_elements": "Hierarchical recipe elements catalog",
                "recipe_element_parameters": "Parameters associated with specific elements",
                "recipe_steps": "Process steps with equipment and hierarchy",
                "recipe_transitions": "Process flow transitions between steps",
                "material_definitions": "Material library with properties and storage",
                "material_properties": "Detailed material property specifications",
                "process_inputs": "Materials consumed by process steps",
                "process_outputs": "Materials produced by process steps"
            }

            for table_name in active_tables:
                if table_name in table_descriptions:
                    f.write(f"- **{active_tables[table_name].display_name}**: ")
                    f.write(f"{table_descriptions[table_name]}\n")

        return readme_path


class DatabaseExporter:
    """Exports database schemas to various formats."""

    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.csv_generator = CSVGenerator(output_dir)

    def export_schema(self, database_schema: DatabaseSchema,
                     master_recipe_id: str, example_name: str) -> Dict[str, Any]:
        """Export complete database schema to files."""
        results = {
            'csv_files': [],
            'readme_file': None,
            'table_count': len(database_schema.active_tables),
            'total_rows': sum(table.row_count for table in database_schema.active_tables.values())
        }

        # Generate CSV files
        csv_files = self.csv_generator.write_csv_files(database_schema)
        results['csv_files'] = [str(f) for f in csv_files]

        # Generate README
        readme_file = self.csv_generator.generate_readme(
            database_schema, master_recipe_id, example_name
        )
        results['readme_file'] = str(readme_file)

        return results