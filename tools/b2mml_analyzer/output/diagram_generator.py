"""Database diagram generation using Mermaid.js."""

from typing import Dict, List, Tuple, Any
from ..core.models import DatabaseSchema, TableData


class MermaidDiagramGenerator:
    """Generates Mermaid ERD diagrams from database schemas."""

    def __init__(self):
        pass

    def generate_database_diagram(self, database_schema: DatabaseSchema) -> str:
        """Generate a professional Mermaid ERD diagram from database schema."""
        active_tables = database_schema.active_tables

        if not active_tables:
            return '<div class="database-diagram" id="database-diagram"><p>No database tables to diagram.</p></div>'

        # Convert DatabaseSchema to legacy format for compatibility
        legacy_tables = self._convert_to_legacy_format(active_tables)

        # Define relationships
        relationships = self._generate_relationships(active_tables, database_schema.relationships)

        # Generate Mermaid ERD syntax
        mermaid_content = "erDiagram\n"

        # Add entities with attributes
        for table_key, table_info in legacy_tables.items():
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

    def _convert_to_legacy_format(self, active_tables: Dict[str, TableData]) -> Dict[str, Dict[str, Any]]:
        """Convert modern DatabaseSchema format to legacy format for compatibility."""
        legacy_tables = {}

        for table_key, table_data in active_tables.items():
            # Convert table names to entity names (capitalize and remove underscores)
            entity_name = self._table_name_to_entity_name(table_key)

            # Build field list from columns
            fields = table_data.columns[:5] if len(table_data.columns) > 5 else table_data.columns

            # Build keys dictionary
            keys = {}
            for pk in table_data.primary_keys:
                keys[pk] = "PK"
            for fk in table_data.foreign_keys:
                keys[fk] = "FK"

            legacy_tables[table_key] = {
                "name": entity_name,
                "display_name": table_data.display_name,
                "fields": fields,
                "keys": keys,
                "has_data": table_data.has_data
            }

        return legacy_tables

    def _table_name_to_entity_name(self, table_name: str) -> str:
        """Convert table name to entity name for Mermaid diagram."""
        # Convert snake_case to PascalCase
        parts = table_name.split('_')
        return ''.join(word.capitalize() for word in parts)

    def _generate_relationships(self, active_tables: Dict[str, TableData],
                              schema_relationships: List[Dict[str, str]]) -> List[Tuple[str, str, str, str]]:
        """Generate relationship tuples for Mermaid diagram."""
        relationships = []

        # Use provided schema relationships if available
        if schema_relationships:
            for rel in schema_relationships:
                from_entity = rel["from"]
                to_entity = rel["to"]
                rel_type = rel.get("type", "||--o{")
                label = rel.get("label", "relates_to")
                relationships.append((from_entity, to_entity, rel_type, label))
        else:
            # Fallback to basic relationships based on table names and foreign keys
            relationships = self._generate_basic_relationships(active_tables)

        return relationships

    def _generate_basic_relationships(self, active_tables: Dict[str, TableData]) -> List[Tuple[str, str, str, str]]:
        """Generate basic relationships based on table structure."""
        relationships = []

        table_entities = {name: self._table_name_to_entity_name(name) for name in active_tables.keys()}

        # Recipe structure relationships
        if 'recipe_elements' in active_tables and 'recipe_header_formula' in active_tables:
            relationships.append((table_entities['recipe_elements'], table_entities['recipe_header_formula'], '||--o{', 'defines'))

        if 'recipe_elements' in active_tables and 'recipe_element_parameters' in active_tables:
            relationships.append((table_entities['recipe_elements'], table_entities['recipe_element_parameters'], '||--o{', 'contains'))

        if 'recipe_elements' in active_tables and 'recipe_steps' in active_tables:
            relationships.append((table_entities['recipe_elements'], table_entities['recipe_steps'], '||--o{', 'includes'))

        # Process flow relationships
        if 'recipe_steps' in active_tables and 'recipe_transitions' in active_tables:
            relationships.append((table_entities['recipe_steps'], table_entities['recipe_transitions'], '||--o{', 'flows_to'))

        # Material relationships
        if 'material_definitions' in active_tables and 'material_properties' in active_tables:
            relationships.append((table_entities['material_definitions'], table_entities['material_properties'], '||--o{', 'has'))

        if 'material_definitions' in active_tables and 'process_inputs' in active_tables:
            relationships.append((table_entities['material_definitions'], table_entities['process_inputs'], '||--o{', 'supplies'))

        if 'material_definitions' in active_tables and 'process_outputs' in active_tables:
            relationships.append((table_entities['material_definitions'], table_entities['process_outputs'], '||--o{', 'produces'))

        if 'recipe_steps' in active_tables and 'process_inputs' in active_tables:
            relationships.append((table_entities['recipe_steps'], table_entities['process_inputs'], '||--o{', 'consumes'))

        if 'recipe_steps' in active_tables and 'process_outputs' in active_tables:
            relationships.append((table_entities['recipe_steps'], table_entities['process_outputs'], '||--o{', 'generates'))

        return relationships


class DiagramGenerator:
    """Main diagram generator supporting multiple formats."""

    def __init__(self):
        self.mermaid_generator = MermaidDiagramGenerator()

    def generate_erd_diagram(self, database_schema: DatabaseSchema, format_type: str = "mermaid") -> str:
        """Generate Entity-Relationship Diagram in the specified format."""
        if format_type == "mermaid":
            return self.mermaid_generator.generate_database_diagram(database_schema)
        else:
            raise ValueError(f"Unsupported diagram format: {format_type}")

    def generate_process_flow_diagram(self, database_schema: DatabaseSchema) -> str:
        """Generate process flow diagram from step and transition data."""
        # TODO: Implement process flow diagram generation
        return "<div>Process flow diagram not yet implemented</div>"