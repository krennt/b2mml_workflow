"""Data models for B2MML recipe analysis."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from xml.etree.ElementTree import Element

# Import enhanced Pydantic models if available
try:
    from .pydantic_models import (
        RecipeDataValidation, TableDataValidation,
        DatabaseSchemaValidation, AnalysisResultValidation,
        PYDANTIC_AVAILABLE
    )

    # Use Pydantic models as primary models if available
    if PYDANTIC_AVAILABLE:
        # Create aliases that map to Pydantic models
        RecipeDataBase = RecipeDataValidation
        TableDataBase = TableDataValidation
        DatabaseSchemaBase = DatabaseSchemaValidation
        AnalysisResultBase = AnalysisResultValidation
        ENHANCED_MODELS_AVAILABLE = True
    else:
        ENHANCED_MODELS_AVAILABLE = False

except ImportError:
    ENHANCED_MODELS_AVAILABLE = False


@dataclass
class RecipeData:
    """Holds all parsed recipe data from XML/JSON input."""

    # Raw XML element
    master_recipe_element: Optional[Element] = None
    root_element: Optional[Element] = None

    # Processed data rows (matches current Ctx structure)
    header_rows: List[Dict[str, str]] = field(default_factory=list)
    element_rows: List[Dict[str, str]] = field(default_factory=list)
    element_param_rows: List[Dict[str, str]] = field(default_factory=list)
    step_rows: List[Dict[str, str]] = field(default_factory=list)
    trans_rows: List[Dict[str, str]] = field(default_factory=list)
    material_def_rows: List[Dict[str, str]] = field(default_factory=list)
    material_property_rows: List[Dict[str, str]] = field(default_factory=list)
    process_input_rows: List[Dict[str, str]] = field(default_factory=list)
    process_output_rows: List[Dict[str, str]] = field(default_factory=list)

    # Metadata
    master_recipe_id: str = ""
    example_name: str = ""
    complexity_level: str = "unknown"

    def get_table_counts(self) -> Dict[str, int]:
        """Get count of rows for each table type."""
        return {
            "header": len(self.header_rows),
            "elements": len(self.element_rows),
            "element_params": len(self.element_param_rows),
            "steps": len(self.step_rows),
            "transitions": len(self.trans_rows),
            "materials": len(self.material_def_rows),
            "properties": len(self.material_property_rows),
            "inputs": len(self.process_input_rows),
            "outputs": len(self.process_output_rows)
        }


@dataclass
class TableData:
    """Represents a single database table with its data and metadata."""

    name: str
    display_name: str
    rows: List[Dict[str, str]]
    columns: List[str]
    primary_keys: List[str] = field(default_factory=list)
    foreign_keys: List[str] = field(default_factory=list)

    @property
    def row_count(self) -> int:
        return len(self.rows)

    @property
    def column_count(self) -> int:
        return len(self.columns)

    @property
    def has_data(self) -> bool:
        return len(self.rows) > 0


@dataclass
class DatabaseSchema:
    """Complete database schema with all tables and relationships."""

    tables: Dict[str, TableData]
    relationships: List[Dict[str, str]] = field(default_factory=list)

    @property
    def active_tables(self) -> Dict[str, TableData]:
        """Return only tables that contain data."""
        return {name: table for name, table in self.tables.items() if table.has_data}


@dataclass
class AnalysisResult:
    """Complete analysis result including all generated outputs."""

    # Input data
    recipe_data: RecipeData

    # Generated database schema
    database_schema: DatabaseSchema

    # Generated outputs
    csv_files: Dict[str, str] = field(default_factory=dict)  # filename -> content
    html_report: str = ""
    diagram_content: str = ""

    # Analysis metadata
    example_name: str = ""
    output_directory: str = ""
    generation_timestamp: str = ""

    @property
    def master_recipe_id(self) -> str:
        return self.recipe_data.master_recipe_id

    @property
    def table_counts(self) -> Dict[str, int]:
        return self.recipe_data.get_table_counts()