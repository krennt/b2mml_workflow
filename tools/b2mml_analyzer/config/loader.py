"""Configuration loader for YAML-based table and relationship definitions."""

import yaml
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from enum import Enum

from ..database.schema import TableDefinition, FieldDefinition, RelationshipDefinition, KeyType


class KeyTypeConfig(Enum):
    """Configuration enum for key types."""
    PRIMARY = "PRIMARY"
    FOREIGN = "FOREIGN"
    INDEX = "INDEX"


@dataclass
class FieldConfig:
    """Configuration for a database field."""
    name: str
    display_name: str
    data_type: str = "string"
    key_type: Optional[str] = None
    nullable: bool = True
    description: str = ""


@dataclass
class TableConfig:
    """Configuration for a database table."""
    name: str
    display_name: str
    description: str
    data_source_attr: str
    fields: List[FieldConfig] = field(default_factory=list)


@dataclass
class RelationshipConfig:
    """Configuration for a table relationship."""
    name: str
    from_table: str
    to_table: str
    relationship_type: str
    label: str
    description: str
    condition_tables: List[str] = field(default_factory=list)


@dataclass
class CategoryConfig:
    """Configuration for relationship categories."""
    name: str
    color: str
    description: str
    relationships: List[str] = field(default_factory=list)


class ConfigLoader:
    """Loads configuration from YAML files."""

    def __init__(self, config_dir: Optional[str] = None):
        if config_dir:
            self.config_dir = Path(config_dir)
        else:
            # Default to config directory relative to this file
            self.config_dir = Path(__file__).parent

        self.tables_config: Dict[str, TableConfig] = {}
        self.relationships_config: List[RelationshipConfig] = []
        self.categories_config: Dict[str, CategoryConfig] = {}

    def load_all_config(self) -> None:
        """Load all configuration files."""
        self.load_tables_config()
        self.load_relationships_config()

    def load_tables_config(self) -> Dict[str, TableConfig]:
        """Load table configuration from YAML."""
        config_file = self.config_dir / "tables.yaml"

        if not config_file.exists():
            raise FileNotFoundError(f"Tables configuration file not found: {config_file}")

        with open(config_file, 'r', encoding='utf-8') as f:
            config_data = yaml.safe_load(f)

        tables_data = config_data.get('tables', {})

        for table_name, table_data in tables_data.items():
            fields = []

            for field_data in table_data.get('fields', []):
                field_config = FieldConfig(
                    name=field_data['name'],
                    display_name=field_data['display_name'],
                    data_type=field_data.get('data_type', 'string'),
                    key_type=field_data.get('key_type'),
                    nullable=field_data.get('nullable', True),
                    description=field_data.get('description', '')
                )
                fields.append(field_config)

            table_config = TableConfig(
                name=table_data['name'],
                display_name=table_data['display_name'],
                description=table_data.get('description', ''),
                data_source_attr=table_data['data_source_attr'],
                fields=fields
            )

            self.tables_config[table_name] = table_config

        return self.tables_config

    def load_relationships_config(self) -> List[RelationshipConfig]:
        """Load relationships configuration from YAML."""
        config_file = self.config_dir / "relationships.yaml"

        if not config_file.exists():
            raise FileNotFoundError(f"Relationships configuration file not found: {config_file}")

        with open(config_file, 'r', encoding='utf-8') as f:
            config_data = yaml.safe_load(f)

        # Load relationships
        relationships_data = config_data.get('relationships', [])

        for rel_data in relationships_data:
            rel_config = RelationshipConfig(
                name=rel_data['name'],
                from_table=rel_data['from_table'],
                to_table=rel_data['to_table'],
                relationship_type=rel_data['relationship_type'],
                label=rel_data['label'],
                description=rel_data.get('description', ''),
                condition_tables=rel_data.get('condition_tables', [])
            )
            self.relationships_config.append(rel_config)

        # Load categories
        categories_data = config_data.get('categories', {})

        for category_name, category_data in categories_data.items():
            category_config = CategoryConfig(
                name=category_data['name'],
                color=category_data['color'],
                description=category_data['description'],
                relationships=category_data.get('relationships', [])
            )
            self.categories_config[category_name] = category_config

        return self.relationships_config

    def get_table_definitions(self) -> Dict[str, TableDefinition]:
        """Convert configuration to TableDefinition objects."""
        if not self.tables_config:
            self.load_tables_config()

        definitions = {}

        for table_name, table_config in self.tables_config.items():
            fields = []

            for field_config in table_config.fields:
                key_type = None
                if field_config.key_type:
                    if field_config.key_type == "PRIMARY":
                        key_type = KeyType.PRIMARY
                    elif field_config.key_type == "FOREIGN":
                        key_type = KeyType.FOREIGN
                    elif field_config.key_type == "INDEX":
                        key_type = KeyType.INDEX

                field_def = FieldDefinition(
                    name=field_config.name,
                    display_name=field_config.display_name,
                    data_type=field_config.data_type,
                    key_type=key_type,
                    nullable=field_config.nullable,
                    description=field_config.description
                )
                fields.append(field_def)

            table_def = TableDefinition(
                name=table_config.name,
                display_name=table_config.display_name,
                fields=fields,
                data_source_attr=table_config.data_source_attr,
                description=table_config.description
            )

            definitions[table_name] = table_def

        return definitions

    def get_relationship_definitions(self) -> List[RelationshipDefinition]:
        """Convert configuration to RelationshipDefinition objects."""
        if not self.relationships_config:
            self.load_relationships_config()

        definitions = []

        for rel_config in self.relationships_config:
            rel_def = RelationshipDefinition(
                from_table=rel_config.from_table,
                to_table=rel_config.to_table,
                relationship_type=rel_config.relationship_type,
                label=rel_config.label,
                condition_tables=rel_config.condition_tables
            )
            definitions.append(rel_def)

        return definitions