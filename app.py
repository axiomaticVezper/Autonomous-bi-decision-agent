"""
Autonomous BI & Decision Agent — Executive Dashboard
====================================================
Full-page parallax space-galaxy background with top-level navigation.
"""

import base64
import os
import time
import streamlit as st
import pandas as pd

from backend_engine import ExasolDataEngine
from agent_observer import AnomalyObserver
from agent_investigator import RootCauseInvestigator
from agent_executor import ActionExecutor, ActionVerifier

# ── Helpers ───────────────────────────────────────────────────────────
STATIC = os.path.join(os.path.dirname(__file__), "static")

def _b64(name):
    with open(os.path.join(STATIC, name), "rb") as f:
        return base64.b64encode(f.read()).decode()

@st.cache_data
def bg_b64():
    return _b64("hero_bg.jpg")

# ── Page config ───────────────────────────────────────────────────────
st.set_page_config(
    page_title="ExaAgent — Autonomous BI",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="collapsed",   # start collapsed — nav is top-level
)

# ══════════════════════════════════════════════════════════════════════
# CSS — Full-page parallax galaxy + glassmorphism + professional fonts
# ══════════════════════════════════════════════════════════════════════
BG = bg_b64()

st.markdown(f"""
<style>
/* ── Fonts ─────────────────────────────────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=Space+Grotesk:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {{
    --font-display: 'Space Grotesk', sans-serif;
    --font-body:    'Inter', sans-serif;
    --font-mono:    'JetBrains Mono', monospace;
    --purple:       #8B5CF6;
    --violet:       #A78BFA;
    --glass:        rgba(10, 6, 30, 0.55);
    --glass-border: rgba(139, 92, 246, 0.14);
}}

/* ═══════════════════════════════════════════════════════════════ */
/*  FULL-PAGE PARALLAX GALAXY BACKGROUND                          */
/*  Image stays FIXED, content scrolls over it                    */
/* ═══════════════════════════════════════════════════════════════ */
.stApp {{
    background-image: url("data:image/jpeg;base64,{BG}");
    background-attachment: fixed;
    background-position: center center;
    background-size: cover;
    background-repeat: no-repeat;
    background-color: #030014;
    color: #E2E8F0;
}}

/* Dark overlay so text is readable over the galaxy */
[data-testid="stAppViewContainer"] {{
    background: linear-gradient(
        180deg,
        rgba(3, 0, 18, 0.55) 0%,
        rgba(3, 0, 18, 0.7) 40%,
        rgba(3, 0, 18, 0.8) 100%
    ) !important;
}}
[data-testid="stHeader"] {{
    background: transparent !important;
}}

/* ── Hide Streamlit chrome ─────────────────────────────────────── */
#MainMenu, footer, [data-testid="stToolbar"],
[data-testid="stDecoration"] {{
    display: none !important;
}}

/* ── Keep sidebar toggle button visible ────────────────────────── */
[data-testid="stSidebar"] {{
    background: rgba(5, 2, 18, 0.95) !important;
    border-right: 1px solid rgba(139,92,246,0.1) !important;
}}
[data-testid="stSidebar"] * {{
    font-family: var(--font-body) !important;
}}
button[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] {{
    color: #A78BFA !important;
    background: rgba(10,5,30,0.8) !important;
    border-radius: 8px !important;
}}

/* ── Typography ────────────────────────────────────────────────── */
h1,h2,h3,h4,h5,h6 {{
    font-family: var(--font-display) !important;
    color: #F1F5F9 !important;
}}
p, span, li, td, th, label, div {{
    font-family: var(--font-body) !important;
}}
code, pre {{
    font-family: var(--font-mono) !important;
}}

/* ── Top Navigation Pills ──────────────────────────────────────── */
div[data-testid="stHorizontalBlock"]:has(> div > div > [data-testid="stRadio"]) {{
    background: rgba(10, 6, 30, 0.6);
    backdrop-filter: blur(16px);
    border: 1px solid rgba(139,92,246,0.12);
    border-radius: 14px;
    padding: 4px 8px;
    margin-bottom: 20px;
}}

/* ── Metrics ───────────────────────────────────────────────────── */
[data-testid="stMetric"] {{
    background: var(--glass) !important;
    backdrop-filter: blur(14px);
    border: 1px solid var(--glass-border) !important;
    border-radius: 14px !important;
    padding: 18px 20px !important;
    transition: transform 0.3s ease, box-shadow 0.3s ease;
}}
[data-testid="stMetric"]:hover {{
    transform: translateY(-3px);
    box-shadow: 0 8px 28px rgba(139,92,246,0.12);
}}
[data-testid="stMetricLabel"] {{
    font-size: 0.72rem !important; text-transform: uppercase;
    letter-spacing: 0.1em; color: #94A3B8 !important; font-weight: 600 !important;
}}
[data-testid="stMetricValue"] {{
    font-family: var(--font-display) !important;
    font-weight: 700 !important; color: #F1F5F9 !important;
}}

/* ── Buttons ───────────────────────────────────────────────────── */
.stButton > button {{
    font-family: var(--font-display) !important;
    font-weight: 600 !important; letter-spacing: 0.03em;
    border-radius: 12px !important;
    transition: all 0.3s ease !important;
}}
.stButton > button[kind="primary"] {{
    background: linear-gradient(135deg, #7C3AED, #6366F1) !important;
    color: white !important; border: none !important;
    box-shadow: 0 4px 20px rgba(124,58,237,0.3);
}}
.stButton > button[kind="primary"]:hover {{
    transform: translateY(-2px);
    box-shadow: 0 8px 30px rgba(124,58,237,0.5) !important;
}}

/* ── Expanders ─────────────────────────────────────────────────── */
[data-testid="stExpander"] {{
    background: rgba(10,6,30,0.5) !important;
    backdrop-filter: blur(10px);
    border: 1px solid rgba(139,92,246,0.1) !important;
    border-radius: 14px !important;
}}

/* ── Code blocks ───────────────────────────────────────────────── */
[data-testid="stCode"], pre {{
    background: rgba(5,2,18,0.8) !important;
    border: 1px solid rgba(139,92,246,0.12) !important;
    border-radius: 12px !important; font-size: 0.82rem !important;
}}

/* ── Tabs ──────────────────────────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] {{
    gap: 4px; background: rgba(10,5,30,0.4);
    border-radius: 12px; padding: 4px;
}}
.stTabs [data-baseweb="tab"] {{
    font-family: var(--font-display) !important;
    border-radius: 10px; font-weight: 500;
}}

/* ── Alerts ─────────────────────────────────────────────────────── */
[data-testid="stAlert"] {{
    background: rgba(10,5,35,0.6) !important;
    border: 1px solid rgba(139,92,246,0.12) !important;
    border-radius: 12px !important; backdrop-filter: blur(8px);
}}

/* ── Scrollbar ─────────────────────────────────────────────────── */
::-webkit-scrollbar {{ width: 5px; }}
::-webkit-scrollbar-track {{ background: transparent; }}
::-webkit-scrollbar-thumb {{ background: rgba(139,92,246,0.25); border-radius: 3px; }}

hr {{ border-color: rgba(139,92,246,0.08) !important; }}

/* ════════════════════════════════════════════════════════════════ */
/*  CUSTOM CARD STYLES                                             */
/* ════════════════════════════════════════════════════════════════ */

@keyframes card-up {{
    from {{ opacity: 0; transform: translateY(24px); }}
    to   {{ opacity: 1; transform: translateY(0); }}
}}

/* Glass card */
.g-card {{
    background: var(--glass);
    backdrop-filter: blur(16px);
    border: 1px solid var(--glass-border);
    border-radius: 16px;
    padding: 28px 30px;
    margin: 14px 0;
    transition: transform 0.3s ease, box-shadow 0.3s ease;
    animation: card-up 0.6s ease both;
}}
.g-card:hover {{
    transform: translateY(-3px);
    box-shadow: 0 10px 35px rgba(139,92,246,0.1);
    border-color: rgba(139,92,246,0.3);
}}

/* Hero banner (transparent — content sits on top of parallax bg) */
.hero-banner {{
    text-align: center;
    padding: 60px 20px 50px;
    animation: card-up 0.8s ease both;
}}
.hero-banner h1 {{
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 3.2rem !important;
    font-weight: 800 !important;
    letter-spacing: -0.02em;
    color: #FFFFFF !important;
    margin-bottom: 14px;
    text-shadow: 0 4px 40px rgba(139,92,246,0.35);
    line-height: 1.15;
}}
.hero-sub {{
    font-family: 'Inter', sans-serif;
    font-size: 1.05rem; font-weight: 400;
    color: #C4B5FD;
    max-width: 680px; margin: 0 auto 24px;
    line-height: 1.7;
}}
.hero-badge {{
    display: inline-block;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 0.7rem; font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.18em;
    color: #A78BFA;
    background: rgba(139,92,246,0.12);
    border: 1px solid rgba(139,92,246,0.25);
    border-radius: 100px;
    padding: 5px 18px; margin-bottom: 18px;
}}

/* Feature card */
.feat-card {{
    background: var(--glass);
    backdrop-filter: blur(14px);
    border: 1px solid var(--glass-border);
    border-radius: 14px;
    padding: 24px 22px;
    text-align: center;
    transition: all 0.3s ease;
    height: 100%;
}}
.feat-card:hover {{
    transform: translateY(-4px);
    box-shadow: 0 12px 35px rgba(139,92,246,0.12);
    border-color: rgba(139,92,246,0.35);
}}
.feat-num {{
    font-family: 'Space Grotesk', sans-serif;
    font-size: 2rem; font-weight: 800;
    background: linear-gradient(135deg, #A78BFA, #6366F1);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 8px;
}}
.feat-title {{
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1rem; font-weight: 700;
    color: #F1F5F9; margin-bottom: 8px;
}}
.feat-desc {{
    font-family: 'Inter', sans-serif;
    font-size: 0.84rem; color: #94A3B8; line-height: 1.6;
}}

/* Section heading */
.sec-head {{
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.3rem; font-weight: 700;
    color: #F1F5F9;
    margin: 28px 0 14px;
    padding-bottom: 8px;
    border-bottom: 1px solid rgba(139,92,246,0.1);
}}

/* Phase pill */
.phase-pill {{
    display: inline-block;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 0.65rem; font-weight: 700;
    text-transform: uppercase; letter-spacing: 0.15em;
    color: var(--violet);
    background: rgba(139,92,246,0.08);
    border: 1px solid rgba(139,92,246,0.2);
    border-radius: 6px;
    padding: 3px 12px; margin-bottom: 4px;
}}

/* Anomaly card */
.anom-card {{
    background: linear-gradient(135deg, rgba(127,29,29,0.3), rgba(69,10,10,0.4));
    backdrop-filter: blur(14px);
    border: 1px solid rgba(248,113,113,0.18);
    border-left: 4px solid #F87171;
    border-radius: 14px;
    padding: 22px 26px; margin: 12px 0;
    animation: card-up 0.5s ease both;
}}
.anom-label {{
    font-family: 'Space Grotesk', sans-serif;
    font-size: 0.68rem; font-weight: 700;
    text-transform: uppercase; letter-spacing: 0.12em;
    color: #FCA5A5; margin-bottom: 6px;
}}
.anom-title {{
    font-family: 'Inter', sans-serif;
    font-size: 0.95rem; font-weight: 600;
    color: #FECACA; margin-bottom: 8px;
}}
.anom-stats {{
    font-family: 'Inter', sans-serif;
    font-size: 0.84rem; color: #FCA5A5;
}}
.anom-stats b {{ color: #FFF; }}

/* Rec card */
.rec-card {{
    background: linear-gradient(135deg, rgba(6,78,59,0.35), rgba(6,95,70,0.3));
    backdrop-filter: blur(14px);
    border: 1px solid rgba(52,211,153,0.18);
    border-left: 4px solid #34D399;
    border-radius: 14px;
    padding: 24px 28px; margin: 14px 0;
    animation: card-up 0.6s ease 0.2s both;
}}
.rec-label {{
    font-family: 'Space Grotesk', sans-serif;
    font-size: 0.68rem; font-weight: 700;
    text-transform: uppercase; letter-spacing: 0.12em;
    color: #6EE7B7; margin-bottom: 6px;
}}
.rec-title {{
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.1rem; font-weight: 700;
    color: #ECFDF5; margin-bottom: 10px;
}}
.rec-body {{
    font-family: 'Inter', sans-serif;
    font-size: 0.86rem; color: #A7F3D0; line-height: 1.65;
}}
.rec-body b {{ color: #FFF; }}
.rec-stats {{
    display: flex; gap: 28px; margin-top: 16px; flex-wrap: wrap;
}}
.rec-stat {{ font-size: 0.78rem; color: #86EFAC; }}
.rec-stat b {{
    display: block;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.05rem; color: #FFF; margin-top: 2px;
}}

/* Verify card */
.ver-card {{
    background: linear-gradient(135deg, rgba(30,58,95,0.35), rgba(30,64,175,0.25));
    backdrop-filter: blur(14px);
    border: 1px solid rgba(96,165,250,0.18);
    border-left: 4px solid #60A5FA;
    border-radius: 14px;
    padding: 22px 26px; margin: 14px 0;
    animation: card-up 0.6s ease 0.3s both;
}}
.ver-label {{
    font-family: 'Space Grotesk', sans-serif;
    font-size: 0.68rem; font-weight: 700;
    text-transform: uppercase; letter-spacing: 0.12em;
    color: #93C5FD; margin-bottom: 6px;
}}
.ver-body {{
    font-family: 'Inter', sans-serif;
    font-size: 0.88rem; color: #BFDBFE; line-height: 1.55;
}}
.ver-body b {{ color: #FFF; }}

/* Success bar */
.ok-bar {{
    background: linear-gradient(135deg, rgba(6,78,59,0.25), rgba(16,185,129,0.12));
    border: 1px solid rgba(52,211,153,0.2);
    border-radius: 12px; padding: 14px 22px;
    font-family: 'Space Grotesk', sans-serif;
    font-size: 0.92rem; font-weight: 600; color: #6EE7B7;
}}

/* Step arrow */
.arrow {{
    text-align: center; padding: 4px 0;
    color: rgba(139,92,246,0.3); font-size: 1.2rem;
    animation: pa 2s ease-in-out infinite;
}}
@keyframes pa {{
    0%,100% {{ opacity: 0.3; }}
    50%     {{ opacity: 0.65; }}
}}

/* Flow step */
.fl-step {{
    display: flex; align-items: flex-start;
    gap: 18px; padding: 16px 0;
    border-bottom: 1px solid rgba(139,92,246,0.06);
}}
.fl-num {{
    min-width: 38px; height: 38px;
    background: linear-gradient(135deg, rgba(139,92,246,0.15), rgba(99,102,241,0.1));
    border: 1px solid rgba(139,92,246,0.25);
    border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    font-family: 'Space Grotesk', sans-serif;
    font-weight: 800; font-size: 0.95rem; color: #A78BFA;
}}
.fl-txt {{ flex: 1; }}
.fl-txt h4 {{
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 0.92rem !important; font-weight: 700 !important;
    color: #E2E8F0 !important; margin: 0 0 4px !important;
}}
.fl-txt p {{
    font-family: 'Inter', sans-serif !important;
    font-size: 0.82rem !important; color: #94A3B8 !important;
    margin: 0 !important; line-height: 1.55;
}}

/* Explainer blurb */
.blurb {{
    font-family: 'Inter', sans-serif;
    font-size: 0.86rem; color: #94A3B8;
    line-height: 1.6; margin-bottom: 14px;
}}
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
# Init
# ══════════════════════════════════════════════════════════════════════
@st.cache_resource
def init():
    e = ExasolDataEngine(use_mock=True)
    return e, AnomalyObserver(e), RootCauseInvestigator(e), ActionExecutor(e), ActionVerifier(e)

engine, observer, investigator, executor, verifier = init()


# ══════════════════════════════════════════════════════════════════════
# TOP-LEVEL NAVIGATION (always visible — no sidebar dependency)
# ══════════════════════════════════════════════════════════════════════
page = st.radio(
    "nav",
    ["Home", "How It Works", "Live Demo", "Data Explorer"],
    horizontal=True,
    label_visibility="collapsed",
)

# Settings in sidebar (optional — user can ignore it)
with st.sidebar:
    st.markdown("### Settings")
    threshold = st.slider("Detection Sensitivity", 5.0, 30.0, 10.0, 1.0,
                          help="Revenue drop % that triggers the agent")
    st.divider()
    st.caption("Exasol AI Build Challenge")


# ══════════════════════════════════════════════════════════════════════
# HOME
# ══════════════════════════════════════════════════════════════════════
if page == "Home":

    st.markdown("""
    <div class="hero-banner">
        <div class="hero-badge">Exasol AI Build Challenge</div>
        <h1>Autonomous Business<br>Intelligence Agent</h1>
        <div class="hero-sub">
            An AI agent that doesn't just answer questions — it <strong>continuously
            monitors</strong> your enterprise data, <strong>autonomously investigates</strong>
            anomalies, and <strong>recommends actions</strong> before you even know
            there's a problem.
        </div>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("""
        <div class="feat-card">
            <div class="feat-num">01</div>
            <div class="feat-title">Autonomous Detection</div>
            <div class="feat-desc">Continuously scans Exasol for revenue drops,
            stockouts, and deviations — no human prompting needed.</div>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown("""
        <div class="feat-card">
            <div class="feat-num">02</div>
            <div class="feat-title">Root-Cause Investigation</div>
            <div class="feat-desc">Drills through regional sales, store inventory,
            warehouse stock, and logistics to find exactly why a problem occurred.</div>
        </div>""", unsafe_allow_html=True)
    with c3:
        st.markdown("""
        <div class="feat-card">
            <div class="feat-num">03</div>
            <div class="feat-title">Action & Verification</div>
            <div class="feat-desc">Recommends precise actions with cost estimates,
            executes with human approval, and verifies the outcome in Exasol.</div>
        </div>""", unsafe_allow_html=True)

    st.write("")
    st.markdown('<div class="sec-head">Traditional BI vs. This Agent</div>', unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("""
        <div class="g-card">
            <div class="feat-title" style="text-align:left; color:#F87171;">Traditional BI Tool</div>
            <div class="feat-desc" style="text-align:left;">
                "Ask a question about your data."<br><br>
                You ask a question → get an answer → ask another → repeat.<br><br>
                <strong style="color:#FCA5A5;">The human does all the thinking.</strong>
            </div>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown("""
        <div class="g-card">
            <div class="feat-title" style="text-align:left; color:#34D399;">This Autonomous Agent</div>
            <div class="feat-desc" style="text-align:left;">
                Revenue dropped → checks regions → South down 42% → discovers stockout
                → locates warehouse stock → checks logistics → recommends transfer
                → executes → verifies.<br><br>
                <strong style="color:#6EE7B7;">The agent does all the thinking.</strong>
            </div>
        </div>""", unsafe_allow_html=True)

    st.markdown("""
    <div style="text-align:center; padding:28px 0 10px;">
        <div class="blurb">
            Select <strong style="color:#A78BFA;">How It Works</strong> above to learn
            the full pipeline, then try the <strong style="color:#A78BFA;">Live Demo</strong>.
        </div>
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
# HOW IT WORKS
# ══════════════════════════════════════════════════════════════════════
elif page == "How It Works":

    st.markdown('<div class="sec-head">The Autonomous Agent Loop</div>', unsafe_allow_html=True)
    st.markdown("""<div class="blurb">
        Unlike traditional BI tools that wait for you to ask questions, this agent
        runs an autonomous loop. Here is exactly what happens at each stage:
    </div>""", unsafe_allow_html=True)

    steps = [
        ("OBSERVE", "Anomaly Detection",
         "Scans today's sales in Exasol against 6-day average. If revenue drops below threshold — triggers investigation."),
        ("PLAN", "Investigation Strategy",
         "Decides what to check: regional breakdown → store inventory → warehouse stock → logistics capacity."),
        ("QUERY", "SQL on Exasol",
         "Generates and executes SQL queries against 5 Exasol tables automatically. Each query drills deeper."),
        ("ANALYZE", "Connect the Evidence",
         "Links findings: revenue drop in South → 3 products out of stock → same products available in North warehouse."),
        ("DECIDE", "Recommend Action",
         "Proposes: transfer 500 units from North warehouse to South via Route N-S. Calculates cost, ETA, confidence."),
        ("ACT", "Execute with Approval",
         "With human click, updates Exasol: deducts warehouse stock, marks stores IN_TRANSIT, logs in audit table."),
        ("VERIFY", "Confirm Results",
         "Re-queries Exasol to confirm inventory updated correctly. Marks action SUCCESS_VERIFIED."),
    ]
    for i, (label, title, desc) in enumerate(steps):
        st.markdown(f"""
        <div class="fl-step">
            <div class="fl-num">{i+1}</div>
            <div class="fl-txt">
                <h4>{label} — {title}</h4>
                <p>{desc}</p>
            </div>
        </div>""", unsafe_allow_html=True)

    st.write("")
    st.markdown('<div class="sec-head">The Demo Scenario</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="g-card">
        <div class="feat-desc" style="text-align:left; line-height:1.8;">
            The database is pre-loaded with a realistic e-commerce scenario:<br><br>
            <strong style="color:#E2E8F0;">10 products</strong> across Electronics,
            Home & Kitchen, Apparel &middot;
            <strong style="color:#E2E8F0;">4 regions</strong> &middot;
            <strong style="color:#E2E8F0;">3 stores each</strong> &middot;
            <strong style="color:#E2E8F0;">7 days of sales data</strong><br><br>
            <strong style="color:#F87171;">Injected problem:</strong> Today, the 3 top-selling
            Electronics products went out of stock in the South region. This creates
            a revenue drop that the agent will detect and investigate.
        </div>
    </div>""", unsafe_allow_html=True)

    st.write("")
    st.markdown('<div class="sec-head">What to Expect in the Live Demo</div>', unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("""
        <div class="feat-card">
            <div class="feat-num">A</div>
            <div class="feat-title">Red Alert Card</div>
            <div class="feat-desc">Shows the detected anomaly with actual vs expected revenue numbers.</div>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown("""
        <div class="feat-card">
            <div class="feat-num">B</div>
            <div class="feat-title">4 Investigation Steps</div>
            <div class="feat-desc">Expandable panels showing the SQL query and results for each drill-down step.</div>
        </div>""", unsafe_allow_html=True)
    with c3:
        st.markdown("""
        <div class="feat-card">
            <div class="feat-num">C</div>
            <div class="feat-title">Green Action Card</div>
            <div class="feat-desc">Recommendation with an "Authorize" button. Click it to execute and see verification.</div>
        </div>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
# LIVE DEMO
# ══════════════════════════════════════════════════════════════════════
elif page == "Live Demo":

    # ── OBSERVE ───────────────────────────────────────────────────────
    st.markdown('<div class="phase-pill">Phase 1 — Observe</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-head">The agent scans Exasol for anomalies</div>', unsafe_allow_html=True)
    st.markdown("""<div class="blurb">
        Comparing today's category revenue against the 6-day historical average:
    </div>""", unsafe_allow_html=True)

    anomalies = observer.check_revenue_anomalies(threshold_pct=threshold)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Engine", "Connected")
    c2.metric("Tables", "5")
    c3.metric("Anomalies", str(len(anomalies)))
    c4.metric("Threshold", f"{threshold:.0f}%")

    if not anomalies:
        st.info("No anomalies at this threshold. Lower the sensitivity in the sidebar.")
        st.stop()

    for a in anomalies:
        sev = "Critical" if a["severity"] == "CRITICAL" else "Warning"
        st.markdown(f"""
        <div class="anom-card">
            <div class="anom-label">{sev} — Revenue Anomaly</div>
            <div class="anom-title">{a['description']}</div>
            <div class="anom-stats">
                Today: <b>${a['actual']:,.0f}</b> &middot;
                Expected: <b>${a['expected']:,.0f}</b> &middot;
                Change: <b>{a['pct_change']:.1f}%</b>
            </div>
        </div>""", unsafe_allow_html=True)

    st.markdown('<div class="arrow">&#9660; &#9660; &#9660;</div>', unsafe_allow_html=True)

    # ── INVESTIGATE ───────────────────────────────────────────────────
    st.markdown('<div class="phase-pill">Phase 2 — Investigate</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-head">The agent drills into the root cause</div>', unsafe_allow_html=True)
    st.markdown("""<div class="blurb">
        The agent autonomously plans 4 SQL queries across different Exasol tables.
        Expand each step to see the query and results:
    </div>""", unsafe_allow_html=True)

    cat = anomalies[0]["category"]
    with st.spinner(f"Investigating {cat} ..."):
        result = investigator.investigate_category_drop(cat)

    for i, step in enumerate(result["investigation_steps"]):
        with st.expander(
            f"Step {step['step']}  —  {step['title']}:  {step['finding']}",
            expanded=(i == 0),
        ):
            col_a, col_b = st.columns([1, 1])
            with col_a:
                st.markdown("**SQL query the agent executed:**")
                st.code(step["query_sql"], language="sql")
            with col_b:
                st.markdown("**Results returned from Exasol:**")
                st.dataframe(pd.DataFrame(step["evidence_data"]),
                             use_container_width=True, hide_index=True)

    st.markdown('<div class="arrow">&#9660; &#9660; &#9660;</div>', unsafe_allow_html=True)

    # ── DECIDE ────────────────────────────────────────────────────────
    st.markdown('<div class="phase-pill">Phase 3 — Decide</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-head">The agent recommends an action</div>', unsafe_allow_html=True)
    st.markdown("""<div class="blurb">
        Based on all evidence collected, the agent synthesized this recommendation:
    </div>""", unsafe_allow_html=True)

    rec = result["recommendation"]
    pstr = ", ".join(p["product_name"] for p in rec.get("affected_products", []))

    st.markdown(f"""
    <div class="rec-card">
        <div class="rec-label">Recommended Action</div>
        <div class="rec-title">{rec['title']}</div>
        <div class="rec-body"><b>Rationale:</b> {rec['rationale']}</div>
        <div class="rec-stats">
            <div class="rec-stat">Products<b>{pstr}</b></div>
            <div class="rec-stat">Units<b>{rec['units']}</b></div>
            <div class="rec-stat">Cost<b>${rec['estimated_cost']:,.2f}</b></div>
            <div class="rec-stat">ETA<b>{rec['estimated_delivery_hours']}h</b></div>
            <div class="rec-stat">Confidence<b>{rec['confidence_score']*100:.0f}%</b></div>
        </div>
    </div>""", unsafe_allow_html=True)

    st.markdown('<div class="arrow">&#9660; &#9660; &#9660;</div>', unsafe_allow_html=True)

    # ── ACT ───────────────────────────────────────────────────────────
    st.markdown('<div class="phase-pill">Phase 4 — Act</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-head">Human authorization required</div>', unsafe_allow_html=True)
    st.markdown("""<div class="blurb">
        The agent will not execute high-impact actions without your approval.
        Click below to authorize the inventory transfer:
    </div>""", unsafe_allow_html=True)

    col_b, _ = st.columns([1, 3])
    with col_b:
        approve = st.button("Authorize & Execute Transfer",
                            type="primary", use_container_width=True)

    if approve and not st.session_state.get("done"):
        with st.spinner("Executing in Exasol ..."):
            time.sleep(0.5)
            aid = executor.execute_transfer(rec)
            st.session_state["aid"] = aid
            st.session_state["done"] = True

    if st.session_state.get("done"):
        aid = st.session_state["aid"]
        st.markdown(f'<div class="ok-bar">Action {aid} executed successfully.</div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="arrow">&#9660; &#9660; &#9660;</div>', unsafe_allow_html=True)

        # ── VERIFY ────────────────────────────────────────────────────
        st.markdown('<div class="phase-pill">Phase 5 — Verify</div>', unsafe_allow_html=True)
        st.markdown('<div class="sec-head">Post-action verification</div>', unsafe_allow_html=True)
        st.markdown("""<div class="blurb">
            The agent queries Exasol again to confirm the transfer took effect:
        </div>""", unsafe_allow_html=True)

        v = verifier.verify(aid)
        st.markdown(f"""
        <div class="ver-card">
            <div class="ver-label">Verification Complete</div>
            <div class="ver-body">
                {v['summary']}<br><br>
                Stores IN_TRANSIT: <b>{v['stores_in_transit']}</b> &middot;
                Still out-of-stock: <b>{v['stores_still_oos']}</b>
            </div>
        </div>""", unsafe_allow_html=True)

        t1, t2 = st.tabs(["Warehouse Inventory", "Store Inventory"])
        with t1:
            st.dataframe(pd.DataFrame(v["warehouse_inventory"]),
                         use_container_width=True, hide_index=True)
        with t2:
            st.dataframe(pd.DataFrame(v["store_inventory"]),
                         use_container_width=True, hide_index=True)
        st.balloons()


# ══════════════════════════════════════════════════════════════════════
# DATA EXPLORER
# ══════════════════════════════════════════════════════════════════════
elif page == "Data Explorer":

    st.markdown('<div class="sec-head">Exasol Data Explorer</div>', unsafe_allow_html=True)
    st.markdown("""<div class="blurb">
        Browse the raw tables the agent uses. These same tables are
        queried during autonomous investigation.
    </div>""", unsafe_allow_html=True)

    tables = ["sales_transactions", "store_inventory",
              "warehouse_inventory", "logistics_capacity", "executed_actions"]
    chosen = st.selectbox("Table", tables, label_visibility="collapsed")

    cnt = engine.execute_query(f"SELECT COUNT(*) AS n FROM {chosen}")["n"].iloc[0]
    st.caption(f"Total rows: {cnt:,}")
    st.dataframe(engine.execute_query(f"SELECT * FROM {chosen} LIMIT 200"),
                 use_container_width=True, hide_index=True)

    st.divider()
    st.markdown('<div class="sec-head">Custom SQL</div>', unsafe_allow_html=True)
    st.markdown("""<div class="blurb">
        Run any SQL against the Exasol engine:
    </div>""", unsafe_allow_html=True)

    sql = st.text_area(
        "q", height=120, label_visibility="collapsed",
        value="SELECT region, category,\n"
              "       SUM(revenue) AS total_revenue,\n"
              "       SUM(units_sold) AS total_units\n"
              "FROM   sales_transactions\n"
              "WHERE  transaction_date = '2026-08-24'\n"
              "GROUP  BY region, category\n"
              "ORDER  BY total_revenue DESC",
    )
    if st.button("Execute Query", type="primary"):
        try:
            st.dataframe(engine.execute_query(sql),
                         use_container_width=True, hide_index=True)
        except Exception as e:
            st.error(f"Query error: {e}")
