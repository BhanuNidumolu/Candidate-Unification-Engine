import json
import logging
import os
import tempfile
import streamlit as st

# Import backend pipeline steps
from pipeline.detector import detect_source_type
from pipeline.extractor import extract_from_pdf, extract_from_json, extract_from_txt
from pipeline.normalizer import normalize_profile
from pipeline.merger import merge_profiles
from pipeline.scorer import score_profile_confidence
from pipeline.projector import project_profile
from pipeline.validator import validate_profile

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("resume_pipeline.app")

# Page configuration
st.set_page_config(
    page_title="Unification Engine Specs",
    page_icon="⚡",
    layout="wide"
)

# Custom Premium Dark AI / Glassmorphic CSS Styling
custom_css = """
<style>
/* Global Page Background & Colors */
.stApp {
    background-color: #0B1220 !important;
    color: #F9FAFB !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}

/* Sidebar Custom Background & Border */
section[data-testid="stSidebar"] {
    background-color: #111827 !important;
    border-right: 1px solid rgba(255,255,255,0.08) !important;
    padding-top: 15px;
}

/* Sidebar selected left blue border styling */
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] {
    color: #F9FAFB !important;
    font-weight: 700 !important;
    font-size: 12px !important;
}

/* Premium Primary Action button with Gradient and Scale/Hover Animation */
div.stButton > button {
    background: linear-gradient(135deg, #2563EB, #3B82F6) !important;
    color: #F9FAFB !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 700 !important;
    font-size: 12.5px !important;
    padding: 8px 18px !important;
    box-shadow: 0 4px 12px rgba(59, 130, 246, 0.2) !important;
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
}
div.stButton > button:hover {
    background: #1D4ED8 !important;
    transform: scale(1.025) !important;
    box-shadow: 0 6px 18px rgba(59, 130, 246, 0.35) !important;
    color: white !important;
}

/* Secondary Button styling */
div.stButton > button[key*="reset"], div.stButton > button[key*="clear"] {
    background: #1F2937 !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    box-shadow: none !important;
}

/* JSON Code Editor / Text Area Design */
textarea {
    border-radius: 12px !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    font-family: 'Fira Code', 'Courier New', monospace !important;
    font-size: 11.5px !important;
    background-color: #111827 !important;
    color: #F9FAFB !important;
    padding: 10px !important;
    box-shadow: inset 0 2px 4px rgba(0,0,0,0.15) !important;
    transition: border-color 0.2s ease-in-out !important;
}
textarea:focus {
    border-color: #3B82F6 !important;
}

/* Table Styling for Audits (Zebra Rows & Rounded Container) */
table {
    border-collapse: collapse;
    width: 100%;
    background-color: #111827;
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid rgba(255,255,255,0.08);
    margin-bottom: 20px;
}
th {
    background-color: #1F2937 !important;
    color: #F9FAFB !important;
    font-size: 11px !important;
    font-weight: 700 !important;
    padding: 8px 12px !important;
    border-bottom: 1px solid rgba(255,255,255,0.08);
    text-align: left;
}
td {
    border-bottom: 1px solid rgba(255,255,255,0.04);
    padding: 8px 12px !important;
    font-size: 11px !important;
    color: #CBD5E1;
}
tr:nth-child(even) {
    background-color: rgba(255,255,255,0.02);
}

/* Streamlit Header Colors and Spacing */
h1, h2, h3, h4, h5, h6 {
    color: #F9FAFB !important;
    font-weight: 700 !important;
}
p, span, label, li {
    color: #CBD5E1 !important;
    font-weight: 400 !important;
}

/* Custom scrollbar */
::-webkit-scrollbar {
    width: 6px;
    height: 6px;
}
::-webkit-scrollbar-track {
    background: #0B1220;
}
::-webkit-scrollbar-thumb {
    background: rgba(255,255,255,0.1);
    border-radius: 3px;
}
::-webkit-scrollbar-thumb:hover {
    background: rgba(255,255,255,0.2);
}
</style>
"""
st.markdown(custom_css, unsafe_allow_html=True)

# 1. Top Hero Section with status badge
def draw_hero_header():
    header_html = """
    <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid rgba(255,255,255,0.08); padding-bottom: 12px; margin-bottom: 20px;">
        <div>
            <h1 style="font-size: 24px; font-weight: 800; color: #F9FAFB; margin: 0; padding: 0; letter-spacing: -0.5px;">Unification Engine</h1>
            <p style="font-size: 11px; color: #CBD5E1; margin: 2px 0 0 0; padding: 0; font-weight: 500;">
                Candidate Unification Pipeline &bull; Nidumolu Bhanu Prasad &bull; bhanunidumolu@gmail.com
            </p>
        </div>
        <div>
            <span style="font-size: 9px; font-weight: 800; color: #06B6D4; background-color: rgba(6, 182, 212, 0.15); border: 1px solid rgba(6, 182, 212, 0.3); padding: 4px 10px; border-radius: 12px; letter-spacing: 0.5px; text-transform: uppercase;">
                Pipeline: Online
            </span>
        </div>
    </div>
    """
    st.markdown(header_html, unsafe_allow_html=True)

draw_hero_header()

# 2. KPI Summary Cards Renderer (Glassmorphic cards)
def draw_kpi_cards(sources_count, candidates_count, confidence, validation_status):
    val_bg = "rgba(34, 197, 94, 0.15)" if validation_status == "PASSED" else "rgba(245, 158, 11, 0.15)"
    val_border = "rgba(34, 197, 94, 0.3)" if validation_status == "PASSED" else "rgba(245, 158, 11, 0.3)"
    val_text = "#22C55E" if validation_status == "PASSED" else "#F59E0B"
    
    html = f"""
    <div style="display: flex; gap: 14px; margin-bottom: 20px;">
        <div style="flex: 1; padding: 12px 16px; background-color: #111827; border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -1px rgba(0,0,0,0.06);">
            <div style="font-size: 9px; font-weight: bold; color: #CBD5E1; text-transform: uppercase; letter-spacing: 0.5px;">📁 Sources Ingested</div>
            <div style="font-size: 20px; font-weight: 700; color: #F9FAFB; margin-top: 4px;">{sources_count} File(s)</div>
        </div>
        <div style="flex: 1; padding: 12px 16px; background-color: #111827; border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -1px rgba(0,0,0,0.06);">
            <div style="font-size: 9px; font-weight: bold; color: #CBD5E1; text-transform: uppercase; letter-spacing: 0.5px;">🤝 Unified Profiles</div>
            <div style="font-size: 20px; font-weight: 700; color: #F9FAFB; margin-top: 4px;">{candidates_count} Candidate(s)</div>
        </div>
        <div style="flex: 1; padding: 12px 16px; background-color: #111827; border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -1px rgba(0,0,0,0.06);">
            <div style="font-size: 9px; font-weight: bold; color: #CBD5E1; text-transform: uppercase; letter-spacing: 0.5px;">📊 Aggregated Confidence</div>
            <div style="font-size: 20px; font-weight: 700; color: #F9FAFB; margin-top: 4px;">{confidence}</div>
        </div>
        <div style="flex: 1; padding: 12px 16px; background-color: #111827; border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -1px rgba(0,0,0,0.06);">
            <div style="font-size: 9px; font-weight: bold; color: #CBD5E1; text-transform: uppercase; letter-spacing: 0.5px;">🛡️ Validation Schema</div>
            <div style="font-size: 11px; font-weight: 800; color: {val_text}; background-color: {val_bg}; border: 1px solid {val_border}; padding: 3px 8px; border-radius: 6px; display: inline-block; margin-top: 6px; text-transform: uppercase; letter-spacing: 0.5px;">{validation_status}</div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

# Custom Status Alerts
def draw_alert(message, type="warning"):
    if type == "error":
        bg = "rgba(239, 68, 68, 0.12)"
        border = "rgba(239, 68, 68, 0.25)"
        text = "#EF4444"
        prefix = "❌"
    elif type == "warning":
        bg = "rgba(245, 158, 11, 0.12)"
        border = "rgba(245, 158, 11, 0.25)"
        text = "#F59E0B"
        prefix = "⚠️"
    elif type == "success":
        bg = "rgba(34, 197, 94, 0.12)"
        border = "rgba(34, 197, 94, 0.25)"
        text = "#22C55E"
        prefix = "✅"
    else:
        bg = "rgba(59, 130, 246, 0.12)"
        border = "rgba(59, 130, 246, 0.25)"
        text = "#3B82F6"
        prefix = "ℹ️"
        
    html = f"""
    <div style="background-color: {bg}; border: 1px solid {border}; color: {text}; padding: 10px 14px; border-radius: 8px; font-size: 11.5px; font-family: sans-serif; font-weight: 500; margin-bottom: 8px;">
        {prefix} {message}
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

# Load configuration into session state
if "config_json" not in st.session_state:
    try:
        with open("schemas/example_config.json", "r", encoding="utf-8") as f:
            st.session_state.config_json = f.read()
    except Exception:
        st.session_state.config_json = "{}"

# 3. Sidebar Layout (Ingestion Configuration Panel)
with st.sidebar:
    st.markdown("### 📁 Ingestion Controls")
    
    input_method = st.radio(
        "Select source data mode:",
        ["Use Preset Samples", "Upload Custom Resumes"]
    )
    
    selected_files = []
    temp_paths = []
    
    if input_method == "Use Preset Samples":
        st.caption("Toggle files to ingest:")
        c1 = st.checkbox("📄 sample_resume.pdf (PDF)", value=True)
        c2 = st.checkbox("🌐 sample_linkedin.json (JSON)", value=True)
        c3 = st.checkbox("📝 sample_resume.txt (TXT)", value=False)
        
        if c1:
            selected_files.append("samples/sample_resume.pdf")
        if c2:
            selected_files.append("samples/sample_linkedin.json")
        if c3:
            selected_files.append("samples/sample_resume.txt")
            
    else:
        uploaded_files = st.file_uploader(
            "Upload unstructured/structured profiles:",
            type=["pdf", "json", "txt"],
            accept_multiple_files=True
        )
        
        if uploaded_files:
            for uf in uploaded_files:
                suffix = os.path.splitext(uf.name)[1]
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                    tmp.write(uf.read())
                    temp_paths.append(tmp.name)
                    selected_files.append(tmp.name)
                    
    st.markdown("---")
    st.markdown("### 🎯 Projection Config Panel")
    
    config_input = st.text_area(
        "Schema configuration:",
        value=st.session_state.config_json,
        height=280
    )
    
    # Check JSON validity live
    parsed_config = None
    try:
        parsed_config = json.loads(config_input)
        st.session_state.config_json = config_input
    except Exception as e:
        st.error(f"Invalid JSON configuration: {e}")
        
    # Reset/Clear Cache Buttons
    st.markdown("<br/>", unsafe_allow_html=True)
    c_btn1, c_btn2 = st.columns(2)
    with c_btn1:
        if st.button("Reset Config", use_container_width=True, key="reset"):
            try:
                with open("schemas/example_config.json", "r", encoding="utf-8") as f:
                    st.session_state.config_json = f.read()
                st.rerun()
            except Exception as e:
                st.error(f"Reset failed: {e}")
    with c_btn2:
        if st.button("Clear Cache", use_container_width=True, key="clear"):
            st.cache_data.clear()
            draw_alert("App cache cleared.", "success")
            st.rerun()

# 4. Main Panel Layout (Analytics Phase)
if selected_files and parsed_config is not None:
    # ⚡ Run Pipeline trigger button
    if st.button("⚡ Run Unification Engine", type="primary"):
        with st.spinner("Executing pipeline phases..."):
            try:
                # Step 1 & 2: Ingest
                extracted = []
                for fp in selected_files:
                    st_type = detect_source_type(fp)
                    if st_type == "pdf":
                        prof = extract_from_pdf(fp)
                    elif st_type == "json":
                        prof = extract_from_json(fp)
                    else:
                        prof = extract_from_txt(fp)
                    extracted.append((prof, st_type))
                
                # Step 3: Normalize
                normalized = []
                for p, src in extracted:
                    n = normalize_profile(p)
                    normalized.append((n, src))
                    
                # Step 4: Merge
                merged = merge_profiles(normalized)
                
                # Step 5: Score
                scored = []
                for p in merged:
                    s = score_profile_confidence(p)
                    scored.append(s)
                    
                # Step 6 & 7: Project & Validate
                final_outputs = []
                canonical_backups = []
                
                for p in scored:
                    canonical_backups.append(p.copy())
                    proj = project_profile(p, parsed_config)
                    val = validate_profile(proj)
                    final_outputs.append(val)
                
                # Clean up temporary uploads
                for path in temp_paths:
                    try:
                        os.remove(path)
                    except Exception:
                        pass
                
                primary_proj = final_outputs[0] if final_outputs else {}
                primary_canon = canonical_backups[0] if canonical_backups else {}
                
                # Draw dynamic KPI summary cards
                val_status = "WARNINGS" if primary_proj.get("errors", []) else "PASSED"
                conf_val = primary_proj.get("confidence", {}).get("overall", 0.0)
                draw_kpi_cards(
                    sources_count=len(selected_files),
                    candidates_count=len(final_outputs),
                    confidence=f"{int(conf_val * 100)}%" if isinstance(conf_val, float) else "0%",
                    validation_status=val_status
                )
                
                draw_alert(f"Execution Log: Merged {len(selected_files)} source files into {len(final_outputs)} candidate profile(s).", "info")
                
                # Separation into neat tabs
                tab_proj, tab_canon, tab_prov, tab_val = st.tabs([
                    "🎯 Projected Profile Output",
                    "📦 Canonical Profile Structure",
                    "🛡️ Ingestion Provenance",
                    "⚠️ Validation Status"
                ])
                
                # Tab 1: Custom Projected Output
                with tab_proj:
                    st.markdown("### Runtime Output Shape")
                    st.caption("Reshaped at runtime using dynamic path mappings:")
                    st.json(primary_proj)
                    
                # Tab 2: Canonical Candidate Record
                with tab_canon:
                    st.markdown("### Internal Canonical Profile")
                    st.caption("The raw merged profile before customization:")
                    st.json(primary_canon)
                    
                # Tab 3: Provenance & Confidence Audits
                with tab_prov:
                    st.markdown("### Provenance & Confidence Audit logs")
                    
                    st.markdown("#### Ingestion Provenance Map")
                    prov = primary_proj.get("provenance", {})
                    if prov:
                        # Render structured table
                        st.table([{"Field Path": k, "Sources": v} for k, v in prov.items()])
                    else:
                        st.caption("Provenance disabled in configuration settings.")
                        
                    st.markdown("#### Field Confidence Details")
                    conf_map = primary_proj.get("confidence", {}).get("per_field", {})
                    if conf_map:
                        st.table([{"Field Path": k, "Score": v} for k, v in conf_map.items()])
                    else:
                        st.caption("Confidence scores disabled in configuration settings.")
                        
                # Tab 4: Validation Errors
                with tab_val:
                    st.markdown("### Validation Specifications")
                    errors = primary_proj.get("errors", [])
                    if errors:
                        st.markdown("#### Schema Violations Captured")
                        for err in errors:
                            draw_alert(err, "warning")
                    else:
                        draw_alert("Draft-7 JSON Schema Validation: Complete. No violations detected.", "success")
                        
            except Exception as e:
                draw_alert(f"Engine Unification Run Failed: {e}", "error")
                logger.error("App execution error: %s", e, exc_info=True)
    else:
        # Default placeholder before pipeline runs
        draw_alert("Select inputs and edit the runtime configuration in the sidebar, then click 'Run Unification Engine' to analyze.", "info")
else:
    draw_alert("Please configure input files in the sidebar configuration panel to proceed.", "warning")
