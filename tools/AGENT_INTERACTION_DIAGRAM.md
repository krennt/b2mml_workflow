# Agent Interaction Diagram

## Multi-Agent System Architecture

```mermaid
graph TD
    %% User Interface
    User[👤 User] -->|CLI Commands| Orch[🎯 Orchestration Agent]

    %% Core Processing Pipeline
    Orch -->|File Path| Input[📥 Input Processing Agent]
    Input -->|RecipeData| Validation[✅ Data Validation Agent]

    %% Schema and Transformation
    Schema[📊 Schema Management Agent] -.->|Schema Definitions| Transform[🔄 Data Transformation Agent]
    Validation -->|Validated Data| Transform

    %% Output Generation
    Transform -->|AnalysisResult| Output[📄 Output Generation Agent]
    Transform -->|AnalysisResult| Report[📋 Report Generation Agent]

    %% Results back to orchestrator
    Output -->|CSV Files| Orch
    Report -->|HTML Reports| Orch
    Orch -->|Results Summary| User

    %% Error and Progress Flow
    Input -.->|Progress/Errors| Orch
    Validation -.->|Progress/Errors| Orch
    Transform -.->|Progress/Errors| Orch
    Output -.->|Progress/Errors| Orch
    Report -.->|Progress/Errors| Orch

    %% Configuration Flow
    Schema -->|Table Schemas| Output
    Schema -->|Template Config| Report

    %% Styling
    classDef agent fill:#e1f5fe,stroke:#0277bd,stroke-width:2px
    classDef user fill:#f3e5f5,stroke:#7b1fa2,stroke-width:2px
    classDef data fill:#e8f5e8,stroke:#2e7d32,stroke-width:2px

    class Orch,Input,Validation,Schema,Transform,Output,Report agent
    class User user
    class RecipeData,AnalysisResult data
```

## Agent Communication Patterns

### 1. Request-Response Pattern
```mermaid
sequenceDiagram
    participant O as Orchestrator
    participant I as Input Agent
    participant V as Validation Agent
    participant T as Transform Agent

    O->>I: parse_file(path)
    I->>I: Parse XML/JSON
    I-->>O: RecipeData

    O->>V: validate(RecipeData)
    V->>V: Run Pydantic validation
    V-->>O: ValidatedData + QualityReport

    O->>T: analyze(ValidatedData)
    T->>T: Transform to tables
    T-->>O: AnalysisResult
```

### 2. Error Propagation
```mermaid
sequenceDiagram
    participant O as Orchestrator
    participant A as Agent
    participant F as Fallback System

    O->>A: request
    A->>A: Process...
    A-->>O: error

    O->>O: Evaluate error severity

    alt Critical Error
        O->>F: fallback_request
        F-->>O: fallback_result
    else Recoverable Error
        O->>A: retry_request
        A-->>O: success/failure
    else Non-critical Error
        O->>O: Continue with warnings
    end
```

### 3. Parallel Execution
```mermaid
sequenceDiagram
    participant O as Orchestrator
    participant T as Transform Agent
    participant Out as Output Agent
    participant Rep as Report Agent

    O->>T: analyze(data)
    T-->>O: AnalysisResult

    par Generate Outputs
        O->>Out: generate_csv(result)
        Out->>Out: Create CSV files
        Out-->>O: csv_files
    and Generate Reports
        O->>Rep: generate_html(result)
        Rep->>Rep: Render templates
        Rep-->>O: html_reports
    end

    O->>O: Combine results
```

## Failure Mode Scenarios

### 1. Agent Timeout Scenario
```mermaid
sequenceDiagram
    participant O as Orchestrator
    participant A as Slow Agent
    participant M as Monitor

    O->>A: request (timeout=30s)
    O->>M: start_monitoring(request_id)

    loop Every 5 seconds
        M->>M: Check agent health
        M->>O: progress_update
    end

    Note over A: Agent takes 35 seconds
    M->>O: timeout_warning
    O->>A: cancel_request
    O->>O: Initiate fallback procedure
```

### 2. Data Corruption Detection
```mermaid
sequenceDiagram
    participant I as Input Agent
    participant V as Validation Agent
    participant O as Orchestrator
    participant U as User

    I->>V: RecipeData (corrupted)
    V->>V: Run validation
    V->>V: Detect schema violations
    V-->>O: ValidationError + Details

    O->>O: Assess error severity

    alt Recoverable Corruption
        O->>U: Warning + Partial Results
    else Severe Corruption
        O->>U: Error + Suggestions
    end
```

### 3. Resource Exhaustion
```mermaid
sequenceDiagram
    participant O as Orchestrator
    participant A as Agent Pool
    participant M as Memory Monitor
    participant GC as Garbage Collector

    O->>A: Large batch request
    A->>A: Process items...
    M->>M: Monitor memory usage

    M->>O: High memory warning (80%)
    O->>A: Reduce batch size

    M->>O: Critical memory (95%)
    O->>GC: Force garbage collection
    O->>A: Pause processing

    GC-->>O: Memory freed
    O->>A: Resume processing
```

## Agent State Management

### 1. Stateless Agent Pattern
```mermaid
graph LR
    subgraph "Request Context"
        RC[Request Context]
        RC --> RID[Request ID]
        RC --> UD[User Data]
        RC --> CFG[Config]
    end

    subgraph "Agent"
        A[Agent Instance]
        A --> P[Process Method]
        P --> R[Result]
    end

    RC --> A
    A --> RC2[Updated Context]
    RC2 --> R

    style A fill:#e1f5fe
    style RC fill:#fff3e0
    style RC2 fill:#e8f5e8
```

### 2. Cache Management Strategy
```mermaid
graph TD
    subgraph "Schema Agent"
        SA[Schema Agent]
        SA --> CC[Configuration Cache]
        SA --> SC[Schema Cache]
    end

    subgraph "Cache Management"
        CC --> TTL[TTL Expiration]
        SC --> LRU[LRU Eviction]
        TTL --> RELOAD[Reload Config]
        LRU --> EVICT[Evict Old Schemas]
    end

    subgraph "Memory Monitoring"
        MEM[Memory Monitor] --> WARN[Memory Warning]
        WARN --> CLEAR[Clear Caches]
    end

    CLEAR --> CC
    CLEAR --> SC

    style SA fill:#e1f5fe
    style CC fill:#fff3e0
    style SC fill:#fff3e0
```

## Performance Optimization Patterns

### 1. Agent Pool Pattern
```mermaid
graph LR
    subgraph "Request Queue"
        Q[Request Queue]
        Q --> R1[Request 1]
        Q --> R2[Request 2]
        Q --> R3[Request 3]
    end

    subgraph "Agent Pool"
        AP[Agent Pool Manager]
        AP --> A1[Agent 1]
        AP --> A2[Agent 2]
        AP --> A3[Agent 3]
    end

    R1 --> A1
    R2 --> A2
    R3 --> A3

    A1 --> RES1[Result 1]
    A2 --> RES2[Result 2]
    A3 --> RES3[Result 3]

    style AP fill:#e1f5fe
    style Q fill:#fff3e0
```

### 2. Circuit Breaker Pattern
```mermaid
stateDiagram-v2
    [*] --> Closed: Agent healthy

    Closed --> Open: Failure threshold exceeded
    Closed --> Closed: Successful requests

    Open --> HalfOpen: Timeout expired
    Open --> Open: Requests blocked

    HalfOpen --> Closed: Test request succeeds
    HalfOpen --> Open: Test request fails

    note right of Open
        All requests fail fast
        Fallback mechanism active
    end note

    note right of HalfOpen
        Single test request allowed
        Decision point for recovery
    end note
```

This comprehensive agent interaction design provides a robust foundation for implementing the multi-agent system while clearly identifying potential failure modes and mitigation strategies.