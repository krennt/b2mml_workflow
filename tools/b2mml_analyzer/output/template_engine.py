"""Jinja2-based template engine for HTML report generation."""

import os
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime

try:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    JINJA2_AVAILABLE = True
except ImportError:
    JINJA2_AVAILABLE = False
    Environment = None
    FileSystemLoader = None

from ..core.models import AnalysisResult, DatabaseSchema, TableData


class TemplateEngine:
    """Jinja2-based template engine for generating HTML reports."""

    def __init__(self, template_dir: Optional[str] = None):
        if not JINJA2_AVAILABLE:
            raise ImportError("Jinja2 is required for template engine. Install with: pip install Jinja2>=3.1.0")

        # Set template directory
        if template_dir:
            self.template_dir = Path(template_dir)
        else:
            # Default to templates directory relative to this file
            self.template_dir = Path(__file__).parent.parent / "templates"

        # Initialize Jinja2 environment
        self.env = Environment(
            loader=FileSystemLoader(str(self.template_dir)),
            autoescape=select_autoescape(['html', 'xml']),
            trim_blocks=True,
            lstrip_blocks=True
        )

        # Register custom filters
        self._register_custom_filters()

    def _register_custom_filters(self):
        """Register custom Jinja2 filters."""

        def format_count(value):
            """Format count with commas."""
            try:
                return f"{int(value):,}"
            except (ValueError, TypeError):
                return str(value)

        def table_entity_name(table_name):
            """Convert table name to entity name."""
            parts = table_name.split('_')
            return ''.join(word.capitalize() for word in parts)

        def truncate_smart(value, length=50, suffix='...'):
            """Smart truncation that tries to break at word boundaries."""
            if len(str(value)) <= length:
                return str(value)

            truncated = str(value)[:length]
            last_space = truncated.rfind(' ')

            if last_space > length * 0.7:  # If we find a space in the last 30%
                return truncated[:last_space] + suffix
            else:
                return truncated + suffix

        # Register the filters
        self.env.filters['format_count'] = format_count
        self.env.filters['table_entity_name'] = table_entity_name
        self.env.filters['truncate_smart'] = truncate_smart

    def render_template(self, template_name: str, context: Dict[str, Any]) -> str:
        """Render a template with the given context."""
        template = self.env.get_template(template_name)
        return template.render(**context)

    def render_analysis_report(self, result: AnalysisResult,
                              xml_filename: str = "input.xml",
                              template_name: str = "reports/analysis_report.html") -> str:
        """Render the main analysis report using templates."""

        # Prepare template context
        context = self._prepare_analysis_context(result, xml_filename)

        # Render template
        return self.render_template(template_name, context)

    def _prepare_analysis_context(self, result: AnalysisResult, xml_filename: str) -> Dict[str, Any]:
        """Prepare context data for analysis report template."""

        # Calculate total rows across all active tables
        total_rows = sum(table.row_count for table in result.database_schema.active_tables.values())

        # Generate structure explanation (simplified for now)
        structure_explanation = self._generate_structure_explanation(result)

        # Generate diagram HTML
        diagram_html = self._generate_diagram_html(result.database_schema)

        # Generate schema insights
        schema_insights = self._generate_schema_insights(result.database_schema)

        context = {
            'example_name': result.example_name,
            'recipe_id': result.master_recipe_id,
            'generation_timestamp': result.generation_timestamp,
            'xml_filename': xml_filename,
            'active_tables': result.database_schema.active_tables,
            'total_rows': total_rows,
            'structure_explanation': structure_explanation,
            'diagram_html': diagram_html,
            'schema_insights': schema_insights,
            'table_counts': result.table_counts
        }

        return context

    def _generate_structure_explanation(self, result: AnalysisResult) -> Optional[str]:
        """Generate structure explanation HTML."""
        # For now, return None - could integrate with legacy function later
        return None

    def _generate_diagram_html(self, database_schema: DatabaseSchema) -> Optional[str]:
        """Generate database diagram HTML."""
        try:
            from .diagram_generator import DiagramGenerator
            diagram_generator = DiagramGenerator()
            return diagram_generator.generate_erd_diagram(database_schema)
        except ImportError:
            return None

    def _generate_schema_insights(self, database_schema: DatabaseSchema) -> List[Dict[str, str]]:
        """Generate schema insights for display."""
        insights = []

        active_tables = database_schema.active_tables

        if active_tables:
            # Table count insight
            insights.append({
                'title': 'Database Tables',
                'description': f'{len(active_tables)} normalized tables generated from B2MML recipe data.'
            })

            # Row count insight
            total_rows = sum(table.row_count for table in active_tables.values())
            insights.append({
                'title': 'Total Data Points',
                'description': f'{total_rows:,} rows of structured data extracted and normalized.'
            })

            # Relationship insight
            if database_schema.relationships:
                insights.append({
                    'title': 'Data Relationships',
                    'description': f'{len(database_schema.relationships)} foreign key relationships maintain data integrity.'
                })

            # Hierarchy insight
            if 'recipe_elements' in active_tables:
                max_level = 0
                for row in active_tables['recipe_elements'].rows:
                    level = int(row.get('level', 0))
                    max_level = max(max_level, level)

                if max_level > 0:
                    insights.append({
                        'title': 'Recipe Complexity',
                        'description': f'{max_level + 1} levels of hierarchical recipe structure.'
                    })

        return insights


class TemplateManager:
    """Manages multiple template engines and themes."""

    def __init__(self, template_dir: Optional[str] = None):
        self.template_dir = Path(template_dir) if template_dir else Path(__file__).parent.parent / "templates"
        self.engines = {}
        self.default_engine = None

    def get_engine(self, theme: str = "default") -> TemplateEngine:
        """Get or create a template engine for the specified theme."""
        if theme not in self.engines:
            theme_dir = self.template_dir
            if theme != "default":
                theme_dir = self.template_dir / "themes" / theme

            self.engines[theme] = TemplateEngine(str(theme_dir))

            if self.default_engine is None:
                self.default_engine = self.engines[theme]

        return self.engines[theme]

    def render_report(self, result: AnalysisResult,
                     xml_filename: str = "input.xml",
                     theme: str = "default",
                     template: str = "reports/analysis_report.html") -> str:
        """Render report using specified theme and template."""
        engine = self.get_engine(theme)
        return engine.render_analysis_report(result, xml_filename, template)