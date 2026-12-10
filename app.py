import base64
import html
import io
import json
import os
import wave
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

st.set_page_config(
    page_title="JADU OS • Universal Learning Studio",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# =========================================================
# 1. UNIVERSAL STRUCTURED SCHEMAS (PYDANTIC)
# =========================================================
class MindNode(BaseModel):
    id: str = Field(description="Short alphanumeric node ID like N1, N2.")
    label: str = Field(description="Concise node title (2-5 words).")
    category: str = Field(description="One of: core, principle, concept, pitfall")

class MindEdge(BaseModel):
    source: str = Field(description="Source node ID.")
    target: str = Field(description="Target node ID.")
    relation: str = Field(description="Short 1-3 word relationship label.")

class VisualChart(BaseModel):
    chart_type: str = Field(description="Use 'line' for continuous mathematical/scientific curves, or 'bar' for comparative metrics, timelines, clinical/economic values, or conceptual weights.")
    title: str = Field(description="Title of a genuinely informative visualization derived from the topic.")
    x_label: str = Field(description="X-axis label (with units if quantitative).")
    y_label: str = Field(description="Y-axis label (with units if quantitative).")
    x_values: list[str] = Field(description="6 to 20 x-axis values (numeric strings for 'line', category labels for 'bar').")
    y_values: list[float] = Field(description="Corresponding numeric y values (same length as x_values).")
    highlight_note: str = Field(description="Key analytical, quantitative, or conceptual takeaway visible in this chart.")

class CorePrinciple(BaseModel):
    name: str = Field(description="Name of the formula, theorem, statute, clinical rule, algorithm, or framework.")
    latex: str = Field(description="Pure LaTeX equation without outer $ or $$ if mathematical; empty string '' if non-mathematical.")
    core_statement: str = Field(description="Precise formal statement, variable definitions with units, or operational rule.")
    scope_and_limits: str = Field(description="Boundary conditions, assumptions, exceptions, or jurisdictions where this applies or breaks down.")

class DeepConcept(BaseModel):
    heading: str
    summary: str = Field(description="Rigorous explanation calibrated to the learner's academic level (inline $LaTeX$ where helpful).")
    real_world_or_research_link: str = Field(description="Practical application, case study, physical intuition, or connection to current research.")
    critical_pitfall: str = Field(description="Subtle misconception, methodological trap, or common grading deduction at this level.")

class FlashcardItem(BaseModel):
    front: str = Field(description="Focused higher-ed active-recall question, theorem prompt, or clinical/legal scenario (inline $LaTeX$ allowed).")
    back: str = Field(description="Crisp, rigorous answer or derivation insight (inline $LaTeX$ allowed).")
    tag: str = Field(description="Short 1-2 word subtopic tag.")

class ExamQuestion(BaseModel):
    question: str
    options: list[str] = Field(description="Exactly 4 distinct answer choices without A/B/C/D prefixes.")
    correct_index: int = Field(description="Zero-based index: 0, 1, 2, or 3.")
    difficulty: str = Field(description="One of: Foundational, Intermediate, Advanced")
    subtopic: str = Field(description="Specific subtopic or skill tested.")
    solution: str = Field(description="Rigorous step-by-step rationale or derivation.")

class StudyModule(BaseModel):
    title: str
    executive_brief: str = Field(description="Crisp 2-3 sentence academic synthesis.")
    estimated_read_mins: int
    prerequisites: list[str] = Field(description="3 to 5 foundational concepts assumed before studying this topic.")
    mind_nodes: list[MindNode] = Field(description="6 to 10 connected concept nodes.")
    mind_edges: list[MindEdge] = Field(description="6 to 12 directed edges connecting node IDs.")
    visual_chart: VisualChart
    core_principles: list[CorePrinciple] = Field(description="Key formulas, theorems, statutes, algorithms, or analytical frameworks.")
    concepts: list[DeepConcept] = Field(description="4 to 6 high-depth conceptual breakdowns.")
    flashcards: list[FlashcardItem] = Field(description="6 to 8 high-yield active-recall flashcards.")
    exam_questions: list[ExamQuestion]

class FeynmanEvaluation(BaseModel):
    accuracy_score: int = Field(description="0 to 100")
    clarity_score: int = Field(description="0 to 100")
    rigor_score: int = Field(description="0 to 100")
    completeness_score: int = Field(description="0 to 100")
    overall_grade: str = Field(description="e.g., A+, A, B+, B, C, Needs Revision")
    what_you_nailed: list[str]
    gaps_and_misconceptions: list[str]
    examiner_deductions: str = Field(description="Exact reasoning flaws or missing details a strict academic/board evaluator would penalize.")
    ideal_explanation: str = Field(description="Model explanation calibrated to the selected academic level.")

class RecoveryDrill(BaseModel):
    focus_summary: str
    questions: list[ExamQuestion]


# =========================================================
# 2. 5-THEME ORBITAL GLASS ENGINE & CLEAN PROFILE LABELS
# =========================================================
BACKDROP_PHOTOS = {
    "Midnight Aurora": "https://images.unsplash.com/photo-1534796636912-3b95b3ab5986?auto=format&fit=crop&w=1920&q=80",
    "Obsidian Emerald": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?auto=format&fit=crop&w=1920&q=80",
    "Solarized Espresso": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1920&q=80",
    "Ivory Monograph": "https://images.unsplash.com/photo-1557683316-973673baf926?auto=format&fit=crop&w=1920&q=80",
    "Nordic Frost": "https://images.unsplash.com/photo-1579546929518-9e396f3cc809?auto=format&fit=crop&w=1920&q=80",
}

THEMES = {
    "Midnight Aurora": {
        "mode": "dark",
        "swatch": "#38BDF8",
        "bg_base": "#070B16",
        "bg_overlay": (
            "radial-gradient(ellipse 65% 48% at 50% 8%, rgba(56, 189, 248, 0.16), transparent 62%), "
            "radial-gradient(ellipse 52% 45% at 88% 18%, rgba(99, 102, 241, 0.22), transparent 60%), "
            "radial-gradient(ellipse 48% 42% at 12% 85%, rgba(129, 140, 248, 0.16), transparent 62%), "
            "linear-gradient(180deg, rgba(6, 10, 22, 0.84) 0%, rgba(10, 16, 34, 0.90) 100%)"
        ),
        "surface": "rgba(18, 26, 48, 0.70)",
        "surface_solid": "#10172C",
        "surface_alt": "rgba(25, 36, 66, 0.74)",
        "surface_alt_solid": "#192442",
        "pill_bg": "rgba(255, 255, 255, 0.06)",
        "btn_bg": "linear-gradient(180deg, rgba(34, 48, 86, 0.76) 0%, rgba(18, 26, 48, 0.86) 100%)",
        "btn_hover": "linear-gradient(180deg, rgba(44, 64, 112, 0.88) 0%, rgba(24, 36, 66, 0.92) 100%)",
        "border": "rgba(148, 163, 184, 0.24)",
        "border_hover": "rgba(56, 189, 248, 0.68)",
        "text": "#F1F5F9",
        "muted": "#94A3B8",
        "accent": "#22D3EE",
        "accent_2": "#818CF8",
        "accent_rgb": "34, 211, 238",
        "accent2_rgb": "129, 140, 248",
        "accent_soft": "rgba(34, 211, 238, 0.16)",
        "amber": "#F472B6",
        "amber_soft": "rgba(244, 114, 182, 0.13)",
        "danger": "#FB7185",
        "plot_template": "plotly_dark",
        "plot_bg": "rgba(15,22,42,0)",
        "dot_bg": "#10172C",
        "dot_font": "#F1F5F9",
        "dot_edge": "#64748B",
        "blur": "12px",
    },
    "Obsidian Emerald": {
        "mode": "dark",
        "swatch": "#10B981",
        "bg_base": "#080B0E",
        "bg_overlay": (
            "radial-gradient(ellipse 65% 45% at 50% 6%, rgba(16, 185, 129, 0.17), transparent 62%), "
            "radial-gradient(ellipse 45% 40% at 88% 82%, rgba(52, 211, 153, 0.12), transparent 60%), "
            "linear-gradient(180deg, rgba(8, 11, 14, 0.86) 0%, rgba(11, 15, 20, 0.92) 100%)"
        ),
        "surface": "rgba(18, 22, 28, 0.78)",
        "surface_solid": "#12161C",
        "surface_alt": "rgba(26, 32, 40, 0.82)",
        "surface_alt_solid": "#1A2028",
        "pill_bg": "rgba(255, 255, 255, 0.055)",
        "btn_bg": "linear-gradient(180deg, rgba(34, 42, 52, 0.82) 0%, rgba(20, 25, 32, 0.90) 100%)",
        "btn_hover": "linear-gradient(180deg, rgba(42, 54, 66, 0.90) 0%, rgba(24, 32, 40, 0.94) 100%)",
        "border": "rgba(255, 255, 255, 0.14)",
        "border_hover": "rgba(16, 185, 129, 0.64)",
        "text": "#F3F5F8",
        "muted": "#8F98A8",
        "accent": "#10B981",
        "accent_2": "#2DD4BF",
        "accent_rgb": "16, 185, 129",
        "accent2_rgb": "45, 212, 191",
        "accent_soft": "rgba(16, 185, 129, 0.15)",
        "amber": "#F59E0B",
        "amber_soft": "rgba(245, 158, 11, 0.13)",
        "danger": "#EF4444",
        "plot_template": "plotly_dark",
        "plot_bg": "rgba(18,22,28,0)",
        "dot_bg": "#12161C",
        "dot_font": "#F3F5F8",
        "dot_edge": "#64748B",
        "blur": "12px",
    },
    "Solarized Espresso": {
        "mode": "dark",
        "swatch": "#EAB308",
        "bg_base": "#13100E",
        "bg_overlay": (
            "radial-gradient(ellipse 65% 45% at 50% 6%, rgba(234, 179, 8, 0.13), transparent 62%), "
            "radial-gradient(ellipse 45% 40% at 85% 20%, rgba(251, 146, 60, 0.12), transparent 60%), "
            "linear-gradient(180deg, rgba(19, 16, 14, 0.86) 0%, rgba(24, 20, 17, 0.92) 100%)"
        ),
        "surface": "rgba(30, 25, 21, 0.80)",
        "surface_solid": "#1E1915",
        "surface_alt": "rgba(42, 35, 29, 0.84)",
        "surface_alt_solid": "#2A231D",
        "pill_bg": "rgba(245, 239, 230, 0.06)",
        "btn_bg": "linear-gradient(180deg, rgba(54, 44, 36, 0.84) 0%, rgba(32, 26, 21, 0.90) 100%)",
        "btn_hover": "linear-gradient(180deg, rgba(68, 56, 44, 0.92) 0%, rgba(42, 34, 27, 0.94) 100%)",
        "border": "rgba(245, 239, 230, 0.15)",
        "border_hover": "rgba(234, 179, 8, 0.64)",
        "text": "#F5EFE6",
        "muted": "#A89B8C",
        "accent": "#EAB308",
        "accent_2": "#FB923C",
        "accent_rgb": "234, 179, 8",
        "accent2_rgb": "251, 146, 60",
        "accent_soft": "rgba(234, 179, 8, 0.15)",
        "amber": "#FB923C",
        "amber_soft": "rgba(251, 146, 60, 0.14)",
        "danger": "#F87171",
        "plot_template": "plotly_dark",
        "plot_bg": "rgba(30,25,21,0)",
        "dot_bg": "#1E1915",
        "dot_font": "#F5EFE6",
        "dot_edge": "#8A7C6E",
        "blur": "12px",
    },
    "Ivory Monograph": {
        "mode": "light",
        "swatch": "#0F766E",
        "bg_base": "#F6F3EC",
        "bg_overlay": (
            "radial-gradient(ellipse 70% 45% at 50% 0%, rgba(15, 118, 110, 0.09), transparent 62%), "
            "linear-gradient(180deg, rgba(246, 243, 236, 0.90) 0%, rgba(241, 237, 228, 0.94) 100%)"
        ),
        "surface": "rgba(255, 255, 255, 0.88)",
        "surface_solid": "#FFFFFF",
        "surface_alt": "rgba(239, 235, 226, 0.88)",
        "surface_alt_solid": "#EFEBE2",
        "pill_bg": "rgba(15, 118, 110, 0.06)",
        "btn_bg": "linear-gradient(180deg, #FFFFFF 0%, #F4F0E8 100%)",
        "btn_hover": "linear-gradient(180deg, #FFFFFF 0%, #E8F4F2 100%)",
        "border": "rgba(23, 25, 30, 0.14)",
        "border_hover": "rgba(15, 118, 110, 0.56)",
        "text": "#17191E",
        "muted": "#5E6472",
        "accent": "#0F766E",
        "accent_2": "#0D9488",
        "accent_rgb": "15, 118, 110",
        "accent2_rgb": "13, 148, 136",
        "accent_soft": "rgba(15, 118, 110, 0.11)",
        "amber": "#C2410C",
        "amber_soft": "rgba(194, 65, 12, 0.10)",
        "danger": "#DC2626",
        "plot_template": "plotly_white",
        "plot_bg": "rgba(255,255,255,0)",
        "dot_bg": "#FFFFFF",
        "dot_font": "#17191E",
        "dot_edge": "#64748B",
        "blur": "10px",
    },
    "Nordic Frost": {
        "mode": "light",
        "swatch": "#2563EB",
        "bg_base": "#EFF4FB",
        "bg_overlay": (
            "radial-gradient(ellipse 70% 45% at 50% 0%, rgba(37, 99, 235, 0.10), transparent 62%), "
            "linear-gradient(180deg, rgba(239, 244, 251, 0.90) 0%, rgba(232, 240, 250, 0.94) 100%)"
        ),
        "surface": "rgba(255, 255, 255, 0.86)",
        "surface_solid": "#FFFFFF",
        "surface_alt": "rgba(235, 241, 249, 0.88)",
        "surface_alt_solid": "#EBF1F9",
        "pill_bg": "rgba(37, 99, 235, 0.06)",
        "btn_bg": "linear-gradient(180deg, #FFFFFF 0%, #EEF4FC 100%)",
        "btn_hover": "linear-gradient(180deg, #FFFFFF 0%, #E0ECFF 100%)",
        "border": "rgba(15, 23, 42, 0.13)",
        "border_hover": "rgba(37, 99, 235, 0.56)",
        "text": "#0F172A",
        "muted": "#475569",
        "accent": "#2563EB",
        "accent_2": "#0284C7",
        "accent_rgb": "37, 99, 235",
        "accent2_rgb": "2, 132, 199",
        "accent_soft": "rgba(37, 99, 235, 0.11)",
        "amber": "#D97706",
        "amber_soft": "rgba(217, 119, 6, 0.10)",
        "danger": "#E11D48",
        "plot_template": "plotly_white",
        "plot_bg": "rgba(255,255,255,0)",
        "dot_bg": "#FFFFFF",
        "dot_font": "#0F172A",
        "dot_edge": "#64748B",
        "blur": "10px",
    },
}

# Crisp display labels (never truncate in sidebar) mapped to full prompt specifications
LEVEL_MAP = {
    "Undergraduate": "Undergraduate (B.S. / B.Tech / B.A.)",
    "Master's / Graduate": "Master's / Graduate",
    "Doctoral / PhD": "Doctoral / Research (PhD)",
    "Medical / Law / Pro": "Medical / Law / Professional",
    "High School / Pre-Uni": "High School / Pre-University",
    "Self-Learner": "Independent / Self-Learner",
}

DISCIPLINE_OPTIONS = [
    "Physics & Engineering",
    "Computer Science & AI",
    "Math & Statistics",
    "Chemistry & Materials",
    "Biology & Medicine",
    "Economics & Finance",
    "Law & Public Policy",
    "Humanities & Philosophy",
    "History & Social Sci",
    "Interdisciplinary",
]

GOAL_MAP = {
    "University Exams": "University Exams (Midterms / Finals)",
    "Research & Literature": "Research Paper & Literature Mastery",
    "Competitive Exams": "Graduate & Competitive Exams (GRE / GATE / GMAT / MCAT / JEE)",
    "Professional Licensing": "Professional Licensing (USMLE / CFA / CPA / Bar)",
    "First-Principles Mastery": "Deep First-Principles Mastery",
}

LEVEL_OPTIONS = list(LEVEL_MAP.keys())
GOAL_OPTIONS = list(GOAL_MAP.keys())

DOMAIN_PRESETS = {
    "Transformers (AI)": {
        "icon": ":material/psychology:",
        "level": "Master's / Graduate",
        "discipline": "Computer Science & AI",
        "course": "Deep Learning Architectures",
        "text": (
            "Scaled Dot-Product Attention maps a query Q and key-value pairs (K, V) to an output: "
            "Attention(Q, K, V) = softmax(Q K^T / sqrt(d_k)) V. Dividing by sqrt(d_k) prevents large dot products "
            "from pushing softmax into regions with vanishingly small gradients. Multi-Head Attention projects Q, K, V "
            "into h parallel subspaces so the model attends jointly to information from different representation subspaces. "
            "Because self-attention is permutation-equivariant and has O(n^2 d) sequence complexity, sinusoidal or rotary (RoPE) "
            "positional encodings inject token order."
        ),
    },
    "Black-Scholes PDE": {
        "icon": ":material/trending_up:",
        "level": "Master's / Graduate",
        "discipline": "Economics & Finance",
        "course": "Quantitative Derivatives",
        "text": (
            "Under geometric Brownian motion dS = mu*S*dt + sigma*S*dW, dynamic delta-hedging eliminates stochastic risk, "
            "yielding the Black-Scholes PDE: dV/dt + 0.5*sigma^2*S^2*(d^2V/dS^2) + r*S*(dV/dS) - r*V = 0. "
            "Notably, the expected asset drift mu drops out, enabling risk-neutral valuation. For a European call option: "
            "C = S*N(d1) - K*e^(-rT)*N(d2), where d1 = [ln(S/K) + (r + 0.5*sigma^2)T] / (sigma*sqrt(T)) and d2 = d1 - sigma*sqrt(T). "
            "Key assumptions include constant volatility, continuous trading, no arbitrage, and frictionless markets; empirical "
            "markets violate constant volatility via the volatility smile."
        ),
    },
    "Cardiac Physiology": {
        "icon": ":material/favorite:",
        "level": "Medical / Law / Pro",
        "discipline": "Biology & Medicine",
        "course": "Cardiovascular Physiology",
        "text": (
            "Ventricular myocytes exhibit a 5-phase fast-response action potential. Phase 0 (rapid depolarization) is driven by "
            "voltage-gated fast Na+ influx (I_Na). Phase 1 (early repolarization) involves Na+ channel inactivation and transient "
            "outward K+ current (I_to). Phase 2 (plateau) balances inward L-type Ca2+ current (I_CaL) against delayed rectifier K+ "
            "efflux, prolonging the effective refractory period (ERP) to prevent tetany and allow ventricular filling. "
            "Phase 3 repolarizes via rapid/slow delayed rectifier K+ channels, and Phase 4 maintains resting potential near -90 mV via I_K1."
        ),
    },
    "Judicial Review": {
        "icon": ":material/gavel:",
        "level": "Medical / Law / Pro",
        "discipline": "Law & Public Policy",
        "course": "Constitutional Law",
        "text": (
            "Constitutional judicial review empowers courts to invalidate legislative statutes or executive actions that contravene "
            "higher constitutional norms. Established in the US via Marbury v. Madison (1803) and codified explicitly in constitutions "
            "such as India (Articles 13, 32, 226) and Germany (Federal Constitutional Court), review operates through standards of scrutiny: "
            "rational basis, intermediate scrutiny, strict scrutiny, or proportionality analysis (legitimate aim, suitability, necessity, "
            "balancing stricto sensu). Core tensions include the counter-majoritarian difficulty and judicial restraint vs. activism."
        ),
    },
}

WORKSPACE_META = {
    "Forge": ":material/auto_awesome: Forge",
    "Atlas": ":material/hub: Atlas",
    "Recall": ":material/style: Recall",
    "Feynman": ":material/record_voice_over: Feynman",
    "Arena": ":material/quiz: Arena",
    "Audio": ":material/graphic_eq: Audio",
    "Lab": ":material/science: Lab",
}


# =========================================================
# 3. API & UTILITY HELPERS
# =========================================================
def resolve_api_key() -> str:
    for key_name in ("GEMINI_KEY", "GEMINI_API_KEY"):
        try:
            if key_name in st.secrets and st.secrets[key_name]:
                return st.secrets[key_name]
        except Exception:
            pass
    return os.getenv("GEMINI_API_KEY", "")

@st.cache_resource
def get_client(api_key: str) -> genai.Client:
    return genai.Client(api_key=api_key)

@st.cache_resource
def get_beta_client(api_key: str) -> genai.Client:
    return genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})

def clean_latex(expr: str) -> str:
    s = (expr or "").strip()
    if s.startswith("$$") and s.endswith("$$"):
        s = s[2:-2].strip()
    elif s.startswith("$") and s.endswith("$"):
        s = s[1:-1].strip()
    return s

def make_thinking_config(model_id: str, depth: str):
    if model_id in ("gemini-4-hydrogen", "gemini-4-neon"):
        return types.ThinkingConfig(thinking_level=depth)
    if model_id in ("gemini-4-carbon", "gemini-3.8-flash", "gemini-3.5-flash-lite"):
        lvl = "HIGH" if depth == "XHIGH" else depth
        return types.ThinkingConfig(thinking_level=lvl)
    return None

def svg_circular_ring(pct: int, accent: str, accent2: str, track: str, size: int = 38, stroke: int = 3.5) -> str:
    r = (size - stroke) / 2
    circ = 2 * 3.1415926 * r
    offset = circ * (1 - max(0, min(100, pct)) / 100)
    grad_id = f"rg_{size}_{pct}"
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" style="transform:rotate(-90deg);flex-shrink:0;">'
        f'<defs><linearGradient id="{grad_id}" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="{accent}"/><stop offset="100%" stop-color="{accent2}"/>'
        f'</linearGradient></defs>'
        f'<circle cx="{size/2}" cy="{size/2}" r="{r:.2f}" fill="none" stroke="{track}" stroke-width="{stroke}"/>'
        f'<circle cx="{size/2}" cy="{size/2}" r="{r:.2f}" fill="none" stroke="url(#{grad_id})" '
        f'stroke-width="{stroke}" stroke-linecap="round" stroke-dasharray="{circ:.2f}" stroke-dashoffset="{offset:.2f}" '
        f'style="transition:stroke-dashoffset 0.55s ease;"/>'
        f'</svg>'
    )

def build_graphviz_dot(module: StudyModule, t: dict) -> str:
    palette = {
        "core": (t["accent"], "#0B1020" if t["mode"] == "dark" else "#FFFFFF"),
        "principle": (t["amber"], "#FFFFFF"),
        "concept": (t["surface_alt_solid"], t["dot_font"]),
        "pitfall": (t["danger"], "#FFFFFF"),
    }
    lines = [
        "digraph KnowledgeAtlas {",
        f'  graph [bgcolor="{t["dot_bg"]}", rankdir=LR, splines=true, nodesep=0.45, ranksep=0.65, pad=0.25];',
        f'  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, margin="0.18,0.1", color="{t["accent"]}"];',
        f'  edge [fontname="Helvetica", fontsize=9, color="{t["dot_edge"]}", fontcolor="{t["muted"]}", arrowsize=0.75];',
    ]
    valid_ids = set()
    for n in module.mind_nodes:
        safe_id = "".join(ch for ch in n.id if ch.isalnum() or ch == "_") or f"N{len(valid_ids)}"
        valid_ids.add(safe_id)
        safe_lbl = n.label.replace('"', "'").replace("\n", " ")
        fill, fcol = palette.get(n.category.lower(), (t["surface_solid"], t["dot_font"]))
        lines.append(f'  {safe_id} [label="{safe_lbl}", fillcolor="{fill}", fontcolor="{fcol}"];')
    for e in module.mind_edges:
        src = "".join(ch for ch in e.source if ch.isalnum() or ch == "_")
        dst = "".join(ch for ch in e.target if ch.isalnum() or ch == "_")
        if src in valid_ids and dst in valid_ids:
            rel = e.relation.replace('"', "'")
            lines.append(f'  {src} -> {dst} [label="{rel}"];')
    lines.append("}")
    return "\n".join(lines)

def build_markdown_export(module: StudyModule, level: str, subject: str, goal: str) -> str:
    lines = [
        f"# {module.title}",
        f"**Level:** {level} | **Subject:** {subject} | **Goal:** {goal}\n",
        f"## Executive Brief\n{module.executive_brief}\n",
        "## Prerequisites\n" + ", ".join(module.prerequisites) + "\n",
        "## Core Formulas, Theorems & Frameworks",
    ]
    for p in module.core_principles:
        lines.append(f"### {p.name}")
        if p.latex.strip():
            lines.append(f"$$\n{clean_latex(p.latex)}\n$$")
        lines.append(f"- **Statement:** {p.core_statement}")
        lines.append(f"- **Scope & Limits:** {p.scope_and_limits}\n")
    lines.append("## Deep Concepts")
    for c in module.concepts:
        lines.append(f"### {c.heading}\n{c.summary}\n- **Application / Research:** {c.real_world_or_research_link}\n- **Critical Pitfall:** {c.critical_pitfall}\n")
    lines.append("## Active-Recall Flashcards")
    for idx, fc in enumerate(module.flashcards, 1):
        lines.append(f"{idx}. **[{fc.tag}] Q:** {fc.front}  \n   **A:** {fc.back}")
    return "\n".join(lines)

def build_printable_html(module: StudyModule, level: str, subject: str, goal: str) -> str:
    esc = html.escape
    prereq_html = " • ".join(esc(p) for p in module.prerequisites) if module.prerequisites else "None listed"
    principle_blocks = []
    for p in module.core_principles:
        eq_html = f'<div class="eq">$${clean_latex(p.latex)}$$</div>' if p.latex.strip() else ""
        principle_blocks.append(
            f"""
            <div class="card">
              <div class="label">{esc(p.name)}</div>
              {eq_html}
              <div class="meta"><b>Core Rule:</b> {esc(p.core_statement)}<br/><b>Scope & Limits:</b> {esc(p.scope_and_limits)}</div>
            </div>
            """
        )
    concept_blocks = "".join(
        f"""
        <div class="card">
          <div class="label">{esc(c.heading)}</div>
          <p>{esc(c.summary)}</p>
          <div class="meta"><b>Application / Research Link:</b> {esc(c.real_world_or_research_link)}</div>
          <div class="trap"><b>Critical Pitfall:</b> {esc(c.critical_pitfall)}</div>
        </div>
        """
        for c in module.concepts
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>{esc(module.title)} - JADU OS Reference Sheet</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"
  onload="renderMathInElement(document.body, {{delimiters:[{{left:'$$',right:'$$',display:true}},{{left:'$',right:'$',display:false}}]}});"></script>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; color: #111; max-width: 920px; margin: 28px auto; padding: 0 20px; line-height: 1.5; }}
  .head {{ border-bottom: 2px solid #111; padding-bottom: 12px; margin-bottom: 18px; display:flex; justify-content:space-between; align-items:flex-end; gap:12px; }}
  h1 {{ margin: 0; font-size: 24px; }}
  h2 {{ margin-top: 24px; font-size: 15px; text-transform: uppercase; letter-spacing: 0.08em; border-bottom: 1px solid #ccc; padding-bottom: 4px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 12px; }}
  .card {{ border: 1px solid #d4d4d8; border-radius: 12px; padding: 12px 14px; break-inside: avoid; }}
  .label {{ font-weight: 700; margin-bottom: 6px; }}
  .eq {{ margin: 8px 0; text-align: center; }}
  .meta {{ font-size: 13px; color: #3f3f46; }}
  .trap {{ margin-top: 6px; font-size: 13px; background: #fef3c7; padding: 6px 8px; border-left: 3px solid #d97706; border-radius: 6px; }}
  @media print {{ body {{ margin: 0; max-width: 100%; }} button {{ display:none; }} }}
</style>
</head>
<body>
  <div class="head">
    <div>
      <h1>{esc(module.title)}</h1>
      <div class="meta">{esc(level)} • {esc(subject)} • {esc(goal)} • JADU OS</div>
    </div>
    <button onclick="window.print()" style="padding:6px 14px;border-radius:999px;cursor:pointer;">Print / Save PDF</button>
  </div>
  <p>{esc(module.executive_brief)}</p>
  <div class="meta"><b>Assumed Prerequisites:</b> {prereq_html}</div>
  <h2>Core Formulas, Theorems & Frameworks</h2>
  <div class="grid">{''.join(principle_blocks)}</div>
  <h2>Conceptual Architecture</h2>
  <div class="grid">{concept_blocks}</div>
</body>
</html>"""

def ensure_wav_bytes(audio_bytes: bytes, sample_rate: int = 24000) -> bytes:
    if audio_bytes[:4] == b"RIFF":
        return audio_bytes
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio_bytes)
    return buf.getvalue()

def synthesize_gemini_tts(api_key: str, transcript: str, voice_name: str, style_note: str) -> bytes:
    beta_client = get_beta_client(api_key)
    try:
        interaction = beta_client.interactions.create(
            model="gemini-3.8-flash-lite-tts",
            input=[{
                "type": "user_input",
                "content": [{
                    "type": "text",
                    "text": transcript,
                    "annotations": [{"type": "speech_metadata", "style": style_note}],
                }],
            }],
            response_format={"type": "audio"},
            generation_config={"speech_config": [{"voice": voice_name}]},
        )
        raw_b64 = None
        if getattr(interaction, "output_audio", None) and getattr(interaction.output_audio, "data", None):
            raw_b64 = interaction.output_audio.data
        elif getattr(interaction, "steps", None):
            for step in interaction.steps:
                for item in getattr(step, "content", []) or []:
                    if getattr(item, "type", "") == "audio" and getattr(item, "data", None):
                        raw_b64 = item.data
                        break
        if raw_b64:
            decoded = base64.b64decode(raw_b64) if isinstance(raw_b64, str) else raw_b64
            return ensure_wav_bytes(decoded)
    except Exception:
        pass

    resp = beta_client.models.generate_content(
        model="gemini-3.8-flash-lite-tts",
        contents=transcript,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name)
                )
            ),
        ),
    )
    for cand in getattr(resp, "candidates", []) or []:
        for part in getattr(cand.content, "parts", []) or []:
            inline = getattr(part, "inline_data", None)
            if inline and inline.data:
                data = base64.b64decode(inline.data) if isinstance(inline.data, str) else inline.data
                return ensure_wav_bytes(data)
    raise RuntimeError("TTS response did not include audio data.")

def export_vault_json(level: str, discipline: str, course: str, goal: str) -> str:
    payload = {
        "jadu_version": "4.2",
        "profile": {
            "academic_level": level,
            "discipline": discipline,
            "course_focus": course,
            "assessment_goal": goal,
        },
        "module": st.session_state.module.model_dump() if st.session_state.module else None,
        "mistake_vault": st.session_state.mistake_vault,
        "feynman_eval": st.session_state.feynman_eval.model_dump() if st.session_state.feynman_eval else None,
        "podcast_script": st.session_state.podcast_script,
        "source_text": st.session_state.source_text,
    }
    return json.dumps(payload, indent=2)


# =========================================================
# 4. ZERO-LAG GPU CURSOR & VISIBLE CONSTELLATION ENGINE
# =========================================================
def inject_interactive_atmosphere(t: dict, enable_constellation: bool, enable_cursor: bool):
    cfg_json = json.dumps({
        "rgb1": t["accent_rgb"],
        "rgb2": t["accent2_rgb"],
        "isDark": t["mode"] == "dark",
        "constellation": enable_constellation,
        "cursor": enable_cursor,
    })

    js_template = """
    <script>
    (function() {
      try {
        const doc = window.parent.document;
        const win = window.parent;
        const CFG = __CFG__;
        win.__JADU_FX_CFG__ = CFG;

        if (win.__JADU_FX_RAF__) {
          win.cancelAnimationFrame(win.__JADU_FX_RAF__);
          win.__JADU_FX_RAF__ = null;
        }

        const appRoot = doc.querySelector('.stApp') || doc.body;

        let canvas = doc.getElementById('jadu-constellation-canvas');
        if (canvas && canvas.parentNode !== appRoot) {
          canvas.remove();
          canvas = null;
        }
        if (!canvas) {
          canvas = doc.createElement('canvas');
          canvas.id = 'jadu-constellation-canvas';
          Object.assign(canvas.style, {
            position: 'fixed',
            inset: '0',
            width: '100vw',
            height: '100vh',
            pointerEvents: 'none',
            zIndex: '0',
            willChange: 'transform',
            transition: 'opacity 0.3s ease'
          });
          appRoot.prepend(canvas);
        }
        canvas.style.opacity = CFG.constellation ? '1' : '0';

        let aura = doc.getElementById('jadu-cursor-aura');
        if (!aura) {
          aura = doc.createElement('div');
          aura.id = 'jadu-cursor-aura';
          Object.assign(aura.style, {
            position: 'fixed',
            top: '-22px',
            left: '-22px',
            width: '44px',
            height: '44px',
            borderRadius: '50%',
            pointerEvents: 'none',
            zIndex: '99999',
            opacity: '0',
            willChange: 'transform',
            transform: 'translate3d(-120px, -120px, 0) scale(1)'
          });
          doc.body.appendChild(aura);
        }
        const isTouch = 'ontouchstart' in win && win.matchMedia('(pointer: coarse)').matches;
        aura.style.display = (CFG.cursor && !isTouch) ? 'block' : 'none';
        aura.style.mixBlendMode = 'normal';
        aura.style.border = `1.5px solid rgba(${CFG.rgb1}, ${CFG.isDark ? 0.72 : 0.48})`;
        aura.style.background = `radial-gradient(circle, rgba(${CFG.rgb1}, ${CFG.isDark ? 0.24 : 0.14}) 0%, rgba(${CFG.rgb2}, 0.06) 56%, transparent 74%)`;
        aura.style.boxShadow = `0 0 18px rgba(${CFG.rgb1}, ${CFG.isDark ? 0.32 : 0.16})`;

        if (!win.__JADU_FX_V41__) {
          win.__JADU_FX_V41__ = true;
          win.__JADU_MOUSE__ = { x: -9999, y: -9999, active: false, down: false, hover: false };

          function paintAura() {
            const c = win.__JADU_FX_CFG__ || CFG;
            const m = win.__JADU_MOUSE__;
            const el = doc.getElementById('jadu-cursor-aura');
            if (!el || !c.cursor) return;
            if (!m.active) {
              el.style.opacity = '0';
              return;
            }
            const sc = m.down ? 0.78 : (m.hover ? 1.28 : 1.0);
            el.style.opacity = '1';
            el.style.transform = `translate3d(${m.x}px, ${m.y}px, 0) scale(${sc})`;
          }

          doc.addEventListener('pointermove', (e) => {
            const m = win.__JADU_MOUSE__;
            m.x = e.clientX;
            m.y = e.clientY;
            m.active = true;
            const tgt = e.target;
            m.hover = !!(tgt && tgt.closest && tgt.closest('button, a, input, textarea, [role="button"], [data-baseweb="select"]'));
            paintAura();
          }, { passive: true });

          doc.addEventListener('pointerleave', () => {
            win.__JADU_MOUSE__.active = false;
            paintAura();
          }, { passive: true });

          doc.addEventListener('pointerdown', () => {
            win.__JADU_MOUSE__.down = true;
            paintAura();
          }, { passive: true });

          doc.addEventListener('pointerup', () => {
            win.__JADU_MOUSE__.down = false;
            paintAura();
          }, { passive: true });
        }

        const ctx = canvas.getContext('2d');
        let w = 0, h = 0;
        const nodes = [];
        const NODE_COUNT = 38;
        const LINK_DIST = 165;
        const LINK_SQ = LINK_DIST * LINK_DIST;
        const CUR_DIST = 195;
        const CUR_SQ = CUR_DIST * CUR_DIST;

        function resize() {
          w = win.innerWidth;
          h = win.innerHeight;
          canvas.width = w;
          canvas.height = h;
        }

        function seed() {
          nodes.length = 0;
          for (let i = 0; i < NODE_COUNT; i++) {
            const pick = Math.random();
            let x = Math.random() * w;
            let y = Math.random() * h;
            if (pick < 0.38) {
              x = w * (0.68 + Math.random() * 0.32);
              y = h * (0.04 + Math.random() * 0.50);
            } else if (pick < 0.76) {
              x = w * (Math.random() * 0.32);
              y = h * (0.46 + Math.random() * 0.52);
            }
            nodes.push({
              x, y,
              vx: (Math.random() - 0.5) * 0.32,
              vy: (Math.random() - 0.5) * 0.32,
              r: 1.5 + Math.random() * 2.1,
              alt: Math.random() > 0.5
            });
          }
        }

        resize();
        seed();
        win.onresize = () => { resize(); seed(); };

        function frame() {
          const c = win.__JADU_FX_CFG__ || CFG;
          const m = win.__JADU_MOUSE__ || { x: -9999, y: -9999, active: false };

          if (c.constellation) {
            ctx.clearRect(0, 0, w, h);
            const baseA = c.isDark ? 0.34 : 0.22;

            for (let i = 0; i < nodes.length; i++) {
              const n = nodes[i];
              n.x += n.vx;
              n.y += n.vy;
              if (n.x < -15) n.x = w + 15;
              else if (n.x > w + 15) n.x = -15;
              if (n.y < -15) n.y = h + 15;
              else if (n.y > h + 15) n.y = -15;

              if (m.active) {
                const dx = m.x - n.x;
                const dy = m.y - n.y;
                const d2 = dx * dx + dy * dy;
                if (d2 > 600 && d2 < CUR_SQ) {
                  const pull = (1 - Math.sqrt(d2) / CUR_DIST) * 0.018;
                  n.x += dx * pull;
                  n.y += dy * pull;
                }
              }
            }

            ctx.lineWidth = 0.95;
            for (let i = 0; i < nodes.length; i++) {
              const a = nodes[i];
              for (let j = i + 1; j < nodes.length; j++) {
                const b = nodes[j];
                const dx = a.x - b.x;
                const dy = a.y - b.y;
                const d2 = dx * dx + dy * dy;
                if (d2 < LINK_SQ) {
                  const alpha = (1 - Math.sqrt(d2) / LINK_DIST) * baseA;
                  ctx.strokeStyle = `rgba(${c.rgb1}, ${alpha.toFixed(3)})`;
                  ctx.beginPath();
                  ctx.moveTo(a.x, a.y);
                  ctx.lineTo(b.x, b.y);
                  ctx.stroke();
                }
              }
            }

            for (let i = 0; i < nodes.length; i++) {
              const n = nodes[i];
              let boost = 0;
              if (m.active) {
                const dx = m.x - n.x;
                const dy = m.y - n.y;
                const d2 = dx * dx + dy * dy;
                if (d2 < CUR_SQ) {
                  boost = 1 - Math.sqrt(d2) / CUR_DIST;
                  ctx.strokeStyle = `rgba(${c.rgb1}, ${(boost * (c.isDark ? 0.58 : 0.36)).toFixed(3)})`;
                  ctx.lineWidth = 1.2;
                  ctx.beginPath();
                  ctx.moveTo(n.x, n.y);
                  ctx.lineTo(m.x, m.y);
                  ctx.stroke();
                }
              }
              const rgb = n.alt ? c.rgb2 : c.rgb1;
              ctx.fillStyle = `rgba(${rgb}, ${(0.48 + boost * 0.50).toFixed(3)})`;
              ctx.beginPath();
              ctx.arc(n.x, n.y, n.r + boost * 2.8, 0, Math.PI * 2);
              ctx.fill();
            }
          }
          win.__JADU_FX_RAF__ = win.requestAnimationFrame(frame);
        }
        win.__JADU_FX_RAF__ = win.requestAnimationFrame(frame);
      } catch (e) {}
    })();
    </script>
    """.replace("__CFG__", cfg_json)

    components.html(js_template, height=0, width=0)


# =========================================================
# 5. INTERACTIVE CLIENT-SIDE WIDGETS
# =========================================================
def render_3d_flashcard_deck(cards: list[FlashcardItem], t: dict):
    cards_json = json.dumps([c.model_dump() for c in cards]).replace("</", "<\\/")
    components.html(
        f"""
        <!DOCTYPE html>
        <html>
        <head>
        <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
        <script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
        <script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"></script>
        <style>
          * {{ box-sizing: border-box; font-family: 'Plus Jakarta Sans', system-ui, sans-serif; }}
          body {{ margin: 0; padding: 4px; background: transparent; color: {t['text']}; user-select: none; }}
          .top-row {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 14px; flex-wrap: wrap; }}
          .pill {{ font-family: monospace; font-size: 12px; padding: 5px 12px; border-radius: 999px;
                   background: {t['accent_soft']}; color: {t['accent']}; border: 1px solid {t['border_hover']}; font-weight: 700; }}
          .bar-wrap {{ flex: 1; min-width: 140px; height: 6px; background: {t['border']}; border-radius: 99px; overflow: hidden; }}
          .bar-fill {{ height: 100%; background: linear-gradient(90deg, {t['accent']}, {t['accent_2']}); width: 0%; transition: width 0.3s ease; }}
          .scene {{ perspective: 1200px; width: 100%; height: 295px; cursor: pointer; }}
          .card {{
            width: 100%; height: 100%; position: relative;
            transition: transform 0.55s cubic-bezier(0.22, 1, 0.36, 1);
            transform-style: preserve-3d;
          }}
          .card.flipped {{ transform: rotateY(180deg); }}
          .face {{
            position: absolute; inset: 0; backface-visibility: hidden; -webkit-backface-visibility: hidden;
            border-radius: 26px; padding: 28px 34px;
            display: flex; flex-direction: column; justify-content: space-between; align-items: center; text-align: center;
            border: 1px solid {t['border']};
            box-shadow: 0 20px 44px rgba(0,0,0,0.22);
          }}
          .front {{ background: {t['surface_solid']}; }}
          .back {{ background: {t['surface_alt_solid']}; transform: rotateY(180deg); border-color: {t['accent']}; }}
          .face-head {{ width: 100%; display: flex; justify-content: space-between; font-size: 11px; letter-spacing: 0.1em;
                        text-transform: uppercase; color: {t['muted']}; font-family: monospace; }}
          .face-body {{ font-size: 19px; font-weight: 600; line-height: 1.55; max-width: 720px; overflow-y: auto; max-height: 180px; padding: 4px; }}
          .face-foot {{ font-size: 11px; color: {t['muted']}; }}
          .controls {{ display: flex; gap: 8px; margin-top: 16px; flex-wrap: wrap; justify-content: center; }}
          button {{
            padding: 9px 16px; border-radius: 999px; border: 1px solid {t['border']};
            background: {t['surface_solid']}; color: {t['text']}; font-weight: 600; font-size: 13px;
            cursor: pointer; transition: all 0.16s ease;
          }}
          button:hover {{ border-color: {t['accent']}; color: {t['accent']}; transform: translateY(-1px); }}
          button.primary {{ background: linear-gradient(135deg, {t['accent']}, {t['accent_2']}); color: #fff; border: none; box-shadow: 0 6px 20px {t['accent_soft']}; }}
          button.primary:hover {{ opacity: 0.94; color: #fff; }}
          button.rate-hard {{ border-color: {t['danger']}; color: {t['danger']}; }}
          button.rate-good {{ border-color: {t['amber']}; color: {t['amber']}; }}
          button.rate-easy {{ border-color: {t['accent']}; color: {t['accent']}; }}
          .kbd {{ font-family: monospace; font-size: 11px; padding: 2px 6px; border-radius: 999px; border: 1px solid {t['border']}; opacity: 0.85; }}
        </style>
        </head>
        <body>
          <div class="top-row">
            <span class="pill" id="counter">1 / 1</span>
            <div class="bar-wrap"><div class="bar-fill" id="progressBar"></div></div>
            <span class="pill" id="masteredCount">Mastered: 0</span>
            <button onclick="toggleFilter()" id="filterBtn">All Cards</button>
            <button onclick="shuffleDeck()">Shuffle</button>
          </div>
          <div class="scene" onclick="flipCard()">
            <div class="card" id="cardEl">
              <div class="face front">
                <div class="face-head"><span id="tagFront">TOPIC</span><span>PROMPT</span></div>
                <div class="face-body" id="frontBody"></div>
                <div class="face-foot">Click card or press <span class="kbd">Space</span> to flip</div>
              </div>
              <div class="face back">
                <div class="face-head"><span id="tagBack">TOPIC</span><span style="color:{t['accent']};">ANSWER</span></div>
                <div class="face-body" id="backBody"></div>
                <div class="face-foot">Rate confidence · <span class="kbd">1</span> Again · <span class="kbd">2</span> Good · <span class="kbd">3</span> Mastered</div>
              </div>
            </div>
          </div>
          <div class="controls">
            <button onclick="prevCard()">← Prev</button>
            <button class="primary" onclick="flipCard()">Flip Card</button>
            <button onclick="nextCard()">Next →</button>
            <span style="width:10px;"></span>
            <button class="rate-hard" onclick="rateCard('hard')">1 · Again</button>
            <button class="rate-good" onclick="rateCard('good')">2 · Good</button>
            <button class="rate-easy" onclick="rateCard('mastered')">3 · Mastered</button>
          </div>
          <script>
            const allCards = {cards_json}.map((c, i) => ({{ ...c, _id: i, status: 'new' }}));
            let activeIndices = allCards.map((_, i) => i);
            let pos = 0, flipped = false, onlyUnmastered = false;
            function renderMath(el) {{
              if (window.renderMathInElement) {{
                renderMathInElement(el, {{
                  delimiters: [{{ left: "$$", right: "$$", display: true }}, {{ left: "$", right: "$", display: false }}],
                  throwOnError: false
                }});
              }}
            }}
            function updateStats() {{
              const mastered = allCards.filter(c => c.status === 'mastered').length;
              document.getElementById('masteredCount').textContent = `Mastered: ${{mastered}} / ${{allCards.length}}`;
              document.getElementById('progressBar').style.width = (allCards.length ? Math.round((mastered / allCards.length) * 100) : 0) + '%';
            }}
            function render() {{
              updateStats();
              document.getElementById('cardEl').classList.toggle('flipped', flipped);
              if (activeIndices.length === 0) {{
                document.getElementById('counter').textContent = 'DONE';
                document.getElementById('tagFront').textContent = 'COMPLETE';
                document.getElementById('frontBody').textContent = 'Every card in this deck is mastered. Switch filter to All Cards to review again.';
                document.getElementById('backBody').textContent = 'Nicely done.';
                return;
              }}
              if (pos >= activeIndices.length) pos = 0;
              if (pos < 0) pos = activeIndices.length - 1;
              const c = allCards[activeIndices[pos]];
              document.getElementById('counter').textContent = `${{pos + 1}} / ${{activeIndices.length}}`;
              document.getElementById('tagFront').textContent = (c.tag || 'CONCEPT').toUpperCase();
              document.getElementById('tagBack').textContent = (c.tag || 'CONCEPT').toUpperCase();
              const fb = document.getElementById('frontBody'), bb = document.getElementById('backBody');
              fb.textContent = c.front; bb.textContent = c.back;
              renderMath(fb); renderMath(bb);
            }}
            function flipCard() {{ flipped = !flipped; document.getElementById('cardEl').classList.toggle('flipped', flipped); }}
            function nextCard() {{ flipped = false; pos = (pos + 1) % Math.max(1, activeIndices.length); render(); }}
            function prevCard() {{ flipped = false; pos = (pos - 1 + Math.max(1, activeIndices.length)) % Math.max(1, activeIndices.length); render(); }}
            function rateCard(level) {{
              if (!activeIndices.length) return;
              allCards[activeIndices[pos]].status = level;
              if (onlyUnmastered && level === 'mastered') {{
                activeIndices = allCards.map((_, i) => i).filter(i => allCards[i].status !== 'mastered');
                flipped = false; render();
              }} else {{ nextCard(); }}
            }}
            function shuffleDeck() {{
              for (let i = activeIndices.length - 1; i > 0; i--) {{
                const j = Math.floor(Math.random() * (i + 1));
                [activeIndices[i], activeIndices[j]] = [activeIndices[j], activeIndices[i]];
              }}
              pos = 0; flipped = false; render();
            }}
            function toggleFilter() {{
              onlyUnmastered = !onlyUnmastered;
              document.getElementById('filterBtn').textContent = onlyUnmastered ? 'Unmastered Only' : 'All Cards';
              activeIndices = onlyUnmastered ? allCards.map((_, i) => i).filter(i => allCards[i].status !== 'mastered') : allCards.map((_, i) => i);
              pos = 0; flipped = false; render();
            }}
            window.addEventListener('keydown', (e) => {{
              if (e.code === 'Space') {{ e.preventDefault(); flipCard(); }}
              else if (e.code === 'ArrowRight') nextCard();
              else if (e.code === 'ArrowLeft') prevCard();
              else if (e.key === '1') rateCard('hard');
              else if (e.key === '2') rateCard('good');
              else if (e.key === '3') rateCard('mastered');
            }});
            window.addEventListener('load', render);
            render();
          </script>
        </body>
        </html>
        """,
        height=435,
    )

def render_pomodoro_widget(t: dict):
    components.html(
        f"""
        <div style="font-family:'JetBrains Mono',monospace;background:{t['surface_alt_solid']};border:1px solid {t['border']};
                    border-radius:18px;padding:14px;color:{t['text']};text-align:center;">
          <div style="font-size:10px;letter-spacing:0.12em;text-transform:uppercase;color:{t['muted']};margin-bottom:4px;">
            POMODORO FOCUS
          </div>
          <div id="clock" style="font-size:28px;font-weight:700;letter-spacing:0.04em;color:{t['accent']};">25:00</div>
          <div style="display:flex;gap:6px;margin-top:10px;justify-content:center;">
            <button onclick="toggleTimer()" id="btnToggle"
              style="flex:1;padding:7px;border-radius:999px;border:none;background:linear-gradient(135deg,{t['accent']},{t['accent_2']});color:#fff;font-weight:700;cursor:pointer;font-size:11px;">
              START
            </button>
            <button onclick="resetTimer(25)"
              style="padding:7px 10px;border-radius:999px;border:1px solid {t['border']};background:transparent;color:{t['text']};cursor:pointer;font-size:11px;">
              25m
            </button>
            <button onclick="resetTimer(50)"
              style="padding:7px 10px;border-radius:999px;border:1px solid {t['border']};background:transparent;color:{t['text']};cursor:pointer;font-size:11px;">
              50m
            </button>
          </div>
        </div>
        <script>
          let secs = 1500, running = false, iv = null;
          function fmt(s) {{ return String(Math.floor(s/60)).padStart(2,'0') + ':' + String(s%60).padStart(2,'0'); }}
          function draw() {{ document.getElementById('clock').textContent = fmt(secs); }}
          function toggleTimer() {{
            if (running) {{ clearInterval(iv); running = false; document.getElementById('btnToggle').textContent = 'START'; }}
            else {{
              running = true; document.getElementById('btnToggle').textContent = 'PAUSE';
              iv = setInterval(() => {{
                if (secs > 0) {{ secs--; draw(); }}
                else {{ clearInterval(iv); running = false; document.getElementById('btnToggle').textContent = 'DONE'; }}
              }}, 1000);
            }}
          }}
          function resetTimer(mins) {{ clearInterval(iv); running = false; secs = mins * 60; document.getElementById('btnToggle').textContent = 'START'; draw(); }}
        </script>
        """,
        height=124,
    )

def render_exam_stopwatch(t: dict):
    components.html(
        f"""
        <div style="font-family:'JetBrains Mono',monospace;display:flex;align-items:center;justify-content:space-between;
                    background:{t['surface_alt_solid']};border:1px solid {t['border']};border-radius:999px;padding:7px 16px;color:{t['text']};">
          <span style="font-size:11px;color:{t['muted']};letter-spacing:0.08em;">EXAM CLOCK</span>
          <span id="sw" style="font-size:17px;font-weight:700;color:{t['accent']};">00:00</span>
          <div style="display:flex;gap:6px;">
            <button onclick="swToggle()" id="swBtn" style="padding:5px 12px;border-radius:999px;border:none;background:linear-gradient(135deg,{t['accent']},{t['accent_2']});color:#fff;font-size:11px;font-weight:700;cursor:pointer;">Start</button>
            <button onclick="swReset()" style="padding:5px 12px;border-radius:999px;border:1px solid {t['border']};background:transparent;color:{t['text']};font-size:11px;cursor:pointer;">Reset</button>
          </div>
        </div>
        <script>
          let e = 0, r = false, h = null;
          function swDraw() {{ document.getElementById('sw').textContent = String(Math.floor(e/60)).padStart(2,'0') + ':' + String(e%60).padStart(2,'0'); }}
          function swToggle() {{
            if (r) {{ clearInterval(h); r = false; document.getElementById('swBtn').textContent = 'Resume'; }}
            else {{ r = true; document.getElementById('swBtn').textContent = 'Pause'; h = setInterval(() => {{ e++; swDraw(); }}, 1000); }}
          }}
          function swReset() {{ clearInterval(h); r = false; e = 0; document.getElementById('swBtn').textContent = 'Start'; swDraw(); }}
        </script>
        """,
        height=52,
    )

def render_browser_tts_button(script_text: str, t: dict):
    safe_json = json.dumps(script_text).replace("</", "<\\/")
    components.html(
        f"""
        <div style="display:flex;gap:8px;font-family:system-ui,sans-serif;">
          <button onclick="speakNow()" style="flex:1;padding:10px 16px;border-radius:999px;border:1px solid {t['border']};
                  background:{t['surface_alt_solid']};color:{t['text']};font-weight:600;cursor:pointer;font-size:13px;">
            Instant Browser Read-Aloud (Zero Quota)
          </button>
          <button onclick="window.speechSynthesis.cancel()" style="padding:10px 16px;border-radius:999px;border:1px solid {t['border']};
                  background:transparent;color:{t['muted']};cursor:pointer;font-size:13px;">
            Stop
          </button>
        </div>
        <script>
          const txt = {safe_json};
          function speakNow() {{ window.speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(txt); u.rate = 1.02; window.speechSynthesis.speak(u); }}
        </script>
        """,
        height=52,
    )

def render_visual_chart(vc: VisualChart, t: dict):
    n = min(len(vc.x_values), len(vc.y_values))
    if n < 2:
        st.caption("Insufficient data points for visualization.")
        return

    xs_raw = vc.x_values[:n]
    ys = vc.y_values[:n]
    fig = go.Figure()

    if vc.chart_type.lower() == "bar":
        fig.add_trace(go.Bar(
            x=xs_raw,
            y=ys,
            marker_color=t["accent"],
            marker_line=dict(color=t["accent_2"], width=1.2),
            hovertemplate="%{x}: <b>%{y}</b><extra></extra>",
        ))
    else:
        try:
            xs = [float(x) for x in xs_raw]
        except ValueError:
            xs = xs_raw
        fig.add_trace(go.Scatter(
            x=xs,
            y=ys,
            mode="lines+markers",
            line=dict(color=t["accent"], width=3, shape="spline"),
            marker=dict(size=7, color=t["amber"], line=dict(width=1.5, color=t["surface_solid"])),
            fill="tozeroy",
            fillcolor=t["accent_soft"],
            hovertemplate=f"{vc.x_label}: %{{x}}<br>{vc.y_label}: <b>%{{y}}</b><extra></extra>",
        ))

    fig.update_layout(
        template=t["plot_template"],
        paper_bgcolor=t["plot_bg"],
        plot_bgcolor=t["plot_bg"],
        xaxis_title=vc.x_label,
        yaxis_title=vc.y_label,
        hovermode="x unified",
        height=310,
        margin=dict(l=20, r=20, t=20, b=35),
    )
    st.plotly_chart(fig, use_container_width=True)

def render_empty_state(title: str, subtitle: str):
    _, mid, _ = st.columns([1, 2.2, 1])
    with mid:
        with st.container(border=True):
            st.markdown(
                f"<div style='text-align:center;padding:1.2rem 0.5rem;'><h3>{title}</h3>"
                f"<p style='opacity:0.78;'>{subtitle}</p></div>",
                unsafe_allow_html=True,
            )
            if st.button("Go to Forge Studio", icon=":material/auto_awesome:", type="primary", use_container_width=True):
                st.session_state._pending_workspace = "Forge"
                st.rerun()


# =========================================================
# 6. SESSION STATE & SAFE NAVIGATION
# =========================================================
WORKSPACES = ["Forge", "Atlas", "Recall", "Feynman", "Arena", "Audio", "Lab"]

INIT_STATE = {
    "theme_name": "Midnight Aurora",
    "backdrop_mode": "Neural Constellation + Photo",
    "cursor_aura": True,
    "custom_bg_url": "",
    "workspace": "Forge",
    "workspace_nav": "Forge",
    "_pending_workspace": None,
    "academic_level": LEVEL_OPTIONS[0],
    "discipline": DISCIPLINE_OPTIONS[1],
    "course_focus": "",
    "assessment_goal": GOAL_OPTIONS[0],
    "module": None,
    "source_files": [],
    "source_text": "",
    "web_context": "",
    "exam_answers": {},
    "exam_submitted": False,
    "mistake_vault": [],
    "recovery_drill": None,
    "recovery_answers": {},
    "recovery_submitted": False,
    "feynman_eval": None,
    "podcast_script": "",
    "podcast_audio": None,
    "tutor_messages": [],
    "atlas_visited": False,
}
for k, v in INIT_STATE.items():
    if k not in st.session_state:
        st.session_state[k] = v

# Gracefully normalize values if upgrading mid-session
if st.session_state.academic_level not in LEVEL_OPTIONS:
    st.session_state.academic_level = LEVEL_OPTIONS[0]
if st.session_state.discipline not in DISCIPLINE_OPTIONS:
    st.session_state.discipline = DISCIPLINE_OPTIONS[1]
if st.session_state.assessment_goal not in GOAL_OPTIONS:
    st.session_state.assessment_goal = GOAL_OPTIONS[0]

if st.session_state._pending_workspace:
    st.session_state.workspace = st.session_state._pending_workspace
    st.session_state.workspace_nav = st.session_state._pending_workspace
    st.session_state._pending_workspace = None


# =========================================================
# 7. SIDEBAR — WIDE, NON-TRUNCATING STUDIO DRAWER
# =========================================================
with st.sidebar:
    st.markdown("### ◈ JADU Studio")
    st.caption("Academic profile, AI engine & session vault.")

    with st.expander("Academic Profile", icon=":material/school:", expanded=True):
        level_key = st.selectbox(
            "Academic Level",
            LEVEL_OPTIONS,
            index=LEVEL_OPTIONS.index(st.session_state.academic_level),
        )
        st.session_state.academic_level = level_key
        academic_level = LEVEL_MAP[level_key]

        discipline = st.selectbox(
            "Field / Discipline",
            DISCIPLINE_OPTIONS,
            index=DISCIPLINE_OPTIONS.index(st.session_state.discipline),
        )
        st.session_state.discipline = discipline

        course_focus = st.text_input(
            "Course / Specialization",
            value=st.session_state.course_focus,
            placeholder="e.g., Quantum Mechanics II",
        )
        st.session_state.course_focus = course_focus
        subject_label = course_focus.strip() if course_focus.strip() else discipline

        goal_key = st.selectbox(
            "Goal / Target",
            GOAL_OPTIONS,
            index=GOAL_OPTIONS.index(st.session_state.assessment_goal),
        )
        st.session_state.assessment_goal = goal_key
        assessment_goal = GOAL_MAP[goal_key]

        q_count = st.slider("Assessment Questions", 4, 10, 5)

    with st.expander("Gemini AI Engine", icon=":material/tune:", expanded=False):
        model_id = st.selectbox(
            "Model",
            options=[
                "gemini-4-hydrogen",
                "gemini-3.8-flash",
                "gemini-3.5-flash-lite",
                "gemini-4-neon",
                "gemini-4-carbon",
            ],
            index=0,
            help="Hydrogen, 3.8 Flash, and 3.5 Flash-Lite support the Free Tier.",
        )
        thinking_depth = st.select_slider(
            "Reasoning Depth",
            options=["LOW", "MEDIUM", "HIGH", "XHIGH"],
            value="MEDIUM",
        )
        api_key = resolve_api_key()
        if not api_key:
            api_key = st.text_input("Gemini API Key", type="password", help="Kept only for this session.")

    with st.expander("Study Vault (Save / Load)", icon=":material/folder:", expanded=False):
        if st.session_state.module is not None:
            vault_json = export_vault_json(level_key, discipline, course_focus, goal_key)
            safe_name = "".join(c if c.isalnum() else "_" for c in st.session_state.module.title.lower())[:26]
            st.download_button(
                "Save Session (.json)",
                icon=":material/download:",
                data=vault_json,
                file_name=f"jadu_{safe_name}.json",
                mime="application/json",
                use_container_width=True,
            )
        loaded_vault = st.file_uploader("Load Saved Session (.json)", type=["json"], key="vault_loader")
        if loaded_vault is not None and st.button("Restore Into Studio", use_container_width=True):
            try:
                data = json.loads(loaded_vault.getvalue().decode("utf-8"))
                if data.get("module"):
                    st.session_state.module = StudyModule.model_validate(data["module"])
                if data.get("feynman_eval"):
                    st.session_state.feynman_eval = FeynmanEvaluation.model_validate(data["feynman_eval"])
                st.session_state.mistake_vault = data.get("mistake_vault", [])
                st.session_state.podcast_script = data.get("podcast_script", "")
                st.session_state.source_text = data.get("source_text", "")
                prof = data.get("profile", {})
                if prof.get("academic_level") in LEVEL_OPTIONS:
                    st.session_state.academic_level = prof["academic_level"]
                if prof.get("discipline") in DISCIPLINE_OPTIONS:
                    st.session_state.discipline = prof["discipline"]
                if prof.get("assessment_goal") in GOAL_OPTIONS:
                    st.session_state.assessment_goal = prof["assessment_goal"]
                st.session_state.course_focus = prof.get("course_focus", "")
                st.session_state._pending_workspace = "Atlas"
                st.toast("Study Vault restored!")
                st.rerun()
            except Exception as exc:
                st.error(f"Invalid session file: {exc}")

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    if st.button("Reset Workspace", icon=":material/refresh:", use_container_width=True):
        keep_theme = st.session_state.theme_name
        keep_bg = st.session_state.backdrop_mode
        for k, v in INIT_STATE.items():
            st.session_state[k] = v
        st.session_state.theme_name = keep_theme
        st.session_state.backdrop_mode = keep_bg
        st.rerun()

t = THEMES[st.session_state.theme_name]
bg_photo = st.session_state.custom_bg_url.strip() or BACKDROP_PHOTOS[st.session_state.theme_name]
use_photo = st.session_state.backdrop_mode in ("Neural Constellation + Photo", "Atmospheric Photo Only")
use_constellation = st.session_state.backdrop_mode in ("Neural Constellation + Photo", "Neural Constellation Only")

bg_before_css = (
    f"background-color: {t['bg_base']}; "
    f"background-image: {t['bg_overlay']}, url('{bg_photo}'); "
    f"background-size: cover; background-position: center;"
    if use_photo
    else f"background-color: {t['bg_base']}; background-image: {t['bg_overlay']};"
)


# =========================================================
# 8. ORBITAL GLASS & ELEVATED PILL BUTTON CSS (v4.2)
# =========================================================
st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
        color: {t['text']};
    }}
    code, pre, .mono {{ font-family: 'JetBrains Mono', monospace !important; }}

    /* GPU-composited wallpaper layer */
    .stApp {{
        background: transparent !important;
        color: {t['text']};
    }}
    .stApp::before {{
        content: "";
        position: fixed;
        inset: 0;
        z-index: -1;
        {bg_before_css}
        transform: translateZ(0);
        pointer-events: none;
    }}

    [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
        position: relative;
        z-index: 1;
        background: transparent !important;
    }}

    header[data-testid="stHeader"] {{ background: transparent !important; }}
    footer {{ visibility: hidden; }}

    .block-container {{
        max-width: 1120px;
        padding-top: 1.05rem;
        padding-bottom: 3.5rem;
    }}

    ::-webkit-scrollbar {{ width: 7px; height: 7px; }}
    ::-webkit-scrollbar-track {{ background: transparent; }}
    ::-webkit-scrollbar-thumb {{ background: {t['border']}; border-radius: 999px; }}
    ::-webkit-scrollbar-thumb:hover {{ background: {t['accent']}; }}

    /* === SIDEBAR: FULL WIDTH WHEN OPEN, ZERO GHOST STRIP WHEN CLOSED === */
    [data-testid="stSidebar"] {{
        background: {t['surface_solid']} !important;
        z-index: 5;
    }}
    [data-testid="stSidebar"][aria-expanded="true"] {{
        width: 348px !important;
        min-width: 340px !important;
        max-width: 370px !important;
        border-right: 1px solid {t['border']} !important;
    }}
    [data-testid="stSidebar"][aria-expanded="false"] {{
        min-width: 0 !important;
        max-width: 0 !important;
        width: 0 !important;
        border-right: none !important;
        overflow: hidden !important;
    }}
    [data-testid="stSidebarContent"] {{
        height: 100vh !important;
        overflow-y: auto !important;
        overflow-x: hidden !important;
        padding-bottom: 2.5rem !important;
    }}
    [data-testid="stSidebarUserContent"] {{
        padding: 0.9rem 0.9rem 2.5rem 0.9rem !important;
    }}
    [data-testid="stSidebar"] [data-testid="stExpander"] {{
        background: {t['surface_alt_solid']} !important;
        border: 1px solid {t['border']} !important;
        border-radius: 18px !important;
        margin-bottom: 0.6rem !important;
        overflow: visible !important;
    }}
    [data-testid="stSidebar"] [data-testid="stExpanderDetails"] {{
        padding: 0.35rem 0.72rem 0.85rem 0.72rem !important;
    }}
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {{
        color: {t['text']} !important;
    }}

    /* Global high-contrast text */
    .stMarkdown, .stMarkdown p, .stMarkdown li, label, h1, h2, h3, h4 {{
        color: {t['text']} !important;
    }}
    [data-testid="stCaptionContainer"] p {{
        color: {t['muted']} !important;
    }}

    /* Brand & Hero */
    .brand-mark {{
        font-size: 1.32rem;
        font-weight: 800;
        letter-spacing: -0.025em;
        color: {t['text']};
        line-height: 1.15;
    }}
    .brand-mark .diamond {{ color: {t['accent']}; margin-right: 4px; }}
    .brand-mark span.os {{
        background: linear-gradient(135deg, {t['accent']}, {t['accent_2']});
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }}
    .brand-meta {{ font-size: 0.77rem; color: {t['muted']}; margin-top: 2px; }}

    .forge-hero {{
        text-align: center;
        margin: 0.95rem auto 1.15rem auto;
        max-width: 720px;
    }}
    .forge-title {{
        font-size: clamp(2.05rem, 4.2vw, 2.95rem);
        font-weight: 800;
        letter-spacing: -0.035em;
        line-height: 1.12;
        margin: 0;
        background: linear-gradient(90deg, {t['accent']} 0%, #60A5FA 48%, {t['accent_2']} 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }}
    .forge-sub {{
        color: {t['muted']};
        font-size: 0.94rem;
        line-height: 1.5;
        margin-top: 0.45rem;
    }}

    /* Frosted Orbital Glass Cards */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: {t['surface']} !important;
        backdrop-filter: blur({t['blur']});
        -webkit-backdrop-filter: blur({t['blur']});
        border: 1px solid {t['border']} !important;
        border-radius: 26px !important;
        padding: 1.25rem 1.4rem !important;
        box-shadow: 0 20px 48px rgba(0, 0, 0, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.09);
        transition: border-color 0.2s ease, box-shadow 0.2s ease;
    }}
    [data-testid="stVerticalBlockBorderWrapper"]:hover {{
        border-color: {t['border_hover']} !important;
        box-shadow: 0 22px 54px rgba(0, 0, 0, 0.32), 0 0 22px rgba({t['accent_rgb']}, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.13);
    }}

    /* === FLOATING WORKSPACE PILL DOCK (HIGH-SPECIFICITY ACTIVE GLOW) === */
    div[data-testid="stSegmentedControl"] > div,
    div[data-testid="stButtonGroup"] > div {{
        background: {t['surface']} !important;
        backdrop-filter: blur({t['blur']});
        -webkit-backdrop-filter: blur({t['blur']});
        border: 1px solid {t['border']} !important;
        border-radius: 999px !important;
        padding: 4px 5px !important;
        gap: 5px !important;
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.22), inset 0 1px 0 rgba(255, 255, 255, 0.08);
    }}
    div[data-testid="stSegmentedControl"] button,
    div[data-testid="stButtonGroup"] button {{
        border-radius: 999px !important;
        border: 1px solid transparent !important;
        background: transparent !important;
        color: {t['muted']} !important;
        font-weight: 600 !important;
        font-size: 0.84rem !important;
        padding: 0.38rem 0.95rem !important;
        min-height: 2.15rem !important;
        transition: all 0.16s cubic-bezier(0.22, 1, 0.36, 1) !important;
    }}
    div[data-testid="stSegmentedControl"] button:hover,
    div[data-testid="stButtonGroup"] button:hover {{
        color: {t['text']} !important;
        background: {t['pill_bg']} !important;
        border-color: {t['border']} !important;
    }}
    div[data-testid="stSegmentedControl"] button[aria-pressed="true"],
    div[data-testid="stButtonGroup"] button[aria-pressed="true"],
    div[data-testid="stButtonGroup"] button[data-testid="stBaseButton-segmented_controlActive"],
    button[data-testid="stBaseButton-segmented_controlActive"],
    button[kind="segmented_controlActive"] {{
        background: linear-gradient(135deg, rgba({t['accent_rgb']}, 0.26) 0%, rgba({t['accent2_rgb']}, 0.24) 100%) !important;
        color: #FFFFFF !important;
        border: 1.5px solid {t['accent']} !important;
        box-shadow: 0 0 18px rgba({t['accent_rgb']}, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.35) !important;
    }}
    button[data-testid="stBaseButton-segmented_controlActive"] p,
    button[data-testid="stBaseButton-segmented_controlActive"] span {{
        color: {'#FFFFFF' if t['mode'] == 'dark' else t['text']} !important;
    }}

    /* === TACTILE PILL RADIO CONTROLS (COMPOSER & LAB MODES) === */
    [data-testid="stRadio"] [role="radiogroup"] {{
        gap: 8px !important;
        flex-wrap: wrap !important;
    }}
    [data-testid="stRadio"] [role="radiogroup"] > label {{
        background: {t['pill_bg']} !important;
        border: 1px solid {t['border']} !important;
        border-radius: 999px !important;
        padding: 0.36rem 0.95rem !important;
        margin: 0 !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06);
        transition: all 0.16s ease !important;
    }}
    [data-testid="stRadio"] [role="radiogroup"] > label:hover {{
        border-color: {t['border_hover']} !important;
        background: rgba({t['accent_rgb']}, 0.09) !important;
    }}
    [data-testid="stRadio"] [role="radiogroup"] > label:has(input:checked) {{
        background: rgba({t['accent_rgb']}, 0.16) !important;
        border-color: {t['accent']} !important;
        box-shadow: 0 0 14px rgba({t['accent_rgb']}, 0.26), inset 0 1px 0 rgba(255, 255, 255, 0.16) !important;
    }}
    [data-testid="stRadio"] [role="radiogroup"] > label > div:first-child {{
        border-color: {t['accent']} !important;
    }}
    [data-testid="stRadio"] [role="radiogroup"] > label:has(input:checked) > div:first-child {{
        background-color: {t['accent']} !important;
        border-color: {t['accent']} !important;
    }}

    /* === PILL-WRAPPED TOGGLE === */
    [data-testid="stCheckbox"] {{
        display: flex;
        justify-content: flex-end;
    }}
    [data-testid="stCheckbox"] label {{
        background: {t['pill_bg']} !important;
        border: 1px solid {t['border']} !important;
        border-radius: 999px !important;
        padding: 0.34rem 0.9rem !important;
        gap: 0.5rem !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06);
        transition: all 0.16s ease !important;
    }}
    [data-testid="stCheckbox"] label:hover {{
        border-color: {t['border_hover']} !important;
    }}
    [data-testid="stCheckbox"] label:has(input:checked) {{
        border-color: {t['accent']} !important;
        background: rgba({t['accent_rgb']}, 0.14) !important;
    }}
    [data-testid="stCheckbox"] label:has(input:checked) > div:first-child {{
        background-color: {t['accent']} !important;
    }}

    /* === CLEAN SINGLE-BORDER PILL INPUTS & DROPDOWNS (NO DOUBLE BORDER, NO TRUNCATION) === */
    [data-testid="stTextInput"] [data-baseweb="input"] {{
        background-color: {t['surface_alt']} !important;
        border: 1px solid {t['border']} !important;
        border-radius: 999px !important;
        padding: 0.08rem 0.35rem !important;
        box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.14) !important;
        transition: border-color 0.16s ease, box-shadow 0.16s ease !important;
    }}
    [data-testid="stTextInput"] [data-baseweb="input"]:focus-within {{
        border-color: {t['accent']} !important;
        box-shadow: 0 0 0 2px rgba({t['accent_rgb']}, 0.24) !important;
    }}
    [data-testid="stTextInput"] [data-baseweb="base-input"],
    [data-testid="stTextInput"] input {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: {t['text']} !important;
        font-size: 0.9rem !important;
    }}

    [data-testid="stTextArea"] [data-baseweb="textarea"] {{
        background-color: {t['surface_alt']} !important;
        border: 1px solid {t['border']} !important;
        border-radius: 18px !important;
        box-shadow: inset 0 1px 3px rgba(0, 0, 0, 0.16) !important;
        transition: border-color 0.16s ease, box-shadow 0.16s ease !important;
    }}
    [data-testid="stTextArea"] [data-baseweb="textarea"]:focus-within {{
        border-color: {t['accent']} !important;
        box-shadow: 0 0 0 2px rgba({t['accent_rgb']}, 0.24) !important;
    }}
    [data-testid="stTextArea"] [data-baseweb="base-input"],
    [data-testid="stTextArea"] textarea {{
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: {t['text']} !important;
        font-size: 0.94rem !important;
        line-height: 1.6 !important;
        padding: 0.75rem 0.95rem !important;
    }}

    .stTextArea textarea::placeholder, .stTextInput input::placeholder {{
        color: {t['muted']} !important;
        opacity: 0.85;
    }}

    /* Selectbox pill + multi-line non-truncating dropdown items */
    div[data-baseweb="select"] > div {{
        background-color: {t['surface_alt']} !important;
        color: {t['text']} !important;
        border: 1px solid {t['border']} !important;
        border-radius: 999px !important;
        padding-left: 0.55rem !important;
        min-height: 2.45rem !important;
        font-size: 0.88rem !important;
        transition: border-color 0.16s ease, box-shadow 0.16s ease !important;
    }}
    div[data-baseweb="select"] > div:hover {{
        border-color: {t['border_hover']} !important;
    }}
    div[data-baseweb="popover"] > div {{
        background-color: {t['surface_solid']} !important;
        border: 1px solid {t['border']} !important;
        border-radius: 18px !important;
        box-shadow: 0 18px 46px rgba(0, 0, 0, 0.40) !important;
    }}
    ul[role="listbox"] {{
        padding: 4px !important;
    }}
    ul[role="listbox"] li[role="option"] {{
        white-space: normal !important;
        word-break: break-word !important;
        height: auto !important;
        min-height: 36px !important;
        line-height: 1.35 !important;
        padding: 7px 12px !important;
        border-radius: 10px !important;
        font-size: 0.87rem !important;
        color: {t['text']} !important;
    }}
    ul[role="listbox"] li[role="option"]:hover {{
        background: rgba({t['accent_rgb']}, 0.14) !important;
    }}

    /* === UPGRADED BUTTON SYSTEM (TRUE 999PX PILLS + GLASS SHEEN + TACTILE PRESS) === */
    button[data-testid="stBaseButton-primary"],
    .stButton button[kind="primary"] {{
        background: linear-gradient(95deg, {t['accent']} 0%, #3B82F6 48%, {t['accent_2']} 100%) !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(255, 255, 255, 0.28) !important;
        border-radius: 999px !important;
        font-weight: 700 !important;
        font-size: 0.92rem !important;
        letter-spacing: 0.01em !important;
        min-height: 2.85rem !important;
        text-shadow: 0 1px 2px rgba(0, 0, 0, 0.22);
        box-shadow: 0 0 26px rgba({t['accent_rgb']}, 0.42), 0 8px 20px rgba(0, 0, 0, 0.26), inset 0 1px 0 rgba(255, 255, 255, 0.45) !important;
        transition: transform 0.14s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.16s ease, filter 0.14s ease !important;
    }}
    button[data-testid="stBaseButton-primary"]:hover,
    .stButton button[kind="primary"]:hover {{
        transform: translateY(-2px) !important;
        filter: brightness(1.07) !important;
        box-shadow: 0 0 34px rgba({t['accent_rgb']}, 0.62), 0 12px 26px rgba(0, 0, 0, 0.30), inset 0 1px 0 rgba(255, 255, 255, 0.55) !important;
    }}
    button[data-testid="stBaseButton-primary"]:active,
    .stButton button[kind="primary"]:active {{
        transform: translateY(0px) scale(0.985) !important;
    }}

    /* ALL Secondary, Download & Popover Trigger Buttons (Descendant selector fixes stPopover!) */
    button[data-testid="stBaseButton-secondary"],
    .stButton button[kind="secondary"],
    [data-testid="stDownloadButton"] button,
    [data-testid="stPopover"] button {{
        background: {t['btn_bg']} !important;
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        color: {t['text']} !important;
        border: 1px solid {t['border']} !important;
        border-radius: 999px !important;
        font-weight: 600 !important;
        font-size: 0.84rem !important;
        min-height: 2.55rem !important;
        padding: 0.4rem 0.95rem !important;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.16), inset 0 1px 0 rgba(255, 255, 255, 0.12) !important;
        transition: all 0.16s cubic-bezier(0.22, 1, 0.36, 1) !important;
    }}
    button[data-testid="stBaseButton-secondary"]:hover,
    .stButton button[kind="secondary"]:hover,
    [data-testid="stDownloadButton"] button:hover,
    [data-testid="stPopover"] button:hover {{
        background: {t['btn_hover']} !important;
        border-color: {t['accent']} !important;
        color: {t['accent']} !important;
        box-shadow: 0 0 18px rgba({t['accent_rgb']}, 0.28), 0 6px 18px rgba(0, 0, 0, 0.22), inset 0 1px 0 rgba(255, 255, 255, 0.22) !important;
        transform: translateY(-1.5px) !important;
    }}
    button[data-testid="stBaseButton-secondary"]:active,
    .stButton button[kind="secondary"]:active,
    [data-testid="stDownloadButton"] button:active,
    [data-testid="stPopover"] button:active {{
        transform: translateY(0px) scale(0.985) !important;
    }}

    /* === PILL TABS & PROGRESS === */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 6px;
        background: {t['surface']};
        padding: 5px;
        border-radius: 999px;
        border: 1px solid {t['border']};
        width: fit-content;
    }}
    .stTabs [data-baseweb="tab"] {{
        border-radius: 999px !important;
        padding: 0.42rem 1rem !important;
        color: {t['muted']} !important;
        font-weight: 600;
        border: none !important;
    }}
    .stTabs [aria-selected="true"] {{
        background: linear-gradient(135deg, rgba({t['accent_rgb']}, 0.24), rgba({t['accent2_rgb']}, 0.24)) !important;
        color: {t['text']} !important;
        border: 1px solid {t['accent']} !important;
    }}
    .stTabs [data-baseweb="tab-highlight"] {{ display: none !important; }}

    [data-testid="stProgressBar"] > div > div > div {{
        background: linear-gradient(90deg, {t['accent']}, {t['accent_2']}) !important;
        border-radius: 999px !important;
    }}

    /* KPI Cards & Callouts */
    .kpi-card {{
        background: {t['surface']};
        backdrop-filter: blur({t['blur']});
        border: 1px solid {t['border']};
        border-radius: 22px;
        padding: 0.95rem 1.2rem;
        transition: border-color 0.16s ease, transform 0.16s ease;
    }}
    .kpi-card:hover {{
        border-color: {t['accent']};
        transform: translateY(-2px);
    }}
    .kpi-val {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.45rem;
        font-weight: 700;
        color: {t['accent']};
    }}
    .kpi-lbl {{
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: {t['muted']};
        margin-top: 2px;
    }}

    .os-chip {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.73rem;
        padding: 0.28rem 0.75rem;
        border-radius: 999px;
        background: {t['pill_bg']};
        border: 1px solid {t['border']};
        color: {t['muted']};
    }}
    .prereq-bar {{
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.45rem;
        margin: 0.5rem 0 1.1rem 0;
    }}

    .callout-amber {{
        background: {t['amber_soft']};
        border-left: 3px solid {t['amber']};
        padding: 0.7rem 1rem;
        border-radius: 0 14px 14px 0;
        margin-top: 0.6rem;
        font-size: 0.9rem;
        color: {t['text']};
    }}
    .callout-accent {{
        background: {t['accent_soft']};
        border-left: 3px solid {t['accent']};
        padding: 0.7rem 1rem;
        border-radius: 0 14px 14px 0;
        margin-top: 0.6rem;
        font-size: 0.9rem;
        color: {t['text']};
    }}

    .subtle-sep {{
        height: 1px;
        background: linear-gradient(90deg, transparent, {t['border']}, transparent);
        margin: 0.45rem 0 0.85rem 0;
    }}

    @media (max-width: 768px) {{
        .block-container {{ padding: 0.8rem 0.75rem 3.2rem 0.75rem !important; }}
        [data-testid="stVerticalBlockBorderWrapper"] {{ padding: 0.95rem !important; border-radius: 20px !important; }}
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# Mount zero-lag GPU cursor aura & visible constellation canvas
inject_interactive_atmosphere(t, enable_constellation=use_constellation, enable_cursor=st.session_state.cursor_aura)


# =========================================================
# 9. ORBITAL TOP BAR + CIRCULAR MASTERY RING + PILL DOCK
# =========================================================
mod: StudyModule | None = st.session_state.module

stages = [
    ("Module Forged", mod is not None),
    ("Atlas Explored", st.session_state.atlas_visited),
    ("Arena Assessed", st.session_state.exam_submitted),
    ("Feynman Defended", st.session_state.feynman_eval is not None),
]
mastery_pct = int((sum(done for _, done in stages) / len(stages)) * 100)

nav_brand, nav_ring, nav_focus, nav_theme = st.columns([2.55, 1.35, 1.05, 1.35], vertical_alignment="center")

with nav_brand:
    active_topic_hint = f" · {mod.title[:26]}" if mod else ""
    st.markdown(
        f"<div class='brand-mark'><span class='diamond'>◈</span> JADU <span class='os'>OS</span></div>"
        f"<div class='brand-meta'>{html.escape(level_key)} · {html.escape(subject_label)}{html.escape(active_topic_hint)}</div>",
        unsafe_allow_html=True,
    )

with nav_ring:
    ring_svg = svg_circular_ring(mastery_pct, t["accent"], t["accent_2"], t["border"], size=36, stroke=3.2)
    r_c1, r_c2 = st.columns([0.52, 1.18], vertical_alignment="center")
    with r_c1:
        st.markdown(f"<div style='display:flex;justify-content:flex-end;'>{ring_svg}</div>", unsafe_allow_html=True)
    with r_c2:
        with st.popover(f"{mastery_pct}% Mastery", use_container_width=True):
            st.markdown("##### Session Mastery")
            st.progress(mastery_pct / 100)
            for lbl, done in stages:
                st.markdown(f"{'●' if done else '○'} {lbl}")
            st.caption("Open the left sidebar (`>>`) to configure your academic profile, AI model, or Save/Load Vault.")

with nav_focus:
    with st.popover("Focus · 25:00", icon=":material/timer:", use_container_width=True):
        render_pomodoro_widget(t)

with nav_theme:
    with st.popover(f"Theme · {st.session_state.theme_name.split()[0]}", icon=":material/palette:", use_container_width=True):
        st.markdown("##### Studio Theme")
        for t_name in THEMES:
            prefix = "● " if t_name == st.session_state.theme_name else "○ "
            if st.button(f"{prefix}{t_name}", key=f"theme_pick_{t_name}", use_container_width=True):
                st.session_state.theme_name = t_name
                st.rerun()

        st.divider()
        st.markdown("##### Interactive Backdrop")
        bg_choice = st.selectbox(
            "Backdrop Style",
            ["Neural Constellation + Photo", "Neural Constellation Only", "Atmospheric Photo Only", "Minimal Gradient"],
            index=["Neural Constellation + Photo", "Neural Constellation Only", "Atmospheric Photo Only", "Minimal Gradient"].index(st.session_state.backdrop_mode),
            label_visibility="collapsed",
        )
        if bg_choice != st.session_state.backdrop_mode:
            st.session_state.backdrop_mode = bg_choice
            st.rerun()

        aura_on = st.toggle("Interactive Cursor Aura", value=st.session_state.cursor_aura)
        if aura_on != st.session_state.cursor_aura:
            st.session_state.cursor_aura = aura_on
            st.rerun()

        custom_url = st.text_input(
            "Custom Background Image URL",
            value=st.session_state.custom_bg_url,
            placeholder="Optional https://... image URL",
        )
        if custom_url != st.session_state.custom_bg_url:
            st.session_state.custom_bg_url = custom_url
            st.rerun()

st.markdown("<div class='subtle-sep'></div>", unsafe_allow_html=True)

# Floating Pill Workspace Dock
if hasattr(st, "segmented_control"):
    picked_ws = st.segmented_control(
        "Workspace",
        options=WORKSPACES,
        format_func=lambda w: WORKSPACE_META[w],
        key="workspace_nav",
        label_visibility="collapsed",
    )
    active_ws = picked_ws if picked_ws else st.session_state.workspace
    st.session_state.workspace = active_ws
else:
    active_ws = st.radio(
        "Workspace",
        options=WORKSPACES,
        format_func=lambda w: WORKSPACE_META[w],
        key="workspace_nav",
        horizontal=True,
        label_visibility="collapsed",
    )
    st.session_state.workspace = active_ws


# =========================================================
# WORKSPACE 1: FORGE (ORBITAL UNIFIED COMPOSER)
# =========================================================
if st.session_state.workspace == "Forge":
    st.markdown(
        """
        <div class="forge-hero">
          <h1 class="forge-title">What are we mastering today?</h1>
          <div class="forge-sub">Drop a paper, lecture notes, voice brief, or topic — JADU builds your interactive Atlas,<br/>3D Recall deck, Feynman defense, and timed exam.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, center_col, _ = st.columns([0.55, 4.5, 0.55])
    with center_col:
        with st.container(border=True):
            mode_c1, mode_c2 = st.columns([2.35, 1.05], vertical_alignment="center")
            with mode_c1:
                input_mode = st.radio(
                    "Mode",
                    ["Notes / Paper Text", "Topic Name Only"],
                    horizontal=True,
                    label_visibility="collapsed",
                )
            with mode_c2:
                use_web = st.toggle(":material/public: Web Grounding", value=False)

            if input_mode == "Topic Name Only":
                topic_name = st.text_input(
                    "Topic or Research Question",
                    placeholder="e.g., Transformer Self-Attention, Black-Scholes PDE, CRISPR-Cas9, Judicial Review",
                    label_visibility="collapsed",
                )
                extra_focus = st.text_input(
                    "Optional focus areas",
                    placeholder="Optional: emphasize proofs, boundary conditions, clinical differentials, or key cases...",
                    label_visibility="collapsed",
                )
                raw_text_input = f"Topic: {topic_name}\nFocus: {extra_focus}" if topic_name.strip() else ""
            else:
                raw_text_input = st.text_area(
                    "Source Text",
                    value=st.session_state.source_text,
                    height=155,
                    label_visibility="collapsed",
                    placeholder="Paste lecture notes, a research abstract, textbook chapter, statute, or derivation here...",
                )

            prev_files = st.session_state.get("forge_uploader") or []
            prev_voice = st.session_state.get("forge_voice")
            file_lbl = f"Files ({len(prev_files)})" if prev_files else "Attach PDF / Image"
            voice_lbl = "Voice Ready" if prev_voice is not None else "Voice Brief"

            tb1, tb2, tb3 = st.columns([1.25, 1.05, 1.65], vertical_alignment="center")
            with tb1:
                with st.popover(file_lbl, icon=":material/attach_file:", use_container_width=True):
                    st.caption("Upload research papers (PDF), slides, or handwritten notes.")
                    uploaded = st.file_uploader(
                        "Academic Files",
                        type=["pdf", "png", "jpg", "jpeg", "webp"],
                        accept_multiple_files=True,
                        key="forge_uploader",
                        label_visibility="collapsed",
                    )
            with tb2:
                with st.popover(voice_lbl, icon=":material/mic:", use_container_width=True):
                    if hasattr(st, "audio_input"):
                        st.caption("Record a spoken summary or research brief.")
                        voice_note = st.audio_input("Voice Brief", key="forge_voice", label_visibility="collapsed")
                    else:
                        voice_note = None
                        st.caption("Requires Streamlit >= 1.40")
            with tb3:
                forge_clicked = st.button("Forge Study Module", icon=":material/bolt:", type="primary", use_container_width=True)

        # Compact Pill Sample Bar
        st.markdown(
            f"<div style='text-align:center;font-size:0.78rem;color:{t['muted']};margin:0.85rem 0 0.5rem 0;'>Try a higher-ed sample</div>",
            unsafe_allow_html=True,
        )
        p_cols = st.columns(len(DOMAIN_PRESETS))
        for col, (p_label, p_data) in zip(p_cols, DOMAIN_PRESETS.items()):
            with col:
                if st.button(p_label, icon=p_data["icon"], key=f"preset_{p_label}", use_container_width=True):
                    st.session_state.academic_level = p_data["level"]
                    st.session_state.discipline = p_data["discipline"]
                    st.session_state.course_focus = p_data["course"]
                    st.session_state.source_text = p_data["text"]
                    st.toast(f"Loaded {p_label}")
                    st.rerun()

        if forge_clicked:
            if not api_key:
                st.error("API key missing. Add `GEMINI_KEY` in Streamlit Secrets or open the left sidebar (`>>`) under **Gemini AI Engine**.")
            elif not raw_text_input.strip() and not uploaded and not voice_note:
                st.warning("Enter a topic, paste notes, attach a PDF/image, or record a voice brief first.")
            else:
                with st.status("Forging Knowledge Atlas, 3D Recall Deck & Exam Arena...", expanded=True) as status:
                    try:
                        client = get_client(api_key)
                        parts = []
                        stored_files = []

                        if uploaded:
                            st.write(f"Reading {len(uploaded)} attached file(s)...")
                            for f in uploaded:
                                raw = f.getvalue()
                                mime = f.type or "application/octet-stream"
                                stored_files.append((raw, mime, f.name))
                                parts.append(types.Part.from_bytes(data=raw, mime_type=mime))

                        if voice_note is not None:
                            st.write("Transcribing & analyzing voice brief...")
                            v_bytes = voice_note.getvalue()
                            stored_files.append((v_bytes, "audio/wav", "voice_brief.wav"))
                            parts.append(types.Part.from_bytes(data=v_bytes, mime_type="audio/wav"))

                        web_notes = ""
                        if use_web and raw_text_input.strip():
                            st.write("Running Google Search grounding...")
                            try:
                                g_resp = client.models.generate_content(
                                    model=model_id,
                                    contents=f"Summarize verified core principles, key references, and current developments at {academic_level} level in {subject_label} for: {raw_text_input[:500]}",
                                    config=types.GenerateContentConfig(
                                        tools=[types.Tool(google_search=types.GoogleSearch())]
                                    ),
                                )
                                web_notes = g_resp.text or ""
                            except Exception:
                                web_notes = ""

                        forge_prompt = f"""
You are a distinguished university professor and domain specialist in {subject_label}.
Calibrate all depth, terminology, mathematical rigor, and analytical nuance strictly for:
- Academic Level: {academic_level}
- Primary Goal: {assessment_goal}

Analyze all provided inputs (text, attached PDFs/images, voice brief, and web context) and generate a complete StudyModule JSON.

Strict guidelines:
1. prerequisites: 3-5 foundational concepts assumed at the {academic_level} level.
2. mind_nodes (6-9 nodes) & mind_edges (6-12 edges): Map logical dependencies from core foundations -> principles/theorems -> applications -> pitfalls. Use IDs N1..N9 and categories core/principle/concept/pitfall.
3. visual_chart: Build ONE genuinely informative chart for this topic:
   - If quantitative/STEM, use chart_type='line' with 14-20 accurate numeric (x_values as numeric strings, y_values as floats) points showing a key relationship or curve.
   - If qualitative/clinical/legal/historical/business, use chart_type='bar' with 5-8 meaningful comparative categories and numeric values.
4. core_principles: Extract key formulas, theorems, statutes, algorithms, or analytical frameworks. Provide pure LaTeX (without outer $ or $$) when mathematical, or '' when non-mathematical. Always state exact scope/assumptions/limits.
5. concepts: 4-6 high-depth conceptual breakdowns with real-world/research connections and critical pitfalls.
6. flashcards: 6-8 sharp active-recall flashcards testing definitions, proofs, edge cases, and intuition.
7. exam_questions: Exactly {q_count} original MCQs calibrated to {academic_level} & {assessment_goal}, mixing Foundational, Intermediate, and Advanced difficulty, with 4 distinct options and valid correct_index (0-3).

LEARNER INPUT:
{raw_text_input if raw_text_input.strip() else "(Analyze attached files/audio)"}

VERIFIED WEB CONTEXT:
{web_notes[:2000]}
"""
                        parts.append(forge_prompt)

                        st.write(f"Synthesizing module with `{model_id}` ({thinking_depth})...")
                        cfg = {
                            "response_mime_type": "application/json",
                            "response_schema": StudyModule,
                        }
                        t_cfg = make_thinking_config(model_id, thinking_depth)
                        if t_cfg is not None:
                            cfg["thinking_config"] = t_cfg

                        resp = client.models.generate_content(
                            model=model_id,
                            contents=parts,
                            config=types.GenerateContentConfig(**cfg),
                        )
                        new_mod = resp.parsed if resp.parsed is not None else StudyModule.model_validate_json(resp.text)

                        st.session_state.module = new_mod
                        st.session_state.source_files = stored_files
                        st.session_state.source_text = raw_text_input
                        st.session_state.web_context = web_notes
                        st.session_state.exam_answers = {}
                        st.session_state.exam_submitted = False
                        st.session_state.feynman_eval = None
                        st.session_state.podcast_script = ""
                        st.session_state.podcast_audio = None
                        st.session_state.tutor_messages = []
                        st.session_state.atlas_visited = True
                        st.session_state._pending_workspace = "Atlas"

                        status.update(label="Module forged!", state="complete", expanded=False)
                        st.toast("Study Module ready!")
                        st.rerun()
                    except Exception as e:
                        status.update(label="Forge failed", state="error", expanded=True)
                        st.error(f"Error: {e}")


# =========================================================
# WORKSPACE 2: KNOWLEDGE ATLAS
# =========================================================
elif st.session_state.workspace == "Atlas":
    if not mod:
        render_empty_state("Knowledge Atlas", "Forge a topic or upload material to generate its concept graph, interactive chart, and principle matrix.")
    else:
        st.session_state.atlas_visited = True
        top_l, top_r1, top_r2 = st.columns([2.8, 0.95, 0.9], vertical_alignment="center")
        with top_l:
            st.markdown(f"## {mod.title}")
            st.caption(mod.executive_brief)
        safe_fname = "".join(c if c.isalnum() else "_" for c in subject_label.lower())[:24]
        with top_r1:
            st.download_button(
                "Print Sheet",
                icon=":material/print:",
                data=build_printable_html(mod, academic_level, subject_label, assessment_goal),
                file_name=f"jadu_{safe_fname}_sheet.html",
                mime="text/html",
                use_container_width=True,
            )
        with top_r2:
            st.download_button(
                "Notes .md",
                icon=":material/download:",
                data=build_markdown_export(mod, academic_level, subject_label, assessment_goal),
                file_name=f"jadu_{safe_fname}_notes.md",
                mime="text/markdown",
                use_container_width=True,
            )

        if mod.prerequisites:
            pills = "".join(f"<span class='os-chip'>{html.escape(p)}</span>" for p in mod.prerequisites)
            st.markdown(
                f"<div class='prereq-bar'><span style='font-size:0.74rem;color:{t['muted']};text-transform:uppercase;letter-spacing:0.06em;'>Prerequisites</span> {pills}</div>",
                unsafe_allow_html=True,
            )

        k1, k2, k3, k4 = st.columns(4)
        for col, val, lbl in [
            (k1, f"{mod.estimated_read_mins}m", "Read Time"),
            (k2, len(mod.core_principles), "Principles"),
            (k3, len(mod.flashcards), "Recall Cards"),
            (k4, len(mod.exam_questions), "Arena Qs"),
        ]:
            with col:
                st.markdown(f"<div class='kpi-card'><div class='kpi-val'>{val}</div><div class='kpi-lbl'>{lbl}</div></div>", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        v_col1, v_col2 = st.columns([1.15, 1], gap="large")

        with v_col1:
            with st.container(border=True):
                st.markdown("#### Concept Dependency Map")
                st.caption("Accent = Core · Amber = Principle · Red = Pitfall")
                try:
                    st.graphviz_chart(build_graphviz_dot(mod, t), use_container_width=True)
                except Exception:
                    for edge in mod.mind_edges:
                        st.markdown(f"- `{edge.source}` — *{edge.relation}* → `{edge.target}`")

        with v_col2:
            with st.container(border=True):
                vc = mod.visual_chart
                st.markdown(f"#### {vc.title}")
                render_visual_chart(vc, t)
                st.markdown(f"<div class='callout-accent'><b>Insight:</b> {vc.highlight_note}</div>", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        search_q = st.text_input("Filter Atlas", placeholder="Search formulas, theorems, or concepts...", label_visibility="collapsed")
        q_low = search_q.strip().lower()

        filtered_principles = [
            p for p in mod.core_principles
            if not q_low or q_low in (p.name + p.core_statement + p.scope_and_limits + p.latex).lower()
        ]
        filtered_concepts = [
            c for c in mod.concepts
            if not q_low or q_low in (c.heading + c.summary + c.real_world_or_research_link + c.critical_pitfall).lower()
        ]

        st.markdown(f"### Core Formulas, Theorems & Frameworks ({len(filtered_principles)})")
        if not filtered_principles:
            st.caption("No principles matched your filter.")
        for i in range(0, len(filtered_principles), 2):
            row = st.columns(2, gap="medium")
            for col, pr in zip(row, filtered_principles[i:i + 2]):
                with col:
                    with st.container(border=True):
                        st.markdown(f"**{pr.name}**")
                        if pr.latex and pr.latex.strip():
                            st.latex(clean_latex(pr.latex))
                            with st.expander("Copy LaTeX"):
                                st.code(clean_latex(pr.latex), language="latex")
                        st.markdown(pr.core_statement)
                        st.markdown(f"<div class='callout-amber'><b>Scope & Limits:</b> {pr.scope_and_limits}</div>", unsafe_allow_html=True)

        st.markdown(f"### Conceptual Architecture ({len(filtered_concepts)})")
        if not filtered_concepts:
            st.caption("No concepts matched your filter.")
        for idx, cp in enumerate(filtered_concepts, 1):
            with st.container(border=True):
                st.markdown(f"#### {idx}. {cp.heading}")
                st.markdown(cp.summary)
                st.markdown(f"<div class='callout-accent'><b>Application & Research:</b> {cp.real_world_or_research_link}</div>", unsafe_allow_html=True)
                st.markdown(f"<div class='callout-amber'><b>Critical Pitfall:</b> {cp.critical_pitfall}</div>", unsafe_allow_html=True)


# =========================================================
# WORKSPACE 3: 3D ACTIVE-RECALL FLASHCARD DECK
# =========================================================
elif st.session_state.workspace == "Recall":
    if not mod or not mod.flashcards:
        render_empty_state("3D Active-Recall Deck", "Forge a study module first to generate an interactive 3D flashcard deck with spaced confidence ratings.")
    else:
        st.markdown(f"### 3D Active-Recall · {mod.title}")
        st.caption("Click the card or press `Space` to flip, `←`/`→` to navigate, and `1`/`2`/`3` to rate mastery.")
        render_3d_flashcard_deck(mod.flashcards, t)

        with st.expander("Quick-Scan Full Card List"):
            for idx, fc in enumerate(mod.flashcards, 1):
                st.markdown(f"**{idx}. [{fc.tag}]** {fc.front}  \n↳ *{fc.back}*")


# =========================================================
# WORKSPACE 4: FEYNMAN DEFENSE LAB
# =========================================================
elif st.session_state.workspace == "Feynman":
    st.markdown("### Feynman Defense Lab")
    st.caption(f"Teach a concept back in your own words (text or voice). Jadu evaluates rigor at the **{level_key}** standard.")

    concept_options = [c.heading for c in mod.concepts] if mod else ["Custom Topic"]
    if mod:
        concept_options.append("Custom Topic")

    with st.container(border=True):
        selected_concept = st.selectbox("Concept to Defend", concept_options)
        if selected_concept == "Custom Topic":
            selected_concept = st.text_input("Custom Concept", placeholder="e.g., Noether's Theorem, Bayesian Updating, Doctrine of Estoppel", label_visibility="collapsed")

        feynman_text = st.text_area(
            "Written Defense",
            height=155,
            label_visibility="collapsed",
            placeholder="Explain the core mechanism, key assumptions, equations or rules, and boundary cases in your own words...",
        )

        prev_f_audio = st.session_state.get("feynman_audio_rec")
        f_aud_lbl = "Spoken Defense Ready" if prev_f_audio is not None else "Record Spoken Defense"

        fc1, fc2 = st.columns([1.2, 2], vertical_alignment="center")
        with fc1:
            with st.popover(f_aud_lbl, icon=":material/mic:", use_container_width=True):
                if hasattr(st, "audio_input"):
                    feynman_audio = st.audio_input("Record oral defense", key="feynman_audio_rec", label_visibility="collapsed")
                else:
                    feynman_audio = None
                    st.caption("Requires Streamlit >= 1.40")
        with fc2:
            grade_btn = st.button("Evaluate My Mastery", icon=":material/science:", type="primary", use_container_width=True)

    if grade_btn:
        if not api_key:
            st.error("API key missing.")
        elif not selected_concept.strip():
            st.warning("Specify a concept first.")
        elif not feynman_text.strip() and feynman_audio is None:
            st.warning("Type an explanation or record your spoken defense first.")
        else:
            with st.spinner("Evaluating conceptual accuracy, clarity, rigor, and completeness..."):
                try:
                    client = get_client(api_key)
                    eval_parts = []
                    if feynman_audio is not None:
                        eval_parts.append(types.Part.from_bytes(data=feynman_audio.getvalue(), mime_type="audio/wav"))
                    eval_parts.append(f"""
You are a rigorous {academic_level} professor and examiner in {subject_label} evaluating a learner for {assessment_goal} using the Feynman Technique.
Target Concept: {selected_concept}
Learner's written explanation: {feynman_text if feynman_text.strip() else "(See attached spoken audio recording)"}

Grade honestly from 0 to 100 on accuracy, clarity, analytical/mathematical rigor, and completeness.
Identify strengths, exact misconceptions or logical leaps, where a strict professor or licensing board would deduct marks, and provide a crisp model explanation.
""")
                    resp = client.models.generate_content(
                        model=model_id,
                        contents=eval_parts,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=FeynmanEvaluation,
                        ),
                    )
                    st.session_state.feynman_eval = resp.parsed or FeynmanEvaluation.model_validate_json(resp.text)
                    st.toast("Feynman evaluation ready!")
                except Exception as e:
                    st.error(f"Evaluation error: {e}")

    ev: FeynmanEvaluation | None = st.session_state.feynman_eval
    if ev:
        st.markdown("<br>", unsafe_allow_html=True)
        avg_score = int((ev.accuracy_score + ev.clarity_score + ev.rigor_score + ev.completeness_score) / 4)
        r_col1, r_col2 = st.columns([1, 1.35], gap="large")
        with r_col1:
            with st.container(border=True):
                ring = svg_circular_ring(avg_score, t["accent"], t["accent_2"], t["border"], size=46, stroke=4.2)
                st.markdown(
                    f"<div style='display:flex;align-items:center;gap:12px;margin-bottom:6px;'>{ring}"
                    f"<div><div style='font-size:1.15rem;font-weight:800;'>Grade: {html.escape(ev.overall_grade)}</div>"
                    f"<div style='font-size:0.78rem;color:{t['muted']};'>Composite Rigor: {avg_score}%</div></div></div>",
                    unsafe_allow_html=True,
                )
                cats = ["Accuracy", "Clarity", "Rigor", "Completeness", "Accuracy"]
                vals = [ev.accuracy_score, ev.clarity_score, ev.rigor_score, ev.completeness_score, ev.accuracy_score]
                radar = go.Figure(go.Scatterpolar(
                    r=vals,
                    theta=cats,
                    fill="toself",
                    line=dict(color=t["accent"], width=2.5),
                    fillcolor=t["accent_soft"],
                ))
                radar.update_layout(
                    template=t["plot_template"],
                    paper_bgcolor=t["plot_bg"],
                    polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
                    height=285,
                    margin=dict(l=30, r=30, t=20, b=20),
                )
                st.plotly_chart(radar, use_container_width=True)

        with r_col2:
            with st.container(border=True):
                st.markdown("#### What You Nailed")
                for item in ev.what_you_nailed:
                    st.markdown(f"- {item}")
                st.markdown("#### Gaps & Misconceptions")
                for item in ev.gaps_and_misconceptions:
                    st.markdown(f"- {item}")
                st.markdown(f"<div class='callout-amber'><b>Examiner Deductions:</b> {ev.examiner_deductions}</div>", unsafe_allow_html=True)
                with st.expander("View Model Academic Explanation"):
                    st.markdown(ev.ideal_explanation)


# =========================================================
# WORKSPACE 5: EXAM ARENA & MISTAKE VAULT
# =========================================================
elif st.session_state.workspace == "Arena":
    if not mod:
        render_empty_state("Timed Exam Arena", "Forge a study module first to launch a rubric-scored mock assessment, analytics dashboard, and Mistake Vault.")
    else:
        s_col1, s_col2 = st.columns([1.3, 1], gap="medium", vertical_alignment="bottom")
        with s_col1:
            scheme_name = st.selectbox(
                "Scoring Rubric",
                [
                    "University / Licensing (+1 / 0)",
                    "Competitive Negative (+4 / -1)",
                    "Partial Penalty (+1 / -0.25)",
                    "Strict Penalty (+4 / -2)",
                ],
            )
            scheme_map = {
                "University / Licensing (+1 / 0)": (1.0, 0.0),
                "Competitive Negative (+4 / -1)": (4.0, -1.0),
                "Partial Penalty (+1 / -0.25)": (1.0, -0.25),
                "Strict Penalty (+4 / -2)": (4.0, -2.0),
            }
            pos_m, neg_m = scheme_map[scheme_name]
        with s_col2:
            render_exam_stopwatch(t)

        arena_tab, vault_tab = st.tabs([
            f"Live Assessment ({len(mod.exam_questions)} Qs)",
            f"Mistake Vault ({len(st.session_state.mistake_vault)})",
        ])

        with arena_tab:
            labels = ["A", "B", "C", "D"]
            for idx, q in enumerate(mod.exam_questions):
                opts = q.options[:4]
                ans = max(0, min(q.correct_index, len(opts) - 1))
                with st.container(border=True):
                    st.markdown(f"**Q{idx + 1}.** `{q.difficulty}` · *{q.subtopic}*  \n\n{q.question}")
                    pick = st.radio(
                        f"Answer Q{idx + 1}",
                        options=list(range(len(opts))),
                        format_func=lambda i, o=opts: f"{labels[i]}) {o[i]}",
                        index=st.session_state.exam_answers.get(idx, None),
                        key=f"arena_q_{idx}",
                        label_visibility="collapsed",
                        disabled=st.session_state.exam_submitted,
                    )
                    if pick is not None:
                        st.session_state.exam_answers[idx] = pick

                    if st.session_state.exam_submitted:
                        chosen = st.session_state.exam_answers.get(idx)
                        if chosen == ans:
                            st.success(f"Correct (+{pos_m:g}) — {labels[ans]}) {opts[ans]}")
                        elif chosen is None:
                            st.warning(f"Skipped (0) — Correct: {labels[ans]}) {opts[ans]}")
                        else:
                            st.error(f"Wrong ({neg_m:g}) — You chose {labels[chosen]}, Correct: {labels[ans]}) {opts[ans]}")
                        st.info(f"**Rationale:** {q.solution}")

            b1, b2 = st.columns([2, 1])
            with b1:
                if not st.session_state.exam_submitted:
                    if st.button("Submit & Grade Assessment", icon=":material/check_circle:", type="primary", use_container_width=True):
                        st.session_state.exam_submitted = True
                        existing_qs = {m["question"] for m in st.session_state.mistake_vault}
                        for idx, q in enumerate(mod.exam_questions):
                            ans = max(0, min(q.correct_index, len(q.options[:4]) - 1))
                            chosen = st.session_state.exam_answers.get(idx)
                            if chosen != ans and q.question not in existing_qs:
                                st.session_state.mistake_vault.append({
                                    "subtopic": q.subtopic,
                                    "difficulty": q.difficulty,
                                    "question": q.question,
                                    "correct_option": q.options[ans],
                                    "solution": q.solution,
                                })
                        st.toast("Assessment graded!")
                        st.rerun()
            with b2:
                if st.session_state.exam_submitted:
                    if st.button("Retake Assessment", icon=":material/refresh:", use_container_width=True):
                        st.session_state.exam_submitted = False
                        st.session_state.exam_answers = {}
                        st.rerun()

            if st.session_state.exam_submitted:
                correct = wrong = skipped = 0
                diff_stats = {"Foundational": [0, 0], "Intermediate": [0, 0], "Advanced": [0, 0]}
                for idx, q in enumerate(mod.exam_questions):
                    ans = max(0, min(q.correct_index, len(q.options[:4]) - 1))
                    chosen = st.session_state.exam_answers.get(idx)
                    d = q.difficulty if q.difficulty in diff_stats else "Intermediate"
                    diff_stats[d][1] += 1
                    if chosen is None:
                        skipped += 1
                    elif chosen == ans:
                        correct += 1
                        diff_stats[d][0] += 1
                    else:
                        wrong += 1

                total_score = correct * pos_m + wrong * neg_m
                max_score = len(mod.exam_questions) * pos_m
                acc = int((correct / max(1, correct + wrong)) * 100)
                acc_ring = svg_circular_ring(acc, t["accent"], t["accent_2"], t["border"], size=44, stroke=4.0)

                st.markdown("<br>", unsafe_allow_html=True)
                a1, a2, a3 = st.columns(3)
                a1.markdown(f"<div class='kpi-card'><div class='kpi-val'>{total_score:g} / {max_score:g}</div><div class='kpi-lbl'>Total Score</div></div>", unsafe_allow_html=True)
                a2.markdown(
                    f"<div class='kpi-card' style='display:flex;align-items:center;gap:12px;'>{acc_ring}"
                    f"<div><div class='kpi-val'>{acc}%</div><div class='kpi-lbl'>Attempt Accuracy</div></div></div>",
                    unsafe_allow_html=True,
                )
                a3.markdown(f"<div class='kpi-card'><div class='kpi-val'>{correct}✓ · {wrong}✗ · {skipped}–</div><div class='kpi-lbl'>Breakdown</div></div>", unsafe_allow_html=True)

                ch1, ch2 = st.columns(2, gap="medium")
                with ch1:
                    donut = go.Figure(go.Pie(
                        labels=["Correct", "Wrong", "Skipped"],
                        values=[correct, wrong, skipped],
                        hole=0.62,
                        marker=dict(colors=[t["accent"], t["danger"], t["muted"]]),
                    ))
                    donut.update_layout(template=t["plot_template"], paper_bgcolor=t["plot_bg"], height=255, margin=dict(t=25, b=10, l=10, r=10), title="Outcome Split")
                    st.plotly_chart(donut, use_container_width=True)
                with ch2:
                    d_labels = list(diff_stats.keys())
                    d_acc = [int((v[0] / v[1]) * 100) if v[1] > 0 else 0 for v in diff_stats.values()]
                    bar = go.Figure(go.Bar(x=d_labels, y=d_acc, marker_color=[t["accent"], t["amber"], t["danger"]]))
                    bar.update_layout(template=t["plot_template"], paper_bgcolor=t["plot_bg"], plot_bgcolor=t["plot_bg"], yaxis=dict(range=[0, 100], title="Accuracy %"), height=255, margin=dict(t=25, b=20, l=20, r=20), title="Accuracy by Complexity")
                    st.plotly_chart(bar, use_container_width=True)

        with vault_tab:
            vault = st.session_state.mistake_vault
            if not vault:
                st.success("Your Mistake Vault is empty. Missed or skipped questions are logged here automatically.")
            else:
                for i, m in enumerate(vault, 1):
                    with st.expander(f"#{i} [{m['difficulty']}] {m['subtopic']}"):
                        st.markdown(m["question"])
                        st.success(f"**Correct Answer:** {m['correct_option']}")
                        st.markdown(f"**Rationale:** {m['solution']}")

                vc1, vc2 = st.columns([2, 1])
                with vc1:
                    if st.button("Generate 3-Question Recovery Drill", icon=":material/bolt:", type="primary", use_container_width=True):
                        if not api_key:
                            st.error("API key missing.")
                        else:
                            with st.spinner("Building targeted remediation questions..."):
                                try:
                                    client = get_client(api_key)
                                    weak_topics = ", ".join(sorted({m["subtopic"] for m in vault}))
                                    resp = client.models.generate_content(
                                        model=model_id,
                                        contents=f"Create 3 fresh {academic_level} {subject_label} remediation MCQs calibrated for {assessment_goal} targeting these exact weak subtopics: {weak_topics}. Include rigorous solutions.",
                                        config=types.GenerateContentConfig(
                                            response_mime_type="application/json",
                                            response_schema=RecoveryDrill,
                                        ),
                                    )
                                    st.session_state.recovery_drill = resp.parsed or RecoveryDrill.model_validate_json(resp.text)
                                    st.session_state.recovery_answers = {}
                                    st.session_state.recovery_submitted = False
                                except Exception as e:
                                    st.error(f"Drill error: {e}")
                with vc2:
                    if st.button("Clear Vault", icon=":material/delete:", use_container_width=True):
                        st.session_state.mistake_vault = []
                        st.session_state.recovery_drill = None
                        st.rerun()

                drill: RecoveryDrill | None = st.session_state.recovery_drill
                if drill:
                    st.markdown("---")
                    st.markdown("#### Targeted Recovery Drill")
                    st.caption(drill.focus_summary)
                    labels = ["A", "B", "C", "D"]
                    for idx, q in enumerate(drill.questions):
                        opts = q.options[:4]
                        ans = max(0, min(q.correct_index, len(opts) - 1))
                        with st.container(border=True):
                            st.markdown(f"**R{idx + 1}.** *{q.subtopic}* — {q.question}")
                            pick = st.radio(
                                f"Recovery {idx}",
                                options=list(range(len(opts))),
                                format_func=lambda i, o=opts: f"{labels[i]}) {o[i]}",
                                index=st.session_state.recovery_answers.get(idx, None),
                                key=f"rec_q_{idx}",
                                label_visibility="collapsed",
                                disabled=st.session_state.recovery_submitted,
                            )
                            if pick is not None:
                                st.session_state.recovery_answers[idx] = pick
                            if st.session_state.recovery_submitted:
                                if st.session_state.recovery_answers.get(idx) == ans:
                                    st.success(f"Mastered! {labels[ans]}) {opts[ans]}")
                                else:
                                    st.error(f"Review again — Correct: {labels[ans]}) {opts[ans]}")
                                st.info(q.solution)
                    if not st.session_state.recovery_submitted:
                        if st.button("Check Recovery Drill", use_container_width=True):
                            st.session_state.recovery_submitted = True
                            st.rerun()


# =========================================================
# WORKSPACE 6: AUDIO SEMINAR STUDIO
# =========================================================
elif st.session_state.workspace == "Audio":
    if not mod:
        render_empty_state("Audio Seminar Studio", "Forge a study module first to generate spoken audio briefings powered by Gemini 3.8 TTS.")
    else:
        st.markdown(f"### Audio Seminar · {mod.title}")
        st.caption("Convert your module into a spoken briefing powered by Gemini 3.8 Flash-Lite TTS.")

        with st.container(border=True):
            c1, c2, c3 = st.columns(3)
            with c1:
                aud_lang = st.selectbox(
                    "Language / Register",
                    ["English", "Academic Seminar English", "Hinglish", "Hindi", "Spanish", "French", "German"],
                )
            with c2:
                aud_format = st.selectbox(
                    "Episode Format",
                    ["90s Executive Briefing", "Deep-Dive Seminar Explainer", "Key Frameworks & Pitfall Review"],
                )
            with c3:
                aud_voice = st.selectbox("Narrator Voice", ["Kore", "Puck", "Fenrir", "Aoede", "Charon"])

            gen_audio_btn = st.button("Generate Script & Synthesize Voice", icon=":material/graphic_eq:", type="primary", use_container_width=True)

        if gen_audio_btn:
            if not api_key:
                st.error("API key missing.")
            else:
                with st.status("Producing audio briefing...", expanded=True) as status:
                    try:
                        client = get_client(api_key)
                        st.write("Drafting spoken seminar script...")
                        script_prompt = f"""
Write a crisp, engaging spoken audio script (~150 to 200 words) for a {academic_level} learner in {subject_label} preparing for {assessment_goal}.
Topic: {mod.title}
Overview: {mod.executive_brief}
Key Concepts & Pitfalls: {"; ".join(c.heading + ": " + c.critical_pitfall for c in mod.concepts)}

Format: {aud_format}
Language / Register: {aud_lang}

Rules:
- Output ONLY the exact words to be spoken aloud. No markdown symbols, no stage directions, no bullet symbols, no LaTeX backslashes.
- Verbalize equations or technical notation naturally in spoken prose.
"""
                        s_resp = client.models.generate_content(model=model_id, contents=script_prompt)
                        script_text = (s_resp.text or "").strip()
                        st.session_state.podcast_script = script_text
                        st.session_state.podcast_audio = None

                        st.write(f"Synthesizing studio audio with `gemini-3.8-flash-lite-tts` ({aud_voice})...")
                        try:
                            wav_data = synthesize_gemini_tts(
                                api_key=api_key,
                                transcript=script_text,
                                voice_name=aud_voice,
                                style_note=f"articulate, engaging {academic_level} lecturer explaining clearly and smoothly",
                            )
                            st.session_state.podcast_audio = wav_data
                            status.update(label="Studio audio ready!", state="complete", expanded=False)
                        except Exception as tts_err:
                            status.update(label="Script ready (browser read-aloud active)", state="complete", expanded=False)
                            st.warning(f"Gemini TTS note: {tts_err}. Use the Instant Browser Read-Aloud player below.")
                    except Exception as e:
                        status.update(label="Audio generation failed", state="error", expanded=True)
                        st.error(f"Error: {e}")

        if st.session_state.podcast_script:
            st.markdown("<br>", unsafe_allow_html=True)
            with st.container(border=True):
                st.markdown("#### Episode Player")
                if st.session_state.podcast_audio:
                    st.audio(st.session_state.podcast_audio, format="audio/wav")
                    st.download_button(
                        "Download Audio (.wav)",
                        icon=":material/download:",
                        data=st.session_state.podcast_audio,
                        file_name="jadu_audio_briefing.wav",
                        mime="audio/wav",
                    )
                render_browser_tts_button(st.session_state.podcast_script, t)
                with st.expander("Read Transcript"):
                    st.write(st.session_state.podcast_script)


# =========================================================
# WORKSPACE 7: SOCRATIC & RESEARCH LAB
# =========================================================
elif st.session_state.workspace == "Lab":
    st.markdown("### Socratic & Research Lab")

    tc1, tc2 = st.columns([2.25, 0.6], vertical_alignment="center")
    with tc1:
        tutor_mode = st.radio(
            "Interaction Mode",
            ["Socratic Coach", "Rigorous Proof / Derivation", "Research Critic"],
            horizontal=True,
            label_visibility="collapsed",
        )
    with tc2:
        if st.button("Clear Chat", icon=":material/delete:", use_container_width=True):
            st.session_state.tutor_messages = []
            st.rerun()

    for m in st.session_state.tutor_messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    quick_prompts = [
        ("First Principles", "Walk me through the core principle of this topic from first principles, highlighting every hidden assumption."),
        ("Counterexample", "Give me a sharp edge case or counterexample where standard intuition for this topic breaks down."),
        ("Seminar Debate", "Present two competing scholarly or practical perspectives on this topic and challenge me to defend one."),
        ("Mental Model", "Compress the core principles and pitfalls of this topic into a crisp, memorable mental model or checklist."),
    ]
    chip_cols = st.columns(len(quick_prompts))
    triggered_chip_text = None
    for col, (c_lbl, c_prompt) in zip(chip_cols, quick_prompts):
        with col:
            if st.button(c_lbl, key=f"lab_chip_{c_lbl}", use_container_width=True):
                triggered_chip_text = c_prompt

    with st.container(border=True):
        doubt_text = st.text_area(
            "Ask a question or propose a hypothesis",
            height=95,
            label_visibility="collapsed",
            placeholder="Ask for a formal proof, clinical differential, legal comparison, code analysis, or stress-test a thesis claim...",
        )

        prev_l_img = st.session_state.get("lab_img")
        prev_l_voice = st.session_state.get("lab_voice")
        l_img_lbl = "Image Attached" if prev_l_img is not None else "Attach Image"
        l_voice_lbl = "Voice Ready" if prev_l_voice is not None else "Ask by Voice"

        lc1, lc2, lc3 = st.columns([1.15, 1.15, 1.7], vertical_alignment="center")
        with lc1:
            with st.popover(l_img_lbl, icon=":material/image:", use_container_width=True):
                doubt_img = st.file_uploader("Upload diagram / problem", type=["png", "jpg", "jpeg", "webp"], key="lab_img", label_visibility="collapsed")
        with lc2:
            with st.popover(l_voice_lbl, icon=":material/mic:", use_container_width=True):
                doubt_voice = st.audio_input("Ask by voice", key="lab_voice", label_visibility="collapsed") if hasattr(st, "audio_input") else None
        with lc3:
            send_doubt = st.button("Send to Lab", icon=":material/send:", type="primary", use_container_width=True)

    active_query = triggered_chip_text if triggered_chip_text else (doubt_text.strip() if send_doubt else "")
    has_media = send_doubt and (doubt_img is not None or doubt_voice is not None)

    if triggered_chip_text or send_doubt:
        if not api_key:
            st.error("API key missing.")
        elif not active_query and not has_media:
            st.warning("Type a question, click a quick chip, attach an image, or record a voice message.")
        else:
            user_label = active_query if active_query else "[Sent Multimodal Image / Voice Inquiry]"
            st.session_state.tutor_messages.append({"role": "user", "content": user_label})
            with st.chat_message("user"):
                st.markdown(user_label)

            with st.chat_message("assistant"):
                try:
                    client = get_client(api_key)
                    c_parts = []
                    if has_media and doubt_img is not None:
                        c_parts.append(types.Part.from_bytes(data=doubt_img.getvalue(), mime_type=doubt_img.type or "image/png"))
                    if has_media and doubt_voice is not None:
                        c_parts.append(types.Part.from_bytes(data=doubt_voice.getvalue(), mime_type="audio/wav"))

                    ctx_summary = f"Active Module: {mod.title} — {mod.executive_brief}" if mod else "No active module."
                    recent_hist = "\n".join(
                        f"{x['role'].upper()}: {x['content']}" for x in st.session_state.tutor_messages[-6:]
                    )
                    if tutor_mode == "Socratic Coach":
                        style_rule = (
                            "Act as a Socratic Coach: DO NOT give the final solution immediately. "
                            "Offer 1-2 targeted hints, pinpoint the governing principle, and ask a sharp next-step question unless the learner explicitly requests the full answer."
                        )
                    elif tutor_mode == "Research Critic":
                        style_rule = (
                            "Act as a rigorous peer reviewer / doctoral advisor: challenge hidden assumptions, identify edge cases, "
                            "point out counterexamples or methodological weaknesses, and suggest deeper extensions."
                        )
                    else:
                        style_rule = (
                            "Provide a clean, rigorous, step-by-step derivation, proof, or structured analysis calibrated to the learner's academic level, "
                            "using proper LaTeX ($...$ and $$...$$) where quantitative."
                        )

                    c_parts.append(f"""
You are JADU OS, an elite {academic_level} professor and research mentor in {subject_label} ({assessment_goal}).
{style_rule}

CONTEXT:
{ctx_summary}
Source Excerpt: {st.session_state.source_text[:2500]}

CONVERSATION:
{recent_hist}

Respond directly and rigorously to the learner's latest input (including any attached image or audio).
""")

                    def stream_tutor():
                        cfg = {}
                        t_cfg = make_thinking_config(model_id, "LOW")
                        if t_cfg is not None:
                            cfg["thinking_config"] = t_cfg
                        stream = client.models.generate_content_stream(
                            model=model_id,
                            contents=c_parts,
                            config=types.GenerateContentConfig(**cfg) if cfg else None,
                        )
                        for chunk in stream:
                            if chunk.text:
                                yield chunk.text

                    answer = st.write_stream(stream_tutor())
                    st.session_state.tutor_messages.append({"role": "assistant", "content": answer})
                except Exception as e:
                    st.error(f"Lab error: {e}")
