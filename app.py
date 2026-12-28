# app.py — FinPilot Enterprise · Autonomous FP&A Simulation Sandbox
# Single-file Streamlit app. Synthetic data only. NO real financial transactions.
# Stack: Streamlit + Pandas + NumPy + Plotly + stdlib sqlite3 (embedded audit ledger
# standing in for PostgreSQL). No API keys. No external services.

import time
import json
import math
import sqlite3
import hashlib
import html as htmlmod
from datetime import datetime

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="FinPilot Enterprise — Autonomous FP&A", page_icon="🧭",
                   layout="wide", initial_sidebar_state="expanded")

# ──────────────────────────────────────────────────────────────────────────────
# DESIGN SYSTEM
# ──────────────────────────────────────────────────────────────────────────────
INK = "#070B14"; BG = "#0A101F"; SURF = "#101830"; SURF2 = "#16203C"
TXT = "#E8EEFC"; MUT = "#8FA3C8"
TEAL = "#2DD4BF"; CYAN = "#38BDF8"; VIOLET = "#A78BFA"; AMBER = "#FBBF24"
ROSE = "#FB7185"; LIME = "#A3E635"; BLUE = "#60A5FA"; MAGENTA = "#F472B6"
PALETTE = [TEAL, CYAN, VIOLET, AMBER, ROSE, LIME, BLUE, MAGENTA]

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600;700&display=swap');
:root{
  --ink:#070B14; --bg:#0A101F; --surf:#101830; --surf2:#16203C;
  --line:rgba(122,152,220,.16); --line2:rgba(122,152,220,.28);
  --txt:#E8EEFC; --mut:#8FA3C8; --teal:#2DD4BF; --cyan:#38BDF8; --violet:#A78BFA;
  --amber:#FBBF24; --rose:#FB7185; --lime:#A3E635; --blue:#60A5FA; --magenta:#F472B6;
}
html{color-scheme:dark;}
html,body{background:var(--ink);}
body::before{content:""; position:fixed; inset:-20%; z-index:0; pointer-events:none;
  background:
    radial-gradient(42% 34% at 12% 8%, rgba(45,212,191,.14), transparent 60%),
    radial-gradient(38% 30% at 88% 12%, rgba(167,139,250,.13), transparent 60%),
    radial-gradient(46% 40% at 70% 92%, rgba(56,189,248,.10), transparent 60%);
  animation:fpAurora 26s ease-in-out infinite alternate;}
body::after{content:""; position:fixed; inset:0; z-index:0; pointer-events:none; opacity:.05; mix-blend-mode:overlay;
  background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2'/><feColorMatrix type='saturate' values='0'/></filter><rect width='160' height='160' filter='url(%23n)' opacity='0.6'/></svg>");}
@keyframes fpAurora{0%{transform:translate(0,0) scale(1);}50%{transform:translate(2%,3%) scale(1.05);}100%{transform:translate(-2%,-2%) scale(1.02);}}
@media (prefers-reduced-motion: reduce){ body::before{animation:none;} .fp-dot{animation:none!important;} }

.stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"]{background:transparent;}
[data-testid="stHeader"]{height:0; min-height:0;}
[data-testid="stToolbar"], #MainMenu, footer{display:none!important; visibility:hidden;}
[data-testid="stAppViewContainer"]{color:var(--txt); font-family:'Inter',system-ui,sans-serif; position:relative; z-index:1;}
.block-container{padding-top:.6rem; padding-bottom:3rem; max-width:1560px;}
h1,h2,h3,h4{font-family:'Space Grotesk','Inter',sans-serif; color:var(--txt); letter-spacing:-.01em;}
p,li,span,div{scrollbar-color:var(--surf2) transparent;}
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li{color:var(--txt);}
[data-testid="stWidgetLabel"] p, label p{color:#C7D3EE!important; font-weight:600; font-size:.82rem;}
[data-testid="stCaptionContainer"], .stCaption{color:var(--mut)!important;}
a{color:var(--cyan);}
::selection{background:rgba(45,212,191,.35);}
*:focus-visible{outline:2px solid var(--teal); outline-offset:2px; border-radius:6px;}

/* scrollbars in the artifact's own language */
*::-webkit-scrollbar{width:10px; height:10px;}
*::-webkit-scrollbar-track{background:rgba(16,24,48,.6); border-radius:8px;}
*::-webkit-scrollbar-thumb{background:linear-gradient(180deg,var(--teal),var(--cyan)); border-radius:8px; border:2px solid var(--bg);}
*::-webkit-scrollbar-thumb:hover{background:linear-gradient(180deg,var(--cyan),var(--violet));}
*{scrollbar-width:thin; scrollbar-color:#1f8f85 rgba(16,24,48,.6);}

/* sidebar */
[data-testid="stSidebar"]{background:linear-gradient(180deg,#0C1326 0%,#0A101F 100%); border-right:1px solid var(--line); width:330px!important;}
[data-testid="stSidebar"] *{color:var(--txt);}
[data-testid="stSidebarCollapsedControl"]{display:flex!important; visibility:visible!important; z-index:60;
  background:var(--surf2); border:1px solid var(--teal); border-radius:10px; color:var(--teal); top:10px; left:10px;}
[data-testid="stSidebarCollapsedControl"] svg{color:var(--teal);}
[data-testid="stSidebar"] hr{border-color:var(--line);}

/* widgets */
[data-baseweb="select"] > div{background:var(--surf2)!important; border-color:var(--line2)!important; color:var(--txt)!important; border-radius:10px;}
[data-baseweb="select"] svg{fill:var(--mut);}
ul[role="listbox"]{background:var(--surf2)!important; border:1px solid var(--line2);}
li[role="option"]{color:var(--txt)!important;} li[role="option"]:hover{background:rgba(45,212,191,.12)!important;}
[data-baseweb="input"], [data-baseweb="base-input"]{background:var(--surf2)!important; border-color:var(--line2)!important; border-radius:10px;}
[data-baseweb="input"] input, textarea{color:var(--txt)!important;}
[data-baseweb="tag"]{background:rgba(45,212,191,.18)!important; color:var(--teal)!important;}
div[role="slider"]{background:var(--ink)!important; border:3px solid var(--teal)!important; box-shadow:0 0 10px rgba(45,212,191,.55); width:18px; height:18px;}
[data-testid="stSlider"] [data-baseweb="slider"] > div > div{background:linear-gradient(90deg,var(--teal),var(--cyan))!important;}
[data-testid="stSlider"] [data-testid="stTickBar"]{color:var(--mut);}
[data-baseweb="checkbox"] input:checked + div, [data-baseweb="radio"] input:checked + div{background:var(--teal)!important; border-color:var(--teal)!important;}
[data-testid="stToggle"] p{color:#C7D3EE!important;}
[data-testid="stRadio"] label p{color:var(--mut)!important; font-family:'JetBrains Mono',monospace; font-size:.78rem;}
[data-testid="stRadio"] label:has(input:checked) p{color:var(--teal)!important;}

/* buttons */
.stButton > button, .stDownloadButton > button{border-radius:10px; font-weight:600; font-family:'Inter',sans-serif;
  background:var(--surf2); color:var(--txt); border:1px solid var(--line2); transition:all .16s ease;}
.stButton > button:hover, .stDownloadButton > button:hover{border-color:var(--teal); color:var(--teal); transform:translateY(-1px); box-shadow:0 6px 18px rgba(45,212,191,.18);}
.stButton > button[kind="primary"], .stButton > button[data-testid="stBaseButton-primary"]{
  background:linear-gradient(90deg,var(--teal),var(--cyan)); color:#06251F; border:none; box-shadow:0 6px 22px rgba(45,212,191,.35);}
.stButton > button[kind="primary"]:hover{color:#06251F; filter:brightness(1.08);}
.stButton > button:disabled{opacity:.45; transform:none; box-shadow:none;}

/* tabs */
[data-testid="stTabs"] [role="tablist"]{gap:2px; border-bottom:1px solid var(--line); background:transparent;}
button[role="tab"]{background:transparent; color:var(--mut); font-weight:600; padding:10px 16px; border-bottom:2px solid transparent;}
button[role="tab"] p{font-family:'Space Grotesk',sans-serif; font-size:.95rem;}
button[role="tab"][aria-selected="true"]{color:var(--txt); border-bottom:2px solid var(--teal); background:linear-gradient(180deg,transparent,rgba(45,212,191,.08));}
button[role="tab"]:hover{color:var(--cyan);}

/* expander / toast / status */
[data-testid="stExpander"] details{background:var(--surf); border:1px solid var(--line); border-radius:12px;}
[data-testid="stExpander"] summary p{color:var(--txt); font-weight:600;}
[data-testid="stToast"]{background:var(--surf2); color:var(--txt); border:1px solid var(--teal); border-radius:12px;}
[data-testid="stToast"] *{color:var(--txt)!important;}
[data-testid="stSpinner"] p{color:var(--mut)!important;}
[data-testid="stVerticalBlockBorderWrapper"]{border-color:var(--line)!important; border-radius:14px; background:rgba(16,24,48,.35);}

/* ── FinPilot components ── */
.st-key-fp_header{position:sticky; top:0; z-index:40; background:rgba(8,12,24,.86); backdrop-filter:blur(12px);
  border:1px solid var(--line); border-radius:16px; padding:14px 20px 12px; margin-bottom:10px;
  box-shadow:0 12px 40px rgba(0,0,0,.45);}
.fp-head{display:flex; align-items:center; gap:16px; flex-wrap:wrap;}
.fp-brand{display:flex; align-items:center; gap:12px;}
.fp-title{font-family:'Space Grotesk',sans-serif; font-size:1.42rem; font-weight:700; letter-spacing:-.02em;
  background:linear-gradient(90deg,#E8EEFC,#9BE8DD 55%,#8CC7F8); -webkit-background-clip:text; background-clip:text; color:transparent;}
.fp-sub{color:var(--mut); font-size:.74rem; letter-spacing:.14em; text-transform:uppercase; font-weight:600;}
.fp-headright{margin-left:auto; display:flex; gap:8px; flex-wrap:wrap; align-items:center;}
.chip{display:inline-flex; align-items:center; gap:6px; padding:3px 10px; border-radius:999px; font-size:.72rem; font-weight:700;
  font-family:'JetBrains Mono',monospace; border:1px solid var(--line2); color:var(--mut); background:rgba(22,32,60,.6); white-space:nowrap;}
.chip.teal{color:var(--teal); border-color:rgba(45,212,191,.5); background:rgba(45,212,191,.1);}
.chip.cyan{color:var(--cyan); border-color:rgba(56,189,248,.5); background:rgba(56,189,248,.1);}
.chip.violet{color:var(--violet); border-color:rgba(167,139,250,.5); background:rgba(167,139,250,.1);}
.chip.amber{color:var(--amber); border-color:rgba(251,191,36,.5); background:rgba(251,191,36,.1);}
.chip.rose{color:var(--rose); border-color:rgba(251,113,133,.5); background:rgba(251,113,133,.12);}
.chip.lime{color:var(--lime); border-color:rgba(163,230,53,.5); background:rgba(163,230,53,.1);}
.chip.blue{color:var(--blue); border-color:rgba(96,165,250,.5); background:rgba(96,165,250,.1);}
.fp-dot{width:8px; height:8px; border-radius:50%; background:var(--lime); box-shadow:0 0 8px var(--lime); animation:fpPulse 1.4s ease-in-out infinite;}
.fp-dot.paused{background:var(--amber); box-shadow:0 0 8px var(--amber); animation:none;}
.fp-dot.done{background:var(--cyan); box-shadow:0 0 8px var(--cyan); animation:none;}
@keyframes fpPulse{0%,100%{opacity:1; transform:scale(1);}50%{opacity:.45; transform:scale(.8);}}
.fp-steps{display:flex; gap:8px; flex-wrap:wrap; margin-top:10px; color:var(--mut); font-size:.74rem; align-items:center;}
.fp-steps b{color:#C7D3EE;}
.fp-alert{border-radius:14px; padding:12px 16px; margin:8px 0; border:1px solid; display:flex; gap:12px; align-items:flex-start; font-size:.9rem;}
.fp-alert.warn{border-color:rgba(251,191,36,.55); background:linear-gradient(90deg,rgba(251,191,36,.14),rgba(251,191,36,.04));}
.fp-alert.crit{border-color:rgba(251,113,133,.6); background:linear-gradient(90deg,rgba(251,113,133,.16),rgba(251,113,133,.04));}
.fp-alert.ok{border-color:rgba(163,230,53,.5); background:linear-gradient(90deg,rgba(163,230,53,.12),rgba(163,230,53,.03));}
.fp-alert .ic{font-size:1.15rem; line-height:1.2;}
.fp-alert b{color:var(--txt);} .fp-alert span{color:#C7D3EE;}
.fp-kpis{display:grid; grid-template-columns:repeat(auto-fit,minmax(172px,1fr)); gap:10px; margin:10px 0;}
.fp-kpi{position:relative; background:linear-gradient(160deg,var(--surf),var(--surf2)); border:1px solid var(--line);
  border-radius:14px; padding:12px 14px 10px; overflow:hidden;}
.fp-kpi::before{content:""; position:absolute; top:0; left:0; right:0; height:3px; background:var(--acc,var(--teal)); opacity:.9;}
.fp-kpi .lbl{color:var(--mut); font-size:.68rem; font-weight:700; letter-spacing:.12em; text-transform:uppercase;}
.fp-kpi .val{font-family:'JetBrains Mono',monospace; font-size:1.42rem; font-weight:700; color:var(--txt); margin-top:3px; letter-spacing:-.02em;}
.fp-kpi .sub{margin-top:4px; font-size:.72rem; color:var(--mut); display:flex; gap:6px; align-items:center; flex-wrap:wrap;}
.fp-up{color:var(--lime); font-weight:700;} .fp-dn{color:var(--rose); font-weight:700;}
.fp-panel{background:linear-gradient(165deg,var(--surf),rgba(22,32,60,.7)); border:1px solid var(--line); border-radius:16px; padding:16px 18px; margin-bottom:12px;}
.fp-panel h3{margin:0 0 8px; font-size:1.02rem;}
.fp-panel .hint{color:var(--mut); font-size:.8rem;}
.fp-sechead{display:flex; align-items:baseline; gap:10px; margin:14px 0 8px;}
.fp-sechead h3{margin:0; font-size:1.08rem;}
.fp-sechead .tag{color:var(--mut); font-size:.76rem;}
.fp-tablewrap{overflow:auto; max-height:430px; border:1px solid var(--line); border-radius:12px; background:rgba(13,20,40,.5);}
table.fp-table{width:100%; border-collapse:collapse; font-size:.82rem;}
.fp-table thead th{position:sticky; top:0; background:#131C38; color:var(--mut); text-transform:uppercase; letter-spacing:.1em;
  font-size:.66rem; font-weight:700; padding:9px 12px; text-align:left; border-bottom:1px solid var(--line2); z-index:2;}
.fp-table tbody td{padding:8px 12px; border-bottom:1px solid rgba(122,152,220,.08); color:#D7E1F6; vertical-align:top;}
.fp-table tbody tr:nth-child(even){background:rgba(22,32,60,.35);}
.fp-table tbody tr:hover{background:rgba(45,212,191,.06);}
.fp-table .r{text-align:right; font-family:'JetBrains Mono',monospace; font-size:.78rem;}
.fp-table .mono{font-family:'JetBrains Mono',monospace; font-size:.74rem; color:var(--mut);}
.fp-bar{height:7px; border-radius:5px; background:rgba(122,152,220,.15); overflow:hidden; min-width:70px;}
.fp-bar > i{display:block; height:100%; border-radius:5px; background:linear-gradient(90deg,var(--teal),var(--cyan));}
.fp-meter{height:9px; border-radius:6px; background:rgba(122,152,220,.14); overflow:hidden; margin-top:6px;}
.fp-meter > i{display:block; height:100%; border-radius:6px;}
.fp-agents{display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:12px;}
.fp-agent{background:linear-gradient(165deg,var(--surf),var(--surf2)); border:1px solid var(--line); border-left:4px solid var(--acc);
  border-radius:14px; padding:14px 16px;}
.fp-agent .top{display:flex; align-items:center; gap:10px;}
.fp-mono-badge{width:38px; height:38px; border-radius:11px; display:flex; align-items:center; justify-content:center;
  font-family:'Space Grotesk',sans-serif; font-weight:700; font-size:1.05rem; color:#081018; background:var(--acc); box-shadow:0 0 18px color-mix(in srgb, var(--acc) 55%, transparent);}
.fp-agent .nm{font-family:'Space Grotesk',sans-serif; font-weight:700; font-size:1rem; color:var(--txt);}
.fp-agent .rl{color:var(--mut); font-size:.72rem;}
.fp-agent ul{margin:10px 0 4px; padding-left:18px;} .fp-agent li{color:#C7D3EE; font-size:.82rem; margin-bottom:5px;}
.fp-trace{font-family:'JetBrains Mono',monospace; font-size:.72rem; color:#9FB4DC; background:rgba(7,11,20,.7);
  border:1px solid var(--line); border-radius:10px; padding:10px 12px; white-space:pre-wrap; line-height:1.7;}
.fp-feed{display:flex; flex-direction:column; gap:6px;}
.fp-ev{display:flex; gap:10px; align-items:flex-start; padding:8px 10px; border-radius:10px; background:rgba(22,32,60,.5); border:1px solid rgba(122,152,220,.1);}
.fp-ev .d{font-family:'JetBrains Mono',monospace; font-size:.68rem; color:var(--mut); min-width:52px; padding-top:2px;}
.fp-ev .t{font-size:.8rem; color:#D7E1F6; flex:1;} .fp-ev .t small{display:block; color:var(--mut); font-size:.68rem;}
.fp-ev .a{font-family:'JetBrains Mono',monospace; font-size:.76rem; font-weight:700; white-space:nowrap;}
.fp-scens{display:grid; grid-template-columns:repeat(auto-fit,minmax(215px,1fr)); gap:10px;}
.fp-scen{background:linear-gradient(165deg,var(--surf),var(--surf2)); border:1px solid var(--line); border-radius:14px; padding:12px 14px; position:relative;}
.fp-scen.rec{border-color:var(--lime); box-shadow:0 0 0 1px var(--lime), 0 0 26px rgba(163,230,53,.18);}
.fp-scen .nm{font-family:'Space Grotesk',sans-serif; font-weight:700; color:var(--acc); font-size:.95rem;}
.fp-scen .tg{color:var(--mut); font-size:.72rem; margin:2px 0 8px;}
.fp-scen .kv{display:flex; justify-content:space-between; font-size:.76rem; color:#C7D3EE; margin:3px 0;}
.fp-scen .kv b{font-family:'JetBrains Mono',monospace; color:var(--txt);}
.fp-recbadge{position:absolute; top:-9px; right:10px; background:var(--lime); color:#122004; font-size:.62rem; font-weight:800;
  padding:2px 9px; border-radius:999px; letter-spacing:.08em;}
.fp-progress{height:8px; background:rgba(122,152,220,.14); border-radius:6px; overflow:hidden; margin:6px 0 2px;}
.fp-progress > i{display:block; height:100%; background:linear-gradient(90deg,var(--violet),var(--cyan),var(--teal)); border-radius:6px;}
.fp-foot{color:var(--mut); font-size:.74rem; text-align:center; margin-top:26px; padding-top:14px; border-top:1px solid var(--line);}
.fp-note{color:var(--mut); font-size:.78rem;}
.fp-sig{display:flex; gap:10px; flex-wrap:wrap; margin-top:10px;}
.fp-boot{font-family:'JetBrains Mono',monospace; font-size:.85rem; color:#9FE8DC; background:rgba(7,11,20,.85);
  border:1px solid rgba(45,212,191,.35); border-radius:16px; padding:22px 26px; line-height:2.1; box-shadow:0 0 60px rgba(45,212,191,.12);}
.fp-boot .ok{color:var(--lime);} .fp-boot .hd{color:var(--txt); font-family:'Space Grotesk',sans-serif; font-size:1.15rem; font-weight:700;}
@media (max-width: 900px){
  [data-testid="stHorizontalBlock"]{flex-wrap:wrap;}
  [data-testid="stHorizontalBlock"] > [data-testid="column"]{flex:1 1 100%!important; min-width:100%!important;}
  .fp-title{font-size:1.15rem;} .st-key-fp_header{position:static;}
  .fp-kpis{grid-template-columns:repeat(auto-fit,minmax(140px,1fr));}
}
"""
st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────────────────────
# DOMAIN CONSTANTS
# ──────────────────────────────────────────────────────────────────────────────
COMPANY = "Meridian Systems, Inc."
HIST_DAYS = 540
SIM_CAP = 120
START_CASH = 620_000.0
DAILY_CATS = ["Cloud & Infrastructure", "Marketing", "Travel & Events", "Contractors"]
LUMP_CATS = ["Payroll", "Office & Rent", "Software & Tools"]
ALL_CATS = LUMP_CATS + DAILY_CATS
CUT_CAPS = {"Marketing": .35, "Contractors": .40, "Travel & Events": .60,
            "Cloud & Infrastructure": .15, "Software & Tools": .20}
CUT_W = {"Marketing": .34, "Contractors": .24, "Travel & Events": .16,
         "Cloud & Infrastructure": .12, "Software & Tools": .14}
DEPTS = {
    "Engineering":   {"Payroll": .55, "Cloud & Infrastructure": 1.0, "Software & Tools": .6, "Contractors": .5},
    "Sales & Mktg":  {"Payroll": .25, "Marketing": 1.0, "Travel & Events": .7},
    "G&A":           {"Payroll": .12, "Office & Rent": 1.0, "Software & Tools": .4, "Taxes & Fees": 1.0},
    "Customer Success": {"Payroll": .08, "Contractors": .5, "Travel & Events": .3},
}
PERSONAS = {
    "Analyst": dict(name="Priya Raman", title="Senior FP&A Analyst", hue=CYAN, ini="PR",
        perms={"levers","shock","sweep","agents","draft","edit","submit","export","export_audit","verify","comment","reset"}),
    "CFO": dict(name="Dana Whitfield", title="Chief Financial Officer", hue=LIME, ini="DW",
        perms={"levers","shock","sweep","agents","draft","edit","submit","approve","rollback","export","export_audit","verify","comment","reset"}),
    "Manager": dict(name="Marcus Lee", title="VP Engineering", hue=AMBER, ini="ML", perms={"comment"}),
    "Auditor": dict(name="Elena Sokolova", title="Internal Audit", hue=VIOLET, ini="ES", perms={"verify","export_audit"}),
}
SCHEDULE = {
    4:  ("info", 0, "Board sync — Q1 operating plan reviewed"),
    6:  ("churn", .88, "Mid-market churn: Nexa Retail cancels (−12% subscriptions)"),
    13: ("oneoff", -88_000, "Cloud commitment true-up — annual reservation invoice"),
    21: ("churn", .93, "SMB churn cluster: 3 accounts non-renew (−7% subscriptions)"),
    27: ("oneoff", -35_000, "Q1 demand-gen campaign burst"),
    34: ("oneoff", -62_000, "Annual D&O + cyber insurance premium"),
    45: ("oneoff", -58_000, "Quarterly estimated tax payment"),
    60: ("win", 120_000, "Enterprise renewal: Helios Corp — annual prepay (+4% MRR)"),
    75: ("oneoff", 65_000, "Annual prepay: Vertex Labs expands seats"),
    95: ("churn", .97, "Pilot non-renewal: Bluepeak pilot ends (−3% subscriptions)"),
    105:("oneoff", -44_000, "Vendor license true-up (annual)"),
}
SCENARIOS = [
    dict(id="baseline", name="Baseline Drift", hue=TEAL, tag="Hold current course", p={}),
    dict(id="growth", name="Growth Push", hue=CYAN, tag="Buy revenue with spend",
         p={"rev_boost": 14, "cats": {"Marketing": 1.35, "Payroll": 1.06}, "oneoff": (10, -150_000, "Growth campaign launch")}),
    dict(id="shock", name="Revenue Shock", hue=ROSE, tag="Stress: churn + slow collections",
         p={"rev_boost": -18, "extra_churn": .90, "dso_delta": 8}),
    dict(id="discipline", name="Cost Discipline", hue=AMBER, tag="Cut burn, protect runway",
         p={"cats": {"Marketing": .72, "Travel & Events": .45, "Contractors": .70, "Software & Tools": .90,
                     "Cloud & Infrastructure": .92}, "freeze": True, "dso_delta": -6}),
    dict(id="hybrid", name="Hybrid Stabilizer", hue=VIOLET, tag="Surgical cuts + retention",
         p={"cats": {"Marketing": .85, "Contractors": .80, "Travel & Events": .60}, "dso_delta": -8,
            "rev_boost": 4, "oneoff": (8, -40_000, "Retention program")}),
    dict(id="plan", name="With Proposed Plan", hue=LIME, tag="Your approval-ready adjustments", p="plan"),
]
SPEEDS = {"0.5×": 2.0, "1×": 1.0, "2×": .5, "4×": .25}
ACTION_HUE = {"SESSION": "teal", "DATA": "teal", "MODEL": "cyan", "AGENT": "violet", "SCENARIO": "cyan",
              "PLAN": "amber", "APPROVAL": "lime", "DENIED": "rose", "ALERT": "rose", "SIM": "blue",
              "PARAM": "blue", "EXPORT": "blue", "ROLE": "violet", "AUDIT": "lime", "COMMENT": "violet"}

ss = st.session_state

# ──────────────────────────────────────────────────────────────────────────────
# SMALL UTILITIES
# ──────────────────────────────────────────────────────────────────────────────
def clamp(v, a, b): return max(a, min(b, v))

def m(v, dec=2):
    v = float(v); s = "−" if v < 0 else ""; v = abs(v)
    if v >= 1e6: return f"{s}${v/1e6:.{dec}f}M"
    if v >= 1e3: return f"{s}${v/1e3:.0f}k"
    return f"{s}${v:.0f}"

def pct(v, dec=1): return f"{'−' if v < 0 else ''}{abs(float(v)):.{dec}f}%"

def chip(txt, kind=""): return f'<span class="chip {kind}">{txt}</span>'

def dstr(ts): return pd.Timestamp(ts).strftime("%b %d")

def spark(vals, color):
    vals = [float(v) for v in vals]
    if len(vals) < 2: return ""
    lo, hi = min(vals), max(vals); rng = (hi - lo) or 1.0
    pts = " ".join(f"{2 + i*(116/(len(vals)-1)):.1f},{30 - (v-lo)/rng*26:.1f}" for i, v in enumerate(vals))
    lx, ly = pts.split()[-1].split(",")
    return (f'<svg width="120" height="32" viewBox="0 0 120 32" style="display:block;margin-top:4px">'
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round"/>'
            f'<circle cx="{lx}" cy="{ly}" r="2.6" fill="{color}"/></svg>')

def kpi(label, value, sub, acc, sparkvals=None):
    sp = spark(sparkvals, acc) if sparkvals else ""
    return (f'<div class="fp-kpi" style="--acc:{acc}"><div class="lbl">{label}</div>'
            f'<div class="val">{value}</div><div class="sub">{sub}</div>{sp}</div>')

def html_table(headers, rows, right_cols=(), maxh=430):
    th = "".join(f'<th class="{"r" if i in right_cols else ""}">{h}</th>' for i, h in enumerate(headers))
    trs = []
    for r in rows:
        tds = "".join(f'<td class="{"r" if i in right_cols else ""}">{c}</td>' for i, c in enumerate(r))
        trs.append(f"<tr>{tds}</tr>")
    return (f'<div class="fp-tablewrap" style="max-height:{maxh}px"><table class="fp-table">'
            f'<thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>')

def meter(v, color):
    return f'<div class="fp-meter"><i style="width:{clamp(v,0,100):.0f}%;background:{color}"></i></div>'

def conf_chip(c):
    k = "lime" if c >= 85 else ("amber" if c >= 70 else "rose")
    lbl = "HIGH" if c >= 85 else ("MED" if c >= 70 else "LOW")
    return chip(f"CONF {c:.0f}% · {lbl}", k)

def persona(): return PERSONAS[ss.get("w_role", "Analyst")]

def can(action): return action in persona()["perms"]

def require(action, label):
    if can(action): return True
    log("DENIED", f"{persona()['name']} ({ss.w_role}) attempted '{label}' — role lacks permission", actor=persona()["name"])
    st.toast(f"🔒 Authorization denied — '{label}' is not permitted for {ss.w_role}. Logged to audit trail.", icon="🔒")
    return False

def base_fig(fig, h=330, legend=True):
    fig.update_layout(height=h, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", color=MUT, size=11.5), margin=dict(l=8, r=8, t=28, b=8),
        hoverlabel=dict(bgcolor=SURF2, bordercolor=TEAL, font=dict(color=TXT, family="JetBrains Mono", size=11)),
        showlegend=legend, legend=dict(orientation="h", y=1.12, x=0, font=dict(size=10.5, color=MUT)))
    fig.update_xaxes(gridcolor="rgba(122,152,220,.10)", zerolinecolor="rgba(122,152,220,.15)", tickfont=dict(size=10.5))
    fig.update_yaxes(gridcolor="rgba(122,152,220,.10)", zerolinecolor="rgba(122,152,220,.15)", tickfont=dict(size=10.5))
    return fig

def plot(fig, key=None):
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False}, key=key)

# ──────────────────────────────────────────────────────────────────────────────
# AUDIT LEDGER — hash-chained SQLite (PostgreSQL stand-in, embedded)
# ──────────────────────────────────────────────────────────────────────────────
def audit_conn():
    if "fp_db" not in ss:
        c = sqlite3.connect(":memory:", check_same_thread=False)
        c.execute("""CREATE TABLE audit(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, actor TEXT, role TEXT,
                     action TEXT, detail TEXT, prev_hash TEXT, hash TEXT)""")
        ss.fp_db = c
    return ss.fp_db

def log(action, detail, actor=None, role=None):
    c = audit_conn()
    row = c.execute("SELECT hash FROM audit ORDER BY id DESC LIMIT 1").fetchone()
    prev = row[0] if row else "GENESIS"
    p = persona() if actor is None else None
    actor = actor or p["name"]; role = role or (ss.get("w_role", "Analyst") if p else "System")
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    payload = json.dumps(dict(ts=ts, actor=actor, role=role, action=action, detail=str(detail), prev=prev), sort_keys=True)
    h = hashlib.sha256(payload.encode()).hexdigest()[:12]
    c.execute("INSERT INTO audit(ts,actor,role,action,detail,prev_hash,hash) VALUES(?,?,?,?,?,?,?)",
              (ts, actor, role, action, str(detail), prev, h))
    c.commit()

def audit_df():
    c = audit_conn()
    rows = c.execute("SELECT id,ts,actor,role,action,detail,prev_hash,hash FROM audit ORDER BY id").fetchall()
    return pd.DataFrame(rows, columns=["id","ts","actor","role","action","detail","prev_hash","hash"])

def verify_chain():
    df = audit_df(); prev = "GENESIS"
    for _, r in df.iterrows():
        payload = json.dumps(dict(ts=r.ts, actor=r.actor, role=r.role, action=r.action,
                                  detail=r.detail, prev=prev), sort_keys=True)
        if hashlib.sha256(payload.encode()).hexdigest()[:12] != r.hash or r.prev_hash != prev:
            return False, int(r.id)
        prev = r.hash
    return True, len(df)

# ──────────────────────────────────────────────────────────────────────────────
# SYNTHETIC LEDGER GENERATION
# ──────────────────────────────────────────────────────────────────────────────
def generate_history(seed):
    rng = np.random.default_rng(seed)
    end = pd.Timestamp.today().normalize()
    dates = pd.date_range(end=end, periods=HIST_DAYS, freq="D")
    t = np.arange(HIST_DAYS)
    dow = dates.dayofweek.values; dom = dates.day.values; mon = dates.month.values
    g = 1.00065 ** t
    subs = 29_000 * g * (1 + .02 * rng.standard_normal(HIST_DAYS))
    wk = np.where(dow >= 5, .14, 1.0)
    services = 11_500 * wk * np.clip(1 + .45 * rng.standard_normal(HIST_DAYS), .1, 3)
    services += (rng.random(HIST_DAYS) < .05) * rng.uniform(20_000, 60_000, HIST_DAYS)
    licensing = 1_000 + (rng.random(HIST_DAYS) < .10) * rng.uniform(15_000, 70_000, HIST_DAYS)
    revenue = subs + services + licensing

    cloud = 4_500 * (1.0015 ** t) * np.clip(1 + .12 * rng.standard_normal(HIST_DAYS), .5, 2)
    for idx in rng.choice(np.arange(60, HIST_DAYS), 4, replace=False):
        cloud[idx] += rng.uniform(30_000, 70_000)
    marketing = 3_000 + (rng.random(HIST_DAYS) < .20) * rng.uniform(12_000, 32_000, HIST_DAYS)
    travel = (rng.random(HIST_DAYS) < .12) * rng.uniform(4_000, 16_000, HIST_DAYS)
    contractors = np.where(dow == 4, 15_500, 0) * np.clip(1 + .2 * rng.standard_normal(HIST_DAYS), .4, 2)
    payroll = np.where(np.isin(dom, [1, 15]), 390_000 * (1.00025 ** t), 0.0)
    rent = np.where(dom == 1, 68_000.0, 0.0)
    software = np.where(dom == 5, 42_000 * (1.0004 ** t), 0.0)
    taxes = np.where((dom == 10) & np.isin(mon, [1, 4, 7, 10]), 58_000.0, 0.0)
    opex = cloud + marketing + travel + contractors + payroll + rent + software + taxes

    dso = 45
    lagged = pd.Series(revenue).shift(dso).bfill().values * .40
    collections = revenue * .60 + lagged
    net = collections - opex
    drift = (START_CASH - 380_000) / HIST_DAYS
    cash = 380_000 + np.cumsum(net - net.mean() + drift)

    df = pd.DataFrame(dict(date=dates, subs=subs, services=services, licensing=licensing, revenue=revenue,
        **{"Cloud & Infrastructure": cloud, "Marketing": marketing, "Travel & Events": travel,
           "Contractors": contractors, "Payroll": payroll, "Office & Rent": rent,
           "Software & Tools": software, "Taxes & Fees": taxes},
        opex=opex, collections=collections, net=net, cash=cash))
    return df

def build_model(hist, seed):
    tail = hist.tail(45)
    rev_rate = float(tail["revenue"].mean())
    rates = {c: float(tail[c].mean()) for c in DAILY_CATS}
    last_pay = hist.loc[hist["Payroll"] > 0, "Payroll"]
    lumps = {"Payroll": float(last_pay.iloc[-1]) if len(last_pay) else 390_000.0,
             "Office & Rent": 68_000.0,
             "Software & Tools": float(hist.loc[hist["Software & Tools"] > 0, "Software & Tools"].iloc[-1])}
    monthly = {c: rates[c] * 30 for c in DAILY_CATS}
    monthly["Payroll"] = lumps["Payroll"] * 2
    monthly["Office & Rent"] = lumps["Office & Rent"]
    monthly["Software & Tools"] = lumps["Software & Tools"]
    monthly["Taxes & Fees"] = 58_000 / 3

    # expense statistics + anomalies
    stats = {}
    for c in ALL_CATS:
        s = hist[c]
        last90 = float(s.tail(90).sum()); prev90 = float(s.iloc[-180:-90].sum())
        growth = (last90 / prev90 - 1) * 100 if prev90 > 0 else 0.0
        mu = s.rolling(60, min_periods=20).mean().shift(1)
        sd = s.rolling(60, min_periods=20).std().shift(1)
        z = (s - mu) / sd.replace(0, np.nan)
        stats[c] = dict(monthly=monthly[c], growth=growth, anomalies=int((z > 2.5).sum()),
                        share=last90 / float(hist[ALL_CATS].tail(90).sum().sum()) * 100)

    # naive-model backtest on real history → honest confidence
    i0 = HIST_DAYS - 70
    win = hist.iloc[i0-45:i0]
    bt_rev = float(win["revenue"].mean())
    bt_rates = {c: float(win[c].mean()) for c in DAILY_CATS}
    bt_pay = float(win.loc[win["Payroll"] > 0, "Payroll"].mean())
    bt_cash = float(hist["cash"].iloc[i0-1])
    bt_queue = [[k, float(win["revenue"].iloc[k]) * .40] for k in range(-45, 0)]
    resid = []; ks = []
    for k in range(30):
        d = hist["date"].iloc[i0+k]; dm = d.day
        rel = sum(a for rd, a in bt_queue if rd <= k); bt_queue = [q for q in bt_queue if q[0] > k]
        bt_queue.append([k + 45, bt_rev * .40])
        pay = sum(bt_rates.values())
        if dm in (1, 15): pay += bt_pay
        if dm == 1: pay += 68_000
        if dm == 5: pay += 42_000
        bt_cash += bt_rev * .60 + rel - pay
        resid.append(bt_cash - float(hist["cash"].iloc[i0+k])); ks.append(k+1)
    actual = hist["cash"].iloc[i0:i0+30].values
    mape = float(np.mean(np.abs(np.array(resid) / actual)) * 100)
    sigma = float(np.std(np.diff(resid))) or 6_000.0
    band = 1.28 * sigma * np.sqrt(np.array(ks))
    coverage = float(np.mean(np.abs(resid) <= band) * 100)
    conf = clamp(97 - mape * 2.0, 58, 96)

    dept_base = {d: sum(monthly.get(c, 0) * w for c, w in m.items()) for d, m in DEPTS.items()}
    budgets = {d: round(v * 3 * 1.06, -3) for d, v in dept_base.items()}
    last90 = hist.tail(90)
    dept_actual = {d: sum(float(last90[c].sum()) * w for c, w in m.items() if c in last90) for d, m in DEPTS.items()}
    cap_q = round(sum(budgets.values()) * 1.02, -3)

    return dict(seed=seed, rev_rate=rev_rate, rates=rates, lumps=lumps, monthly=monthly, stats=stats,
                mape=mape, sigma=sigma, coverage=coverage, conf=conf, budgets=budgets,
                dept_base=dept_base, dept_actual=dept_actual, cap_q=cap_q,
                generated=datetime.now().strftime("%Y-%m-%d %H:%M"), rows=len(hist))

# ──────────────────────────────────────────────────────────────────────────────
# SHARED PROJECTION CORE (used by live sim AND all forecasts)
# ──────────────────────────────────────────────────────────────────────────────
def read_world():
    return dict(rev_growth=float(ss.get("w_rev", 6)), opex_pressure=float(ss.get("w_opex", 6)),
                vol=float(ss.get("w_vol", 1.0)), dso=int(ss.get("w_dso", 45)),
                freeze=bool(ss.get("w_freeze", False)), safety=float(ss.get("w_safety", 500)) * 1000)

def make_ctx(world, scen_p=None, plan=None, sim=None):
    p = {} if scen_p in (None, "plan") else dict(scen_p)
    mult = dict(p.get("cats", {}))
    dso_delta = p.get("dso_delta", 0); freeze = world["freeze"] or p.get("freeze", False)
    rev_boost = p.get("rev_boost", 0)
    if scen_p == "plan" and plan:
        mult.update(plan["mult"]); dso_delta = plan["dso_delta"]; freeze = freeze or plan["freeze"]
    if sim and sim.get("plan_mult"):
        mult.update(sim["plan_mult"]); dso_delta += sim.get("plan_dso", 0); freeze = freeze or sim.get("plan_freeze", False)
    return dict(rev_rate=ss.fp_model["rev_rate"], rates=ss.fp_model["rates"], lumps=ss.fp_model["lumps"],
        growth=(world["rev_growth"] + rev_boost) / 365.0, pressure=1 + world["opex_pressure"] / 100.0,
        mult=mult, dso=clamp(world["dso"] + dso_delta, 20, 75), freeze=freeze,
        churn=sim["churn"] if sim else 1.0, rev_mult=sim["rev_mult"] if sim else 1.0,
        extra_churn=p.get("extra_churn"), oneoff=p.get("oneoff"), safety=world["safety"])

def core_day(day, date, ctx):
    """Mean-path revenue & opex for one simulated day (before noise / random events)."""
    rev = ctx["rev_rate"] * ((1 + ctx["growth"]) ** day) * ctx["churn"] * ctx["rev_mult"]
    opex = 0.0; lumps = []
    for c in DAILY_CATS:
        mm = ctx["mult"].get(c, 1.0)
        if ctx["freeze"] and c == "Contractors": mm *= .88
        opex += ctx["rates"][c] * mm
    opex *= ctx["pressure"]
    dom = date.day
    if dom in (1, 15):
        amt = ctx["lumps"]["Payroll"] * ctx["mult"].get("Payroll", 1.0) * (0.94 if ctx["freeze"] else 1.0) * ctx["pressure"]
        opex += amt; lumps.append(("Payroll run (semi-monthly)", -amt))
    if dom == 1:
        amt = ctx["lumps"]["Office & Rent"] * ctx["pressure"]; opex += amt
        lumps.append(("Office lease + facilities", -amt))
    if dom == 5:
        amt = ctx["lumps"]["Software & Tools"] * ctx["mult"].get("Software & Tools", 1.0) * ctx["pressure"]
        opex += amt; lumps.append(("SaaS stack renewal", -amt))
    return rev, opex, lumps

def forecast(start_cash, queue, ctx, day0, start_date, horizon=90, with_schedule=True):
    q = [list(x) for x in queue]
    cash = start_cash; churn = ctx["churn"]
    rows = []; pulled = False
    for k in range(1, horizon + 1):
        day = day0 + k; date = start_date + pd.Timedelta(days=k)
        if with_schedule and day in SCHEDULE:
            kind, val, _ = SCHEDULE[day]
            if kind == "churn": churn *= val
            elif kind == "win": churn *= 1.04; cash += val
            elif kind == "oneoff": cash += val
        if ctx["extra_churn"] and k == 5: churn *= ctx["extra_churn"]
        if ctx["oneoff"] and k == ctx["oneoff"][0]: cash += ctx["oneoff"][1]
        if ctx.get("plan_pull") and not pulled and k == 2:
            pull = .20 * sum(a for _, a in q); cash += pull
            q = [[rd, a * .8] for rd, a in q]; pulled = True
        c2 = dict(ctx); c2["churn"] = churn
        rev, opex, _ = core_day(day, date, c2)
        rel = sum(a for rd, a in q if rd <= day); q = [x for x in q if x[0] > day]
        q.append([day + ctx["dso"], rev * .40])
        cash += rev * .60 + rel - opex
        band = 1.28 * ss.fp_model["sigma"] * math.sqrt(k)
        rows.append(dict(date=date, day=day, cash=cash, lo=cash - band, hi=cash + band, rev=rev, opex=opex))
    return pd.DataFrame(rows)

def current_ctx(world, scen_p=None, plan=None):
    return make_ctx(world, scen_p, plan, ss.fp_sim)

def run_forecast(scen_p=None, horizon=90, plan=None):
    sim = ss.fp_sim; world = read_world()
    ctx = current_ctx(world, scen_p, plan)
    if scen_p == "plan" and plan: ctx["plan_pull"] = True
    return forecast(sim["cash"], sim["queue"], ctx, sim["day"], sim["hist"][-1]["date"], horizon)

# ──────────────────────────────────────────────────────────────────────────────
# LIVE SIMULATION ENGINE
# ──────────────────────────────────────────────────────────────────────────────
def init_sim(pre=0):
    world = read_world(); hist = ss.fp_data
    dso = world["dso"]
    queue = [[k, float(hist["revenue"].iloc[k]) * .40] for k in range(HIST_DAYS - dso, HIST_DAYS)]
    queue = [[rd - HIST_DAYS, a] for rd, a in queue]  # release days relative to sim day 0
    ss.fp_sim = dict(day=0, cash=START_CASH, queue=queue, churn=1.0, rev_mult=1.0,
        hist=[dict(date=hist["date"].iloc[-1], cash=START_CASH, rev=0.0, opex=0.0, net=0.0)],
        events=[], running=True, done=False, alert=None, last_tick=0.0,
        plan_mult={}, plan_dso=0, plan_freeze=False, pull_pending=0.0, breaches=0, shocks=0)
    ss.fp_autodrafted = False
    for _ in range(pre): sim_step(silent=True)

def push_event(day, date, title, amt, kind, note=""):
    ev = dict(day=day, date=date, title=title, amt=float(amt), kind=kind, note=note)
    ss.fp_sim["events"].insert(0, ev)
    ss.fp_sim["events"] = ss.fp_sim["events"][:60]
    return ev

def sim_step(silent=False):
    sim = ss.fp_sim
    if sim["done"]: return
    world = read_world(); sim["day"] += 1; day = sim["day"]
    date = ss.fp_data["date"].iloc[-1] + pd.Timedelta(days=day)
    rng = np.random.default_rng(ss.fp_model["seed"] + 7919 * day)
    ctx = current_ctx(world)

    if day in SCHEDULE:
        kind, val, title = SCHEDULE[day]
        if kind == "churn":
            sim["churn"] *= val
            push_event(day, date, title, 0, "churn", f"subscription base ×{val:.2f}")
            log("SIM", f"Day {day}: {title}", actor="Market Feed", role="System")
        elif kind == "win":
            sim["churn"] *= 1.04; sim["cash"] += val
            push_event(day, date, title, val, "win"); log("SIM", f"Day {day}: {title} ({m(val)})", actor="Market Feed", role="System")
        elif kind == "oneoff":
            sim["cash"] += val
            push_event(day, date, title, val, "oneoff")
            if abs(val) >= 50_000: log("SIM", f"Day {day}: {title} ({m(val)})", actor="Market Feed", role="System")
        else:
            push_event(day, date, title, 0, "info")

    if sim["pull_pending"] > 0:
        amt = sim["pull_pending"]; sim["pull_pending"] = 0.0; sim["cash"] += amt
        sim["queue"] = [[rd, a * .8] for rd, a in sim["queue"]]
        push_event(day, date, "Plan applied: accelerated collections (20% of AR pulled forward)", amt, "plan")

    rev, opex, lumps = core_day(day, date, ctx)
    rev *= float(np.clip(rng.lognormal(0, .10 * world["vol"]), .55, 1.7))
    opex *= float(np.clip(rng.lognormal(0, .06 * world["vol"]), .7, 1.5))
    for label, amt in lumps:
        push_event(day, date, label, amt, "lump")

    r = rng.random()
    if r < .05:
        amt = float(rng.uniform(4_000, 14_000)); sim["cash"] += amt
        push_event(day, date, "Usage overage billed — enterprise tier", amt, "windfall")
    elif r < .09:
        amt = -float(rng.uniform(3_000, 9_000)); sim["cash"] += amt
        push_event(day, date, "Customer refund issued", amt, "leak")
    elif r < .13 and sim["queue"]:
        i = int(rng.integers(len(sim["queue"]))); sim["queue"][i][0] += 6
        push_event(day, date, "Late payer: invoice slipped +6 days", 0, "risk", "DSO pressure")

    rel = sum(a for rd, a in sim["queue"] if rd <= day)
    sim["queue"] = [q for q in sim["queue"] if q[0] > day]
    sim["queue"].append([day + ctx["dso"], rev * .40])
    inflow = rev * .60 + rel
    net = inflow - opex
    sim["cash"] += net
    sim["hist"].append(dict(date=date, cash=sim["cash"], rev=inflow, opex=opex, net=net))

    # alerting on actual + projected position
    fc = forecast(sim["cash"], sim["queue"], ctx, day, date, 60)
    proj_min = float(fc["cash"].min()); safety = world["safety"]
    prev_level = sim["alert"]["level"] if sim["alert"] else "ok"
    if sim["cash"] < safety:
        level = "critical"; msg = f"Cash {m(sim['cash'])} is BELOW the {m(safety,0)} safety floor. Immediate stabilization required."
    elif proj_min < safety:
        bd = int(fc.loc[fc["cash"] < safety, "day"].iloc[0]) - day
        level = "warning"; msg = f"ATLAS projects a breach of the {m(safety,0)} floor in ~{bd} days (min {m(proj_min)}). Review Scenario Lab → approve a plan."
    else:
        level = "ok"; msg = f"Trajectory stabilized — projected 60-day minimum {m(proj_min)} stays above the {m(safety,0)} floor."
    sim["alert"] = dict(level=level, msg=msg, day=day, proj_min=proj_min)
    sim["proj_min"] = proj_min
    if level in ("warning", "critical") and prev_level != level:
        sim["breaches"] += 1
        if not silent:
            log("ALERT", f"Day {day}: {msg}", actor="ATLAS · agent", role="System")
            st.toast(("🚨 " if level == "critical" else "⚠️ ") + msg, icon="🚨" if level == "critical" else "⚠️")
        if ss.fp_plan is None and not ss.fp_autodrafted:
            ss.fp_autodrafted = True
            build_plan(auto=True)
            if not silent: st.toast("🤖 BALANCE auto-drafted a stabilization plan — review it in Budget Plan.", icon="🤖")

    if day % 15 == 0: do_sweep(actor="ORACLE · agent", quiet=True)
    if day >= SIM_CAP:
        sim["running"] = False; sim["done"] = True
        log("SIM", f"Simulation complete at day {SIM_CAP}. End cash {m(sim['cash'])}; breaches {sim['breaches']}.",
            actor="FinPilot", role="System")
        if not silent: st.toast("🏁 Simulation complete — review outcomes or restart.", icon="🏁")

# ──────────────────────────────────────────────────────────────────────────────
# AGENTS
# ──────────────────────────────────────────────────────────────────────────────
def run_agents(actor=None):
    t0 = time.perf_counter(); world = read_world(); model = ss.fp_model
    fc = run_forecast(None, 90)
    min_i = int(fc["cash"].idxmin()); min_cash = float(fc["cash"].min())
    min_date = fc["date"].iloc[min_i]; safety = world["safety"]
    breach_rows = fc[fc["cash"] < safety]
    breach_in = int(breach_rows["day"].iloc[0] - ss.fp_sim["day"]) if len(breach_rows) else None
    end_cash = float(fc["cash"].iloc[-1])
    burn = float(fc["opex"].mean() - (fc["rev"] * .60).mean())
    conf_a = model["conf"]
    atlas = dict(code="ATLAS", letter="A", hue=TEAL, role="Cash-Flow Forecaster", conf=conf_a,
        ms=round((time.perf_counter() - t0) * 1000, 1),
        findings=[
            f"90-day projected minimum {m(min_cash)} on {dstr(min_date)} — safety floor {m(safety,0)}.",
            (f"Breach of floor expected in ~{breach_in} days under current levers." if breach_in is not None
             else "No floor breach projected within the 90-day horizon."),
            f"Ending position {m(end_cash)}; mean daily opex {m(fc['opex'].mean())}. Backtest MAPE {model['mape']:.1f}%."],
        trace=[f"load ledger · {model['rows']} daily rows · seed {model['seed']}",
            f"run-rates ← trailing 45d · revenue {m(model['rev_rate'])}/day",
            f"AR pipeline: {len(ss.fp_sim['queue'])} open invoices · DSO {world['dso']}d",
            f"calendar lumps: payroll 1st/15th · rent 1st · SaaS 5th",
            f"schedule risks: churn d6/d21 · true-up d13 · tax d45",
            f"project 90d → min {m(min_cash)} @ {dstr(min_date)} · 80% band ±{m(1.28*model['sigma']*math.sqrt(90))}",
            f"confidence {conf_a:.0f}% ← backtest MAPE {model['mape']:.1f}% · coverage {model['coverage']:.0f}%"])

    t1 = time.perf_counter(); stats = model["stats"]
    ranked = sorted(ALL_CATS, key=lambda c: -stats[c]["growth"])
    pool = sum(stats[c]["monthly"] * CUT_CAPS.get(c, 0) * .5 for c in CUT_CAPS)
    vera = dict(code="VERA", letter="V", hue=MAGENTA, role="Expense Analyst",
        conf=clamp(94 - sum(s["anomalies"] for s in stats.values()) * .15, 70, 96),
        ms=round((time.perf_counter() - t1) * 1000, 1),
        findings=[
            f"{ranked[0]} grew {pct(stats[ranked[0]]['growth'])} QoQ — {stats[ranked[0]]['anomalies']} anomaly days (z>2.5).",
            f"{ranked[1]} up {pct(stats[ranked[1]]['growth'])} QoQ; largest cost block is Payroll at {m(stats['Payroll']['monthly'])}/mo.",
            f"Identified discretionary savings pool ≈ {m(pool)}/mo across {len(CUT_CAPS)} categories."],
        trace=[f"scan {len(ALL_CATS)} cost categories · 540d window",
            f"rolling z-scores (60d) → {sum(s['anomalies'] for s in stats.values())} anomaly days flagged",
            f"QoQ growth leader: {ranked[0]} {pct(stats[ranked[0]]['growth'])}",
            f"cloud spikes detected: commitment true-ups recur quarterly",
            f"discretionary pool {m(pool)}/mo → handoff to BALANCE"])

    t2 = time.perf_counter()
    util = {d: model["dept_actual"][d] / model["budgets"][d] * 100 for d in DEPTS}
    hot = max(util, key=util.get)
    gap = max(0.0, safety * 1.15 - min_cash)
    balance = dict(code="BALANCE", letter="B", hue=AMBER, role="Budget Allocator",
        conf=clamp(91 - (5 if gap > 150_000 else 0), 70, 95),
        ms=round((time.perf_counter() - t2) * 1000, 1),
        findings=[
            f"Quarterly cap {m(model['cap_q'])}; hottest dept: {hot} at {util[hot]:.0f}% of budget.",
            (f"Stabilization gap {m(gap)} to reach 115% of floor — a draft plan can close it." if gap > 0
             else "No stabilization gap — reallocation optional, headroom preserved."),
            "Constraint policy: dept floors ≥80% of baseline, category cut caps enforced, CFO approval required."],
        trace=[f"dept actuals (90d) vs quarterly budgets → {hot} {util[hot]:.0f}%",
            f"cap check: proposed total ≤ {m(model['cap_q'])} / quarter",
            f"gap-to-floor: {m(gap)} · AR pull-forward lever available",
            f"greedy allocation under caps {json.dumps({k: f'{v:.0%}' for k, v in CUT_CAPS.items()})}",
            "output: approval-ready line items + rationale + risk flags"])

    t3 = time.perf_counter()
    if ss.fp_scen is None: do_sweep(actor="ORACLE · agent", quiet=True)
    rec = ss.fp_scen["rec"]; sdf = ss.fp_scen["df"]
    rrow = sdf[sdf["id"] == rec].iloc[0]
    oracle = dict(code="ORACLE", letter="O", hue=VIOLET, role="Scenario Planner",
        conf=clamp(conf_a - 3, 60, 95), ms=round((time.perf_counter() - t3) * 1000, 1),
        findings=[
            f"Evaluated {len(sdf)} scenarios over 90 days. Recommended: {rrow['name']}.",
            f"{rrow['name']}: min cash {m(rrow['min_cash'])}, end {m(rrow['end_cash'])}, breach-days {int(rrow['breach_days'])}.",
            ss.fp_scen["why"][0]] ,
        trace=[f"fan-out {len(sdf)} scenario contexts (shared projection core)",
            "apply deltas: revenue boost · category multipliers · DSO · freeze · one-offs",
            f"score = .45·end + .35·min-safety + .10·revenue + .10·conf − breach penalty",
            f"winner: {rrow['name']} · score {rrow['score']:.3f}",
            "recommendation is advisory — human CFO approval gates any change"])
    ss.fp_agents = dict(atlas=atlas, vera=vera, balance=balance, oracle=oracle)
    for a in (atlas, vera, balance, oracle):
        log("AGENT", f"{a['code']} completed in {a['ms']}ms · conf {a['conf']:.0f}% · {a['findings'][0]}",
            actor=actor or f"{a['code']} · agent", role="System" if actor is None else ss.w_role)
    return ss.fp_agents

def do_sweep(actor=None, quiet=False):
    world = read_world(); rows = []; details = {}
    for sc in SCENARIOS:
        fc = run_forecast(sc["p"], 90, ss.fp_plan)
        min_cash = float(fc["cash"].min()); end_cash = float(fc["cash"].iloc[-1])
        breach_days = int((fc["cash"] < world["safety"]).sum())
        rev90 = float(fc["rev"].sum()); opex90 = float(fc["opex"].sum())
        net_daily = (end_cash - ss.fp_sim["cash"]) / 90
        runway = 999 if net_daily >= 0 else int(ss.fp_sim["cash"] / -net_daily)
        conf = clamp(ss.fp_model["conf"] - (4 if sc["id"] in ("shock", "growth") else 0), 55, 96)
        rows.append(dict(id=sc["id"], name=sc["name"], hue=sc["hue"], tag=sc["tag"], min_cash=min_cash,
            end_cash=end_cash, breach_days=breach_days, rev90=rev90, opex90=opex90,
            net_daily=net_daily, runway=runway, conf=conf))
        details[sc["id"]] = fc
    df = pd.DataFrame(rows)
    def norm(s):
        lo, hi = s.min(), s.max(); return (s - lo) / (hi - lo) if hi > lo else s * 0 + .5
    df["risk"] = (df["breach_days"] / 90 * 70 + (1 - (df["min_cash"] / world["safety"]).clip(0, 1.5) / 1.5) * 30).round(1)
    df["score"] = (.45 * norm(df["end_cash"]) + .35 * norm(df["min_cash"]) + .10 * norm(df["rev90"])
                   + .10 * df["conf"] / 100 - df["breach_days"] / 90 * .5)
    rec = df.loc[df["score"].idxmax(), "id"]
    r = df[df["id"] == rec].iloc[0]; b = df[df["id"] == "baseline"].iloc[0]
    why = [
        f"{r['name']} keeps the 90-day minimum at {m(r['min_cash'])} vs {m(b['min_cash'])} baseline "
        f"({m(r['min_cash'] - b['min_cash'])} safer) while ending at {m(r['end_cash'])}.",
        (f"It eliminates all {int(b['breach_days'])} baseline breach-days below the {m(world['safety'],0)} floor."
         if r["breach_days"] == 0 and b["breach_days"] > 0 else
         f"Breach-days: {int(r['breach_days'])} vs {int(b['breach_days'])} baseline."),
        f"Trade-off: 90-day revenue {m(r['rev90'])} vs {m(b['rev90'])} baseline "
        f"({m(r['rev90'] - b['rev90'])}); opex {m(r['opex90'])} ({m(r['opex90'] - b['opex90'])}).",
        f"Confidence {r['conf']:.0f}% from a {ss.fp_model['mape']:.1f}% backtest MAPE — advisory only; CFO approval gates execution."]
    ss.fp_scen = dict(df=df, details=details, rec=rec, why=why, at_day=ss.fp_sim["day"])
    if not quiet:
        log("SCENARIO", f"Sweep of {len(df)} scenarios @ day {ss.fp_sim['day']} → recommend {r['name']} (score {r['score']:.3f})",
            actor=actor)
    return ss.fp_scen

# ──────────────────────────────────────────────────────────────────────────────
# BUDGET PLAN (approval-ready)
# ──────────────────────────────────────────────────────────────────────────────
def plan_from_lines(lines, dso_delta, freeze, version, status, note="", by=None):
    model = ss.fp_model
    mult = {}; monthly_prop = dict(model["monthly"])
    for ln in lines:
        if ln["type"] == "cat":
            cur = model["monthly"][ln["cat"]]
            mult[ln["cat"]] = ln["proposed"] / cur if cur else 1.0
            monthly_prop[ln["cat"]] = ln["proposed"]
    cur_total = sum(model["monthly"][c] for c in ALL_CATS)
    prop_total = sum(monthly_prop[c] for c in ALL_CATS)
    dept_prop = {d: sum(monthly_prop.get(c, 0) * w for c, w in m.items()) for d, m in DEPTS.items()}
    violations = []
    for d in DEPTS:
        floor = model["dept_base"][d] * .80
        if dept_prop[d] < floor:
            violations.append(f"{d} proposed {m(dept_prop[d]*3)}/q below 80% floor {m(floor*3)}/q")
    if prop_total * 3 > model["cap_q"]:
        violations.append(f"Total {m(prop_total*3)}/q exceeds quarterly cap {m(model['cap_q'])}")
    if prop_total < cur_total * .78:
        violations.append("Aggregate cut deeper than 22% policy limit")
    plan = dict(lines=lines, mult=mult, dso_delta=dso_delta, freeze=freeze, version=version,
        status=status, note=note, by=by or persona()["name"], monthly_cur=cur_total, monthly_prop=prop_total,
        savings=cur_total - prop_total, dept_prop=dept_prop, violations=violations,
        created=datetime.now().strftime("%b %d %H:%M"), decision_by=None, decision_note=None)
    fc_b = run_forecast(None, 90); fc_p = run_forecast("plan", 90, plan)
    plan["impact"] = dict(min_b=float(fc_b["cash"].min()), min_p=float(fc_p["cash"].min()),
        end_b=float(fc_b["cash"].iloc[-1]), end_p=float(fc_p["cash"].iloc[-1]),
        pull=.20 * sum(a for _, a in ss.fp_sim["queue"]))
    return plan

def build_plan(auto=False):
    model = ss.fp_model; world = read_world(); stats = model["stats"]
    fc = run_forecast(None, 90); min_cash = float(fc["cash"].min())
    needed = max(0.0, world["safety"] * 1.15 - min_cash) + 40_000
    pull_est = .20 * sum(a for _, a in ss.fp_sim["queue"])
    residual = max(0.0, needed - .8 * pull_est)
    monthly_cut = clamp(residual * 30 / 45, 25_000, sum(model["monthly"][c] for c in CUT_CAPS) * .22)
    lines = []; remaining = monthly_cut
    for cat in sorted(CUT_W, key=lambda c: -CUT_W[c]):
        if remaining <= 0: break
        want = monthly_cut * CUT_W[cat]; cap = model["monthly"][cat] * CUT_CAPS[cat]
        cut = min(want, cap, remaining); remaining -= cut
        if cut < 1500: continue
        cur = model["monthly"][cat]
        lines.append(dict(type="cat", cat=cat, dept=next(d for d, mm in DEPTS.items() if cat in mm),
            current=cur, proposed=round(cur - cut, -2),
            rationale=f"QoQ {pct(stats[cat]['growth'])}, {stats[cat]['anomalies']} anomaly days; "
                      f"cut {cut/cur*100:.0f}% (cap {CUT_CAPS[cat]*100:.0f}%). Frees {m(cut)}/mo.",
            risk="Low" if cut / cur < .25 else "Medium", approver="CFO"))
    if lines:
        sw = next((l for l in lines if l["cat"] == "Software & Tools"), None)
        invest = 8_000
        if sw: sw["proposed"] += invest; sw["rationale"] += f" Includes +{m(invest)}/mo CS retention tooling."
        else:
            cur = model["monthly"]["Software & Tools"]
            lines.append(dict(type="cat", cat="Software & Tools", dept="Customer Success", current=cur,
                proposed=round(cur + invest, -2),
                rationale=f"Reinvest {m(invest)}/mo into retention tooling to counter churn.", risk="Low", approver="CFO"))
    dso_delta = -7 if needed > 0 else 0
    if dso_delta:
        lines.append(dict(type="lever", cat="Collections acceleration", dept="G&A",
            current=f"DSO {world['dso']}d", proposed=f"DSO {world['dso']+dso_delta}d",
            rationale=f"Tighten dunning + early-pay discounts: −7d DSO, ~{m(pull_est)} one-time AR pull-forward.",
            risk="Low", approver="CFO"))
    freeze = monthly_cut > 60_000
    if freeze:
        lines.append(dict(type="lever", cat="Hiring freeze", dept="Engineering", current="Open reqs",
            proposed="Frozen ≤90d", rationale="Payroll −6%, contractors −12% while floor is at risk.",
            risk="Medium", approver="CFO"))
    for k in [k for k in ss.keys() if str(k).startswith("pl_")]: del ss[k]
    actor = "BALANCE · agent" if auto else persona()["name"]
    plan = plan_from_lines(lines, dso_delta, freeze, 1, "DRAFT",
        note="Auto-drafted from ATLAS breach alert." if auto else "Drafted from Scenario Lab recommendation.", by=actor)
    ss.fp_plan = plan
    log("PLAN", f"{'Auto-draft' if auto else 'Draft'} v1: {len([l for l in lines if l['type']=='cat'])} adjustments · "
        f"net savings {m(plan['savings'])}/mo · projected min {m(plan['impact']['min_p'])}", actor=actor,
        role="System" if auto else ss.w_role)
    return plan

def refresh_plan_from_widgets():
    p = ss.fp_plan
    if not p: return
    lines = []
    for i, ln in enumerate(p["lines"]):
        ln = dict(ln)
        if ln["type"] == "cat":
            ln["proposed"] = float(ss.get(f"pl_{i}", ln["proposed"]))
        lines.append(ln)
    np_ = plan_from_lines(lines, p["dso_delta"], p["freeze"], p["version"], p["status"], p["note"], p["by"])
    np_["decision_by"] = p["decision_by"]; np_["decision_note"] = p["decision_note"]; np_["created"] = p["created"]
    ss.fp_plan = np_

def apply_plan_to_sim():
    p = ss.fp_plan; sim = ss.fp_sim
    sim["plan_mult"] = dict(p["mult"]); sim["plan_dso"] = p["dso_delta"]; sim["plan_freeze"] = p["freeze"]
    sim["pull_pending"] = .20 * sum(a for _, a in sim["queue"])
    p["status"] = "APPLIED"
    log("APPROVAL", f"Plan v{p['version']} APPLIED to simulation · savings {m(p['savings'])}/mo · "
        f"AR pull {m(sim['pull_pending'])} queued · sandbox only, no real transactions", actor=persona()["name"])

# ──────────────────────────────────────────────────────────────────────────────
# EXPORTS
# ──────────────────────────────────────────────────────────────────────────────
def plan_csv():
    p = ss.fp_plan
    rows = [dict(dept=l["dept"], item=l["cat"], type=l["type"],
        current=l["current"] if l["type"] == "cat" else l["current"],
        proposed=l["proposed"], monthly_delta=(l["proposed"] - l["current"]) if l["type"] == "cat" else 0,
        rationale=l["rationale"], risk=l["risk"], approver=l["approver"]) for l in p["lines"]]
    return pd.DataFrame(rows).to_csv(index=False)

def report_md():
    world = read_world(); sim = ss.fp_sim; model = ss.fp_model
    L = [f"# FinPilot Enterprise — FP&A Decision Brief", f"**{COMPANY}** · generated {datetime.now():%Y-%m-%d %H:%M}",
         f"", f"> Simulation sandbox — synthetic data only. No real financial transactions executed.", f"",
         f"## Position (sim day {sim['day']})",
         f"- Cash on hand: **{m(sim['cash'])}** · safety floor {m(world['safety'],0)}",
         f"- Projected 90-day minimum (baseline): **{m(sim.get('proj_min', 0))}**",
         f"- Backtest MAPE {model['mape']:.1f}% · forecast confidence {model['conf']:.0f}%", f""]
    if ss.fp_scen:
        L += ["## Scenario comparison (90 days)", "| Scenario | Min cash | End cash | Breach days | Confidence |",
              "|---|---|---|---|---|"]
        for _, r in ss.fp_scen["df"].iterrows():
            star = " ⭐" if r["id"] == ss.fp_scen["rec"] else ""
            L.append(f"| {r['name']}{star} | {m(r['min_cash'])} | {m(r['end_cash'])} | {int(r['breach_days'])} | {r['conf']:.0f}% |")
        L += ["", "**Recommendation rationale:**"] + [f"- {w}" for w in ss.fp_scen["why"]] + [""]
    if ss.fp_plan:
        p = ss.fp_plan
        L += [f"## Budget adjustment plan v{p['version']} — {p['status']}",
              f"Net monthly savings **{m(p['savings'])}** · prepared by {p['by']}",
              f"Projected minimum: {m(p['impact']['min_b'])} → **{m(p['impact']['min_p'])}**", "",
              "| Dept | Item | Current | Proposed | Rationale |", "|---|---|---|---|---|"]
        for l in p["lines"]:
            cur = m(l["current"]) if l["type"] == "cat" else str(l["current"])
            prop = m(l["proposed"]) if l["type"] == "cat" else str(l["proposed"])
            L.append(f"| {l['dept']} | {l['cat']} | {cur} | {prop} | {l['rationale']} |")
        L += ["", f"Constraint checks: {'PASS' if not p['violations'] else 'FAIL — ' + '; '.join(p['violations'])}"]
    adf = audit_df().tail(12)
    L += ["", "## Audit trail (latest)", "| Time | Actor | Action | Detail | Hash |", "|---|---|---|---|---|"]
    for _, r in adf.iterrows():
        L.append(f"| {r.ts} | {r.actor} | {r.action} | {r.detail[:90]} | `{r.hash}` |")
    return "\n".join(L)

# ──────────────────────────────────────────────────────────────────────────────
# BOOT SEQUENCE
# ──────────────────────────────────────────────────────────────────────────────
def boot():
    seed = int(ss.get("fp_seed", 20261228))
    box = st.empty()
    def stage(lines):
        body = "<br>".join(lines)
        box.markdown(f'<div class="fp-boot"><span class="hd">🧭 FinPilot Enterprise</span> · autonomous FP&A boot<br><br>{body}</div>',
                     unsafe_allow_html=True)
    audit_conn()
    stage(["▸ provisioning synthetic ledger…"]); time.sleep(.25)
    ss.fp_data = generate_history(seed); ss.fp_model = build_model(ss.fp_data, seed)
    log("SESSION", f"Session initialized · persona {persona()['name']} ({ss.get('w_role','Analyst')})", actor="FinPilot", role="System")
    log("DATA", f"Synthetic ledger generated · seed {seed} · {ss.fp_model['rows']} daily rows · "
        f"{HIST_DAYS//30} months · closing cash {m(START_CASH)}", actor="FinPilot", role="System")
    stage(["▸ provisioning synthetic ledger… <span class='ok'>✓ 540 days · 3 revenue streams · 8 cost categories</span>",
           "▸ calibrating projection model (walk-forward backtest)…"]); time.sleep(.3)
    log("MODEL", f"Backtest MAPE {ss.fp_model['mape']:.1f}% · band coverage {ss.fp_model['coverage']:.0f}% · "
        f"confidence {ss.fp_model['conf']:.0f}%", actor="ATLAS · agent", role="System")
    init_sim(pre=0)
    ss.fp_plan = None; ss.fp_scen = None
    stage(["▸ provisioning synthetic ledger… <span class='ok'>✓</span>",
           "▸ calibrating projection model… <span class='ok'>✓ MAPE " + f"{ss.fp_model['mape']:.1f}%</span>",
           "▸ spawning agents: ATLAS · VERA · BALANCE · ORACLE…"]); time.sleep(.3)
    do_sweep(actor="ORACLE · agent", quiet=True); run_agents()
    stage(["▸ ledger <span class='ok'>✓</span> · model <span class='ok'>✓</span> · agents <span class='ok'>✓ 4/4 online</span>",
           "▸ scenario sweep… <span class='ok'>✓ 6 evaluated · recommendation ready</span>",
           "▸ engaging live simulation autopilot…"]); time.sleep(.3)
    init_sim(pre=14)
    log("SIM", "Autopilot engaged · pre-ran 14 days · live ticking enabled", actor="FinPilot", role="System")
    stage(["▸ ledger <span class='ok'>✓</span> · model <span class='ok'>✓</span> · agents <span class='ok'>✓</span> · scenarios <span class='ok'>✓</span>",
           "▸ live simulation <span class='ok'>✓ RUNNING — day 14 · cash " + m(ss.fp_sim["cash"]) + "</span>",
           "<span class='ok'>✓ handoff to operator — sandbox mode, no real transactions</span>"]); time.sleep(.45)
    box.empty()
    ss.fp_ready = True

# ──────────────────────────────────────────────────────────────────────────────
# RENDER: HEADER + SIDEBAR
# ──────────────────────────────────────────────────────────────────────────────
LOGO = """<svg width="42" height="42" viewBox="0 0 48 48"><defs>
<linearGradient id="fpg" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#2DD4BF"/><stop offset=".55" stop-color="#38BDF8"/><stop offset="1" stop-color="#A78BFA"/>
</linearGradient></defs>
<rect x="2" y="2" width="44" height="44" rx="12" fill="none" stroke="url(#fpg)" stroke-width="2.5"/>
<path d="M12 30 L24 10 L36 30 L24 24 Z" fill="url(#fpg)"/>
<circle cx="24" cy="34" r="3" fill="#2DD4BF"/></svg>"""

def render_header():
    sim = ss.fp_sim; p = persona()
    mode = "done" if sim["done"] else ("live" if sim["running"] else "paused")
    dot = f'<span class="fp-dot {"" if mode=="live" else mode}"></span>'
    mlabel = {"live": "LIVE", "paused": "PAUSED", "done": "COMPLETE"}[mode]
    alert = sim.get("alert")
    achip = ""
    if alert and alert["level"] == "critical": achip = chip("● CASH BREACH", "rose")
    elif alert and alert["level"] == "warning": achip = chip("● BREACH PROJECTED", "amber")
    elif alert: achip = chip("● STABLE", "lime")
    with st.container(key="fp_header"):
        st.markdown(f"""<div class="fp-head">
<div class="fp-brand">{LOGO}<div><div class="fp-title">FinPilot Enterprise</div>
<div class="fp-sub">Autonomous FP&A · {COMPANY}</div></div></div>
<div class="fp-headright">{chip(f"{dot} {mlabel} · DAY {sim['day']}/{SIM_CAP}", "teal")}
{achip}{chip("🛡 SANDBOX — NO REAL TRANSACTIONS", "violet")}
{chip(f"👤 {p['name']} · {ss.get('w_role','Analyst')}", "cyan")}</div></div>
<div class="fp-steps"><b>Demo flow:</b> ① watch live cash & alerts → ② compare scenarios →
③ submit plan as Analyst → ④ switch to CFO, approve & apply → ⑤ watch recovery · every action lands in the hash-chained audit trail</div>""",
            unsafe_allow_html=True)

def render_sidebar():
    with st.sidebar:
        st.markdown(f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:6px">{LOGO}'
                    f'<div><div style="font-family:Space Grotesk;font-weight:700;font-size:1.05rem">Mission Control</div>'
                    f'<div class="fp-sub">persona · levers · exports</div></div></div>', unsafe_allow_html=True)
        ss.setdefault("w_role", "Analyst")
        role = st.selectbox("Active persona (RBAC)", list(PERSONAS.keys()), key="w_role",
            format_func=lambda r: f"{PERSONAS[r]['name']} — {r}")
        if ss.get("fp_prev_role") != role:
            if ss.get("fp_prev_role") is not None:
                log("ROLE", f"Persona switched {ss.fp_prev_role} → {role} ({PERSONAS[role]['name']})", actor=PERSONAS[role]["name"], role=role)
            ss.fp_prev_role = role
        p = persona()
        st.markdown(f'<div class="fp-panel" style="padding:10px 12px"><div style="display:flex;gap:10px;align-items:center">'
            f'<div class="fp-mono-badge" style="--acc:{p["hue"]};background:{p["hue"]}">{p["ini"]}</div>'
            f'<div><b>{p["name"]}</b><div class="fp-note">{p["title"]}</div></div></div>'
            f'<div style="margin-top:8px">{chip(f"{len(p["perms"])} permissions", "cyan")} '
            f'{chip("approve" if can("approve") else "no approval rights", "lime" if can("approve") else "amber")}</div></div>',
            unsafe_allow_html=True)
        lock = not can("levers")
        if lock: st.caption("🔒 Levers are read-only for this persona. Switch to Analyst or CFO to steer.")
        st.markdown("##### 🎛 Simulation levers — applied live")
        for k, v in [("w_rev", 6), ("w_opex", 6), ("w_vol", 1.0), ("w_dso", 45), ("w_safety", 500), ("w_freeze", False)]:
            ss.setdefault(k, v)
        st.slider("Revenue momentum (%/yr)", -20, 40, step=1, key="w_rev", disabled=lock,
                  help="Annualized growth applied to the revenue run-rate.")
        st.slider("Opex pressure (%)", -15, 25, step=1, key="w_opex", disabled=lock,
                  help="Inflation / spend drift on all operating costs.")
        st.slider("Market volatility (×)", 0.4, 2.0, step=0.1, key="w_vol", disabled=lock,
                  help="Scales daily revenue & cost noise — widens forecast bands.")
        st.slider("Collections DSO (days)", 30, 60, step=1, key="w_dso", disabled=lock,
                  help="Days until 40% of each invoice is collected.")
        st.slider("Cash safety floor ($k)", 250, 800, step=25, key="w_safety", disabled=lock,
                  help="Alert threshold used by ATLAS and all scenario scoring.")
        st.toggle("Hiring freeze (payroll −6%, contractors −12%)", key="w_freeze", disabled=lock)
        if ss.get("fp_prev_freeze") != ss.w_freeze and ss.get("fp_prev_freeze") is not None and can("levers"):
            log("PARAM", f"Hiring freeze {'ON' if ss.w_freeze else 'OFF'}")
        ss.fp_prev_freeze = ss.w_freeze

        st.markdown("##### 📤 Approval-ready exports")
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Forecast CSV", use_container_width=True):
                if require("export", "export forecast"):
                    fc = run_forecast(None, 90)
                    log("EXPORT", "90-day cash-flow forecast CSV")
                    st.download_button("⬇ Download forecast", fc.to_csv(index=False), "finpilot_forecast.csv",
                                       "text/csv", use_container_width=True)
        with c2:
            if st.button("Decision brief", use_container_width=True):
                if require("export", "export brief"):
                    log("EXPORT", "Markdown decision brief (scenarios + plan + audit)")
                    st.download_button("⬇ Download brief", report_md(), "finpilot_brief.md",
                                       "text/markdown", use_container_width=True)
        st.markdown("##### ⚙️ Dataset")
        if st.button("🎲 Regenerate synthetic dataset", use_container_width=True):
            if require("reset", "regenerate dataset"):
                ss.fp_seed = int(np.random.default_rng().integers(1_000_000, 9_999_999))
                ss.fp_reset_all = True; st.rerun()
        if st.button("↺ Restart simulation (keep dataset)", use_container_width=True):
            if require("reset", "restart simulation"):
                ss.fp_restart = True; st.rerun()
        adf = audit_df()
        st.markdown(f'<div class="fp-note" style="margin-top:10px">Ledger: <b>{len(adf)}</b> hash-chained entries · '
                    f'tip <span style="font-family:JetBrains Mono;color:{TEAL}">{adf["hash"].iloc[-1] if len(adf) else "—"}</span><br>'
                    f'Seed {ss.get("fp_seed", 20261228)} · SQLite embedded audit store (PostgreSQL stand-in)</div>',
                    unsafe_allow_html=True)

# ──────────────────────────────────────────────────────────────────────────────
# RENDER: LIVE COCKPIT (auto-ticking fragment)
# ──────────────────────────────────────────────────────────────────────────────
def cockpit_body():
    sim = ss.fp_sim; world = read_world()
    interval = SPEEDS[ss.get("fp_speed", "1×")]
    if sim["running"] and not sim["done"] and time.time() - sim["last_tick"] >= interval * .85:
        sim["last_tick"] = time.time(); sim_step()

    # control deck — permanently visible
    c = st.columns([1.15, .85, .85, 1.25, 1.9, 1.15, 1.05])
    with c[0]:
        lbl = "⏸ Pause" if sim["running"] else "▶ Resume"
        if sim["done"]: lbl = "🏁 Complete"
        if st.button(lbl, use_container_width=True, type="primary", disabled=sim["done"]):
            sim["running"] = not sim["running"]
            log("SIM", f"Operator {'resumed' if sim['running'] else 'paused'} live simulation at day {sim['day']}")
            st.rerun()
    with c[1]:
        if st.button("⏭ +1 day", use_container_width=True, disabled=sim["done"]):
            sim_step(); sim["last_tick"] = time.time()
            st.rerun(scope="fragment") if hasattr(st, "fragment") else st.rerun()
    with c[2]:
        if st.button("⏩ +7 days", use_container_width=True, disabled=sim["done"]):
            for _ in range(7): sim_step(silent=True)
            log("SIM", f"Fast-forward +7 days → day {sim['day']}"); st.rerun()
    with c[3]:
        if st.button("⚡ Inject revenue shock", use_container_width=True, disabled=sim["done"],
                     help="−15% revenue step + $45k pipeline freeze. Stress the platform."):
            if require("shock", "inject revenue shock"):
                sim["rev_mult"] *= .85; sim["cash"] -= 45_000; sim["shocks"] += 1
                d = sim["hist"][-1]["date"]
                push_event(sim["day"], d, "SHOCK: pipeline freeze — revenue base −15%", -45_000, "shock")
                log("PARAM", f"Revenue shock injected (×0.85, −$45k) at day {sim['day']}")
                st.toast("⚡ Shock injected — watch ATLAS re-project the floor.", icon="⚡"); st.rerun()
    with c[4]:
        ss.setdefault("spd", ss.get("fp_speed", "1×"))
        spd = st.radio("Speed", list(SPEEDS.keys()), key="spd", horizontal=True, label_visibility="collapsed")
        if spd != ss.get("fp_speed", "1×"):
            ss.fp_speed = spd; log("PARAM", f"Simulation speed → {spd}"); st.rerun()
    with c[5]:
        if st.button("🧪 Run scenario sweep", use_container_width=True):
            if require("sweep", "run scenario sweep"):
                do_sweep(); run_agents(); st.toast("🧪 6 scenarios re-evaluated from live position.", icon="🧪"); st.rerun()
    with c[6]:
        if st.button("↺ Restart", use_container_width=True):
            if require("reset", "restart simulation"):
                ss.fp_restart = True; st.rerun()

    st.markdown(f'<div class="fp-progress"><i style="width:{sim["day"]/SIM_CAP*100:.0f}%"></i></div>'
                f'<div class="fp-note">Sim day {sim["day"]} / {SIM_CAP} · {dstr(sim["hist"][-1]["date"])} · '
                f'levers: growth {ss.w_rev:+d}%/yr · opex {ss.w_opex:+d}% · DSO {ss.w_dso}d · '
                f'vol {ss.w_vol:.1f}× · floor {m(world["safety"],0)}'
                f'{" · 🧊 freeze" if ss.w_freeze else ""}{" · 📋 plan active" if sim["plan_mult"] else ""}</div>',
                unsafe_allow_html=True)

    alert = sim.get("alert")
    if alert:
        cls, ic = {"ok": ("ok", "🟢"), "warning": ("warn", "⚠️"), "critical": ("crit", "🚨")}[alert["level"]]
        st.markdown(f'<div class="fp-alert {cls}"><div class="ic">{ic}</div><div><b>ATLAS · day {alert["day"]}</b><br>'
                    f'<span>{alert["msg"]}</span></div></div>', unsafe_allow_html=True)

    if sim["done"]:
        nets = [h["net"] for h in sim["hist"][1:]]
        st.markdown(f'<div class="fp-panel"><h3>🏁 Simulation complete — 120-day outcome</h3>'
            f'<div class="fp-kpis">'
            + kpi("End cash", m(sim["cash"]), f"start {m(START_CASH)}", TEAL)
            + kpi("Floor breaches", str(sim["breaches"]), "alert escalations", ROSE if sim["breaches"] else LIME)
            + kpi("Avg daily net", m(float(np.mean(nets)) if nets else 0), "collections − opex", CYAN)
            + kpi("Shocks absorbed", str(sim["shocks"]), "operator stress tests", AMBER)
            + kpi("Events logged", str(len(audit_df())), "hash-chained", VIOLET)
            + '</div><div class="fp-note">Restart to replay with new levers, or regenerate the dataset for a fresh company trajectory.</div></div>',
            unsafe_allow_html=True)

    # KPI row
    hist_tail = sim["hist"][-30:]
    nets7 = [h["net"] for h in sim["hist"][-7:]] or [0]
    net7 = float(np.mean(nets7))
    daily_opex = float(np.mean([h["opex"] for h in sim["hist"][-7:]]) or 48_000)
    coverage = sim["cash"] / daily_opex if daily_opex else 0
    model = ss.fp_model
    util = max(model["dept_actual"][d] / model["budgets"][d] * 100 for d in DEPTS)
    proj = sim.get("proj_min", sim["cash"])
    pchip = chip("BELOW FLOOR", "rose") if proj < world["safety"] else chip("ABOVE FLOOR", "lime")
    st.markdown('<div class="fp-kpis">'
        + kpi("Cash on hand", m(sim["cash"]), f'<span class="{"fp-up" if net7>=0 else "fp-dn"}">{"▲" if net7>=0 else "▼"} {m(abs(net7))}/day</span> 7d avg', TEAL, [h["cash"] for h in hist_tail])
        + kpi("Net daily flow", m(net7), "collections − opex", CYAN, nets7)
        + kpi("Proj. 60d minimum", m(proj), pchip, VIOLET)
        + kpi("Opex coverage", f"{coverage:.0f}d", "cash ÷ daily opex", AMBER)
        + kpi("Budget heat (Q)", f"{util:.0f}%", "hottest dept vs budget", MAGENTA)
        + kpi("Forecast confidence", f"{model['conf']:.0f}%", f"MAPE {model['mape']:.1f}% · cov {model['coverage']:.0f}%", LIME)
        + '</div>', unsafe_allow_html=True)

    # live chart
    tail = pd.DataFrame(sim["hist"]).tail(100)
    fc = run_forecast(None, 45)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=tail["date"], y=tail["cash"], name="Actual cash", mode="lines",
        line=dict(color=TEAL, width=2.5), fill="tozeroy", fillcolor="rgba(45,212,191,.10)"))
    fig.add_trace(go.Scatter(x=fc["date"], y=fc["hi"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=fc["date"], y=fc["lo"], mode="lines", line=dict(width=0), fill="tonexty",
        fillcolor="rgba(56,189,248,.12)", name="80% interval"))
    fig.add_trace(go.Scatter(x=fc["date"], y=fc["cash"], name="ATLAS projection", mode="lines",
        line=dict(color=CYAN, width=2, dash="dash")))
    fig.add_hline(y=world["safety"], line=dict(color=AMBER, width=1.5, dash="dot"),
                  annotation_text=f"safety floor {m(world['safety'],0)}", annotation_font_color=AMBER, annotation_font_size=10)
    breach = fc[fc["cash"] < world["safety"]]
    if len(breach):
        fig.add_vrect(x0=breach["date"].iloc[0], x1=breach["date"].iloc[-1], fillcolor="rgba(251,113,133,.10)", line_width=0)
    evs = [e for e in sim["events"] if abs(e["amt"]) >= 30_000][:12]
    if evs:
        fig.add_trace(go.Scatter(x=[e["date"] for e in evs],
            y=[next((h["cash"] for h in sim["hist"] if h["date"] == e["date"]), sim["cash"]) for e in evs],
            mode="markers", name="Major events", marker=dict(symbol="diamond", size=9,
            color=[LIME if e["amt"] > 0 else ROSE for e in evs], line=dict(color=INK, width=1)),
            text=[f"{e['title']} · {m(e['amt'])}" for e in evs], hoverinfo="text+x"))
    fig.add_vline(x=tail["date"].iloc[-1], line=dict(color=VIOLET, width=1.5),
                  annotation_text="now", annotation_font_color=VIOLET, annotation_font_size=10)
    base_fig(fig, 340)
    plot(fig, key="live_cash")

    left, right = st.columns([1.25, 1])
    with left:
        st.markdown('<div class="fp-sechead"><h3>📡 Event wire</h3><span class="tag">market feed · lumps · agent actions</span></div>', unsafe_allow_html=True)
        rows = []
        kind_icon = {"churn": "📉", "win": "🎉", "oneoff": "🧾", "lump": "🏦", "windfall": "✨", "leak": "💧",
                     "risk": "⏳", "info": "🗓", "shock": "⚡", "plan": "📋"}
        for e in ss.fp_sim["events"][:30]:
            amt = ""
            if e["amt"]:
                cls = "fp-up" if e["amt"] > 0 else "fp-dn"
                amt = f'<span class="a {cls}">{m(e["amt"])}</span>'
            note = f'<small>{htmlmod.escape(e["note"])}</small>' if e["note"] else ""
            rows.append(f'<div class="fp-ev"><span class="d">D{e["day"]}<br>{dstr(e["date"])}</span>'
                        f'<span class="t">{kind_icon.get(e["kind"],"•")} {htmlmod.escape(e["title"])}{note}</span>{amt}</div>')
        with st.container(height=330):
            st.markdown(f'<div class="fp-feed">{"".join(rows) or "<div class=fp-note>Feed warming up…</div>"}</div>',
                        unsafe_allow_html=True)
    with right:
        st.markdown('<div class="fp-sechead"><h3>🤖 Agent wire</h3><span class="tag">autonomous reasoning</span></div>', unsafe_allow_html=True)
        rec_name = ss.fp_scen["df"].loc[ss.fp_scen["df"]["id"] == ss.fp_scen["rec"], "name"].iloc[0] if ss.fp_scen else "—"
        plan = ss.fp_plan
        pstat = plan["status"] if plan else "not drafted"
        phue = {"DRAFT": "amber", "PENDING": "cyan", "APPLIED": "lime", "REJECTED": "rose", "APPROVED": "lime"}.get(pstat, "")
        comp = float(np.mean([a["conf"] for a in ss.fp_agents.values()])) if ss.get("fp_agents") else model["conf"]
        st.markdown(f"""<div class="fp-panel">
<div class="fp-note">Composite agent confidence</div>{meter(comp, LIME if comp>=85 else AMBER)}
<div style="margin-top:10px;display:flex;gap:6px;flex-wrap:wrap">
{chip(f"ORACLE → {rec_name}", "violet")}{chip(f"PLAN · {pstat}", phue)}{chip(f"AR open {m(sum(a for _,a in sim['queue']))}", "cyan")}</div>
<div class="fp-note" style="margin-top:10px">{"BALANCE has a plan ready — open <b>Budget Plan</b> to review, submit (Analyst) and approve (CFO)." if plan else "Agents are monitoring. On the first floor alert, BALANCE auto-drafts a stabilization plan."}<br>
Open <b>Scenario Lab</b> for the full comparison and rationale.</div></div>""", unsafe_allow_html=True)
        if plan is None:
            if st.button("🤖 Draft stabilization plan now", use_container_width=True):
                if require("draft", "draft plan"):
                    build_plan(); do_sweep(quiet=True); st.toast("📋 BALANCE drafted plan v1.", icon="📋"); st.rerun()

# ──────────────────────────────────────────────────────────────────────────────
# RENDER: TABS
# ──────────────────────────────────────────────────────────────────────────────
def tab_overview():
    hist = ss.fp_data; world = read_world()
    st.markdown('<div class="fp-sechead"><h3>Cash trajectory — history + autonomous projection</h3>'
                '<span class="tag">540-day ledger · 90-day ATLAS forecast from live position</span></div>', unsafe_allow_html=True)
    htail = hist.tail(180); fc = run_forecast(None, 90)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=htail["date"], y=htail["cash"], name="Ledger cash", line=dict(color=TEAL, width=2.5),
        fill="tozeroy", fillcolor="rgba(45,212,191,.08)"))
    fig.add_trace(go.Scatter(x=fc["date"], y=fc["hi"], line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=fc["date"], y=fc["lo"], line=dict(width=0), fill="tonexty",
        fillcolor="rgba(167,139,250,.12)", name="80% interval"))
    fig.add_trace(go.Scatter(x=fc["date"], y=fc["cash"], name="90d projection", line=dict(color=VIOLET, width=2.2, dash="dash")))
    fig.add_hline(y=world["safety"], line=dict(color=AMBER, width=1.5, dash="dot"),
        annotation_text="safety floor", annotation_font_color=AMBER, annotation_font_size=10)
    breach = fc[fc["cash"] < world["safety"]]
    if len(breach):
        fig.add_vrect(x0=breach["date"].iloc[0], x1=breach["date"].iloc[-1], fillcolor="rgba(251,113,133,.10)", line_width=0,
                      annotation_text="projected shortage zone", annotation_font_color=ROSE, annotation_font_size=10)
    base_fig(fig, 360); plot(fig, key="ov_cash")

    l, r = st.columns(2)
    with l:
        st.markdown('<div class="fp-sechead"><h3>Revenue vs operating spend</h3><span class="tag">monthly · last 12 months</span></div>', unsafe_allow_html=True)
        mo = hist.set_index("date")[["revenue", "opex", "net"]].resample("ME").sum().tail(12)
        f2 = go.Figure()
        f2.add_trace(go.Bar(x=mo.index, y=mo["revenue"], name="Revenue", marker_color=TEAL, opacity=.9))
        f2.add_trace(go.Bar(x=mo.index, y=mo["opex"], name="Opex", marker_color=VIOLET, opacity=.9))
        f2.add_trace(go.Scatter(x=mo.index, y=mo["net"], name="Net", line=dict(color=AMBER, width=2.5), mode="lines+markers"))
        f2.update_layout(barmode="group"); base_fig(f2, 320); plot(f2, key="ov_rev")
    with r:
        st.markdown('<div class="fp-sechead"><h3>Where the money goes</h3><span class="tag">last 90 days · hue = QoQ growth</span></div>', unsafe_allow_html=True)
        stats = ss.fp_model["stats"]; cats = ALL_CATS
        vals = [float(hist[c].tail(90).sum()) for c in cats]
        growths = [stats[c]["growth"] for c in cats]
        f3 = go.Figure(go.Treemap(labels=cats, parents=["Opex"] * len(cats), values=vals,
            customdata=growths, marker=dict(colors=growths, colorscale=[[0, TEAL], [.5, AMBER], [1, ROSE]],
                cmin=-5, cmax=35, line=dict(color=INK, width=2)),
            texttemplate="<b>%{label}</b><br>$%{value:,.0f}<br>QoQ %{customdata:.0f}%",
            textfont=dict(family="Inter", size=12), hovertemplate="%{label}<br>$%{value:,.0f}<br>QoQ %{customdata:.1f}%<extra></extra>",
            root_color=SURF2))
        base_fig(f3, 320, legend=False); plot(f3, key="ov_tree")

    l2, r2 = st.columns([1.2, 1])
    with l2:
        st.markdown('<div class="fp-sechead"><h3>Department budgets — quarterly</h3><span class="tag">90d actuals vs budget · constraint anchors for BALANCE</span></div>', unsafe_allow_html=True)
        model = ss.fp_model; ds = list(DEPTS.keys())
        act = [model["dept_actual"][d] for d in ds]; bud = [model["budgets"][d] for d in ds]
        utils = [a / b * 100 for a, b in zip(act, bud)]
        cols = [TEAL if u <= 90 else (AMBER if u <= 100 else ROSE) for u in utils]
        f4 = go.Figure()
        f4.add_trace(go.Bar(y=ds, x=act, orientation="h", name="90d actual", marker_color=cols, opacity=.9,
            text=[f"{u:.0f}%" for u in utils], textposition="outside", textfont=dict(color=TXT, family="JetBrains Mono")))
        f4.add_trace(go.Scatter(y=ds, x=bud, mode="markers", name="Quarterly budget",
            marker=dict(symbol="line-ns", size=16, color=CYAN, line=dict(width=3, color=CYAN))))
        base_fig(f4, 300); f4.update_xaxes(range=[0, max(bud) * 1.2]); plot(f4, key="ov_budget")
    with r2:
        st.markdown('<div class="fp-sechead"><h3>VERA — expense findings</h3><span class="tag">anomaly scan · savings pool</span></div>', unsafe_allow_html=True)
        vera = ss.fp_agents["vera"]
        rows = []
        for c in sorted(ALL_CATS, key=lambda c: -ss.fp_model["stats"][c]["growth"]):
            s = ss.fp_model["stats"][c]
            gchip = chip(pct(s["growth"]), "rose" if s["growth"] > 15 else ("amber" if s["growth"] > 5 else "lime"))
            rows.append([c, m(s["monthly"]), gchip, str(s["anomalies"]), f"{s['share']:.0f}%"])
        st.markdown(html_table(["Category", "$/mo", "QoQ", "Anomaly days", "Share"], rows, right_cols=(1, 3, 4), maxh=252), unsafe_allow_html=True)
        st.markdown(f'<div class="fp-note" style="margin-top:8px">🔎 {vera["findings"][2]}</div>', unsafe_allow_html=True)

    st.markdown('<div class="fp-sechead"><h3>Monthly P&L — last 6 months</h3><span class="tag">synthetic ledger · calibrated cash path</span></div>', unsafe_allow_html=True)
    mo6 = hist.set_index("date")[["revenue", "opex", "net", "cash"]].resample("ME").agg(
        dict(revenue="sum", opex="sum", net="sum", cash="last")).tail(6)
    rows = []
    for d, r in mo6.iterrows():
        margin = r["net"] / r["revenue"] * 100
        rows.append([d.strftime("%b %Y"), m(r["revenue"]), m(r["opex"]),
                     f'<span class="{"fp-up" if r["net"]>=0 else "fp-dn"}">{m(r["net"])}</span>',
                     pct(margin), m(r["cash"])])
    st.markdown(html_table(["Month", "Revenue", "Opex", "Net", "Margin", "Cash (close)"], rows, right_cols=(1, 2, 3, 4, 5), maxh=280), unsafe_allow_html=True)
    model = ss.fp_model
    st.markdown(f'<div class="fp-note" style="margin-top:8px">Data lineage · seed <b>{model["seed"]}</b> · {model["rows"]} daily rows · '
                f'{HIST_DAYS//30} months · generated {model["generated"]} · revenue = subscriptions + services + licensing · '
                f'cash = 60% instant + 40% at DSO · calibrated to {m(START_CASH)} closing position.</div>', unsafe_allow_html=True)

def tab_agents():
    st.markdown('<div class="fp-sechead"><h3>Agent Studio</h3><span class="tag">four specialists · shared projection core · every run audited</span></div>', unsafe_allow_html=True)
    cards = []
    for a in ss.fp_agents.values():
        finds = "".join(f"<li>{htmlmod.escape(f)}</li>" for f in a["findings"])
        cards.append(f'<div class="fp-agent" style="--acc:{a["hue"]}"><div class="top">'
            f'<div class="fp-mono-badge" style="--acc:{a["hue"]};background:{a["hue"]}">{a["letter"]}</div>'
            f'<div><div class="nm">{a["code"]}</div><div class="rl">{a["role"]}</div></div>'
            f'<div style="margin-left:auto">{chip(f"✓ {a["ms"]}ms", "teal")}</div></div>'
            f'<div style="margin-top:8px">{conf_chip(a["conf"])}</div>{meter(a["conf"], a["hue"])}'
            f'<ul>{finds}</ul></div>')
    st.markdown(f'<div class="fp-agents">{"".join(cards)}</div>', unsafe_allow_html=True)
    for a in ss.fp_agents.values():
        with st.expander(f"🧠 {a['code']} — reasoning trace ({a['role']})"):
            st.markdown(f'<div class="fp-trace">{chr(10).join(htmlmod.escape(t) for t in a["trace"])}</div>', unsafe_allow_html=True)
    l, r = st.columns([1, 1.3])
    with l:
        model = ss.fp_model
        comp = float(np.mean([a["conf"] for a in ss.fp_agents.values()]))
        g = go.Figure(go.Indicator(mode="gauge+number", value=comp,
            number=dict(suffix="%", font=dict(color=TXT, family="JetBrains Mono", size=40)),
            title=dict(text="Composite forecast confidence", font=dict(color=MUT, size=13)),
            gauge=dict(axis=dict(range=[0, 100], tickcolor=MUT, tickfont=dict(size=10)),
                bar=dict(color=TEAL, thickness=.28), bgcolor="rgba(0,0,0,0)", borderwidth=0,
                steps=[dict(range=[0, 70], color="rgba(251,113,133,.25)"),
                       dict(range=[70, 85], color="rgba(251,191,36,.25)"),
                       dict(range=[85, 100], color="rgba(163,230,53,.22)")])))
        base_fig(g, 260, legend=False); plot(g, key="ag_gauge")
    with r:
        model = ss.fp_model
        st.markdown(f"""<div class="fp-panel"><h3>How confidence is earned — walk-forward backtest</h3>
<div class="fp-note">ATLAS re-projects a known 30-day window of the ledger from a cold start, then scores itself against what actually happened. No self-reported confidence.</div>
<div class="fp-kpis" style="margin-top:10px">
{kpi("Backtest MAPE", f"{model['mape']:.1f}%", "mean abs % error on cash path", CYAN)}
{kpi("80% band coverage", f"{model['coverage']:.0f}%", "actuals inside interval", LIME)}
{kpi("Daily σ", m(model['sigma']), "residual volatility → bands", VIOLET)}
</div><div class="fp-note">Bands widen with √horizon. Volatility lever widens them live. Scenario confidence is discounted for stress assumptions.</div></div>""",
            unsafe_allow_html=True)
        if st.button("🔁 Re-run full agent sweep from live position", type="primary", use_container_width=True):
            if require("agents", "re-run agents"):
                box = st.empty()
                for i, nm in enumerate(["ATLAS re-projecting…", "VERA re-scanning anomalies…", "BALANCE re-checking constraints…", "ORACLE re-scoring scenarios…"]):
                    box.markdown(f'<div class="fp-alert ok"><div class="ic">🤖</div><div><b>{nm}</b></div></div>', unsafe_allow_html=True)
                    time.sleep(.22)
                box.empty()
                do_sweep(quiet=True); run_agents(actor=persona()["name"])
                st.toast("✅ All four agents re-ran against the live position.", icon="✅"); st.rerun()

def tab_scenarios():
    sw = ss.fp_scen; world = read_world()
    st.markdown(f'<div class="fp-sechead"><h3>Scenario Lab</h3><span class="tag">6 strategies · 90-day horizon · scored from live day {sw["at_day"]} position</span></div>', unsafe_allow_html=True)
    cards = []
    for _, r in sw["df"].iterrows():
        rec = r["id"] == sw["rec"]
        bchip = chip(f"{int(r['breach_days'])} breach-days", "rose" if r["breach_days"] else "lime")
        cards.append(f'<div class="fp-scen {"rec" if rec else ""}" style="--acc:{r["hue"]}">'
            f'{"<span class=fp-recbadge>RECOMMENDED</span>" if rec else ""}'
            f'<div class="nm">{r["name"]}</div><div class="tg">{r["tag"]}</div>'
            f'<div class="kv"><span>Min cash</span><b>{m(r["min_cash"])}</b></div>'
            f'<div class="kv"><span>End cash</span><b>{m(r["end_cash"])}</b></div>'
            f'<div class="kv"><span>90d revenue</span><b>{m(r["rev90"])}</b></div>'
            f'<div style="margin-top:8px;display:flex;gap:5px;flex-wrap:wrap">{bchip}{conf_chip(r["conf"])}</div></div>')
    st.markdown(f'<div class="fp-scens">{"".join(cards)}</div>', unsafe_allow_html=True)

    fig = go.Figure()
    for _, r in sw["df"].iterrows():
        fc = sw["details"][r["id"]]
        fig.add_trace(go.Scatter(x=fc["date"], y=fc["cash"], name=r["name"],
            line=dict(color=r["hue"], width=3.5 if r["id"] == sw["rec"] else 1.8),
            opacity=1 if r["id"] == sw["rec"] else .8))
    fig.add_hline(y=world["safety"], line=dict(color=AMBER, width=1.5, dash="dot"),
        annotation_text="safety floor", annotation_font_color=AMBER, annotation_font_size=10)
    base_fig(fig, 380); plot(fig, key="sc_curves")

    rows = []
    maxend = sw["df"]["end_cash"].max()
    for _, r in sw["df"].sort_values("score", ascending=False).iterrows():
        bar = f'<div class="fp-bar"><i style="width:{clamp(r["end_cash"]/maxend*100,3,100):.0f}%;background:{r["hue"]}"></i></div>'
        risk = chip(f"{r['risk']:.0f}", "rose" if r["risk"] > 45 else ("amber" if r["risk"] > 20 else "lime"))
        rw = "∞" if r["runway"] >= 999 else f"{int(r['runway'])}d"
        star = "⭐ " if r["id"] == sw["rec"] else ""
        rows.append([f'{star}<b style="color:{r["hue"]}">{r["name"]}</b>', m(r["min_cash"]), m(r["end_cash"]) + bar,
                     chip(str(int(r["breach_days"])), "rose" if r["breach_days"] else "lime"),
                     m(r["rev90"]), m(r["net_daily"]) + "/d", rw, risk, f'{r["conf"]:.0f}%', f'{r["score"]:.3f}'])
    st.markdown(html_table(["Scenario", "Min cash", "End cash", "Breach-days", "90d revenue", "Net burn", "Runway", "Risk", "Conf", "Score"],
                           rows, right_cols=(1, 3, 4, 5, 6, 8, 9), maxh=340), unsafe_allow_html=True)

    rrow = sw["df"][sw["df"]["id"] == sw["rec"]].iloc[0]
    why = "".join(f"<li>{htmlmod.escape(w)}</li>" for w in sw["why"])
    st.markdown(f"""<div class="fp-panel" style="border-color:rgba(163,230,53,.4)">
<h3>🧭 ORACLE recommendation — {rrow['name']}</h3>
<ul style="margin:6px 0 4px;padding-left:18px;color:#C7D3EE;font-size:.86rem;line-height:1.8">{why}</ul>
<div class="fp-note">Your sidebar levers feed the Baseline; “With Proposed Plan” previews the draft/applied budget plan live. Approvals never auto-execute — and nothing here touches real money.</div></div>""",
        unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🧪 Re-run sweep", use_container_width=True, key="sc_sweep"):
            if require("sweep", "run scenario sweep"):
                do_sweep(); st.toast("🧪 Scenarios refreshed.", icon="🧪"); st.rerun()
    with c2:
        if st.button("📋 Draft budget plan from recommendation", use_container_width=True, type="primary", key="sc_draft"):
            if require("draft", "draft plan"):
                build_plan(); do_sweep(quiet=True)
                st.toast("📋 BALANCE drafted an approval-ready plan — open Budget Plan.", icon="📋"); st.rerun()

def tab_plan():
    p = ss.fp_plan
    st.markdown('<div class="fp-sechead"><h3>Budget Plan & Approvals</h3>'
                '<span class="tag">Analyst drafts & submits → CFO approves & applies · sandbox only</span></div>', unsafe_allow_html=True)
    if p is None:
        st.markdown("""<div class="fp-panel"><h3>No plan on the desk yet</h3>
<div class="fp-note">BALANCE auto-drafts when ATLAS raises a floor alert — or commission one now. The plan arrives with line-item rationale, constraint checks, projected cash impact and a CFO signature block.</div></div>""",
            unsafe_allow_html=True)
        if st.button("🤖 Commission BALANCE to draft the plan", type="primary"):
            if require("draft", "draft plan"):
                build_plan(); do_sweep(quiet=True); st.rerun()
        return

    refresh_plan_from_widgets()
    p = ss.fp_plan
    shue = {"DRAFT": "amber", "PENDING": "cyan", "APPROVED": "lime", "APPLIED": "lime", "REJECTED": "rose"}[p["status"]]
    imp = p["impact"]
    vchips = chip("✓ CONSTRAINTS PASS", "lime") if not p["violations"] else chip("✕ " + " · ".join(p["violations"]), "rose")
    st.markdown(f"""<div class="fp-panel">
<div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
{chip(f"● {p['status']}", shue)}{chip(f"v{p['version']}", "violet")}{chip(f"prepared · {p['by']}", "cyan")}
{chip(p['created'], "")}{vchips}</div>
<div class="fp-kpis" style="margin-top:10px">
{kpi("Current opex", m(p['monthly_cur']) + "/mo", "all departments", MUT)}
{kpi("Proposed opex", m(p['monthly_prop']) + "/mo", f"net savings {m(p['savings'])}/mo", TEAL)}
{kpi("One-time AR pull", m(imp['pull']), "20% of open invoices", CYAN)}
{kpi("Proj. minimum", m(imp['min_b']) + " → " + m(imp['min_p']), "without → with plan", LIME if imp['min_p'] > imp['min_b'] else AMBER)}
{kpi("Proj. end cash", m(imp['end_b']) + " → " + m(imp['end_p']), "90-day horizon", VIOLET)}
</div><div class="fp-note">{htmlmod.escape(p['note'])} · No real transactions — applying updates the simulation only.</div></div>""",
        unsafe_allow_html=True)

    # waterfall
    cuts = [(l["cat"], l["proposed"] - l["current"]) for l in p["lines"] if l["type"] == "cat" and l["proposed"] < l["current"]]
    invs = [(l["cat"] + " (invest)", l["proposed"] - l["current"]) for l in p["lines"] if l["type"] == "cat" and l["proposed"] > l["current"]]
    xs = ["Current opex"] + [c for c, _ in cuts] + [c for c, _ in invs] + ["Proposed opex"]
    ys = [p["monthly_cur"]] + [d for _, d in cuts] + [d for _, d in invs] + [p["monthly_prop"]]
    meas = ["absolute"] + ["relative"] * (len(cuts) + len(invs)) + ["total"]
    wf = go.Figure(go.Waterfall(x=xs, y=ys, measure=meas,
        decreasing=dict(marker=dict(color=ROSE)), increasing=dict(marker=dict(color=LIME)),
        totals=dict(marker=dict(color=VIOLET)), connector=dict(line=dict(color="rgba(122,152,220,.35)", width=1.5)),
        text=[m(v) for v in ys], textposition="outside", textfont=dict(color=TXT, family="JetBrains Mono", size=10)))
    base_fig(wf, 300, legend=False); plot(wf, key="pl_wf")

    rows = []
    for l in p["lines"]:
        if l["type"] == "cat":
            d = l["proposed"] - l["current"]
            dchip = chip(m(d), "lime" if d < 0 else "amber")
            cur, prop = m(l["current"]), m(l["proposed"])
        else:
            dchip = chip("lever", "cyan"); cur, prop = str(l["current"]), str(l["proposed"])
        rows.append([l["dept"], f'<b>{l["cat"]}</b>', cur, prop, dchip,
                     f'<span style="font-size:.76rem;color:#AFC0E4">{htmlmod.escape(l["rationale"])}</span>',
                     chip(l["risk"], "lime" if l["risk"] == "Low" else "amber"), chip(l["approver"], "violet")])
    st.markdown(html_table(["Dept", "Line item", "Current", "Proposed", "Δ / mo", "Rationale", "Risk", "Approver"],
                           rows, right_cols=(2, 3), maxh=380), unsafe_allow_html=True)

    editable = p["status"] in ("DRAFT", "REJECTED") and can("edit")
    with st.expander("✏️ Adjust proposed amounts (Analyst / CFO · draft stage)", expanded=False):
        if not editable:
            st.caption("🔒 Editing requires Analyst or CFO while the plan is in DRAFT or REJECTED state.")
        cols = st.columns(2)
        for i, l in enumerate(p["lines"]):
            if l["type"] != "cat": continue
            k = f"pl_{i}"; ss.setdefault(k, float(l["proposed"]))
            with cols[i % 2]:
                st.number_input(f"{l['cat']} — proposed $/mo", min_value=0.0,
                    max_value=float(l["current"]) * 2.0, step=1000.0, key=k, disabled=not editable)
        st.caption("Totals, constraint checks and cash impact recompute instantly as you type.")

    st.markdown('<div class="fp-sechead"><h3>Approval workflow</h3><span class="tag">role-gated · every decision hash-chained</span></div>', unsafe_allow_html=True)
    note = st.text_input("Decision note (required for rejection)", key="plan_note", placeholder="e.g. Approved with monitoring — revisit at day 60 renewal.")
    b = st.columns(5)
    with b[0]:
        if st.button("📤 Submit for approval", use_container_width=True, disabled=p["status"] not in ("DRAFT", "REJECTED")):
            if require("submit", "submit plan"):
                if p["violations"]:
                    st.toast("⛔ Constraint violations must be resolved before submission.", icon="⛔")
                    log("PLAN", f"Submission blocked — {len(p['violations'])} constraint violation(s)")
                else:
                    p["status"] = "PENDING"; p["version"] += 1 if p["version"] > 1 or p["by"] != persona()["name"] else 1
                    log("PLAN", f"Plan v{p['version']} submitted for CFO approval · savings {m(p['savings'])}/mo")
                    st.toast("📤 Submitted. Switch persona to CFO to approve.", icon="📤"); st.rerun()
    with b[1]:
        if st.button("✅ Approve & apply", use_container_width=True, type="primary", disabled=p["status"] != "PENDING"):
            if require("approve", "approve & apply plan"):
                p["decision_by"] = persona()["name"]; p["decision_note"] = ss.get("plan_note") or "Approved."
                log("APPROVAL", f"Plan v{p['version']} APPROVED by {persona()['name']} · note: {p['decision_note']}")
                apply_plan_to_sim(); do_sweep(quiet=True)
                st.toast("✅ Approved & applied to the simulation — watch the cash curve lift.", icon="✅"); st.rerun()
    with b[2]:
        if st.button("❌ Reject", use_container_width=True, disabled=p["status"] != "PENDING"):
            if require("approve", "reject plan"):
                if not (ss.get("plan_note") or "").strip():
                    st.toast("A decision note is required to reject.", icon="📝")
                else:
                    p["status"] = "REJECTED"; p["decision_by"] = persona()["name"]; p["decision_note"] = ss.plan_note
                    log("APPROVAL", f"Plan v{p['version']} REJECTED by {persona()['name']} · note: {p['decision_note']}")
                    st.toast("❌ Rejected — returned to Analyst for revision.", icon="❌"); st.rerun()
    with b[3]:
        if st.button("↩ Rollback from sim", use_container_width=True, disabled=p["status"] != "APPLIED"):
            if require("rollback", "rollback plan"):
                sim = ss.fp_sim; sim["plan_mult"] = {}; sim["plan_dso"] = 0; sim["plan_freeze"] = False; sim["pull_pending"] = 0
                p["status"] = "APPROVED"
                log("APPROVAL", f"Plan v{p['version']} rolled back from simulation by {persona()['name']}")
                st.toast("↩ Plan removed from the live simulation.", icon="↩️"); st.rerun()
    with b[4]:
        if st.button("🔁 Re-draft with BALANCE", use_container_width=True):
            if require("draft", "re-draft plan"):
                build_plan(); do_sweep(quiet=True); st.rerun()

    e = st.columns(3)
    with e[0]:
        if st.button("⬇ Plan CSV", use_container_width=True):
            if require("export", "export plan"):
                log("EXPORT", f"Budget plan v{p['version']} CSV")
                st.download_button("⬇ Download plan CSV", plan_csv(), "finpilot_budget_plan.csv", "text/csv", use_container_width=True)
    with e[1]:
        if st.button("⬇ Decision brief (MD)", use_container_width=True, key="pl_md"):
            if require("export", "export brief"):
                log("EXPORT", "Decision brief with plan")
                st.download_button("⬇ Download brief", report_md(), "finpilot_brief.md", "text/markdown", use_container_width=True)
    with e[2]:
        if st.button("💬 Add review comment", use_container_width=True):
            if require("comment", "comment on plan"):
                txt = (ss.get("plan_note") or "").strip()
                if txt:
                    log("COMMENT", f"On plan v{p['version']}: {txt}")
                    st.toast("💬 Comment recorded in the audit trail.", icon="💬")
                else:
                    st.toast("Write the comment in the decision-note field first.", icon="📝")

    st.markdown(f"""<div class="fp-sig">{chip(f"Prepared · {p['by']}", "cyan")}
{chip(f"Reviewed · {'CFO' if p['decision_by'] else '— pending'}", "violet")}
{chip(f"Decision · {p['decision_by'] or '—'}", "lime" if p['status'] in ('APPROVED','APPLIED') else ('rose' if p['status']=='REJECTED' else 'amber'))}
{chip(f"Effect · {'LIVE IN SIM' if p['status']=='APPLIED' else 'not applied'}", "lime" if p['status']=='APPLIED' else "")}</div>""",
        unsafe_allow_html=True)
    if p["decision_note"]:
        st.markdown(f'<div class="fp-note" style="margin-top:6px">Decision note: “{htmlmod.escape(p["decision_note"])}”</div>', unsafe_allow_html=True)
    adf = audit_df()
    tl = adf[adf["action"].isin(["PLAN", "APPROVAL", "COMMENT"])].tail(6)
    rows = [[r.ts, r.actor, chip(r.action, ACTION_HUE.get(r.action, "")), htmlmod.escape(r.detail),
             f'<span class="mono">{r.hash}</span>'] for _, r in tl.iterrows()]
    st.markdown('<div class="fp-sechead"><h3>Plan timeline</h3><span class="tag">from the audit ledger</span></div>', unsafe_allow_html=True)
    st.markdown(html_table(["Time", "Actor", "Action", "Detail", "Hash"], rows, maxh=240), unsafe_allow_html=True)

def tab_audit():
    st.markdown('<div class="fp-sechead"><h3>Audit & Governance</h3>'
                '<span class="tag">hash-chained ledger · RBAC matrix · data lineage</span></div>', unsafe_allow_html=True)
    adf = audit_df()
    ok, info = verify_chain()
    l, r = st.columns([1.1, 1])
    with l:
        st.markdown(f"""<div class="fp-panel"><h3>🔐 Ledger integrity</h3>
<div style="display:flex;gap:6px;flex-wrap:wrap">{chip(f"{len(adf)} entries", "cyan")}
{chip("✓ CHAIN VALID" if ok else f"✕ BROKEN @ {info}", "lime" if ok else "rose")}
{chip(f"tip {adf['hash'].iloc[-1] if len(adf) else '—'}", "teal")}</div>
<div class="fp-note" style="margin-top:8px">Each entry embeds the previous SHA-256 digest — tampering breaks the chain. Embedded SQLite stands in for the PostgreSQL audit store; schema is portable.</div></div>""",
            unsafe_allow_html=True)
        if st.button("🔎 Verify hash chain", use_container_width=True):
            if require("verify", "verify audit chain"):
                ok2, n = verify_chain()
                log("AUDIT", f"Integrity verification {'PASSED' if ok2 else 'FAILED'} · {n} entries checked")
                st.toast(("✅ Chain verified — " if ok2 else "🚨 Chain broken — ") + f"{n} entries.", icon="✅" if ok2 else "🚨")
                st.rerun()
        if st.button("⬇ Export audit CSV", use_container_width=True):
            if require("export_audit", "export audit"):
                log("EXPORT", "Audit ledger CSV export")
                st.download_button("⬇ Download audit CSV", audit_df().to_csv(index=False),
                                   "finpilot_audit.csv", "text/csv", use_container_width=True)
    with r:
        model = ss.fp_model
        st.markdown(f"""<div class="fp-panel"><h3>🛡 Governance posture</h3>
<div style="display:flex;gap:6px;flex-wrap:wrap">{chip("SANDBOX — NO REAL TRANSACTIONS", "violet")}
{chip("HUMAN APPROVAL GATE", "lime")}{chip("LEAST PRIVILEGE", "cyan")}</div>
<div class="fp-note" style="margin-top:8px">Agents recommend; only a CFO persona can apply a plan, and applying updates the simulation only. Denied actions are logged, not silently dropped.<br><br>
<b>Lineage:</b> seed {model['seed']} · {model['rows']} rows · generated {model['generated']} · backtest MAPE {model['mape']:.1f}% · Python + Pandas engine.</div></div>""",
            unsafe_allow_html=True)

    st.markdown('<div class="fp-sechead"><h3>Role-based authorization matrix</h3><span class="tag">current persona highlighted by header chip</span></div>', unsafe_allow_html=True)
    matrix = [("View dashboards & traces", lambda r: True), ("Adjust simulation levers", lambda r: "levers" in PERSONAS[r]["perms"]),
        ("Inject revenue shock", lambda r: "shock" in PERSONAS[r]["perms"]), ("Run agents / scenario sweeps", lambda r: "sweep" in PERSONAS[r]["perms"]),
        ("Draft & edit budget plan", lambda r: "draft" in PERSONAS[r]["perms"]), ("Submit plan for approval", lambda r: "submit" in PERSONAS[r]["perms"]),
        ("Approve · apply · rollback", lambda r: "approve" in PERSONAS[r]["perms"]), ("Export data & briefs", lambda r: "export" in PERSONAS[r]["perms"]),
        ("Verify & export audit", lambda r: "verify" in PERSONAS[r]["perms"]), ("Comment on plans", lambda r: "comment" in PERSONAS[r]["perms"])]
    rows = []
    for label, fn in matrix:
        rows.append([label] + [f'<span style="color:{LIME if fn(r) else MUT}">{"✓" if fn(r) else "—"}</span>' for r in PERSONAS])
    st.markdown(html_table(["Capability"] + [f"{r}<br><span class='mono'>{PERSONAS[r]['name']}</span>" for r in PERSONAS],
                           rows, right_cols=(1, 2, 3, 4), maxh=330), unsafe_allow_html=True)

    st.markdown('<div class="fp-sechead"><h3>Audit ledger</h3><span class="tag">newest first · filterable</span></div>', unsafe_allow_html=True)
    f = st.columns([1.2, 1, 1.4])
    with f[0]:
        ss.setdefault("aud_act", [])
        acts = st.multiselect("Action types", sorted(adf["action"].unique()), key="aud_act")
    with f[1]:
        ss.setdefault("aud_actor", "All")
        actor = st.selectbox("Actor", ["All"] + sorted(adf["actor"].unique().tolist()), key="aud_actor")
    with f[2]:
        ss.setdefault("aud_q", "")
        q = st.text_input("Search detail", key="aud_q", placeholder="e.g. shock, approve, churn…")
    view = adf.copy()
    if acts: view = view[view["action"].isin(acts)]
    if actor != "All": view = view[view["actor"] == actor]
    if q.strip(): view = view[view["detail"].str.contains(q.strip(), case=False, na=False)]
    view = view.tail(200).iloc[::-1]
    rows = [[f'<span class="mono">{r.ts}</span>', f'{r.actor}<br><span class="mono">{r.role}</span>',
             chip(r.action, ACTION_HUE.get(r.action, "")), htmlmod.escape(r.detail),
             f'<span class="mono">{r.prev_hash} → <b style="color:{TEAL}">{r.hash}</b></span>'] for _, r in view.iterrows()]
    st.markdown(html_table(["Timestamp", "Actor / role", "Action", "Detail", "Hash chain"], rows, maxh=430), unsafe_allow_html=True)
    st.caption(f"{len(view)} of {len(adf)} entries shown.")

# ──────────────────────────────────────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────────────────────────────────────
def main():
    ss.setdefault("fp_seed", 20261228)
    ss.setdefault("fp_speed", "1×")
    # deferred resets (processed before any widgets instantiate)
    if ss.get("fp_reset_all"):
        ss.fp_reset_all = False
        log("DATA", f"Dataset regeneration requested · new seed {ss.fp_seed}")
        for k in ["fp_data", "fp_model", "fp_agents", "fp_scen", "fp_plan", "fp_sim", "fp_ready",
                  "w_rev", "w_opex", "w_vol", "w_dso", "w_safety", "w_freeze", "fp_prev_freeze"]:
            ss.pop(k, None)
        for k in [k for k in list(ss.keys()) if str(k).startswith("pl_")]: del ss[k]
    if ss.get("fp_restart"):
        ss.fp_restart = False
        log("SIM", "Simulation restarted by operator — fresh day 0, plan cleared")
        for k in [k for k in list(ss.keys()) if str(k).startswith("pl_")]: del ss[k]
        ss.fp_plan = None; init_sim(pre=0); do_sweep(actor="ORACLE · agent", quiet=True); run_agents()
    if not ss.get("fp_ready"):
        boot()

    render_header()
    render_sidebar()

    interval = SPEEDS[ss.get("fp_speed", "1×")]
    running = ss.fp_sim["running"] and not ss.fp_sim["done"]
    if hasattr(st, "fragment"):
        frag = st.fragment(run_every=interval if running else None)(cockpit_body)
        frag()
    else:
        st.caption("Live auto-tick requires a recent Streamlit — use ⏭ +1 day / ⏩ +7 days to advance.")
        cockpit_body()

    t1, t2, t3, t4, t5 = st.tabs(["📊 Overview", "🤖 Agent Studio", "🧪 Scenario Lab",
                                 f"📋 Budget Plan{' ●' if ss.fp_plan and ss.fp_plan['status']=='PENDING' else ''}",
                                 "🔐 Audit & RBAC"])
    with t1: tab_overview()
    with t2: tab_agents()
    with t3: tab_scenarios()
    with t4: tab_plan()
    with t5: tab_audit()

    st.markdown(f'<div class="fp-foot">🧭 <b>FinPilot Enterprise</b> · autonomous FP&A sandbox · synthetic data · '
                f'<b>no real financial transactions are executed</b> · Streamlit + Pandas + Plotly · '
                f'embedded hash-chained audit ledger · seed {ss.get("fp_seed")}</div>', unsafe_allow_html=True)

main()