"""Database schema definitions and management."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum

from ..core.models import RecipeData, TableData, DatabaseSchema


class KeyType(Enum):
    """Enumeration for database key types."""
    PRIMARY = "PK"
    FOREIGN = "FK"
    INDEX = "IDX"


@dataclass
class FieldDefinition:
    """Definition of a database field."""
    name: str
    display_name: str
    data_type: str = "string"
    key_type: Optional[KeyType] = None
    nullable: bool = True
    description: str = ""


@dataclass
class TableDefinition:
    """Definition of a database table."""
    name: str
    display_name: str
    fields: List[FieldDefinition]
    data_source_attr: str  # Attribute name in RecipeData (e.g., 'header_rows')
    description: str = ""

    @property
    def primary_keys(self) -> List[str]:
        """Get list of primary key field names."""
        return [f.name for f in self.fields if f.key_type == KeyType.PRIMARY]

    @property
    def foreign_keys(self) -> List[str]:
        """Get list of foreign key field names."""
        return [f.name for f in self.fields if f.key_type == KeyType.FOREIGN]


@dataclass
class RelationshipDefinition:
    """Definition of a relationship between tables."""
    from_table: str
    to_table: str
    relationship_type: str  # e.g., "||--o{" for Mermaid ERD
    label: str
    condition_tables: List[str]  # Tables that must exist for this relationship


class TableSchemaManager:
    """Manages table schema definitions and generates database schemas."""

    def __init__(self, config_dir: str = None, use_config: bool = True):
        self.use_config = use_config
        self.config_loader = None

        if use_config:
            try:
                from ..config.loader import ConfigLoader
                self.config_loader = ConfigLoader(config_dir)
                self.config_loader.load_all_config()
                self.table_definitions = self.config_loader.get_table_definitions()
                self.relationship_definitions = self.config_loader.get_relationship_definitions()
            except (ImportError, FileNotFoundError) as e:
                print(f"Warning: Could not load YAML configuration: {e}")
                print("Falling back to hardcoded definitions.")
                self.table_definitions = self._create_default_table_definitions()
                self.relationship_definitions = self._create_default_relationships()
        else:
            self.table_definitions = self._create_default_table_definitions()
            self.relationship_definitions = self._create_default_relationships()

    def _create_default_table_definitions(self) -> Dict[str, TableDefinition]:
        """Create default table definitions matching current B2MML schema."""

        definitions = {}

        # Recipe Header & Formula Table
        definitions["recipe_header_formula"] = TableDefinition(
            name="recipe_header_formula",
            display_name="Recipe Header & Formula",
            fields=[
                FieldDefinition("Section", "Section", "string"),
                FieldDefinition("MasterRecipe_ID", "Master Recipe ID", "string", KeyType.PRIMARY),
                FieldDefinition("Description", "Description", "string"),
                FieldDefinition("Parameter_ID", "Parameter ID", "string"),
                FieldDefinition("Parameter_Description", "Parameter Description", "string"),
                FieldDefinition("Parameter_Type", "Parameter Type", "string"),
                FieldDefinition("Parameter_QuantityString", "Quantity", "string"),
                FieldDefinition("Parameter_UnitOfMeasure", "Unit of Measure", "string"),
                FieldDefinition("Parameter_Scope", "Parameter Scope", "string"),
                FieldDefinition("Parameter_ElementPath", "Element Path", "string"),
                FieldDefinition("Parameter_ElementID", "Element ID", "string", KeyType.FOREIGN)
            ],
            data_source_attr="header_rows",
            description="Unified parameters table with master and element-level parameters"
        )

        # Recipe Elements Table
        definitions["recipe_elements"] = TableDefinition(
            name="recipe_elements",
            display_name="Recipe Elements",
            fields=[
                FieldDefinition("recipe_path", "Recipe Path", "string", KeyType.PRIMARY),
                FieldDefinition("level", "Hierarchy Level", "integer"),
                FieldDefinition("RecipeElement_ID", "Element ID", "string"),
                FieldDefinition("RecipeElement_Name", "Element Name", "string"),
                FieldDefinition("RecipeElement_Description", "Element Description", "string")
            ],
            data_source_attr="element_rows",
            description="Hierarchical recipe elements catalog"
        )

        # Recipe Element Parameters Table
        definitions["recipe_element_parameters"] = TableDefinition(
            name="recipe_element_parameters",
            display_name="Recipe Element Parameters",
            fields=[
                FieldDefinition("recipe_path", "Recipe Path", "string", KeyType.FOREIGN),
                FieldDefinition("level", "Hierarchy Level", "integer"),
                FieldDefinition("RecipeElement_ID", "Element ID", "string", KeyType.FOREIGN),
                FieldDefinition("RecipeElement_Name", "Element Name", "string"),
                FieldDefinition("Parameter_ID", "Parameter ID", "string"),
                FieldDefinition("Parameter_Description", "Parameter Description", "string"),
                FieldDefinition("Parameter_Type", "Parameter Type", "string"),
                FieldDefinition("Parameter_QuantityString", "Quantity", "string"),
                FieldDefinition("Parameter_UnitOfMeasure", "Unit of Measure", "string")
            ],
            data_source_attr="element_param_rows",
            description="Legacy element parameters table (for compatibility)"
        )

        # Process Steps Table
        definitions["recipe_steps"] = TableDefinition(
            name="recipe_steps",
            display_name="Process Steps",
            fields=[
                FieldDefinition("recipe_path", "Recipe Path", "string", KeyType.FOREIGN),
                FieldDefinition("parent_path", "Parent Path", "string"),
                FieldDefinition("level", "Hierarchy Level", "integer"),
                FieldDefinition("Step_ID", "Step ID", "string", KeyType.PRIMARY),
                FieldDefinition("Step_Name", "Step Name", "string"),
                FieldDefinition("Step_RecipeElementID_ref", "Recipe Element Reference", "string"),
                FieldDefinition("EquipmentRequirement_EquipmentID", "Equipment ID", "string")
            ],
            data_source_attr="step_rows",
            description="Flattened steps with hierarchy information"
        )

        # Process Transitions Table
        definitions["recipe_transitions"] = TableDefinition(
            name="recipe_transitions",
            display_name="Process Transitions",
            fields=[
                FieldDefinition("recipe_path", "Recipe Path", "string"),
                FieldDefinition("level", "Hierarchy Level", "integer"),
                FieldDefinition("Transition_ID", "Transition ID", "string", KeyType.PRIMARY),
                FieldDefinition("FromID", "From Step ID", "string", KeyType.FOREIGN),
                FieldDefinition("ToID", "To Step ID", "string", KeyType.FOREIGN),
                FieldDefinition("From_path_hint", "From Path Hint", "string"),
                FieldDefinition("To_path_hint", "To Path Hint", "string")
            ],
            data_source_attr="trans_rows",
            description="Process transitions with path hints"
        )

        # Material Definitions Table
        definitions["material_definitions"] = TableDefinition(
            name="material_definitions",
            display_name="Material Definitions",
            fields=[
                FieldDefinition("MaterialDefinition_ID", "Material ID", "string", KeyType.PRIMARY),
                FieldDefinition("MaterialDefinition_Name", "Material Name", "string"),
                FieldDefinition("MaterialDefinition_Description", "Description", "string"),
                FieldDefinition("MaterialDefinition_Type", "Material Type", "string"),
                FieldDefinition("StorageRequirements_Temperature", "Storage Temperature", "string"),
                FieldDefinition("StorageRequirements_Humidity", "Storage Humidity", "string"),
                FieldDefinition("StorageRequirements_Container", "Storage Container", "string")
            ],
            data_source_attr="material_def_rows",
            description="Material library with properties and storage"
        )

        # Material Properties Table
        definitions["material_properties"] = TableDefinition(
            name="material_properties",
            display_name="Material Properties",
            fields=[
                FieldDefinition("MaterialDefinition_ID", "Material ID", "string", KeyType.FOREIGN),
                FieldDefinition("Property_ID", "Property ID", "string"),
                FieldDefinition("Property_Description", "Property Description", "string"),
                FieldDefinition("Property_Value", "Property Value", "string"),
                FieldDefinition("Property_UnitOfMeasure", "Unit of Measure", "string"),
                FieldDefinition("Property_DataType", "Data Type", "string")
            ],
            data_source_attr="material_property_rows",
            description="Detailed material properties catalog"
        )

        # Process Inputs Table
        definitions["process_inputs"] = TableDefinition(
            name="process_inputs",
            display_name="Process Inputs",
            fields=[
                FieldDefinition("recipe_path", "Recipe Path", "string"),
                FieldDefinition("level", "Hierarchy Level", "integer"),
                FieldDefinition("Step_ID", "Step ID", "string", KeyType.FOREIGN),
                FieldDefinition("Step_Name", "Step Name", "string"),
                FieldDefinition("MaterialDefinition_ID", "Material ID", "string", KeyType.FOREIGN),
                FieldDefinition("Quantity", "Quantity", "string"),
                FieldDefinition("UnitOfMeasure", "Unit of Measure", "string"),
                FieldDefinition("Note", "Note", "string")
            ],
            data_source_attr="process_input_rows",
            description="Process inputs with material flow tracking"
        )

        # Process Outputs Table
        definitions["process_outputs"] = TableDefinition(
            name="process_outputs",
            display_name="Process Outputs",
            fields=[
                FieldDefinition("recipe_path", "Recipe Path", "string"),
                FieldDefinition("level", "Hierarchy Level", "integer"),
                FieldDefinition("Step_ID", "Step ID", "string", KeyType.FOREIGN),
                FieldDefinition("Step_Name", "Step Name", "string"),
                FieldDefinition("MaterialDefinition_ID", "Material ID", "string", KeyType.FOREIGN),
                FieldDefinition("Quantity", "Quantity", "string"),
                FieldDefinition("UnitOfMeasure", "Unit of Measure", "string"),
                FieldDefinition("Note", "Note", "string")
            ],
            data_source_attr="process_output_rows",
            description="Process outputs with material flow tracking"
        )

        return definitions

    def _create_default_relationships(self) -> List[RelationshipDefinition]:
        """Create default relationship definitions."""
        relationships = []

        # Recipe structure relationships
        relationships.append(RelationshipDefinition(
            from_table="RecipeElements",
            to_table="RecipeHeaderFormula",
            relationship_type="||--o{",
            label="defines",
            condition_tables=["recipe_elements", "recipe_header_formula"]
        ))

        relationships.append(RelationshipDefinition(
            from_table="RecipeElements",
            to_table="RecipeElementParameters",
            relationship_type="||--o{",
            label="contains",
            condition_tables=["recipe_elements", "recipe_element_parameters"]
        ))

        relationships.append(RelationshipDefinition(
            from_table="RecipeElements",
            to_table="ProcessSteps",
            relationship_type="||--o{",
            label="includes",
            condition_tables=["recipe_elements", "recipe_steps"]
        ))

        # Process flow relationships
        relationships.append(RelationshipDefinition(
            from_table="ProcessSteps",
            to_table="ProcessTransitions",
            relationship_type="||--o{",
            label="flows_to",
            condition_tables=["recipe_steps", "recipe_transitions"]
        ))

        # Material relationships
        relationships.append(RelationshipDefinition(
            from_table="MaterialDefinitions",
            to_table="MaterialProperties",
            relationship_type="||--o{",
            label="has",
            condition_tables=["material_definitions", "material_properties"]
        ))

        relationships.append(RelationshipDefinition(
            from_table="MaterialDefinitions",
            to_table="ProcessInputs",
            relationship_type="||--o{",
            label="supplies",
            condition_tables=["material_definitions", "process_inputs"]
        ))

        relationships.append(RelationshipDefinition(
            from_table="MaterialDefinitions",
            to_table="ProcessOutputs",
            relationship_type="||--o{",
            label="produces",
            condition_tables=["material_definitions", "process_outputs"]
        ))

        relationships.append(RelationshipDefinition(
            from_table="ProcessSteps",
            to_table="ProcessInputs",
            relationship_type="||--o{",
            label="consumes",
            condition_tables=["recipe_steps", "process_inputs"]
        ))

        relationships.append(RelationshipDefinition(
            from_table="ProcessSteps",
            to_table="ProcessOutputs",
            relationship_type="||--o{",
            label="generates",
            condition_tables=["recipe_steps", "process_outputs"]
        ))

        return relationships

    def generate_database_schema(self, recipe_data: RecipeData) -> DatabaseSchema:
        """Generate a complete database schema from recipe data."""
        tables = {}

        # Create tables from definitions
        for table_name, table_def in self.table_definitions.items():
            # Get data from recipe_data
            data_rows = getattr(recipe_data, table_def.data_source_attr, [])

            # Extract column names from first row or use field definitions
            if data_rows:
                columns = list(data_rows[0].keys())
            else:
                columns = [f.name for f in table_def.fields]

            # Create table data
            table_data = TableData(
                name=table_def.name,
                display_name=table_def.display_name,
                rows=data_rows,
                columns=columns,
                primary_keys=table_def.primary_keys,
                foreign_keys=table_def.foreign_keys
            )

            tables[table_name] = table_data

        # Filter relationships based on active tables
        active_table_names = {name for name, table in tables.items() if table.has_data}

        active_relationships = []
        for rel in self.relationship_definitions:
            # Check if all required tables exist and have data
            if all(table_name in active_table_names for table_name in rel.condition_tables):
                active_relationships.append({
                    "from": rel.from_table,
                    "to": rel.to_table,
                    "type": rel.relationship_type,
                    "label": rel.label
                })

        return DatabaseSchema(
            tables=tables,
            relationships=active_relationships
        )