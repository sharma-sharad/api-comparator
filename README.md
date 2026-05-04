# API Comparison & Testing Framework 🔀

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.9%2B-green.svg)

Automated validation for seamless API migrations and upgrades. This utility allows developers and QA teams to run bulk tests comparing legacy APIs against new APIs, intelligently identifying field differences and generating compliance reports.

## Features

- **Automated Bulk Testing**: Upload a CSV to execute thousands of test cases instantly.
- **Cross-Protocol Support**: Compare Legacy SOAP (XML) against Modern REST (JSON).
- **Intelligent Response Mapping**: Logically map legacy field names to new field names prior to comparison to eliminate false-negative errors.
- **Deep Comparison Engine**: Ignores irrelevant data (like dynamic timestamps) to focus strictly on structural and data integrity.
- **Dual Interfaces**: Includes both a web-based **Streamlit** app and a standalone **Desktop GUI** (macOS / Windows).

---

## 🏗️ Architecture

```mermaid
graph TD
    %% Styling
    classDef ui fill:#4f46e5,stroke:#312e81,stroke-width:2px,color:#fff;
    classDef input fill:#0891b2,stroke:#164e63,stroke-width:2px,color:#fff;
    classDef engine fill:#ea580c,stroke:#9a3412,stroke-width:2px,color:#fff;
    classDef api fill:#16a34a,stroke:#14532d,stroke-width:2px,color:#fff;
    classDef output fill:#9333ea,stroke:#581c87,stroke-width:2px,color:#fff;

    A[User Interfaces <br> Web or Desktop]:::ui
    
    subgraph Data Inputs
        B1[Bulk Upload <br> CSV Test Cases]:::input
        B2[Manual Input <br> Single Test Form]:::input
    end
    
    subgraph Core Execution Engine
        C[Request Dispatcher]:::engine
        D[Response Normalizer <br> JSON & XML to Dict]:::engine
        E[Field Mapping Engine <br> Translates Old to New Schema]:::engine
        F[Deep Diff Comparator <br> Identifies Data Discrepancies]:::engine
    end
    
    subgraph External APIs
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

## 🚦 Functional Workflow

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
        Note over Engine: 6. Engine performs Deep Comparison
    end
    
    Engine-->>UI: 7. Aggregates Results
    UI-->>User: 8. Displays Visual Dashboard
    User->>UI: 9. Downloads Final QA Report for Sign-off
```

---

## 🚀 Getting Started

First, clone this repository and install dependencies:
```bash
git clone https://github.com/your-username/api-comparator-tool.git
cd api-comparator-tool
```

### Option 1: Web Application (Streamlit)
Ideal for cloud deployment or running in a browser environment.

```bash
cd web-app
pip install -r requirements.txt
streamlit run app.py
```

### Option 2: Desktop Application (GUI)
A standalone native window built with CustomTkinter.

```bash
cd desktop-app
pip install -r requirements.txt
python desktop_app.py
```

#### Packaging the Desktop App for Distribution
You can create a standalone executable (`.exe` or `.app`) so users can run it without Python installed.
* **Mac**: `pyinstaller --noconfirm --onedir --windowed --name "API Tester" desktop_app.py`
* **Windows**: `pyinstaller --noconfirm --onefile --windowed --name "API Tester" desktop_app.py`
The output will be found in the `desktop-app/dist/` folder.

---

## 🛠️ How to use Response Mapping

When migrating APIs, the response structure often changes (e.g., camelCase to snake_case, or nested arrays). The **Response Field Mapping** feature solves this.

You provide a JSON dictionary where the `key` is the legacy field, and the `value` is the new field.

**Example Mapping:**
```json
{
  "userId": "user_identifier",
  "metadata.createdAt": "metadata.created_date",
  "old_root_level_field": "new_nested_object.field"
}
```
*Before comparison, the engine will safely mutate the legacy response to mirror the new structure, ensuring a perfect match is detected without throwing false alarms.*

---

## 🤝 Contributing
Contributions are welcome! Please open an issue or submit a Pull Request.

## 📄 License
This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
