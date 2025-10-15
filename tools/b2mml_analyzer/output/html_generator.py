"""HTML report generation for B2MML analysis results."""

import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any

# For now, import legacy functions for compatibility
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))

try:
    from b2mml_recipe_to_tables_nested import (
        write_html as legacy_write_html,
        get_plain_english_explanation,
        html_table,
        Ctx
    )
    LEGACY_FUNCTIONS_AVAILABLE = True
except ImportError:
    LEGACY_FUNCTIONS_AVAILABLE = False

from ..core.models import AnalysisResult, DatabaseSchema
from .diagram_generator import DiagramGenerator

try:
    from .template_engine import TemplateEngine, TemplateManager
    TEMPLATE_ENGINE_AVAILABLE = True
except ImportError:
    TEMPLATE_ENGINE_AVAILABLE = False
    TemplateEngine = None
    TemplateManager = None


class HTMLGenerator:
    """Generates HTML reports from B2MML analysis results."""

    def __init__(self, output_dir: str, use_templates: bool = True):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.use_templates = use_templates and TEMPLATE_ENGINE_AVAILABLE

        # Initialize template manager if available
        if self.use_templates:
            try:
                self.template_manager = TemplateManager()
            except Exception as e:
                print(f"Warning: Could not initialize template engine: {e}")
                print("Falling back to legacy HTML generation.")
                self.use_templates = False

    def generate_report(self, result: AnalysisResult, xml_filename: str = "input.xml") -> Path:
        """Generate complete HTML report."""
        if self.use_templates:
            return self._generate_template_report(result, xml_filename)
        elif LEGACY_FUNCTIONS_AVAILABLE:
            return self._generate_legacy_report(result, xml_filename)
        else:
            return self._generate_modular_report(result, xml_filename)

    def _generate_template_report(self, result: AnalysisResult, xml_filename: str) -> Path:
        """Generate report using Jinja2 templates."""
        try:
            html_content = self.template_manager.render_report(
                result=result,
                xml_filename=xml_filename,
                theme="default"
            )

            html_path = self.output_dir / "recipe_analysis.html"
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(html_content)

            return html_path

        except Exception as e:
            print(f"Warning: Template generation failed: {e}")
            # Fallback to legacy generation
            if LEGACY_FUNCTIONS_AVAILABLE:
                return self._generate_legacy_report(result, xml_filename)
            else:
                return self._generate_modular_report(result, xml_filename)

    def _generate_legacy_report(self, result: AnalysisResult, xml_filename: str) -> Path:
        """Generate report using legacy HTML generation function."""
        # Create legacy Ctx object
        ctx = Ctx()
        ctx.header_rows = result.recipe_data.header_rows
        ctx.element_rows = result.recipe_data.element_rows
        ctx.element_param_rows = result.recipe_data.element_param_rows
        ctx.step_rows = result.recipe_data.step_rows
        ctx.trans_rows = result.recipe_data.trans_rows
        ctx.material_def_rows = result.recipe_data.material_def_rows
        ctx.material_property_rows = result.recipe_data.material_property_rows
        ctx.process_input_rows = result.recipe_data.process_input_rows
        ctx.process_output_rows = result.recipe_data.process_output_rows

        html_path = self.output_dir / "recipe_analysis.html"
        legacy_write_html(str(html_path), ctx, result.example_name, xml_filename)
        return html_path

    def _generate_modular_report(self, result: AnalysisResult, xml_filename: str) -> Path:
        """Generate report using modular HTML generation (future implementation)."""
        # This will be the future modular implementation
        # For now, create a minimal HTML report
        html_path = self.output_dir / "recipe_analysis.html"

        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>B2MML Recipe Analysis: {result.master_recipe_id}</title>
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
        .meta-info {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 30px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .table-section {{
            background: white;
            margin-bottom: 30px;
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>B2MML Recipe Analysis</h1>
        <p class="subtitle">{result.example_name} - {result.master_recipe_id}</p>
    </div>

    <div class="meta-info">
        <h2>Analysis Summary</h2>
        <p>Generated: {result.generation_timestamp}</p>
        <p>Active Tables: {len(result.database_schema.active_tables)}</p>
        <p>Total Rows: {sum(table.row_count for table in result.database_schema.active_tables.values())}</p>
    </div>

    <div class="table-section">
        <h2>Database Schema</h2>
        <p>This is a simplified HTML report. Legacy functions not available for full report generation.</p>

        <h3>Active Tables:</h3>
        <ul>
"""

        for table_name, table_data in result.database_schema.active_tables.items():
            html_content += f"            <li><strong>{table_data.display_name}</strong> - {table_data.row_count} rows</li>\n"

        html_content += """        </ul>
    </div>
</body>
</html>"""

        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return html_path


class HTMLReportGenerator:
    """Main HTML report generator with template support."""

    def __init__(self, template_dir: str = None):
        self.template_dir = Path(template_dir) if template_dir else None
        self.use_legacy = LEGACY_FUNCTIONS_AVAILABLE

    def generate_analysis_report(self, result: AnalysisResult,
                               output_path: str,
                               xml_filename: str = "input.xml") -> str:
        """Generate complete HTML analysis report."""
        generator = HTMLGenerator(str(Path(output_path).parent))
        report_path = generator.generate_report(result, xml_filename)
        return str(report_path)

    def generate_table_html(self, rows: List[Dict[str, str]],
                          title: str,
                          table_id: str) -> str:
        """Generate HTML table from data rows."""
        if LEGACY_FUNCTIONS_AVAILABLE and html_table:
            return html_table(rows, title, table_id)
        else:
            # Fallback simple HTML table generation
            if not rows:
                return f'<div class="no-data">No {title} data available</div>'

            html = f'<div id="{table_id}"><h3>{title}</h3><table class="data-table">'

            # Header
            if rows:
                html += '<thead><tr>'
                for col in rows[0].keys():
                    html += f'<th>{col}</th>'
                html += '</tr></thead>'

                # Body
                html += '<tbody>'
                for i, row in enumerate(rows):
                    css_class = 'even' if i % 2 == 0 else 'odd'
                    html += f'<tr class="{css_class}">'
                    for col in rows[0].keys():
                        html += f'<td>{row.get(col, "")}</td>'
                    html += '</tr>'
                html += '</tbody>'

            html += '</table></div>'
            return html