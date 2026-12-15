"""SovereignLab — main Streamlit entry point."""
import streamlit as st

st.set_page_config(
    page_title="SovereignLab",
    page_icon="🧪",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Design system ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Color tokens ── */
:root {
    --white:        #FFFFFF;
    --sky-mist:     #EAF5FC;
    --sky-blue:     #72BCE8;
    --sky-mid:      #5aaccf;
    --coral:        #F18B78;
    --coral-dark:   #d9674e;
    --slate:        #263F59;
    --slate-mid:    #3d5c78;
    --slate-sec:    #546e82;
    --slate-muted:  #7a97a8;
    --slate-faint:  #b0c8d6;
    --border:       #cde5f2;
    --border-mid:   #b2d5e8;
    --success:      #2a9d7f;
    --warning:      #d4821a;
    --error:        #c94040;
}

/* ── Chrome suppression ── */
#MainMenu, footer, header { visibility: hidden; height: 0; }
.stAppHeader { display: none !important; }
div[data-testid="stDecoration"] { display: none !important; }
.stDeployButton { display: none !important; }
div[data-testid="collapsedControl"] { display: none !important; }

/* ── App background ── */
.stApp { background: var(--white) !important; }
.block-container {
    padding: 1.8rem 2.4rem 2.4rem !important;
    max-width: 1200px !important;
}

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: var(--sky-mist) !important;
    border-right: 1.5px solid var(--border) !important;
    padding-top: 0 !important;
}
section[data-testid="stSidebar"] > div:first-child { padding-top: 0 !important; }

/* ── Sidebar radio → nav items ── */
section[data-testid="stSidebar"] .stRadio label[data-testid="stWidgetLabel"] {
    display: none !important;
}
section[data-testid="stSidebar"] .stRadio > div[data-baseweb="radio-group"] {
    gap: 1px !important;
}
section[data-testid="stSidebar"] .stRadio > div > div > label {
    display: flex !important;
    align-items: center !important;
    padding: 8px 14px 8px 16px !important;
    border-radius: 7px !important;
    cursor: pointer !important;
    margin: 1px 6px !important;
    color: var(--slate-sec) !important;
    font-size: 13.5px !important;
    font-weight: 400 !important;
    letter-spacing: 0.01em !important;
    border-left: 3px solid transparent !important;
    transition: background 0.1s, color 0.1s !important;
    gap: 0 !important;
}
section[data-testid="stSidebar"] .stRadio > div > div > label:hover {
    background: rgba(114,188,232,0.12) !important;
    color: var(--slate) !important;
}
/* Hide radio circle */
section[data-testid="stSidebar"] .stRadio > div > div > label > div:first-child {
    display: none !important;
}
/* Active label */
section[data-testid="stSidebar"] .stRadio > div > div [aria-checked="true"] + label,
section[data-testid="stSidebar"] .stRadio div[data-baseweb="radio"][aria-checked="true"] ~ label {
    background: var(--white) !important;
    color: var(--slate) !important;
    font-weight: 600 !important;
    border-left-color: var(--coral) !important;
}

/* ── Headings ── */
h1, h2, h3, h4, h5, h6 { color: var(--slate) !important; }
h1 { font-size: 1.5rem !important; font-weight: 700 !important; letter-spacing: -0.02em !important; }
h2 { font-size: 1.15rem !important; font-weight: 600 !important; letter-spacing: -0.01em !important; }
h3 { font-size: 1rem !important; font-weight: 600 !important; }

/* ── Body text ── */
p, li { color: var(--slate-sec) !important; font-size: 14px !important; line-height: 1.65 !important; }
span { color: var(--slate-sec) !important; }
label { color: var(--slate-mid) !important; font-size: 13.5px !important; }

/* ── Buttons ── */
.stButton > button {
    background: var(--coral) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 8px !important;
    font-size: 13.5px !important;
    font-weight: 600 !important;
    padding: 8px 20px !important;
    transition: background 0.12s !important;
    letter-spacing: 0.01em !important;
}
.stButton > button:hover { background: var(--coral-dark) !important; }
.stButton > button[kind="secondary"] {
    background: var(--white) !important;
    color: var(--slate) !important;
    border: 1.5px solid var(--border-mid) !important;
}
.stButton > button[kind="secondary"]:hover {
    background: var(--sky-mist) !important;
    border-color: var(--sky-blue) !important;
}

/* ── Inputs ── */
.stTextInput input, .stNumberInput input {
    background: var(--white) !important;
    border: 1.5px solid var(--border-mid) !important;
    border-radius: 7px !important;
    color: var(--slate) !important;
    font-size: 13.5px !important;
}
.stTextArea textarea {
    background: var(--white) !important;
    border: 1.5px solid var(--border-mid) !important;
    border-radius: 7px !important;
    color: var(--slate) !important;
    font-size: 13.5px !important;
    line-height: 1.6 !important;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: var(--sky-blue) !important;
    box-shadow: 0 0 0 3px rgba(114,188,232,0.18) !important;
}

/* ── Selectbox ── */
.stSelectbox div[data-baseweb="select"] > div {
    background: var(--white) !important;
    border: 1.5px solid var(--border-mid) !important;
    border-radius: 7px !important;
    color: var(--slate) !important;
}
.stSelectbox span { color: var(--slate) !important; }

/* ── Multiselect ── */
.stMultiSelect div[data-baseweb="select"] > div {
    background: var(--white) !important;
    border: 1.5px solid var(--border-mid) !important;
    border-radius: 7px !important;
}
.stMultiSelect span { color: var(--slate) !important; }

/* ── Slider ── */
.stSlider [data-baseweb="slider"] { margin-top: 4px !important; }
.stSlider [data-testid="stThumbValue"] { color: var(--slate) !important; }

/* ── Metric cards ── */
div[data-testid="metric-container"] {
    background: var(--sky-mist) !important;
    border: 1.5px solid var(--border) !important;
    border-radius: 10px !important;
    padding: 16px 20px !important;
}
div[data-testid="metric-container"] [data-testid="stMetricLabel"] {
    font-size: 11px !important;
    color: var(--slate-muted) !important;
    text-transform: uppercase !important;
    letter-spacing: 0.07em !important;
    font-weight: 600 !important;
}
div[data-testid="metric-container"] [data-testid="stMetricValue"] {
    font-size: 1.5rem !important;
    color: var(--slate) !important;
    font-weight: 700 !important;
    letter-spacing: -0.02em !important;
}
div[data-testid="metric-container"] [data-testid="stMetricDelta"] {
    font-size: 12px !important;
}

/* ── Dataframe ── */
.stDataFrame { border-radius: 10px !important; overflow: hidden !important; border: 1.5px solid var(--border) !important; }

/* ── Expanders ── */
details[data-testid="stExpander"] summary {
    background: var(--sky-mist) !important;
    border: 1.5px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--slate-mid) !important;
    font-size: 13.5px !important;
    padding: 10px 16px !important;
}
details[data-testid="stExpander"][open] summary { border-radius: 8px 8px 0 0 !important; }
details[data-testid="stExpander"] > div {
    border: 1.5px solid var(--border) !important;
    border-top: none !important;
    border-radius: 0 0 8px 8px !important;
    background: var(--white) !important;
    padding: 4px 0 !important;
}

/* ── Alerts ── */
div[data-testid="stAlert"] {
    border-radius: 8px !important;
    font-size: 13.5px !important;
    border-left-width: 3px !important;
}

/* ── Code blocks ── */
code {
    background: var(--sky-mist) !important;
    color: var(--slate) !important;
    border-radius: 5px !important;
    padding: 2px 6px !important;
    font-size: 12.5px !important;
    border: 1px solid var(--border) !important;
}
pre {
    background: var(--sky-mist) !important;
    border: 1.5px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--slate) !important;
}

/* ── Progress bar ── */
.stProgress > div > div { background: var(--sky-blue) !important; }
.stProgress > div { background: var(--border) !important; border-radius: 4px !important; }

/* ── Spinner ── */
.stSpinner > div { border-top-color: var(--sky-blue) !important; }

/* ── Download button ── */
.stDownloadButton > button {
    background: var(--white) !important;
    color: var(--slate-mid) !important;
    border: 1.5px solid var(--border-mid) !important;
    font-size: 13px !important;
    font-weight: 500 !important;
}
.stDownloadButton > button:hover {
    background: var(--sky-mist) !important;
    border-color: var(--sky-blue) !important;
    color: var(--slate) !important;
}

/* ── Checkbox ── */
.stCheckbox span { color: var(--slate-mid) !important; font-size: 13.5px !important; }

/* ── Separator ── */
hr { border-color: var(--border) !important; margin: 1.2rem 0 !important; }

/* ── Caption ── */
.stCaption, caption { color: var(--slate-muted) !important; font-size: 12px !important; }

/* ── Number input ── */
.stNumberInput button {
    background: var(--sky-mist) !important;
    border-color: var(--border-mid) !important;
    color: var(--slate) !important;
}

/* ── Radio (page-level, not sidebar) ── */
.main .stRadio > div > div > label {
    color: var(--slate-mid) !important;
    font-size: 13.5px !important;
}
</style>
""", unsafe_allow_html=True)

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
<div style="
    padding: 20px 16px 16px;
    border-bottom: 1.5px solid #cde5f2;
    margin-bottom: 10px;
">
    <div style="display:flex;align-items:center;gap:10px;">
        <span style="font-size:22px;">🧪</span>
        <div>
            <div style="color:#263F59;font-size:15px;font-weight:700;letter-spacing:-0.02em;">SovereignLab</div>
            <div style="color:#7a97a8;font-size:11px;margin-top:1px;letter-spacing:0.02em;">Local AI Studio</div>
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

    # Apply any pending navigation BEFORE the radio widget is instantiated.
    # _navigate() in views writes to "_pending_nav"; we transfer it here so we
    # never mutate "page_nav" after the widget already exists in this run.
    if "_pending_nav" in st.session_state:
        st.session_state["page_nav"] = st.session_state.pop("_pending_nav")

    st.markdown("""<div style="color:#b0c8d6;font-size:10px;text-transform:uppercase;
        letter-spacing:0.09em;font-weight:600;padding:4px 14px 6px;">Navigate</div>""",
        unsafe_allow_html=True)

    page = st.radio(
        "nav",
        key="page_nav",
        options=[
            "Overview",
            "Playground",
            "Evaluations",
            "Comparison",
            "Inference Lab",
            "Cost Analysis",
            "History",
            "Fine-Tuning",
            "Settings",
        ],
        format_func=lambda x: {
            "Overview":      "🏠  Home",
            "Playground":    "🎮  Playground",
            "Evaluations":   "📊  Evaluations",
            "Comparison":    "⚖️   Comparison",
            "Inference Lab": "🔬  Inference Lab",
            "Cost Analysis": "💰  Cost Analysis",
            "History":       "📚  History",
            "Fine-Tuning":   "🧠  Fine-Tuning",
            "Settings":      "⚙️   Settings",
        }[x],
        label_visibility="collapsed",
    )

    st.markdown("""<div style="
        position:absolute;bottom:16px;left:0;right:0;
        padding:12px 16px;
        border-top:1.5px solid #cde5f2;
        color:#b0c8d6;font-size:11px;line-height:1.6;
    ">Local-first · No telemetry<br>Ollama default backend</div>""",
        unsafe_allow_html=True)

# ── Routing ────────────────────────────────────────────────────────────────────
if page == "Overview":
    from views.overview import render
elif page == "Playground":
    from views.playground import render
elif page == "Evaluations":
    from views.evaluations import render
elif page == "Comparison":
    from views.comparison import render
elif page == "Inference Lab":
    from views.inference_lab import render
elif page == "Cost Analysis":
    from views.cost_analysis import render
elif page == "History":
    from views.history import render
elif page == "Fine-Tuning":
    from views.finetuning import render
elif page == "Settings":
    from views.settings import render

render()
