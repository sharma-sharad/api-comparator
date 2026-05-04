# API Comparison & Testing Framework 🔀
### *Automated validation for seamless API migrations and upgrades.*

---

## Executive Summary
Modernizing legacy systems is critical for business growth, but migrating APIs (from legacy SOAP to modern REST, or between different JSON schemas) introduces massive risk. Manually verifying that a new API returns the exact same data as the old one is incredibly time-consuming and prone to human error.

The **API Comparison Testing Framework** is an automated, high-performance tool designed to eliminate this risk. It allows QA engineers, developers, and functional testers to execute thousands of test cases across legacy and new APIs simultaneously, automatically identifying data discrepancies down to the exact field, and generating business-ready compliance reports.

---

## Key Business Value

1. **Accelerate Migrations & Upgrades**: Reduce manual QA time from weeks to minutes by executing bulk comparisons via CSV uploads.
2. **Eliminate Human Error**: Automated "Deep Diff" algorithms catch micro-discrepancies (like type changes or missing nested fields) that the human eye would miss.
3. **No-Code Operation**: Designed with a simple, intuitive web interface (Streamlit) so non-technical QA and business analysts can run tests and download reports without writing code.
4. **Future-Proof**: Supports both legacy (SOAP/XML) and modern (REST/JSON) protocols natively, allowing seamless bridging between old and new architectures.

---

## Core Capabilities

*   **Intelligent Response Mapping**: If the new API uses different field names than the legacy API (e.g., `user_id` is now `userId`), the framework can logically map them together prior to comparison, preventing false alarms.
*   **Deep Comparison Engine**: Ignores irrelevant differences (like dynamic timestamps or changing order of list items) to focus strictly on structural and data integrity.
*   **Distinct Request Configuration**: Send completely different request headers or payload bodies to the legacy system vs. the new system in a single test case.
*   **Audit & Reporting**: Generates immediate visual feedback and downloadable, detailed CSV reports for compliance, sign-offs, and bug tracking.

---

## High-Level Architecture
*How the framework processes data from start to finish.*

```mermaid
graph TD
    %% Styling
    classDef ui fill:#4f46e5,stroke:#312e81,stroke-width:2px,color:#fff;
    classDef input fill:#0891b2,stroke:#164e63,stroke-width:2px,color:#fff;
    classDef engine fill:#ea580c,stroke:#9a3412,stroke-width:2px,color:#fff;
    classDef api fill:#16a34a,stroke:#14532d,stroke-width:2px,color:#fff;
    classDef output fill:#9333ea,stroke:#581c87,stroke-width:2px,color:#fff;

    A[User Interface <br> Dashboard & Forms]:::ui
    
    subgraph Data Inputs
        B1[Bulk Upload <br> CSV Test Cases]:::input
        B2[Manual Input <br> Single Test Form]:::input
    end
    
    subgraph Core Execution Engine
        C[Request Dispatcher]:::engine
        D[Response Normalizer <br> JSON & XML to Standard Format]:::engine
        E[Field Mapping Engine <br> Translates Old to New Schema]:::engine
        F[Deep Diff Comparator <br> Identifies Data Discrepancies]:::engine
    end
    
    subgraph External Systems
        API1[(Legacy API <br> SOAP / REST)]:::api
        API2[(New API <br> REST)]:::api
    end
    
    subgraph Outputs
        O1[Visual Diff Breakdown]:::output
        O2[Downloadable QA Report]:::output
    end

    %% Flow
    A --> B1 & B2
    B1 --> C
    B2 --> C
    
    C -- Legacy Request --> API1
    C -- New Request --> API2
    
    API1 -- Legacy Response --> D
    API2 -- New Response --> D
    
    D --> E
    E --> F
    
    F --> O1 & O2
    O1 --> A
    O2 --> A
```

---

## User Workflow (Functional Flow)
*How a QA or Functional Tester interacts with the tool.*

```mermaid
sequenceDiagram
    actor User as QA / Analyst
    participant UI as Testing Dashboard
    participant Engine as Execution Engine
    participant APIs as Legacy & New APIs

    User->>UI: 1. Uploads CSV of Test Scenarios
    Note left of UI: CSV contains URLs, Inputs,<br>and Field Mappings.
    UI->>Engine: 2. Triggers Bulk Execution
    
    loop For each Test Case
        Engine->>APIs: 3. Sends Legacy Request
        APIs-->>Engine: Returns Legacy Data
        Engine->>APIs: 4. Sends New Request
        APIs-->>Engine: Returns New Data
        
        Note over Engine: 5. Engine translates Legacy Schema<br>to match New Schema (Mapping)
        Note over Engine: 6. Engine performs Deep Comparison<br>ignoring timestamps/dynamic IDs
    end
    
    Engine-->>UI: 7. Aggregates Results
    UI-->>User: 8. Displays Visual Match/Mismatch Dashboard
    User->>UI: 9. Downloads Final QA Report for Sign-off
```

---

## Who Benefits?

| Role | Benefit |
| :--- | :--- |
| **QA / Testing Teams** | Can execute thousands of test cases with a click. Visualizes exactly *what* broke down to the specific field level, replacing hours of manual Postman/SoapUI checking. |
| **Developers** | Get immediate, clear feedback on API migration tasks. Can rapidly verify if their new endpoint logic perfectly mirrors legacy behavior. |
| **Business / Product Owners** | Gains confidence in system migrations. Downloadable reports provide a clear audit trail for compliance and Go-Live sign-offs, ensuring zero data loss or corruption during upgrades. |
