# input

**Recipe ID**: COMPLEX_CAKE_001

## Tables Generated

### Recipe Header & Formula
- **File**: `recipe_header_formula.csv`
- **Rows**: 33
- **Columns**: 11
- **Primary Keys**: MasterRecipe_ID
- **Foreign Keys**: Parameter_ElementID

### Recipe Elements
- **File**: `recipe_elements.csv`
- **Rows**: 15
- **Columns**: 5
- **Primary Keys**: recipe_path

### Recipe Element Parameters
- **File**: `recipe_element_parameters.csv`
- **Rows**: 26
- **Columns**: 9
- **Foreign Keys**: recipe_path, RecipeElement_ID

### Process Steps
- **File**: `recipe_steps.csv`
- **Rows**: 37
- **Columns**: 7
- **Primary Keys**: Step_ID
- **Foreign Keys**: recipe_path

### Process Transitions
- **File**: `recipe_transitions.csv`
- **Rows**: 22
- **Columns**: 7
- **Primary Keys**: Transition_ID
- **Foreign Keys**: FromID, ToID

## Data Structure Overview

This dataset represents a B2MML (Batch Markup Language) recipe parsed into relational tables for analysis. Each table captures different aspects of the manufacturing recipe:

- **Recipe Header & Formula**: Master recipe parameters and formula definitions
- **Recipe Elements**: Hierarchical recipe elements catalog
- **Recipe Element Parameters**: Parameters associated with specific elements
- **Process Steps**: Process steps with equipment and hierarchy
- **Process Transitions**: Process flow transitions between steps
