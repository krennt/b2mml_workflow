"""Enhanced data models using Pydantic v2 for type safety and validation."""

import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from enum import Enum

try:
    from pydantic import BaseModel, Field, ConfigDict
    from pydantic import field_validator, model_validator
    PYDANTIC_AVAILABLE = True
except ImportError:
    PYDANTIC_AVAILABLE = False
    BaseModel = object
    Field = lambda **kwargs: None
    field_validator = lambda *args, **kwargs: lambda func: func
    model_validator = lambda *args, **kwargs: lambda func: func
    ConfigDict = dict


class RecipeDataValidation(BaseModel if PYDANTIC_AVAILABLE else object):
    """Enhanced RecipeData model with Pydantic validation."""

    if PYDANTIC_AVAILABLE:
        model_config = ConfigDict(
            arbitrary_types_allowed=True,
            validate_assignment=True,
            extra='forbid'
        )

    # Core data attributes
    master_recipe_element: Optional[ET.Element] = Field(None, description="Parsed MasterRecipe XML element")
    root_element: Optional[ET.Element] = Field(None, description="Root XML element")

    # Recipe identification
    master_recipe_id: str = Field("", description="Master recipe identifier")
    example_name: str = Field("", description="Example name for output")

    # Parsed data tables
    header_rows: List[Dict[str, str]] = Field(default_factory=list, description="Recipe header and formula parameters")
    element_rows: List[Dict[str, str]] = Field(default_factory=list, description="Recipe elements hierarchy")
    element_param_rows: List[Dict[str, str]] = Field(default_factory=list, description="Element-specific parameters")
    step_rows: List[Dict[str, str]] = Field(default_factory=list, description="Process steps")
    trans_rows: List[Dict[str, str]] = Field(default_factory=list, description="Process transitions")

    # Material definitions
    material_def_rows: List[Dict[str, str]] = Field(default_factory=list, description="Material definitions")
    material_property_rows: List[Dict[str, str]] = Field(default_factory=list, description="Material properties")

    # Process flow data
    process_input_rows: List[Dict[str, str]] = Field(default_factory=list, description="Process inputs")
    process_output_rows: List[Dict[str, str]] = Field(default_factory=list, description="Process outputs")

    if PYDANTIC_AVAILABLE:
        @field_validator('master_recipe_id')
        @classmethod
        def validate_recipe_id(cls, v):
            """Validate master recipe ID format."""
            if v and not isinstance(v, str):
                raise ValueError('Master recipe ID must be a string')
            return v.strip() if v else ""

        @field_validator('example_name')
        @classmethod
        def validate_example_name(cls, v):
            """Validate example name format."""
            if v and not isinstance(v, str):
                raise ValueError('Example name must be a string')
            # Remove invalid filename characters
            invalid_chars = '<>:"/\\|?*'
            return ''.join(c for c in v if c not in invalid_chars).strip()

        @field_validator('header_rows', 'element_rows', 'element_param_rows', 'step_rows',
                        'trans_rows', 'material_def_rows', 'material_property_rows',
                        'process_input_rows', 'process_output_rows')
        @classmethod
        def validate_data_rows(cls, v):
            """Validate that all data rows are dictionaries with string values."""
            if not isinstance(v, list):
                raise ValueError('Data rows must be a list')

            for i, row in enumerate(v):
                if not isinstance(row, dict):
                    raise ValueError(f'Row {i} must be a dictionary')

                # Ensure all values are strings
                for key, value in row.items():
                    if not isinstance(key, str):
                        raise ValueError(f'Row {i}: keys must be strings')
                    if value is not None and not isinstance(value, str):
                        # Convert to string if possible
                        row[key] = str(value)

            return v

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

    def validate_data_integrity(self) -> Dict[str, List[str]]:
        """Validate data integrity and return any issues found."""
        issues = {"warnings": [], "errors": []}

        # Check for master recipe ID
        if not self.master_recipe_id:
            issues["warnings"].append("No master recipe ID found")

        # Check for minimum required data
        if not any([self.header_rows, self.element_rows, self.step_rows]):
            issues["errors"].append("No meaningful data found in recipe")

        # Check step/transition consistency
        step_ids = {row.get("Step_ID") for row in self.step_rows if row.get("Step_ID")}
        for trans in self.trans_rows:
            from_id = trans.get("FromID")
            to_id = trans.get("ToID")
            if from_id and from_id not in step_ids:
                issues["warnings"].append(f"Transition references unknown step: {from_id}")
            if to_id and to_id not in step_ids:
                issues["warnings"].append(f"Transition references unknown step: {to_id}")

        return issues


class TableDataValidation(BaseModel if PYDANTIC_AVAILABLE else object):
    """Enhanced TableData model with validation."""

    if PYDANTIC_AVAILABLE:
        model_config = ConfigDict(validate_assignment=True)

    name: str = Field(..., description="Table name")
    display_name: str = Field(..., description="Human-readable table name")
    rows: List[Dict[str, str]] = Field(default_factory=list, description="Table data rows")
    columns: List[str] = Field(default_factory=list, description="Column names")
    primary_keys: List[str] = Field(default_factory=list, description="Primary key columns")
    foreign_keys: List[str] = Field(default_factory=list, description="Foreign key columns")

    if PYDANTIC_AVAILABLE:
        @field_validator('name', 'display_name')
        @classmethod
        def validate_names(cls, v):
            """Validate table names."""
            if not v or not isinstance(v, str):
                raise ValueError('Table name cannot be empty')
            return v.strip()

        @field_validator('columns')
        @classmethod
        def validate_columns(cls, v):
            """Validate column names."""
            if not isinstance(v, list):
                raise ValueError('Columns must be a list')

            # Check for duplicates
            if len(v) != len(set(v)):
                raise ValueError('Column names must be unique')

            return v

        @model_validator(mode='after')
        def validate_table_data(self):
            """Validate overall table data consistency."""
            rows = self.rows
            columns = self.columns

            if rows and not columns:
                # Auto-generate columns from first row
                if rows[0]:
                    self.columns = list(rows[0].keys())
                    columns = self.columns

            # Validate that all rows have consistent columns
            for i, row in enumerate(rows):
                if set(row.keys()) != set(columns):
                    missing = set(columns) - set(row.keys())
                    extra = set(row.keys()) - set(columns)
                    msg = f"Row {i} column mismatch."
                    if missing:
                        msg += f" Missing: {missing}."
                    if extra:
                        msg += f" Extra: {extra}."
                    raise ValueError(msg)

            # Validate keys exist in columns
            for key in self.primary_keys:
                if key not in columns:
                    raise ValueError(f'Primary key column "{key}" not found in table columns')

            for key in self.foreign_keys:
                if key not in columns:
                    raise ValueError(f'Foreign key column "{key}" not found in table columns')

            return self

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


class DatabaseSchemaValidation(BaseModel if PYDANTIC_AVAILABLE else object):
    """Enhanced DatabaseSchema model with validation."""

    if PYDANTIC_AVAILABLE:
        model_config = ConfigDict(validate_assignment=True)

    tables: Dict[str, TableDataValidation] = Field(default_factory=dict, description="Database tables")
    relationships: List[Dict[str, str]] = Field(default_factory=list, description="Table relationships")

    @property
    def active_tables(self) -> Dict[str, TableDataValidation]:
        """Get tables that have data."""
        return {name: table for name, table in self.tables.items() if table.has_data}

    def get_table_summary(self) -> Dict[str, Any]:
        """Get summary statistics for the database schema."""
        active = self.active_tables
        total_rows = sum(table.row_count for table in active.values())
        total_columns = sum(table.column_count for table in active.values())

        return {
            "total_tables": len(self.tables),
            "active_tables": len(active),
            "total_rows": total_rows,
            "total_columns": total_columns,
            "relationships": len(self.relationships),
            "table_details": {
                name: {"rows": table.row_count, "columns": table.column_count}
                for name, table in active.items()
            }
        }


class AnalysisResultValidation(BaseModel if PYDANTIC_AVAILABLE else object):
    """Enhanced AnalysisResult model with comprehensive validation."""

    if PYDANTIC_AVAILABLE:
        model_config = ConfigDict(validate_assignment=True)

    recipe_data: RecipeDataValidation = Field(..., description="Parsed recipe data")
    database_schema: DatabaseSchemaValidation = Field(..., description="Generated database schema")
    example_name: str = Field(..., description="Analysis example name")
    output_directory: str = Field(..., description="Output directory path")
    generation_timestamp: str = Field(default_factory=lambda: datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                                     description="When analysis was generated")

    if PYDANTIC_AVAILABLE:
        @field_validator('example_name')
        @classmethod
        def validate_example_name(cls, v):
            """Validate example name."""
            if not v or not isinstance(v, str):
                raise ValueError('Example name cannot be empty')
            return v.strip()

        @field_validator('output_directory')
        @classmethod
        def validate_output_directory(cls, v):
            """Validate output directory path."""
            if not v or not isinstance(v, str):
                raise ValueError('Output directory cannot be empty')

            # Ensure directory exists or can be created
            path = Path(v)
            try:
                path.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                raise ValueError(f'Cannot create output directory "{v}": {e}')

            return str(path.resolve())

        @field_validator('generation_timestamp')
        @classmethod
        def validate_timestamp(cls, v):
            """Validate timestamp format."""
            if not isinstance(v, str):
                raise ValueError('Timestamp must be a string')

            try:
                datetime.strptime(v, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                raise ValueError('Timestamp must be in format YYYY-MM-DD HH:MM:SS')

            return v

    @property
    def master_recipe_id(self) -> str:
        """Get master recipe ID from recipe data."""
        return self.recipe_data.master_recipe_id

    @property
    def table_counts(self) -> Dict[str, int]:
        """Get table counts from recipe data."""
        return self.recipe_data.get_table_counts()

    def validate_analysis_quality(self) -> Dict[str, Any]:
        """Perform comprehensive analysis quality validation."""
        quality_report = {
            "status": "valid",
            "score": 100,
            "issues": {"critical": [], "warnings": [], "info": []},
            "metrics": {}
        }

        # Check recipe data integrity
        data_issues = self.recipe_data.validate_data_integrity()
        quality_report["issues"]["warnings"].extend(data_issues["warnings"])
        quality_report["issues"]["critical"].extend(data_issues["errors"])

        # Check database schema quality
        schema_summary = self.database_schema.get_table_summary()
        quality_report["metrics"].update(schema_summary)

        # Quality scoring
        if quality_report["issues"]["critical"]:
            quality_report["status"] = "critical"
            quality_report["score"] = 0
        elif quality_report["issues"]["warnings"]:
            quality_report["status"] = "warning"
            quality_report["score"] = max(50, 100 - len(quality_report["issues"]["warnings"]) * 10)

        # Add completeness metrics
        table_counts = self.table_counts
        if table_counts["header"] == 0:
            quality_report["issues"]["warnings"].append("No recipe header data found")
        if table_counts["steps"] == 0:
            quality_report["issues"]["warnings"].append("No process steps found")
        if sum(table_counts.values()) == 0:
            quality_report["issues"]["critical"].append("No data extracted from recipe")

        return quality_report


# Export the models
RecipeData = RecipeDataValidation
TableData = TableDataValidation
DatabaseSchema = DatabaseSchemaValidation
AnalysisResult = AnalysisResultValidation