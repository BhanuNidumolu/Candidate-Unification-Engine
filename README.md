# Resume Parsing Pipeline

A candidate profile unification pipeline built for the Eightfold.ai backend coding challenge. It ingests candidate data from structured (JSON) and unstructured (PDF, TXT) inputs, normalizes fields, merges matching duplicate profiles with provenance and confidence scores, and supports runtime-configurable output projections.

## 🛠️ Setup Instructions

Ensure Python 3.9+ is installed, then run the following in your terminal:

```bash
# 1. Install required packages
pip install -r requirements.txt reportlab

# 2. Download the spaCy English Named Entity Recognition (NER) model
python -m spacy download en_core_web_sm
```

---

## 🚀 Running the Pipeline

### 1. Default Canonical Output (Single Source)
Ingests and parses a single unstructured text resume, writing canonical data to `profile_txt.json`:
```bash
python main.py --input samples/sample_resume.txt --output profile_txt.json
```

### 2. Multi-Source Unification & Runtime Configuration (PDF + JSON)
Merges a PDF resume and structured LinkedIn JSON profile, applies the runtime projection template from `schemas/example_config.json`, and writes output to `profile_merged_projected.json`:
```bash
python main.py --input samples/sample_resume.pdf --input samples/sample_linkedin.json --config schemas/example_config.json --output profile_merged_projected.json
```
*Note: Use the `--verbose` flag to trace pipeline decisions in real-time.*

### 3. Optional Streamlit Web Demonstration Interface (UI)
Provides a visual web dashboard to select/upload resumes, edit the projection mapping configuration live, run the pipeline, and view validation, confidence, and provenance metrics:
```bash
python -m streamlit run app.py
```
*Note: This starts a local server at http://localhost:8501.*

---

## 🧪 Running Automated Tests

Run the test suite containing 21 tests covering extraction, normalization, merging, and edge cases:
```bash
python -m unittest discover -s tests -p "test_*.py"
```

---

## 📐 System Architecture

```mermaid
graph TD
    %% Styling definitions
    classDef ingest fill:#ECEFF1,stroke:#37474F,stroke-width:1px,color:#263238;
    classDef process fill:#E0F2F1,stroke:#004D40,stroke-width:1.5px,color:#004D40;
    classDef output fill:#E8EAF6,stroke:#1A237E,stroke-width:2px,color:#1A237E;
    
    subgraph Ingestion["Ingestion Phase"]
        PDF["📄 PDF Resume"]
        TXT["📝 Plain Text Resume"]
        JSON["🌐 LinkedIn JSON Profile"]
    end
    class PDF,TXT,JSON ingest;

    subgraph Pipeline["Unified Processing Pipeline"]
        direction TB
        DET["🔍 Step 1: Detect Format"]
        EXT["⚙️ Step 2: Extract Fields<br/>(spaCy NER + RegEx)"]
        NORM["✨ Step 3: Normalize Data<br/>(Dates, Phones, Skills)"]
        MERGE["🤝 Step 4: Candidate Merger<br/>(Priority: Email > Phone > Name)"]
        SCORE["📊 Step 5: Confidence Scorer<br/>(0.0 - 1.0 Field Weights)"]
    end
    class DET,EXT,NORM,MERGE,SCORE process;

    subgraph Projection["Runtime Delivery & Security"]
        PROJ["🎯 Step 6: Config Projector<br/>(Renaming / Path Subscripts)"]
        VAL["🛡️ Step 7: Schema Validator<br/>(jsonschema Draft-7)"]
    end
    class PROJ,VAL process;

    FINAL["📦 Final Projected Profile JSON<br/>(With Provenance & errors[])"]
    class FINAL output;

    %% Connect flows
    Ingestion --> DET
    DET --> EXT
    EXT --> NORM
    NORM --> MERGE
    MERGE --> SCORE
    SCORE --> PROJ
    PROJ --> VAL
    VAL --> FINAL
```

---

## 🌟 Key Edge Cases Handled

1. **Corrupted or Empty PDF**: Catches pdfplumber failures, logs warning details, and returns empty schemas instead of crashing.
2. **Malformed Phone Formats**: Standardizes phone inputs. Falls back to raw strings with low confidence scores (`0.3`) if unresolvable.
3. **No Overlapping Identifiers (Separation)**: Treats files as separate candidate profiles if they share no match keys (email, phone, or name).
4. **Year-Only Dates**: Intercepts `YYYY` inputs and normalizes to `YYYY-01` directly for determinism.
5. **Field-level Normalization**: Normalizes fields at the projection layer (e.g. `"normalize": "E164"` or `"normalize": "canonical"`).
6. **Enabling/Disabling Metadata**: Configures switches like `"include_confidence"` and `"include_provenance"` to include/omit metadata blocks.
7. **Missing Field Strategies**: Implements `"on_missing"` policies: `"null"` (maps to null), `"omit"` (removes key), or `"error"` (records warning to the errors array).
8. **Validation Safety**: Validation errors are collected gracefully in `"errors"`, enabling partial profile output without execution crashes.
