"""Tests for data models."""

import pytest
from b2mml_analyzer.core.models import RecipeData, TableData, DatabaseSchema, AnalysisResult


class TestRecipeData:
    """Test cases for RecipeData model."""

    def test_recipe_data_initialization(self):
        """Test RecipeData initializes with empty lists."""
        data = RecipeData()

        assert data.header_rows == []
        assert data.element_rows == []
        assert data.master_recipe_id == ""
        assert data.example_name == ""

    def test_get_table_counts(self):
        """Test table count calculation."""
        data = RecipeData()
        data.header_rows = [{"col1": "val1"}, {"col1": "val2"}]
        data.element_rows = [{"col1": "val1"}]

        counts = data.get_table_counts()

        assert counts["header"] == 2
        assert counts["elements"] == 1
        assert counts["steps"] == 0


class TestTableData:
    """Test cases for TableData model."""

    def test_table_data_properties(self):
        """Test TableData properties."""
        rows = [
            {"col1": "val1", "col2": "val2"},
            {"col1": "val3", "col2": "val4"}
        ]
        columns = ["col1", "col2"]

        table = TableData(
            name="test_table",
            display_name="Test Table",
            rows=rows,
            columns=columns,
            primary_keys=["col1"]
        )

        assert table.row_count == 2
        assert table.column_count == 2
        assert table.has_data == True

    def test_empty_table_data(self):
        """Test empty table data."""
        table = TableData(
            name="empty_table",
            display_name="Empty Table",
            rows=[],
            columns=["col1", "col2"]
        )

        assert table.row_count == 0
        assert table.column_count == 2
        assert table.has_data == False


class TestDatabaseSchema:
    """Test cases for DatabaseSchema model."""

    def test_active_tables_filtering(self):
        """Test filtering of tables with data."""
        table_with_data = TableData(
            name="active_table",
            display_name="Active Table",
            rows=[{"col": "val"}],
            columns=["col"]
        )

        empty_table = TableData(
            name="empty_table",
            display_name="Empty Table",
            rows=[],
            columns=["col"]
        )

        schema = DatabaseSchema(tables={
            "active": table_with_data,
            "empty": empty_table
        })

        active_tables = schema.active_tables
        assert len(active_tables) == 1
        assert "active" in active_tables
        assert "empty" not in active_tables


class TestAnalysisResult:
    """Test cases for AnalysisResult model."""

    def test_analysis_result_properties(self):
        """Test AnalysisResult derived properties."""
        recipe_data = RecipeData()
        recipe_data.master_recipe_id = "TEST_001"
        recipe_data.header_rows = [{"col": "val"}]

        schema = DatabaseSchema(tables={})

        result = AnalysisResult(
            recipe_data=recipe_data,
            database_schema=schema,
            example_name="test_example"
        )

        assert result.master_recipe_id == "TEST_001"
        assert result.table_counts["header"] == 1