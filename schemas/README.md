# Database Schemas

This directory contains database schema definitions and mappings derived from B2MML/BatchML examples.

## Schema Categories

### 1. Recipe Management Schemas
- **recipe_header**: Master recipe metadata and identifiers
- **recipe_parameters**: Formula parameters with types and units
- **recipe_elements**: Hierarchical recipe element definitions
- **recipe_hierarchy**: Parent-child relationships between elements

### 2. Process Flow Schemas
- **process_steps**: Individual process steps with equipment requirements
- **process_transitions**: Flow control between steps
- **equipment_requirements**: Equipment assignments per process step

### 3. Common Reference Tables
- **equipment_catalog**: Available equipment definitions
- **parameter_types**: Standard parameter classifications
- **unit_measures**: Standardized units of measurement

## Usage

These schemas serve as templates for implementing B2MML-based manufacturing execution systems in relational databases.

## Files (To be added as examples are analyzed)

- `recipe_management.sql` - Core recipe and formula tables
- `process_flow.sql` - Step and transition management
- `equipment_management.sql` - Equipment resource tables
- `reference_data.sql` - Lookup tables and constraints

## Design Principles

1. **Hierarchical Data Support**: Tables designed to handle nested recipe structures
2. **Referential Integrity**: Foreign key constraints maintain data consistency
3. **Extensibility**: Schema allows for custom parameters and equipment types
4. **Performance**: Indexed columns for efficient querying of large datasets
5. **Standards Compliance**: Column names and structures reflect B2MML terminology