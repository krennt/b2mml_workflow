# input

**Recipe ID**: COFFEE_MATERIALS_001

## Tables Generated

### Recipe Header & Formula
- **File**: `recipe_header_formula.csv`
- **Rows**: 4
- **Columns**: 11
- **Primary Keys**: MasterRecipe_ID
- **Foreign Keys**: Parameter_ElementID

### Recipe Elements
- **File**: `recipe_elements.csv`
- **Rows**: 1
- **Columns**: 5
- **Primary Keys**: recipe_path

### Process Steps
- **File**: `recipe_steps.csv`
- **Rows**: 4
- **Columns**: 7
- **Primary Keys**: Step_ID
- **Foreign Keys**: recipe_path

### Process Transitions
- **File**: `recipe_transitions.csv`
- **Rows**: 3
- **Columns**: 7
- **Primary Keys**: Transition_ID
- **Foreign Keys**: FromID, ToID

### Material Definitions
- **File**: `material_definitions.csv`
- **Rows**: 6
- **Columns**: 7
- **Primary Keys**: MaterialDefinition_ID

### Material Properties
- **File**: `material_properties.csv`
- **Rows**: 10
- **Columns**: 6
- **Foreign Keys**: MaterialDefinition_ID

### Process Inputs
- **File**: `process_inputs.csv`
- **Rows**: 5
- **Columns**: 8
- **Foreign Keys**: Step_ID, MaterialDefinition_ID

### Process Outputs
- **File**: `process_outputs.csv`
- **Rows**: 5
- **Columns**: 8
- **Foreign Keys**: Step_ID, MaterialDefinition_ID

## Data Structure Overview

This dataset represents a B2MML (Batch Markup Language) recipe parsed into relational tables for analysis. Each table captures different aspects of the manufacturing recipe:

- **Recipe Header & Formula**: Master recipe parameters and formula definitions
- **Recipe Elements**: Hierarchical recipe elements catalog
- **Process Steps**: Process steps with equipment and hierarchy
- **Process Transitions**: Process flow transitions between steps
- **Material Definitions**: Material library with properties and storage
- **Material Properties**: Detailed material property specifications
- **Process Inputs**: Materials consumed by process steps
- **Process Outputs**: Materials produced by process steps
