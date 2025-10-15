# Multi-Agent System Design for B2MML Analyzer

**Project**: B2MML Analyzer v2.0
**Date**: October 13, 2025
**Purpose**: Design optimal agent boundaries for modular B2MML analysis workflows

## 📋 Current Workflow Analysis

Based on the Phase 3 modular structure, the B2MML Analyzer follows this workflow:

```
Input File → Parse → Validate → Analyze → Generate Tables → Create Reports → Output
```

**Current Modules**:
- `core/parser.py` - XML/JSON parsing and data extraction
- `core/analyzer.py` - Business logic coordination
- `core/models.py` - Data models and validation
- `database/schema.py` - Table schema management
- `database/generator.py` - CSV generation and export
- `output/html_generator.py` - HTML report generation
- `output/template_engine.py` - Jinja2 template rendering
- `cli/main.py` - User interface and coordination

## 🤖 Proposed Multi-Agent System

### Agent 1: Input Processing Agent
**Scope**: File parsing, format detection, and data extraction
**Responsibility**: Transform raw B2MML files into structured data

**Arguments for Scope**:
- **Domain Expertise**: Specialized in B2MML/BatchML XML/JSON formats
- **Single Responsibility**: Only handles data ingestion, no business logic
- **Clear Boundaries**: Input is file path, output is structured RecipeData
- **Error Isolation**: Parsing errors contained within this agent
- **Efficiency**: Can cache parsed data and detect format changes

**Components**:
- `core/parser.py` - XML/JSON parsing logic
- Format validation and error handling
- Data extraction and normalization

**Input**: File path (XML/JSON)
**Output**: `RecipeData` object with normalized structure

### Agent 2: Data Validation Agent
**Scope**: Data quality validation, type checking, and consistency verification
**Responsibility**: Ensure data integrity before processing

**Arguments for Scope**:
- **Quality Assurance**: Specialized in data validation patterns
- **Cross-cutting Concern**: All downstream agents benefit from validated data
- **Performance**: Early validation prevents expensive downstream failures
- **Modularity**: Validation rules can be updated independently
- **Small but Critical**: Focused scope with high-value output

**Components**:
- `core/pydantic_models.py` - Pydantic validation models
- Data quality assessment methods
- Consistency checking across recipe elements

**Input**: `RecipeData` object (raw)
**Output**: `RecipeData` object (validated) + quality report

### Agent 3: Schema Management Agent
**Scope**: Table schema definitions, relationship management, and database structure
**Responsibility**: Maintain and provide database schema knowledge

**Arguments for Scope**:
- **Configuration Management**: Centralized schema definitions
- **Relationship Expertise**: Complex table relationships require specialization
- **Version Control**: Schema changes need careful coordination
- **Separation of Concerns**: Schema logic separate from data processing
- **Reusability**: Schema definitions used by multiple downstream agents

**Components**:
- `database/schema.py` - Table schema definitions
- `config/tables.yaml` - Configuration-driven schema
- `config/relationships.yaml` - Relationship definitions
- `config/loader.py` - Configuration loading

**Input**: Schema configuration requests
**Output**: Table schemas, relationships, and metadata

### Agent 4: Data Transformation Agent
**Scope**: Business logic, recipe analysis, and data transformation
**Responsibility**: Convert validated recipe data into database tables

**Arguments for Scope**:
- **Business Logic**: Core domain knowledge about recipe analysis
- **Data Processing**: Complex transformation operations require focus
- **Algorithm Optimization**: Recipe parsing algorithms need specialization
- **State Management**: Maintains analysis context and hierarchy
- **Medium Complexity**: Substantial enough to warrant dedicated agent

**Components**:
- `core/analyzer.py` - Main analysis coordination
- Recipe hierarchy processing
- Material flow analysis
- Process step extraction

**Input**: Validated `RecipeData` + Schema definitions
**Output**: `AnalysisResult` with structured tables

### Agent 5: Output Generation Agent
**Scope**: File generation, CSV export, and data serialization
**Responsibility**: Create CSV files and structured data outputs

**Arguments for Scope**:
- **Output Formatting**: Specialized in data serialization formats
- **File Management**: Handles directory structure and file operations
- **Efficiency**: Optimized for bulk data writing operations
- **Error Recovery**: Handles disk I/O failures gracefully
- **Clean Interface**: Simple input/output contract

**Components**:
- `database/generator.py` - CSV generation logic
- File I/O operations and directory management
- Data serialization and formatting

**Input**: `AnalysisResult` + output directory path
**Output**: CSV files and structured data exports

### Agent 6: Report Generation Agent
**Scope**: HTML reports, templates, and presentation
**Responsibility**: Create visual reports and documentation

**Arguments for Scope**:
- **Presentation Layer**: Specialized in user-facing report generation
- **Template Management**: Complex template rendering requires focus
- **Visual Design**: HTML/CSS expertise for professional reports
- **Interactive Features**: Mermaid diagrams and dynamic content
- **User Experience**: Report quality directly impacts user satisfaction

**Components**:
- `output/html_generator.py` - HTML report coordination
- `output/template_engine.py` - Jinja2 template rendering
- `templates/` directory - Template assets and styling

**Input**: `AnalysisResult` + template preferences
**Output**: HTML reports and visual documentation

### Agent 7: Orchestration Agent
**Scope**: Workflow coordination, CLI interface, and agent communication
**Responsibility**: Coordinate agents and provide user interface

**Arguments for Scope**:
- **Workflow Management**: Coordinates complex multi-agent workflows
- **User Interface**: Provides consistent CLI experience
- **Error Handling**: Manages failures across agent boundaries
- **Progress Tracking**: Monitors and reports workflow progress
- **Configuration**: Manages global settings and preferences

**Components**:
- `cli/main.py` - Click-based CLI interface
- Agent coordination and communication
- Progress reporting and user feedback
- Error handling and recovery

**Input**: User commands and preferences
**Output**: Coordinated workflow execution and user feedback

## 🔄 Agent Interaction Patterns

### Primary Workflow (Happy Path)
```
Orchestration Agent
    ↓ (file_path)
Input Processing Agent
    ↓ (RecipeData)
Data Validation Agent
    ↓ (Validated RecipeData + QualityReport)
Schema Management Agent ←→ Data Transformation Agent
    ↓ (AnalysisResult)
    ├→ Output Generation Agent → CSV Files
    └→ Report Generation Agent → HTML Reports
    ↓
Orchestration Agent (Results Summary)
```

### Agent Communication Protocol

#### 1. Message Passing Interface
```python
class AgentMessage:
    agent_id: str
    message_type: str  # 'request', 'response', 'error', 'progress'
    payload: Any
    timestamp: datetime
    correlation_id: str
```

#### 2. Request-Response Pattern
```python
# Example: Schema request
request = AgentMessage(
    agent_id="transformation",
    message_type="request",
    payload={"operation": "get_table_schema", "table": "recipe_steps"},
    correlation_id="uuid-123"
)

response = schema_agent.handle_request(request)
```

#### 3. Event-Driven Updates
```python
# Progress events for long-running operations
progress_event = AgentMessage(
    agent_id="input_processing",
    message_type="progress",
    payload={"stage": "parsing_xml", "progress": 45},
    correlation_id="uuid-123"
)
```

### Error Propagation Strategy

#### 1. Graceful Degradation Chain
- **Input Agent Failure**: Falls back to legacy parsing
- **Validation Agent Failure**: Proceeds with warnings
- **Schema Agent Failure**: Uses embedded default schemas
- **Transformation Failure**: Returns partial results
- **Output Agent Failure**: Retries with simplified formats
- **Report Agent Failure**: Falls back to basic HTML

#### 2. Error Recovery Patterns
```python
class AgentErrorHandler:
    def handle_error(self, error: Exception, context: dict) -> RecoveryAction:
        if isinstance(error, ValidationError):
            return RecoveryAction.CONTINUE_WITH_WARNINGS
        elif isinstance(error, SchemaError):
            return RecoveryAction.USE_DEFAULT_SCHEMA
        elif isinstance(error, IOError):
            return RecoveryAction.RETRY_WITH_BACKOFF
        else:
            return RecoveryAction.ESCALATE_TO_ORCHESTRATOR
```

### Performance Optimization

#### 1. Caching Strategy
- **Schema Agent**: Cache loaded configurations
- **Input Agent**: Cache parsed data for repeated analysis
- **Validation Agent**: Cache validation rules compilation
- **Template Agent**: Cache compiled templates

#### 2. Parallel Execution
```python
# Independent operations can run in parallel
async def generate_outputs(analysis_result):
    csv_task = output_agent.generate_csv(analysis_result)
    html_task = report_agent.generate_html(analysis_result)

    csv_files, html_report = await asyncio.gather(csv_task, html_task)
    return csv_files, html_report
```

## ⚠️ Potential Shortcomings and Failure Modes

### 1. **Agent Communication Overhead**

**Problem**: Message passing between agents introduces latency and complexity
**Symptoms**:
- Slower performance compared to monolithic approach
- Complex debugging across agent boundaries
- Increased memory usage from message queuing

**Manifestation in Workflow**:
```python
# Instead of direct function call:
result = analyze_recipe(data)  # ~50ms

# Multi-agent requires:
request → input_agent → validation_agent → transformation_agent  # ~200ms
```

**Mitigation**:
- Use in-process message passing (not network calls)
- Implement agent fusion for critical paths
- Profile and optimize hot paths

### 2. **Data Serialization Tax**

**Problem**: Converting data between agents requires serialization/deserialization
**Symptoms**:
- Memory copying overhead for large datasets
- Type conversion errors at agent boundaries
- Increased GC pressure from object creation

**Manifestation in Workflow**:
```python
# Large B2MML files (>100MB) cause:
RecipeData → JSON → RecipeData → ValidationResult → JSON → AnalysisResult
# Each conversion: ~10-50ms + memory allocation
```

**Mitigation**:
- Use shared memory for large datasets
- Implement zero-copy data structures
- Add size-based routing (small=multi-agent, large=monolithic)

### 3. **Error Attribution Complexity**

**Problem**: Failures can occur at any agent boundary, making debugging difficult
**Symptoms**:
- Stack traces span multiple agents
- Root cause analysis requires correlation across logs
- Partial failures create inconsistent states

**Manifestation in Workflow**:
```python
# User sees: "HTML report generation failed"
# Actual problem: Schema agent returned invalid relationship config
# Debug requires: Orchestrator → Report → Template → Schema agent logs
```

**Mitigation**:
- Implement distributed tracing with correlation IDs
- Add comprehensive logging at agent boundaries
- Create agent health monitoring and diagnostics

### 4. **Configuration Synchronization**

**Problem**: Agent configurations can become inconsistent
**Symptoms**:
- Schema agent using different table definitions than transformation agent
- Validation rules out of sync with schema requirements
- Template agent missing required data fields

**Manifestation in Workflow**:
```python
# Schema agent loads tables.yaml v1.2
# Transformation agent still using cached v1.1 schema
# Result: Missing columns in generated CSV files
```

**Mitigation**:
- Implement configuration versioning and change detection
- Use centralized configuration management
- Add configuration validation across agent boundaries

### 5. **Agent State Management**

**Problem**: Agents may need to maintain state across requests
**Symptoms**:
- Memory leaks from accumulated state
- Race conditions in concurrent processing
- Inconsistent behavior across workflow runs

**Manifestation in Workflow**:
```python
# Schema agent caches 100 different table configurations
# Memory usage grows: 50MB → 200MB → 500MB over time
# Eventually: OutOfMemoryError during large batch processing
```

**Mitigation**:
- Implement stateless agents with explicit context passing
- Add memory monitoring and garbage collection
- Use bounded caches with LRU eviction

### 6. **Agent Discovery and Routing**

**Problem**: Orchestrator needs to know which agent handles which operations
**Symptoms**:
- Hardcoded agent routing creates brittleness
- New agents require orchestrator code changes
- Agent failures cause workflow failures

**Manifestation in Workflow**:
```python
# Adding new "Quality Assessment Agent" requires:
# 1. Update orchestrator routing logic
# 2. Modify message contracts
# 3. Update error handling paths
# 4. Change integration tests
```

**Mitigation**:
- Implement agent registry with capability discovery
- Use message routing based on content type
- Add circuit breakers for agent failures

### 7. **Transaction and Consistency**

**Problem**: Multi-agent workflows lack ACID properties
**Symptoms**:
- Partial outputs when middle agents fail
- Inconsistent state between CSV and HTML outputs
- No rollback capability for failed workflows

**Manifestation in Workflow**:
```python
# Workflow fails after CSV generation but before HTML generation
# Result: CSV files exist but no HTML report
# User confusion: "Why do I have tables but no report?"
```

**Mitigation**:
- Implement saga pattern for workflow compensation
- Add atomic output generation (all-or-nothing)
- Create cleanup procedures for partial failures

## 🎯 Implementation Strategy

### Phase 1: Agent Foundation
1. **Message Infrastructure**: Implement agent communication protocol
2. **Base Agent Class**: Create common agent interface and lifecycle
3. **Orchestration Framework**: Build workflow coordination system

### Phase 2: Core Agents
1. **Input Processing Agent**: Migrate parser logic with caching
2. **Schema Management Agent**: Extract schema management with versioning
3. **Data Transformation Agent**: Modularize analysis logic

### Phase 3: Output Agents
1. **Output Generation Agent**: Parallelize CSV generation
2. **Report Generation Agent**: Optimize template rendering
3. **Performance Optimization**: Add caching and parallel execution

### Phase 4: Advanced Features
1. **Monitoring and Observability**: Add distributed tracing
2. **Agent Health Management**: Implement circuit breakers
3. **Auto-scaling**: Dynamic agent instantiation based on load

## 📊 Cost-Benefit Analysis

### Benefits
- **Modularity**: Easier to maintain and extend individual components
- **Scalability**: Agents can be scaled independently based on load
- **Fault Isolation**: Failures contained within agent boundaries
- **Specialization**: Each agent optimized for specific domain
- **Testability**: Isolated testing of individual components

### Costs
- **Complexity**: Increased architectural complexity and debugging difficulty
- **Performance**: Communication overhead and serialization costs
- **Development**: More complex development and deployment procedures
- **Monitoring**: Need for distributed system monitoring capabilities

### Recommendation
**Hybrid Approach**: Implement multi-agent system with monolithic fallback
- Use multi-agent for complex workflows requiring parallelization
- Fall back to monolithic processing for simple, high-performance cases
- Provide configuration option for users to choose processing mode

## ✅ Conclusion

The multi-agent approach provides significant benefits for the B2MML Analyzer's modular architecture, but requires careful implementation to avoid common distributed system pitfalls. The key is to:

1. **Start Simple**: Begin with in-process agents before considering distribution
2. **Measure Performance**: Profile carefully to ensure acceptable overhead
3. **Design for Failure**: Implement comprehensive error handling and recovery
4. **Maintain Escape Hatch**: Keep monolithic option for critical use cases

The proposed 7-agent architecture provides optimal balance between modularity and complexity, with clear boundaries and interaction patterns that align with the existing codebase structure.