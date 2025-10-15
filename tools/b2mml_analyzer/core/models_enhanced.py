"""Enhanced data models with Pydantic integration and dataclass fallback."""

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
    ENHANCED_MODELS_AVAILABLE = True
except ImportError:
    ENHANCED_MODELS_AVAILABLE = False
    PYDANTIC_AVAILABLE = False


if ENHANCED_MODELS_AVAILABLE and PYDANTIC_AVAILABLE:
    # Use Pydantic models for enhanced validation and features
    RecipeData = RecipeDataValidation
    TableData = TableDataValidation
    DatabaseSchema = DatabaseSchemaValidation
    AnalysisResult = AnalysisResultValidation

else:
    # Fallback to dataclass-based models for compatibility

    @dataclass
    class RecipeData:
        """Holds all parsed recipe data from XML/JSON input."""

        # Raw XML element
        master_recipe_element: Optional[Element] = None
        root_element: Optional[Element] = None

        # Recipe identification
        master_recipe_id: str = ""
        example_name: str = ""

        # Processed data rows (matches current Ctx structure)
        header_rows: List[Dict[str, str]] = field(default_factory=list)
        element_rows: List[Dict[str, str]] = field(default_factory=list)
        element_param_rows: List[Dict[str, str]] = field(default_factory=list)
        step_rows: List[Dict[str, str]] = field(default_factory=list)
        trans_rows: List[Dict[str, str]] = field(default_factory=list)

        # Material definitions
        material_def_rows: List[Dict[str, str]] = field(default_factory=list)
        material_property_rows: List[Dict[str, str]] = field(default_factory=list)

        # Process flow data
        process_input_rows: List[Dict[str, str]] = field(default_factory=list)
        process_output_rows: List[Dict[str, str]] = field(default_factory=list)

        def get_table_counts(self) -> Dict[str, int]:
            """Get counts of rows in each table."""
            return {
                "header": len(self.header_rows),
                "elements": len(self.element_rows),
                "element_params": len(self.element_param_rows),
                "steps": len(self.step_rows),
                "transitions": len(self.trans_rows),
                "materials": len(self.material_def_rows),
                "material_properties": len(self.material_property_rows),
                "process_inputs": len(self.process_input_rows),
                "process_outputs": len(self.process_output_rows)
            }

    @dataclass
    class TableData:
        """Represents a single database table with its data."""

        name: str
        display_name: str
        rows: List[Dict[str, str]] = field(default_factory=list)
        columns: List[str] = field(default_factory=list)
        primary_keys: List[str] = field(default_factory=list)
        foreign_keys: List[str] = field(default_factory=list)

        @property
        def row_count(self) -> int:
            """Get number of rows."""
            return len(self.rows)

        @property
        def column_count(self) -> int:
            """Get number of columns."""
            return len(self.columns)

        @property
        def has_data(self) -> bool:
            """Check if table has data."""
            return len(self.rows) > 0

    @dataclass
    class DatabaseSchema:
        """Represents the complete database schema with tables and relationships."""

        tables: Dict[str, TableData] = field(default_factory=dict)
        relationships: List[Dict[str, str]] = field(default_factory=list)

        @property
        def active_tables(self) -> Dict[str, TableData]:
            """Get tables that have data."""
            return {name: table for name, table in self.tables.items() if table.has_data}

    @dataclass
    class AnalysisResult:
        """Complete analysis result including data, schema, and metadata."""

        recipe_data: RecipeData
        database_schema: DatabaseSchema
        example_name: str
        output_directory: str
        generation_timestamp: str

        @property
        def master_recipe_id(self) -> str:
            """Get master recipe ID from recipe data."""
            return self.recipe_data.master_recipe_id

        @property
        def table_counts(self) -> Dict[str, int]:
            """Get table counts from recipe data."""
            return self.recipe_data.get_table_counts()


# Create validation functions that work with both model types
def validate_recipe_data(recipe_data: RecipeData) -> Dict[str, List[str]]:
    """Validate recipe data and return issues."""
    if ENHANCED_MODELS_AVAILABLE and hasattr(recipe_data, 'validate_data_integrity'):
        return recipe_data.validate_data_integrity()

    # Basic validation for dataclass models
    issues = {"warnings": [], "errors": []}

    if not recipe_data.master_recipe_id:
        issues["warnings"].append("No master recipe ID found")

    if not any([recipe_data.header_rows, recipe_data.element_rows, recipe_data.step_rows]):
        issues["errors"].append("No meaningful data found in recipe")

    return issues


def validate_analysis_quality(result: AnalysisResult) -> Dict[str, Any]:
    """Validate analysis result quality."""
    if ENHANCED_MODELS_AVAILABLE and hasattr(result, 'validate_analysis_quality'):
        return result.validate_analysis_quality()

    # Basic quality check for dataclass models
    quality_report = {
        "status": "valid",
        "score": 100,
        "issues": {"critical": [], "warnings": [], "info": []},
        "metrics": {
            "total_tables": len(result.database_schema.tables),
            "active_tables": len(result.database_schema.active_tables),
            "total_rows": sum(table.row_count for table in result.database_schema.active_tables.values())
        }
    }

    # Basic data validation
    data_issues = validate_recipe_data(result.recipe_data)
    quality_report["issues"]["warnings"].extend(data_issues["warnings"])
    quality_report["issues"]["critical"].extend(data_issues["errors"])

    if quality_report["issues"]["critical"]:
        quality_report["status"] = "critical"
        quality_report["score"] = 0
    elif quality_report["issues"]["warnings"]:
        quality_report["status"] = "warning"
        quality_report["score"] = max(50, 100 - len(quality_report["issues"]["warnings"]) * 10)

    return quality_report


# Export information about model capabilities
MODEL_FEATURES = {
    "pydantic_available": PYDANTIC_AVAILABLE,
    "enhanced_models": ENHANCED_MODELS_AVAILABLE,
    "validation": True,
    "serialization": PYDANTIC_AVAILABLE,
    "type_safety": PYDANTIC_AVAILABLE
}