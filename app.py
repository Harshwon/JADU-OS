import base64
import csv
import html
import io
import json
import os
import re
import time
import wave
from typing import TypeVar

import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

st.set_page_config(
    page_title="JADU OS • Universal Learning Studio",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

T = TypeVar("T", bound=BaseModel)


# =========================================================
# 1. STRUCTURED SCHEMAS (PYDANTIC)
# =========================================================
class MindNode(BaseModel):
    id: str = Field(description="Short alphanumeric ID like N1, N2.")
    label: str = Field(description="Concise node title (2-5 words).")
    category: str = Field(description="One of: core, principle, concept, pitfall")


class MindEdge(BaseModel):
    source: str
    target: str
    relation: str = Field(description="Short 1-3 word relationship label.")


class VisualChart(BaseModel):
    chart_type: str = Field(description="'line' for continuous curves, or 'bar' for comparative data.")
    title: str
    x_label: str
    y_label: str
    x_values: list[str]
    y_values: list[float]
    highlight_note: str


class CorePrinciple(BaseModel):
    name: str
    latex: str = Field(description="Pure LaTeX without outer $ or $$ if mathematical; '' if non-mathematical.")
    core_statement: str
    scope_and_limits: str


class DeepConcept(BaseModel):
    heading: str
    summary: str
    real_world_or_research_link: str
    critical_pitfall: str


class FlashcardItem(BaseModel):
    front: str
    back: str
    tag: str


class ExamQuestion(BaseModel):
    question: str
    options: list[str] = Field(description="Exactly 4 options without A/B/C/D prefixes.")
    correct_index: int = Field(description="0, 1, 2, or 3.")
    difficulty: str = Field(description="One of: Foundational, Intermediate, Advanced")
    subtopic: str
    solution: str


class StudyModule(BaseModel):
    title: str
    executive_brief: str
    estimated_read_mins: int
    prerequisites: list[str]
    mind_nodes: list[MindNode]
    mind_edges: list[MindEdge]
    visual_chart: VisualChart
    core_principles: list[CorePrinciple]
    concepts: list[DeepConcept]
    flashcards: list[FlashcardItem]
    exam_questions: list[ExamQuestion]


class FeynmanEvaluation(BaseModel):
    accuracy_score: int
    clarity_score: int
    rigor_score: int
    completeness_score: int
    overall_grade: str
    what_you_nailed: list[str]
    gaps_and_misconceptions: list[str]
    examiner_deductions: str
    ideal_explanation: str


class RecoveryDrill(BaseModel):
    focus_summary: str
    questions: list[ExamQuestion]


class ExamSetBatch(BaseModel):
    set_focus: str = Field(description="Short note summarizing the fresh angles tested in this test set.")
    questions: list[ExamQuestion]


class FlashcardBatch(BaseModel):
    flashcards: list[FlashcardItem]


class ConceptBatch(BaseModel):
    concepts: list[DeepConcept]


class DefenseChallenge(BaseModel):
    prompt_title: str = Field(description="Short 4-8 word title for this oral/written defense challenge.")
    scenario_prompt: str = Field(description="A concrete, unseen academic scenario, paradox, or derivation prompt to defend.")


# =========================================================
# 2. FREE-TIER MODELS, 5 THEMES & PROFILE MAPS
# =========================================================
FREE_TIER_MODELS = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-4-hydrogen"]
MODEL_SELECTOR_OPTIONS = ["Auto (Smart Free Tier)"] + FREE_TIER_MODELS

BACKDROP_PHOTOS = {
    "Midnight Aurora": "https://images.unsplash.com/photo-1534796636912-3b95b3ab5986?auto=format&fit=crop&w=1920&q=80",
    "Obsidian Emerald": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?auto=format&fit=crop&w=1920&q=80",
    "Solarized Espresso": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1920&q=80",
    "Ivory Monograph": "https://images.unsplash.com/photo-1557683316-973673baf926?auto=format&fit=crop&w=1920&q=80",
    "Nordic Frost": "https://images.unsplash.com/photo-1579546929518-9e396f3cc809?auto=format&fit=crop&w=1920&q=80",
}

THEMES = {
    "Midnight Aurora": {
        "mode": "dark", "bg_base": "#060914",
        "bg_overlay": "radial-gradient(ellipse 68% 48% at 50% 5%, rgba(34,211,238,0.17), transparent 62%), radial-gradient(ellipse 52% 45% at 88% 18%, rgba(99,102,241,0.24), transparent 60%), linear-gradient(180deg, rgba(6,9,20,0.82) 0%, rgba(9,14,30,0.90) 100%)",
        "surface": "rgba(16,24,46,0.70)", "surface_solid": "#0E162B", "surface_alt": "rgba(24,35,65,0.74)", "surface_alt_solid": "#172240",
        "pill_bg": "rgba(255,255,255,0.06)", "btn_bg": "linear-gradient(180deg, rgba(34,48,88,0.78) 0%, rgba(16,24,46,0.88) 100%)",
        "btn_hover": "linear-gradient(180deg, rgba(44,66,118,0.90) 0%, rgba(22,34,64,0.94) 100%)",
        "border": "rgba(148,163,184,0.22)", "border_hover": "rgba(34,211,238,0.68)", "text": "#F1F5F9", "muted": "#94A3B8",
        "accent": "#22D3EE", "accent_2": "#818CF8", "accent_rgb": "34,211,238", "accent2_rgb": "129,140,248",
        "accent_soft": "rgba(34,211,238,0.16)", "amber": "#F472B6", "amber_soft": "rgba(244,114,182,0.13)", "danger": "#FB7185",
        "plot_template": "plotly_dark", "plot_bg": "rgba(15,22,42,0)", "dot_bg": "#0E162B", "dot_font": "#F1F5F9", "dot_edge": "#64748B", "blur": "14px",
    },
    "Obsidian Emerald": {
        "mode": "dark", "bg_base": "#070A0D",
        "bg_overlay": "radial-gradient(ellipse 68% 45% at 50% 4%, rgba(16,185,129,0.18), transparent 62%), linear-gradient(180deg, rgba(7,10,13,0.85) 0%, rgba(10,15,19,0.92) 100%)",
        "surface": "rgba(17,22,28,0.78)", "surface_solid": "#11161C", "surface_alt": "rgba(25,32,40,0.82)", "surface_alt_solid": "#192028",
        "pill_bg": "rgba(255,255,255,0.055)", "btn_bg": "linear-gradient(180deg, rgba(32,42,52,0.84) 0%, rgba(18,24,30,0.90) 100%)",
        "btn_hover": "linear-gradient(180deg, rgba(40,54,66,0.92) 0%, rgba(22,32,40,0.95) 100%)",
        "border": "rgba(255,255,255,0.13)", "border_hover": "rgba(16,185,129,0.65)", "text": "#F3F5F8", "muted": "#8F98A8",
        "accent": "#10B981", "accent_2": "#2DD4BF", "accent_rgb": "16,185,129", "accent2_rgb": "45,212,191",
        "accent_soft": "rgba(16,185,129,0.15)", "amber": "#F59E0B", "amber_soft": "rgba(245,158,11,0.13)", "danger": "#EF4444",
        "plot_template": "plotly_dark", "plot_bg": "rgba(17,22,28,0)", "dot_bg": "#11161C", "dot_font": "#F3F5F8", "dot_edge": "#64748B", "blur": "14px",
    },
    "Solarized Espresso": {
        "mode": "dark", "bg_base": "#120F0D",
        "bg_overlay": "radial-gradient(ellipse 68% 45% at 50% 5%, rgba(234,179,8,0.14), transparent 62%), linear-gradient(180deg, rgba(18,15,13,0.85) 0%, rgba(24,19,16,0.92) 100%)",
        "surface": "rgba(30,24,20,0.80)", "surface_solid": "#1E1814", "surface_alt": "rgba(42,34,28,0.84)", "surface_alt_solid": "#2A221C",
        "pill_bg": "rgba(245,239,230,0.06)", "btn_bg": "linear-gradient(180deg, rgba(54,44,36,0.86) 0%, rgba(32,26,20,0.92) 100%)",
        "btn_hover": "linear-gradient(180deg, rgba(68,56,44,0.94) 0%, rgba(42,34,26,0.95) 100%)",
        "border": "rgba(245,239,230,0.14)", "border_hover": "rgba(234,179,8,0.65)", "text": "#F5EFE6", "muted": "#A89B8C",
        "accent": "#EAB308", "accent_2": "#FB923C", "accent_rgb": "234,179,8", "accent2_rgb": "251,146,60",
        "accent_soft": "rgba(234,179,8,0.15)", "amber": "#FB923C", "amber_soft": "rgba(251,146,60,0.14)", "danger": "#F87171",
        "plot_template": "plotly_dark", "plot_bg": "rgba(30,24,20,0)", "dot_bg": "#1E1814", "dot_font": "#F5EFE6", "dot_edge": "#8A7C6E", "blur": "12px",
    },
    "Ivory Monograph": {
        "mode": "light", "bg_base": "#F6F3EC",
        "bg_overlay": "radial-gradient(ellipse 70% 45% at 50% 0%, rgba(15,118,110,0.10), transparent 62%), linear-gradient(180deg, rgba(246,243,236,0.90) 0%, rgba(241,237,228,0.94) 100%)",
        "surface": "rgba(255,255,255,0.88)", "surface_solid": "#FFFFFF", "surface_alt": "rgba(239,235,226,0.88)", "surface_alt_solid": "#EFEBE2",
        "pill_bg": "rgba(15,118,110,0.06)", "btn_bg": "linear-gradient(180deg, #FFFFFF 0%, #F4F0E8 100%)",
        "btn_hover": "linear-gradient(180deg, #FFFFFF 0%, #E8F4F2 100%)",
        "border": "rgba(23,25,30,0.14)", "border_hover": "rgba(15,118,110,0.56)", "text": "#17191E", "muted": "#5E6472",
        "accent": "#0F766E", "accent_2": "#0D9488", "accent_rgb": "15,118,110", "accent2_rgb": "13,148,136",
        "accent_soft": "rgba(15,118,110,0.11)", "amber": "#C2410C", "amber_soft": "rgba(194,65,12,0.10)", "danger": "#DC2626",
        "plot_template": "plotly_white", "plot_bg": "rgba(255,255,255,0)", "dot_bg": "#FFFFFF", "dot_font": "#17191E", "dot_edge": "#64748B", "blur": "10px",
    },
    "Nordic Frost": {
        "mode": "light", "bg_base": "#EFF4FB",
        "bg_overlay": "radial-gradient(ellipse 70% 45% at 50% 0%, rgba(37,99,235,0.11), transparent 62%), linear-gradient(180deg, rgba(239,244,251,0.90) 0%, rgba(232,240,250,0.94) 100%)",
        "surface": "rgba(255,255,255,0.86)", "surface_solid": "#FFFFFF", "surface_alt": "rgba(235,241,249,0.88)", "surface_alt_solid": "#EBF1F9",
        "pill_bg": "rgba(37,99,235,0.06)", "btn_bg": "linear-gradient(180deg, #FFFFFF 0%, #EEF4FC 100%)",
        "btn_hover": "linear-gradient(180deg, #FFFFFF 0%, #E0ECFF 100%)",
        "border": "rgba(15,23,42,0.13)", "border_hover": "rgba(37,99,235,0.56)", "text": "#0F172A", "muted": "#475569",
        "accent": "#2563EB", "accent_2": "#0284C7", "accent_rgb": "37,99,235", "accent2_rgb": "2,132,199",
        "accent_soft": "rgba(37,99,235,0.11)", "amber": "#D97706", "amber_soft": "rgba(217,119,6,0.10)", "danger": "#E11D48",
        "plot_template": "plotly_white", "plot_bg": "rgba(255,255,255,0)", "dot_bg": "#FFFFFF", "dot_font": "#0F172A", "dot_edge": "#64748B", "blur": "10px",
    },
}

LEVEL_MAP = {
    "Undergraduate": "Undergraduate (B.S. / B.Tech / B.A.)",
    "Master's / Graduate": "Master's / Graduate",
    "Doctoral / PhD": "Doctoral / Research (PhD)",
    "Medical / Law / Pro": "Medical / Law / Professional",
    "High School / Pre-Uni": "High School / Pre-University",
    "Self-Learner": "Independent / Self-Learner",
}
DISCIPLINE_OPTIONS = [
    "Physics & Engineering", "Computer Science & AI", "Math & Statistics",
    "Chemistry & Materials", "Biology & Medicine", "Economics & Finance",
    "Law & Public Policy", "Humanities & Philosophy", "History & Social Sci", "Interdisciplinary",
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
        "icon": ":material/psychology:", "level": "Master's / Graduate", "discipline": "Computer Science & AI", "course": "Deep Learning Architectures",
        "text": "Scaled Dot-Product Attention maps query Q and key-value pairs (K, V) via Attention(Q,K,V) = softmax(Q K^T / sqrt(d_k)) V. Dividing by sqrt(d_k) stabilizes gradients. Multi-Head Attention projects into h parallel subspaces. Because self-attention is permutation-equivariant with O(n^2 d) complexity, sinusoidal or rotary (RoPE) positional encodings inject token order.",
    },
    "Black-Scholes PDE": {
        "icon": ":material/trending_up:", "level": "Master's / Graduate", "discipline": "Economics & Finance", "course": "Quantitative Derivatives",
        "text": "Under geometric Brownian motion dS = mu*S*dt + sigma*S*dW, dynamic delta-hedging gives the Black-Scholes PDE: dV/dt + 0.5*sigma^2*S^2*(d^2V/dS^2) + r*S*(dV/dS) - r*V = 0. Drift mu drops out, yielding risk-neutral pricing: C = S*N(d1) - K*e^(-rT)*N(d2). Assumes constant volatility, continuous trading, and no arbitrage; real markets show a volatility smile.",
    },
    "Cardiac Physiology": {
        "icon": ":material/favorite:", "level": "Medical / Law / Pro", "discipline": "Biology & Medicine", "course": "Cardiovascular Physiology",
        "text": "Ventricular myocytes show a 5-phase action potential: Phase 0 fast Na+ influx (I_Na); Phase 1 Na+ inactivation and I_to K+ efflux; Phase 2 plateau balancing L-type Ca2+ influx against K+ efflux, extending ERP to prevent tetany; Phase 3 delayed rectifier K+ repolarization; Phase 4 resting potential near -90 mV via I_K1.",
    },
    "Judicial Review": {
        "icon": ":material/gavel:", "level": "Medical / Law / Pro", "discipline": "Law & Public Policy", "course": "Constitutional Law",
        "text": "Constitutional judicial review empowers courts to invalidate statutes or executive actions conflicting with constitutional norms (e.g., Marbury v. Madison 1803; India Arts. 13, 32, 226; German Constitutional Court). Courts apply rational basis, intermediate/strict scrutiny, or proportionality analysis, balancing constitutional supremacy against the counter-majoritarian difficulty.",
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
# 3. ESCAPING, SANITIZATION & RESILIENT GEMINI HELPERS
# =========================================================
def esc(text: str | None) -> str:
    """Safely escape any dynamic string before interpolating into raw HTML."""
    return html.escape(str(text or ""), quote=True)


def dot_esc(text: str | None) -> str:
    """Escape Graphviz DOT string literals safely."""
    return (
        str(text or "")
        .replace("\\", "\\\\")
        .replace('"', "'")
        .replace("\r", " ")
        .replace("\n", " ")
        .strip()
    )


def clean_latex(expr: str | None) -> str:
    s = (expr or "").strip()
    if s.startswith("$$") and s.endswith("$$"):
        return s[2:-2].strip()
    if s.startswith("$") and s.endswith("$"):
        return s[1:-1].strip()
    return s


def sanitize_exam_questions(questions: list[ExamQuestion]) -> list[ExamQuestion]:
    """Guarantees every MCQ has 2-4 clean options, valid index, and valid difficulty."""
    valid_diffs = {"foundational": "Foundational", "intermediate": "Intermediate", "advanced": "Advanced"}
    cleaned: list[ExamQuestion] = []
    for q in questions or []:
        opts = [str(o).strip() for o in (q.options or []) if str(o).strip()][:4]
        if len(opts) < 2:
            continue
        idx = max(0, min(int(q.correct_index), len(opts) - 1))
        diff = valid_diffs.get((q.difficulty or "").strip().lower(), "Intermediate")
        cleaned.append(
            ExamQuestion(
                question=(q.question or "Untitled question").strip(),
                options=opts,
                correct_index=idx,
                difficulty=diff,
                subtopic=(q.subtopic or "Core Concept").strip(),
                solution=(q.solution or "Review the core principle in Atlas.").strip(),
            )
        )
    return cleaned


def sanitize_module(module: StudyModule) -> StudyModule:
    module.exam_questions = sanitize_exam_questions(module.exam_questions)
    module.estimated_read_mins = max(1, int(module.estimated_read_mins or 5))
    return module


def resolve_api_key() -> str:
    for name in ("GEMINI_KEY", "GEMINI_API_KEY"):
        try:
            if name in st.secrets and st.secrets[name]:
                return st.secrets[name]
        except Exception:
            pass
    return os.getenv("GEMINI_API_KEY", "")


@st.cache_resource
def get_client(api_key: str) -> genai.Client:
    return genai.Client(api_key=api_key)


@st.cache_resource
def get_beta_client(api_key: str) -> genai.Client:
    return genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})


def get_fallback_chain(selected_option: str) -> list[str]:
    if selected_option == "Auto (Smart Free Tier)":
        return list(FREE_TIER_MODELS)
    return [selected_option] + [m for m in FREE_TIER_MODELS if m != selected_option]


def is_transient_error(err: Exception) -> bool:
    up = str(err).upper()
    return any(k in up for k in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "OVERLOADED", "DEADLINE_EXCEEDED"))


def friendly_error_message(err: Exception) -> str:
    msg = str(err)
    up = msg.upper()
    if "API_KEY_INVALID" in up or ("400" in up and "KEY" in up):
        return "Invalid Gemini API key. Verify `GEMINI_KEY` in Streamlit Secrets or re-enter it in the sidebar."
    if "503" in up or "UNAVAILABLE" in up:
        return "All Free-Tier Gemini endpoints are temporarily busy. Wait 30–60 seconds and try again."
    if "429" in up or "RESOURCE_EXHAUSTED" in up:
        return "Free-Tier rate limit reached. Pause ~30 seconds or turn off Web Grounding and retry."
    if "EMPTY OR SAFETY-FILTERED" in up:
        return "Gemini returned an empty or filtered structured response. Try rephrasing or switching Reasoning Depth."
    return f"Request error: {msg[:260]}"


def build_gen_config(depth: str | None = None, schema=None, use_search: bool = False):
    kw = {}
    if schema is not None:
        kw["response_mime_type"] = "application/json"
        kw["response_schema"] = schema
    if depth in ("LOW", "MEDIUM", "HIGH"):
        kw["thinking_config"] = types.ThinkingConfig(thinking_level=depth)
    if use_search:
        kw["tools"] = [types.Tool(google_search=types.GoogleSearch())]
    return types.GenerateContentConfig(**kw) if kw else None


def parse_structured(resp, schema_cls: type[T]) -> T:
    """Safely extracts and validates a Pydantic model even when resp.parsed or resp.text is quirky."""
    parsed = getattr(resp, "parsed", None)
    if parsed is not None:
        return parsed if isinstance(parsed, schema_cls) else schema_cls.model_validate(parsed)

    raw_text = (getattr(resp, "text", None) or "").strip()
    if not raw_text:
        raise ValueError("Model returned an empty or safety-filtered response.")

    if raw_text.startswith("```"):
        raw_text = re.sub(r"^```(?:json)?\s*", "", raw_text, flags=re.IGNORECASE)
        raw_text = re.sub(r"\s*```$", "", raw_text)

    return schema_cls.model_validate_json(raw_text)


def generate_resilient(client: genai.Client, selected_model: str, contents, depth=None, use_search: bool = False, status_logger=None):
    """Calls Gemini Free-Tier models for free-form text with retry and multi-model failover."""
    chain = get_fallback_chain(selected_model)
    last_err = None
    for idx, m_id in enumerate(chain):
        for attempt in range(2):
            try:
                if status_logger and attempt == 0:
                    status_logger(f"Synthesizing with `{m_id}`...")
                resp = client.models.generate_content(
                    model=m_id, contents=contents, config=build_gen_config(depth, None, use_search)
                )
                st.session_state.last_used_model = m_id
                return resp, m_id
            except Exception as exc:
                last_err = exc
                if not is_transient_error(exc):
                    raise
                if attempt == 0:
                    time.sleep(1.1)
                elif idx + 1 < len(chain) and status_logger:
                    status_logger(f"`{m_id}` busy — switching to `{chain[idx + 1]}`...")
    raise last_err if last_err else RuntimeError("Free-Tier synthesis failed.")


def generate_structured(client: genai.Client, selected_model: str, contents, schema: type[T], depth=None, status_logger=None) -> tuple[T, str]:
    """Calls Gemini Free-Tier models and validates Pydantic output inside the failover loop."""
    chain = get_fallback_chain(selected_model)
    last_err = None
    for idx, m_id in enumerate(chain):
        for attempt in range(2):
            try:
                if status_logger and attempt == 0:
                    status_logger(f"Synthesizing structured output with `{m_id}`...")
                resp = client.models.generate_content(
                    model=m_id, contents=contents, config=build_gen_config(depth, schema, False)
                )
                parsed = parse_structured(resp, schema)
                st.session_state.last_used_model = m_id
                return parsed, m_id
            except Exception as exc:
                last_err = exc
                retryable = is_transient_error(exc) or isinstance(exc, (ValueError, json.JSONDecodeError))
                if not retryable:
                    raise
                if attempt == 0:
                    time.sleep(1.0)
                elif idx + 1 < len(chain) and status_logger:
                    status_logger(f"`{m_id}` returned an incomplete/busy response — switching to `{chain[idx + 1]}`...")
    raise last_err if last_err else RuntimeError("Structured Free-Tier synthesis failed.")


def stream_resilient(client: genai.Client, selected_model: str, contents, depth: str = "LOW"):
    """Streams from Free-Tier models, seamlessly failing over before the first token if busy."""
    chain = get_fallback_chain(selected_model)
    last_err = None
    for m_id in chain:
        yielded = False
        try:
            stream = client.models.generate_content_stream(
                model=m_id, contents=contents, config=build_gen_config(depth=depth)
            )
            for chunk in stream:
                if chunk.text:
                    yielded = True
                    st.session_state.last_used_model = m_id
                    yield chunk.text
            return
        except Exception as exc:
            last_err = exc
            if yielded or not is_transient_error(exc):
                raise
            time.sleep(0.8)
    raise last_err if last_err else RuntimeError("All Free-Tier endpoints are currently busy.")


def compute_mastery_report() -> dict:
    """Weighted 100-point performance mastery across all study pillars."""
    mod = st.session_state.module
    ev = st.session_state.feynman_eval

    atlas_pts = (10 if mod else 0) + (5 if st.session_state.atlas_visited and mod else 0)
    recall_pts = round(20 * (st.session_state.recall_mastered_pct / 100)) if mod else 0

    arena_pts = 0
    if mod and (st.session_state.exam_submitted or st.session_state.best_exam_accuracy_pct > 0):
        base_acc = max(st.session_state.exam_accuracy_pct, st.session_state.best_exam_accuracy_pct)
        if st.session_state.recovery_submitted and base_acc < 100:
            rec_bonus = (100 - base_acc) * 0.5 * (st.session_state.recovery_accuracy_pct / 100)
            eff_acc = min(100.0, base_acc + rec_bonus)
        else:
            eff_acc = float(base_acc)
        arena_pts = round(35 * (eff_acc / 100))

    feynman_pts = 0
    if ev is not None:
        avg = (ev.accuracy_score + ev.clarity_score + ev.rigor_score + ev.completeness_score) / 4.0
        feynman_pts = round(20 * (avg / 100))

    seminar_pts = (5 if st.session_state.podcast_script else 0) + (5 if len(st.session_state.tutor_messages) >= 2 else 0)
    total = min(100, atlas_pts + recall_pts + arena_pts + feynman_pts + seminar_pts)

    if total >= 90:
        rank = "Master"
    elif total >= 70:
        rank = "Scholar"
    elif total >= 45:
        rank = "Practitioner"
    elif total >= 20:
        rank = "Explorer"
    else:
        rank = "Novice"

    if not mod:
        next_ws, next_label = "Forge", "Forge your first study module (+15 pts)"
    elif not st.session_state.exam_submitted and st.session_state.best_exam_accuracy_pct == 0:
        next_ws, next_label = "Arena", "Complete the timed assessment (+35 pts)"
    elif ev is None:
        next_ws, next_label = "Feynman", "Defend a concept orally or in writing (+20 pts)"
    elif st.session_state.recall_mastered_pct < 80:
        next_ws, next_label = "Recall", "Drill & sync 3D Recall flashcards (+20 pts)"
    elif st.session_state.mistake_vault and not st.session_state.recovery_submitted:
        next_ws, next_label = "Arena", "Run a Recovery Drill to reclaim missed points"
    elif len(st.session_state.tutor_messages) < 2:
        next_ws, next_label = "Lab", "Stress-test your intuition in Socratic Lab (+5 pts)"
    elif not st.session_state.podcast_script:
        next_ws, next_label = "Audio", "Synthesize an Audio Seminar briefing (+5 pts)"
    else:
        next_ws, next_label = "Arena", "Generate a Fresh Test to sharpen mastery"

    return {
        "total": total,
        "rank": rank,
        "next_ws": next_ws,
        "next_label": next_label,
        "pillars": [
            ("Atlas & Synthesis", atlas_pts, 15),
            ("3D Active Recall", recall_pts, 20),
            ("Exam Arena", arena_pts, 35),
            ("Feynman Defense", feynman_pts, 20),
            ("Seminar & Inquiry", seminar_pts, 10),
        ],
    }


def svg_circular_ring(pct: int, accent: str, accent2: str, track: str, size: int = 38, stroke: float = 3.5) -> str:
    r = (size - stroke) / 2
    circ = 2 * 3.1415926 * r
    offset = circ * (1 - max(0, min(100, pct)) / 100)
    gid = f"rg_{size}_{pct}"
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" style="transform:rotate(-90deg);flex-shrink:0;">'
        f'<defs><linearGradient id="{gid}" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="{accent}"/><stop offset="100%" stop-color="{accent2}"/>'
        f'</linearGradient></defs>'
        f'<circle cx="{size/2}" cy="{size/2}" r="{r:.2f}" fill="none" stroke="{track}" stroke-width="{stroke}"/>'
        f'<circle cx="{size/2}" cy="{size/2}" r="{r:.2f}" fill="none" stroke="url(#{gid})" '
        f'stroke-width="{stroke}" stroke-linecap="round" stroke-dasharray="{circ:.2f}" stroke-dashoffset="{offset:.2f}" '
        f'style="transition:stroke-dashoffset 0.5s ease;"/></svg>'
    )


def build_graphviz_dot(module: StudyModule, t: dict) -> str:
    pal = {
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
    valid = set()
    for n in module.mind_nodes:
        nid = "".join(ch for ch in n.id if ch.isalnum() or ch == "_") or f"N{len(valid)}"
        valid.add(nid)
        lbl = dot_esc(n.label)
        fill, fcol = pal.get(n.category.lower(), (t["surface_solid"], t["dot_font"]))
        lines.append(f'  {nid} [label="{lbl}", fillcolor="{fill}", fontcolor="{fcol}"];')
    for e in module.mind_edges:
        s = "".join(ch for ch in e.source if ch.isalnum() or ch == "_")
        d = "".join(ch for ch in e.target if ch.isalnum() or ch == "_")
        if s in valid and d in valid:
            lines.append(f'  {s} -> {d} [label="{dot_esc(e.relation)}"];')
    lines.append("}")
    return "\n".join(lines)


def build_anki_csv(cards: list[FlashcardItem]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Front", "Back", "Tag"])
    for c in cards:
        w.writerow([c.front, c.back, c.tag.replace(" ", "_")])
    return buf.getvalue()


def build_markdown_export(module: StudyModule, level: str, subject: str, goal: str) -> str:
    out = [
        f"# {module.title}",
        f"**Level:** {level} | **Subject:** {subject} | **Goal:** {goal}\n",
        f"## Brief\n{module.executive_brief}\n",
        "## Prerequisites\n" + ", ".join(module.prerequisites) + "\n",
        "## Core Principles",
    ]
    for p in module.core_principles:
        out.append(f"### {p.name}")
        if p.latex.strip():
            out.append(f"$$\n{clean_latex(p.latex)}\n$$")
        out.append(f"- **Statement:** {p.core_statement}\n- **Scope & Limits:** {p.scope_and_limits}\n")
    out.append("## Deep Concepts")
    for c in module.concepts:
        out.append(f"### {c.heading}\n{c.summary}\n- **Application:** {c.real_world_or_research_link}\n- **Pitfall:** {c.critical_pitfall}\n")
    out.append("## Flashcards")
    for i, fc in enumerate(module.flashcards, 1):
        out.append(f"{i}. **[{fc.tag}] Q:** {fc.front}  \n   **A:** {fc.back}")
    return "\n".join(out)


def build_printable_html(module: StudyModule, level: str, subject: str, goal: str) -> str:
    prereq = " • ".join(esc(p) for p in module.prerequisites) or "None"
    p_html = "".join(
        f'<div class="card"><div class="label">{esc(p.name)}</div>'
        + (f'<div class="eq">$${esc(clean_latex(p.latex))}$$</div>' if p.latex.strip() else "")
        + f'<div class="meta"><b>Rule:</b> {esc(p.core_statement)}<br/><b>Limits:</b> {esc(p.scope_and_limits)}</div></div>'
        for p in module.core_principles
    )
    c_html = "".join(
        f'<div class="card"><div class="label">{esc(c.heading)}</div><p>{esc(c.summary)}</p>'
        f'<div class="meta"><b>Application:</b> {esc(c.real_world_or_research_link)}</div>'
        f'<div class="trap"><b>Pitfall:</b> {esc(c.critical_pitfall)}</div></div>'
        for c in module.concepts
    )
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"/><title>{esc(module.title)} - JADU OS</title>
<link rel="stylesheet" href="[https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css](https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css)">
<script defer src="[https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js](https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js)"></script>
<script defer src="[https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js](https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js)" onload="renderMathInElement(document.body,{{delimiters:[{{left:'$$',right:'$$',display:true}},{{left:'$',right:'$',display:false}}]}});"></script>
<style>body{{font-family:system-ui,sans-serif;color:#111;max-width:920px;margin:28px auto;padding:0 20px;line-height:1.5}}.head{{border-bottom:2px solid #111;padding-bottom:12px;margin-bottom:18px;display:flex;justify-content:space-between;align-items:flex-end}}h1{{margin:0;font-size:24px}}h2{{margin-top:22px;font-size:15px;text-transform:uppercase;letter-spacing:.08em;border-bottom:1px solid #ccc;padding-bottom:4px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px}}.card{{border:1px solid #d4d4d8;border-radius:12px;padding:12px 14px;break-inside:avoid}}.label{{font-weight:700;margin-bottom:6px}}.eq{{margin:8px 0;text-align:center}}.meta{{font-size:13px;color:#3f3f46}}.trap{{margin-top:6px;font-size:13px;background:#fef3c7;padding:6px 8px;border-left:3px solid #d97706;border-radius:6px}}@media print{{body{{margin:0;max-width:100%}}button{{display:none}}}}</style>
</head><body><div class="head"><div><h1>{esc(module.title)}</h1><div class="meta">{esc(level)} • {esc(subject)} • {esc(goal)}</div></div>
<button onclick="window.print()" style="padding:6px 14px;border-radius:999px;cursor:pointer;">Print / Save PDF</button></div>
<p>{esc(module.executive_brief)}</p><div class="meta"><b>Prerequisites:</b> {prereq}</div>
<h2>Core Formulas, Theorems & Frameworks</h2><div class="grid">{p_html}</div>
<h2>Conceptual Architecture</h2><div class="grid">{c_html}</div></body></html>"""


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
    if not transcript.strip():
        raise ValueError("Audio transcript is empty.")
    beta_client = get_beta_client(api_key)
    try:
        inter = beta_client.interactions.create(
            model="gemini-3.8-flash-lite-tts",
            input=[{"type": "user_input", "content": [{"type": "text", "text": transcript, "annotations": [{"type": "speech_metadata", "style": style_note}]}]}],
            response_format={"type": "audio"},
            generation_config={"speech_config": [{"voice": voice_name}]},
        )
        raw_b64 = getattr(getattr(inter, "output_audio", None), "data", None)
        if not raw_b64 and getattr(inter, "steps", None):
            for step in inter.steps:
                for item in getattr(step, "content", []) or []:
                    if getattr(item, "type", "") == "audio" and getattr(item, "data", None):
                        raw_b64 = item.data
                        break
        if raw_b64:
            return ensure_wav_bytes(base64.b64decode(raw_b64) if isinstance(raw_b64, str) else raw_b64)
    except Exception:
        pass
    resp = beta_client.models.generate_content(
        model="gemini-3.8-flash-lite-tts",
        contents=transcript,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name))),
        ),
    )
    for cand in getattr(resp, "candidates", []) or []:
        for part in getattr(cand.content, "parts", []) or []:
            inline = getattr(part, "inline_data", None)
            if inline and inline.data:
                return ensure_wav_bytes(base64.b64decode(inline.data) if isinstance(inline.data, str) else inline.data)
    raise RuntimeError("No audio data returned.")


def export_vault_json(level: str, discipline: str, course: str, goal: str) -> str:
    return json.dumps({
        "jadu_version": "4.9",
        "profile": {"academic_level": level, "discipline": discipline, "course_focus": course, "assessment_goal": goal},
        "module": st.session_state.module.model_dump() if st.session_state.module else None,
        "mistake_vault": st.session_state.mistake_vault,
        "feynman_eval": st.session_state.feynman_eval.model_dump() if st.session_state.feynman_eval else None,
        "podcast_script": st.session_state.podcast_script,
        "source_text": st.session_state.source_text,
        "seen_exam_questions": st.session_state.seen_exam_questions[-40:],
        "mastery_state": {
            "atlas_visited": st.session_state.atlas_visited,
            "recall_mastered_pct": st.session_state.recall_mastered_pct,
            "exam_submitted": st.session_state.exam_submitted,
            "exam_accuracy_pct": st.session_state.exam_accuracy_pct,
            "best_exam_accuracy_pct": st.session_state.best_exam_accuracy_pct,
            "exam_attempt_num": st.session_state.exam_attempt_num,
            "recovery_submitted": st.session_state.recovery_submitted,
            "recovery_accuracy_pct": st.session_state.recovery_accuracy_pct,
            "tutor_messages": st.session_state.tutor_messages[-12:],
        },
    }, indent=2)


# =========================================================
# 4. SANDBOX-SAFE ATMOSPHERE, CLOCKS & CLIENT WIDGETS
# =========================================================
SAFE_STORAGE_JS = """const S=(()=>{const m={};const fb={getItem:k=>Object.prototype.hasOwnProperty.call(m,k)?m[k]:null,setItem:(k,v)=>{m[k]=String(v);}};
for(const fn of [()=>window.parent.localStorage,()=>window.localStorage]){try{const s=fn();s.setItem('__jadu_t__','1');s.removeItem('__jadu_t__');return s;}catch(e){}}
return fb;})();"""


def inject_interactive_atmosphere(t: dict, enable_constellation: bool, enable_cursor: bool):
    """Mounts cursor aura, persistent constellation canvas & focus clock sync when same-origin; degrades cleanly in strict sandboxes."""
    cfg_json = json.dumps({
        "rgb1": t["accent_rgb"], "rgb2": t["accent2_rgb"], "isDark": t["mode"] == "dark",
        "constellation": enable_constellation, "cursor": enable_cursor,
    })
    js = """<script>(function(){
let doc=null,win=null;
try{if(window.parent&&window.parent.document&&window.parent.document.body){doc=window.parent.document;win=window.parent;}}catch(e){return;}
if(!doc||!win)return;
try{
const CFG=__CFG__;
win.__JADU_FX_CFG__=CFG;
if(win.__JADU_FX_RAF__){win.cancelAnimationFrame(win.__JADU_FX_RAF__);win.__JADU_FX_RAF__=null;}
if(win.__JADU_CLOCK_IV__){win.clearInterval(win.__JADU_CLOCK_IV__);win.__JADU_CLOCK_IV__=null;}
if(win.__JADU_RESIZE__){win.removeEventListener('resize',win.__JADU_RESIZE__);win.__JADU_RESIZE__=null;}
if(win.__JADU_LISTENERS__){
  const L=win.__JADU_LISTENERS__;
  doc.removeEventListener('pointermove',L.move);
  doc.removeEventListener('pointerleave',L.leave);
  doc.removeEventListener('pointerdown',L.down);
  doc.removeEventListener('pointerup',L.up);
  win.__JADU_LISTENERS__=null;
}

function chime(){try{const AC=win.AudioContext||win.webkitAudioContext;if(!AC)return;const ctx=new AC();
[523.25,659.25,783.99,1046.5].forEach((f,i)=>{const o=ctx.createOscillator(),g=ctx.createGain();o.frequency.value=f;
const s=ctx.currentTime+i*0.13;g.gain.setValueAtTime(0.001,s);g.gain.exponentialRampToValueAtTime(0.14,s+0.03);
g.gain.exponentialRampToValueAtTime(0.0001,s+0.5);o.connect(g);g.connect(ctx.destination);o.start(s);o.stop(s+0.55);});}catch(e){}}
function fmt(sec){const s=Math.max(0,Math.floor(sec));return String(Math.floor(s/60)).padStart(2,'0')+':'+String(s%60).padStart(2,'0');}

function syncClock(){try{
const raw=win.localStorage.getItem('jadu_focus_clock_v1');if(!raw)return;
const st=JSON.parse(raw);let cur=st.remaining||1500;
const pfx=st.mode==='stopwatch'?'Stopwatch':(st.mode==='break'?'Break':'Focus');
if(st.running){
  if(st.mode==='stopwatch'){cur=Math.floor((Date.now()-st.startTime)/1000);}
  else{cur=Math.max(0,Math.ceil((st.endTime-Date.now())/1000));
    if(cur<=0){st.running=false;st.remaining=0;
      if(st.mode==='focus'||st.mode==='deep'){st.sessions=(st.sessions||0)+1;st.totalMins=(st.totalMins||0)+Math.round((st.totalSecs||1500)/60);}
      win.localStorage.setItem('jadu_focus_clock_v1',JSON.stringify(st));if(st.chime!==false)chime();}}
}
const f=fmt(cur),lbl=(st.running?'● ':'')+pfx+' · '+f;
doc.querySelectorAll('[data-testid="stPopover"] button p').forEach(p=>{
  const tx=(p.textContent||'').trim();
  if(tx.includes('Focus ·')||tx.includes('Break ·')||tx.includes('Stopwatch ·')){if(p.textContent!==lbl)p.textContent=lbl;}
});
if(st.running)doc.title=f+' • JADU OS';
else if(/^\\d{2}:\\d{2} • JADU OS$/.test(doc.title))doc.title='JADU OS • Universal Learning Studio';
}catch(e){}}
syncClock();win.__JADU_CLOCK_IV__=win.setInterval(syncClock,500);

const appRoot=doc.querySelector('.stApp')||doc.body;
let canvas=doc.getElementById('jadu-constellation-canvas');
if(canvas&&canvas.parentNode!==appRoot){canvas.remove();canvas=null;}
if(!canvas){canvas=doc.createElement('canvas');canvas.id='jadu-constellation-canvas';
Object.assign(canvas.style,{position:'fixed',inset:'0',width:'100vw',height:'100vh',pointerEvents:'none',zIndex:'0',willChange:'transform',transition:'opacity 0.3s ease'});
appRoot.prepend(canvas);}
canvas.style.opacity=CFG.constellation?'1':'0';

let aura=doc.getElementById('jadu-cursor-aura');
if(!aura){aura=doc.createElement('div');aura.id='jadu-cursor-aura';
Object.assign(aura.style,{position:'fixed',top:'-22px',left:'-22px',width:'44px',height:'44px',borderRadius:'50%',pointerEvents:'none',zIndex:'99999',opacity:'0',willChange:'transform',transform:'translate3d(-120px,-120px,0) scale(1)'});
doc.body.appendChild(aura);}
const isTouch='ontouchstart' in win&&win.matchMedia('(pointer: coarse)').matches;
aura.style.display=(CFG.cursor&&!isTouch)?'block':'none';
aura.style.mixBlendMode='normal';
aura.style.border=`1.8px solid rgba(${CFG.rgb1},${CFG.isDark?0.78:0.70})`;
aura.style.background=`radial-gradient(circle,rgba(${CFG.rgb1},${CFG.isDark?0.26:0.20}) 0%,rgba(${CFG.rgb2},${CFG.isDark?0.08:0.06}) 58%,transparent 74%)`;
aura.style.boxShadow=`0 0 20px rgba(${CFG.rgb1},${CFG.isDark?0.36:0.26})`;

if(!win.__JADU_MOUSE__){win.__JADU_MOUSE__={x:-9999,y:-9999,active:false,down:false,hover:false};}
function paint(){
  const c=win.__JADU_FX_CFG__||CFG,m=win.__JADU_MOUSE__,el=doc.getElementById('jadu-cursor-aura');
  if(!el||!c.cursor)return;
  if(!m.active){el.style.opacity='0';return;}
  const sc=m.down?0.78:(m.hover?1.28:1.0);
  el.style.opacity='1';
  el.style.transform=`translate3d(${m.x}px,${m.y}px,0) scale(${sc})`;
}
const L={
  move:e=>{const m=win.__JADU_MOUSE__;m.x=e.clientX;m.y=e.clientY;m.active=true;
    m.hover=!!(e.target&&e.target.closest&&e.target.closest('button,a,input,textarea,[role="button"],[data-baseweb="select"]'));paint();},
  leave:()=>{win.__JADU_MOUSE__.active=false;paint();},
  down:()=>{win.__JADU_MOUSE__.down=true;paint();},
  up:()=>{win.__JADU_MOUSE__.down=false;paint();}
};
doc.addEventListener('pointermove',L.move,{passive:true});
doc.addEventListener('pointerleave',L.leave,{passive:true});
doc.addEventListener('pointerdown',L.down,{passive:true});
doc.addEventListener('pointerup',L.up,{passive:true});
win.__JADU_LISTENERS__=L;
paint();

const ctx=canvas.getContext('2d');let w=0,h=0;const N=38,LD=165,LSQ=LD*LD,CD=195,CSQ=CD*CD;
function resize(){w=win.innerWidth;h=win.innerHeight;canvas.width=w;canvas.height=h;}
function seed(){const arr=[];for(let i=0;i<N;i++){const p=Math.random();let x=Math.random()*w,y=Math.random()*h;
if(p<0.38){x=w*(0.68+Math.random()*0.32);y=h*(0.04+Math.random()*0.50);}
else if(p<0.76){x=w*(Math.random()*0.32);y=h*(0.46+Math.random()*0.52);}
arr.push({x,y,vx:(Math.random()-0.5)*0.32,vy:(Math.random()-0.5)*0.32,r:1.5+Math.random()*2.1,alt:Math.random()>0.5});}
win.__JADU_NODES__=arr;win.__JADU_DIMS__={w,h};return arr;}
resize();
const prevDims=win.__JADU_DIMS__||{w:0,h:0};
let nodes=(Array.isArray(win.__JADU_NODES__)&&win.__JADU_NODES__.length===N&&Math.abs(prevDims.w-w)<120&&Math.abs(prevDims.h-h)<120)?win.__JADU_NODES__:seed();
const onResize=()=>{resize();nodes=seed();};
win.addEventListener('resize',onResize);win.__JADU_RESIZE__=onResize;

function frame(){const c=win.__JADU_FX_CFG__||CFG,m=win.__JADU_MOUSE__||{x:-9999,y:-9999,active:false};
if(c.constellation){ctx.clearRect(0,0,w,h);const bA=c.isDark?0.34:0.24;
for(let i=0;i<nodes.length;i++){const n=nodes[i];n.x+=n.vx;n.y+=n.vy;
if(n.x<-15)n.x=w+15;else if(n.x>w+15)n.x=-15;if(n.y<-15)n.y=h+15;else if(n.y>h+15)n.y=-15;
if(m.active){const dx=m.x-n.x,dy=m.y-n.y,d2=dx*dx+dy*dy;if(d2>600&&d2<CSQ){const k=(1-Math.sqrt(d2)/CD)*0.018;n.x+=dx*k;n.y+=dy*k;}}}
ctx.lineWidth=0.95;
for(let i=0;i<nodes.length;i++){const a=nodes[i];for(let j=i+1;j<nodes.length;j++){const b=nodes[j],dx=a.x-b.x,dy=a.y-b.y,d2=dx*dx+dy*dy;
if(d2<LSQ){ctx.strokeStyle=`rgba(${c.rgb1},${((1-Math.sqrt(d2)/LD)*bA).toFixed(3)})`;ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke();}}}
for(let i=0;i<nodes.length;i++){const n=nodes[i];let boost=0;
if(m.active){const dx=m.x-n.x,dy=m.y-n.y,d2=dx*dx+dy*dy;if(d2<CSQ){boost=1-Math.sqrt(d2)/CD;
ctx.strokeStyle=`rgba(${c.rgb1},${(boost*(c.isDark?0.58:0.38)).toFixed(3)})`;ctx.lineWidth=1.2;ctx.beginPath();ctx.moveTo(n.x,n.y);ctx.lineTo(m.x,m.y);ctx.stroke();}}
ctx.fillStyle=`rgba(${n.alt?c.rgb2:c.rgb1},${(0.48+boost*0.50).toFixed(3)})`;ctx.beginPath();ctx.arc(n.x,n.y,n.r+boost*2.8,0,Math.PI*2);ctx.fill();}}
win.__JADU_FX_RAF__=win.requestAnimationFrame(frame);}
win.__JADU_FX_RAF__=win.requestAnimationFrame(frame);
}catch(e){}})();</script>""".replace("__CFG__", cfg_json)
    components.html(js, height=0, width=0)


def render_focus_clock_widget(t: dict):
    components.html(f"""<!DOCTYPE html><html><head><style>
*{{box-sizing:border-box;font-family:'Plus Jakarta Sans',system-ui,sans-serif}}
body{{margin:0;padding:2px;background:transparent;color:{t['text']};user-select:none}}
.wrap{{background:{t['surface_alt_solid']};border:1px solid {t['border']};border-radius:20px;padding:14px;text-align:center}}
.modes{{display:grid;grid-template-columns:repeat(4,1fr);gap:5px;margin-bottom:12px}}
.mbtn{{padding:5px 4px;border-radius:999px;border:1px solid {t['border']};background:transparent;color:{t['muted']};font-size:11px;font-weight:700;cursor:pointer}}
.mbtn.active{{background:{t['accent_soft']};color:{t['accent']};border-color:{t['accent']}}}
.ring{{position:relative;width:134px;height:134px;margin:4px auto 12px}}
.ring svg{{transform:rotate(-90deg)}}
.rc{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center}}
.tm{{font-family:monospace;font-size:26px;font-weight:800;color:{t['text']}}}
.ml{{font-size:10px;letter-spacing:.1em;color:{t['accent']};font-weight:700;margin-top:2px}}
.act{{display:flex;gap:7px;margin-bottom:10px}}
.b1{{flex:1.4;padding:8px 12px;border-radius:999px;border:none;background:linear-gradient(95deg,{t['accent']},{t['accent_2']});color:#fff;font-weight:700;font-size:12px;cursor:pointer}}
.b2{{padding:8px 12px;border-radius:999px;border:1px solid {t['border']};background:transparent;color:{t['text']};font-weight:600;font-size:12px;cursor:pointer}}
.st{{display:flex;justify-content:space-between;align-items:center;padding-top:9px;border-top:1px solid {t['border']};font-size:11px;color:{t['muted']};font-family:monospace}}
.cb{{padding:3px 9px;border-radius:999px;border:1px solid {t['border']};background:transparent;color:{t['muted']};font-size:10px;font-weight:700;cursor:pointer}}
.cb.on{{color:{t['accent']};border-color:{t['accent']};background:{t['accent_soft']}}}
</style></head><body><div class="wrap">
<div class="modes">
  <button class="mbtn" id="m_focus" onclick="setM('focus',1500)">25m</button>
  <button class="mbtn" id="m_deep" onclick="setM('deep',3000)">50m</button>
  <button class="mbtn" id="m_break" onclick="setM('break',300)">5m</button>
  <button class="mbtn" id="m_stopwatch" onclick="setM('stopwatch',0)">Watch</button>
</div>
<div class="ring"><svg width="134" height="134" viewBox="0 0 134 134">
  <defs><linearGradient id="cg" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="{t['accent']}"/><stop offset="100%" stop-color="{t['accent_2']}"/></linearGradient></defs>
  <circle cx="67" cy="67" r="57" fill="none" stroke="{t['border']}" stroke-width="6"/>
  <circle id="arc" cx="67" cy="67" r="57" fill="none" stroke="url(#cg)" stroke-width="6" stroke-linecap="round" stroke-dasharray="358.14" stroke-dashoffset="0" style="transition:stroke-dashoffset .35s linear"/>
</svg><div class="rc"><div class="tm" id="tm">25:00</div><div class="ml" id="ml">FOCUS</div></div></div>
<div class="act"><button class="b1" id="tb" onclick="tog()">Start</button><button class="b2" onclick="rst()">Reset</button></div>
<div class="st"><span id="st">0 blocks · 0m</span><button class="cb on" id="cb" onclick="tChime()">🔔 Chime</button></div>
</div><script>
const K='jadu_focus_clock_v1',C=358.14;
{SAFE_STORAGE_JS}
const def=()=>({{mode:'focus',totalSecs:1500,remaining:1500,running:false,endTime:0,startTime:0,sessions:0,totalMins:0,chime:true}});
const ld=()=>{{try{{const r=S.getItem(K);return r?{{...def(),...JSON.parse(r)}}:def()}}catch(e){{return def()}}}};
const sv=s=>{{try{{S.setItem(K,JSON.stringify(s))}}catch(e){{}}}};
const fmt=x=>String(Math.floor(Math.max(0,x)/60)).padStart(2,'0')+':'+String(Math.floor(Math.max(0,x))%60).padStart(2,'0');
function beep(){{try{{const AC=window.AudioContext||window.webkitAudioContext;if(!AC)return;const c=new AC();[523.25,659.25,783.99].forEach((f,i)=>{{const o=c.createOscillator(),g=c.createGain();o.frequency.value=f;const t0=c.currentTime+i*.13;g.gain.setValueAtTime(.001,t0);g.gain.exponentialRampToValueAtTime(.14,t0+.03);g.gain.exponentialRampToValueAtTime(.0001,t0+.48);o.connect(g);g.connect(c.destination);o.start(t0);o.stop(t0+.5)}})}}catch(e){{}}}}
function setM(m,sec){{const s=ld();s.mode=m;s.totalSecs=sec;s.remaining=sec;s.running=false;s.endTime=0;s.startTime=0;sv(s);draw()}}
function tog(){{const s=ld();if(s.running){{s.remaining=s.mode==='stopwatch'?Math.floor((Date.now()-s.startTime)/1000):Math.max(0,Math.ceil((s.endTime-Date.now())/1000));s.running=false}}else{{if(s.mode==='stopwatch')s.startTime=Date.now()-(s.remaining||0)*1000;else{{if(s.remaining<=0)s.remaining=s.totalSecs||1500;s.endTime=Date.now()+s.remaining*1000}}s.running=true}}sv(s);draw()}}
function rst(){{const s=ld();s.running=false;s.remaining=s.mode==='stopwatch'?0:(s.totalSecs||1500);sv(s);draw()}}
function tChime(){{const s=ld();s.chime=!s.chime;sv(s);draw()}}
function draw(){{const s=ld();let cur=s.remaining;
if(s.running){{if(s.mode==='stopwatch')cur=Math.floor((Date.now()-s.startTime)/1000);else{{cur=Math.max(0,Math.ceil((s.endTime-Date.now())/1000));if(cur<=0){{s.running=false;s.remaining=0;if(s.mode==='focus'||s.mode==='deep'){{s.sessions=(s.sessions||0)+1;s.totalMins=(s.totalMins||0)+Math.round((s.totalSecs||1500)/60)}}sv(s);if(s.chime)beep()}}}}}}
document.getElementById('tm').textContent=fmt(cur);
const mp={{focus:'FOCUS',deep:'DEEP WORK',break:'BREAK',stopwatch:'STOPWATCH'}};
document.getElementById('ml').textContent=(s.running?'● ':'')+(mp[s.mode]||'FOCUS');
document.getElementById('tb').textContent=s.running?'Pause':(cur>0&&cur<s.totalSecs&&s.mode!=='stopwatch'?'Resume':'Start');
const fr=s.mode==='stopwatch'?(cur%60)/60:(s.totalSecs>0?cur/s.totalSecs:1);
document.getElementById('arc').setAttribute('stroke-dashoffset',(C*(1-Math.max(0,Math.min(1,fr)))).toFixed(2));
['focus','deep','break','stopwatch'].forEach(m=>document.getElementById('m_'+m).classList.toggle('active',s.mode===m));
document.getElementById('st').textContent=`${{s.sessions||0}} blocks · ${{s.totalMins||0}}m`;
const cb=document.getElementById('cb');cb.classList.toggle('on',s.chime!==false);cb.textContent=s.chime!==false?'🔔 Chime On':'🔕 Muted';
}}
draw();setInterval(draw,350);
</script></body></html>""", height=292)


def render_exam_stopwatch(t: dict, exam_id: str = "default"):
    """Persistent Exam Arena clock supporting Stopwatch, 10m, 20m, and 30m countdowns."""
    safe_id = json.dumps(f"jadu_exam_clock_{exam_id[:32]}")
    components.html(f"""<!DOCTYPE html><html><head><style>
*{{box-sizing:border-box;font-family:monospace}}body{{margin:0;background:transparent;color:{t['text']}}}
.bar{{display:flex;align-items:center;justify-content:space-between;gap:6px;background:{t['surface_alt_solid']};border:1px solid {t['border']};border-radius:999px;padding:6px 12px}}
.tm{{font-size:17px;font-weight:800;color:{t['accent']};min-width:54px;text-align:center}}.tm.warn{{color:{t['danger']}}}
.g{{display:flex;gap:4px;align-items:center}}
button{{padding:4px 9px;border-radius:999px;border:1px solid {t['border']};background:transparent;color:{t['text']};font-size:11px;font-weight:700;cursor:pointer}}
button.p{{border:none;background:linear-gradient(135deg,{t['accent']},{t['accent_2']});color:#fff}}
button.c{{padding:3px 6px;font-size:10px;color:{t['muted']}}}button.c.active{{color:{t['accent']};border-color:{t['accent']};background:{t['accent_soft']}}}
</style></head><body><div class="bar">
<div class="g"><button class="c" id="c_sw" onclick="pm('sw',0)">UP</button><button class="c" id="c_10" onclick="pm('10',600)">10m</button><button class="c" id="c_20" onclick="pm('20',1200)">20m</button><button class="c" id="c_30" onclick="pm('30',1800)">30m</button></div>
<span class="tm" id="sw">00:00</span>
<div class="g"><button class="p" id="sb" onclick="tog()">Start</button><button onclick="rst()">Reset</button></div>
</div><script>
const K={safe_id};
{SAFE_STORAGE_JS}
const def=()=>({{mode:'sw',total:0,val:0,running:false,t0:0,tEnd:0}});
const ld=()=>{{try{{const r=S.getItem(K);return r?{{...def(),...JSON.parse(r)}}:def()}}catch(e){{return def()}}}};
const sv=s=>{{try{{S.setItem(K,JSON.stringify(s))}}catch(e){{}}}};
const fmt=x=>String(Math.floor(Math.max(0,x)/60)).padStart(2,'0')+':'+String(Math.floor(Math.max(0,x))%60).padStart(2,'0');
function pm(m,tot){{sv({{mode:m,total:tot,val:m==='sw'?0:tot,running:false,t0:0,tEnd:0}});draw()}}
function tog(){{const s=ld();if(s.running){{s.val=s.mode==='sw'?Math.floor((Date.now()-s.t0)/1000):Math.max(0,Math.ceil((s.tEnd-Date.now())/1000));s.running=false}}else{{if(s.mode==='sw')s.t0=Date.now()-(s.val||0)*1000;else{{if(s.val<=0)s.val=s.total;s.tEnd=Date.now()+s.val*1000}}s.running=true}}sv(s);draw()}}
function rst(){{const s=ld();s.running=false;s.val=s.mode==='sw'?0:s.total;sv(s);draw()}}
function draw(){{const s=ld();let cur=s.val;if(s.running){{cur=s.mode==='sw'?Math.floor((Date.now()-s.t0)/1000):Math.max(0,Math.ceil((s.tEnd-Date.now())/1000));if(s.mode!=='sw'&&cur<=0){{s.running=false;s.val=0;sv(s)}}}}
const el=document.getElementById('sw');el.textContent=fmt(cur);el.classList.toggle('warn',s.mode!=='sw'&&cur>0&&cur<=60);
document.getElementById('sb').textContent=s.running?'Pause':'Start';['sw','10','20','30'].forEach(k=>document.getElementById('c_'+k).classList.toggle('active',s.mode===k))}}
draw();setInterval(draw,400);
</script></body></html>""", height=46)


def render_3d_flashcard_deck(cards: list[FlashcardItem], t: dict, deck_id: str = "default"):
    cards_json = json.dumps([c.model_dump() for c in cards]).replace("</", "<\\/")
    safe_key = json.dumps(f"jadu_deck_{deck_id[:36]}")
    components.html(f"""<!DOCTYPE html><html><head>
<link rel="stylesheet" href="[https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css](https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css)">
<script src="[https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js](https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js)"></script>
<script src="[https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js](https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js)"></script>
<style>
*{{box-sizing:border-box;font-family:'Plus Jakarta Sans',system-ui,sans-serif}}body{{margin:0;padding:4px;background:transparent;color:{t['text']};user-select:none}}
.top{{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:14px;flex-wrap:wrap}}
.pill{{font-family:monospace;font-size:12px;padding:5px 12px;border-radius:999px;background:{t['accent_soft']};color:{t['accent']};border:1px solid {t['border_hover']};font-weight:700}}
.bw{{flex:1;min-width:140px;height:6px;background:{t['border']};border-radius:99px;overflow:hidden}}.bf{{height:100%;background:linear-gradient(90deg,{t['accent']},{t['accent_2']});width:0%;transition:width .3s ease}}
.sc{{perspective:1200px;width:100%;height:290px;cursor:pointer}}.cd{{width:100%;height:100%;position:relative;transition:transform .55s cubic-bezier(.22,1,.36,1);transform-style:preserve-3d}}.cd.fl{{transform:rotateY(180deg)}}
.fc{{position:absolute;inset:0;backface-visibility:hidden;-webkit-backface-visibility:hidden;border-radius:26px;padding:26px 32px;display:flex;flex-direction:column;justify-content:space-between;align-items:center;text-align:center;border:1px solid {t['border']};box-shadow:0 20px 44px rgba(0,0,0,.22)}}
.fr{{background:{t['surface_solid']}}}.bk{{background:{t['surface_alt_solid']};transform:rotateY(180deg);border-color:{t['accent']}}}
.fh{{width:100%;display:flex;justify-content:space-between;font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:{t['muted']};font-family:monospace}}
.fb{{font-size:19px;font-weight:600;line-height:1.55;max-width:720px;overflow-y:auto;max-height:175px;padding:4px}}.ff{{font-size:11px;color:{t['muted']}}}
.ct{{display:flex;gap:8px;margin-top:16px;flex-wrap:wrap;justify-content:center}}
button{{padding:9px 15px;border-radius:999px;border:1px solid {t['border']};background:{t['surface_solid']};color:{t['text']};font-weight:600;font-size:13px;cursor:pointer}}
button:hover{{border-color:{t['accent']};color:{t['accent']}}}button.pr{{background:linear-gradient(135deg,{t['accent']},{t['accent_2']});color:#fff;border:none}}
button.rh{{border-color:{t['danger']};color:{t['danger']}}}button.rg{{border-color:{t['amber']};color:{t['amber']}}}button.re{{border-color:{t['accent']};color:{t['accent']}}}
</style></head><body>
<div class="top"><span class="pill" id="cnt">1/1</span><div class="bw"><div class="bf" id="pb"></div></div><span class="pill" id="mc">Mastered: 0</span>
<button onclick="tf()" id="fbtn">All Cards</button><button onclick="shf()">Shuffle</button></div>
<div class="sc" onclick="flp()"><div class="cd" id="cd">
  <div class="fc fr"><div class="fh"><span id="t1">TOPIC</span><span>PROMPT</span></div><div class="fb" id="b1"></div><div class="ff">Click or press Space to flip</div></div>
  <div class="fc bk"><div class="fh"><span id="t2">TOPIC</span><span style="color:{t['accent']}">ANSWER</span></div><div class="fb" id="b2"></div><div class="ff">Rate: 1 Again · 2 Good · 3 Mastered</div></div>
</div></div>
<div class="ct"><button onclick="prv()">← Prev</button><button class="pr" onclick="flp()">Flip Card</button><button onclick="nxt()">Next →</button>
<span style="width:8px"></span><button class="rh" onclick="rt('hard')">1 · Again</button><button class="rg" onclick="rt('good')">2 · Good</button><button class="re" onclick="rt('mastered')">3 · Mastered</button></div>
<script>
const DK={safe_key};
{SAFE_STORAGE_JS}
let svd={{}};try{{svd=JSON.parse(S.getItem(DK)||'{{}}')}}catch(e){{}}
const all={cards_json}.map((c,i)=>({{...c,status:svd[i]||'new'}}));
let idx=all.map((_,i)=>i),pos=0,fl=false,unm=false;
function persist(){{try{{const o={{}};all.forEach((c,i)=>o[i]=c.status);S.setItem(DK,JSON.stringify(o))}}catch(e){{}}}}
function math(el){{if(window.renderMathInElement)renderMathInElement(el,{{delimiters:[{{left:"$$",right:"$$",display:true}},{{left:"$",right:"$",display:false}}],throwOnError:false}})}}
function render(){{
  const ms=all.filter(c=>c.status==='mastered').length;
  document.getElementById('mc').textContent=`Mastered: ${{ms}} / ${{all.length}}`;
  document.getElementById('pb').style.width=(all.length?Math.round(ms/all.length*100):0)+'%';
  document.getElementById('cd').classList.toggle('fl',fl);
  if(!idx.length){{document.getElementById('cnt').textContent='DONE';document.getElementById('b1').textContent='All cards mastered! Generate more fresh cards or sync 100% below.';document.getElementById('b2').textContent='Well done.';return}}
  if(pos>=idx.length)pos=0;if(pos<0)pos=idx.length-1;const c=all[idx[pos]];
  document.getElementById('cnt').textContent=`${{pos+1}} / ${{idx.length}}`;
  document.getElementById('t1').textContent=document.getElementById('t2').textContent=(c.tag||'CONCEPT').toUpperCase();
  const e1=document.getElementById('b1'),e2=document.getElementById('b2');e1.textContent=c.front;e2.textContent=c.back;math(e1);math(e2);
}}
function flp(){{fl=!fl;document.getElementById('cd').classList.toggle('fl',fl)}}
function nxt(){{fl=false;pos=(pos+1)%Math.max(1,idx.length);render()}}
function prv(){{fl=false;pos=(pos-1+Math.max(1,idx.length))%Math.max(1,idx.length);render()}}
function rt(lv){{if(!idx.length)return;all[idx[pos]].status=lv;persist();if(unm&&lv==='mastered'){{idx=all.map((_,i)=>i).filter(i=>all[i].status!=='mastered');fl=false;render()}}else nxt()}}
function shf(){{for(let i=idx.length-1;i>0;i--){{const j=Math.floor(Math.random()*(i+1));[idx[i],idx[j]]=[idx[j],idx[i]]}}pos=0;fl=false;render()}}
function tf(){{unm=!unm;document.getElementById('fbtn').textContent=unm?'Unmastered Only':'All Cards';idx=unm?all.map((_,i)=>i).filter(i=>all[i].status!=='mastered'):all.map((_,i)=>i);pos=0;fl=false;render()}}
window.addEventListener('keydown',e=>{{if(e.code==='Space'){{e.preventDefault();flp()}}else if(e.code==='ArrowRight')nxt();else if(e.code==='ArrowLeft')prv();else if(e.key==='1')rt('hard');else if(e.key==='2')rt('good');else if(e.key==='3')rt('mastered')}});
window.addEventListener('load',render);render();
</script></body></html>""", height=430)


def render_browser_tts_button(script_text: str, t: dict):
    safe_json = json.dumps(script_text).replace("</", "<\\/")
    components.html(f"""<div style="display:flex;gap:8px;font-family:system-ui,sans-serif;">
<button onclick="sp()" style="flex:1;padding:10px 16px;border-radius:999px;border:1px solid {t['border']};background:{t['surface_alt_solid']};color:{t['text']};font-weight:600;cursor:pointer;font-size:13px;">Instant Browser Read-Aloud (Zero Quota)</button>
<button onclick="window.speechSynthesis.cancel()" style="padding:10px 16px;border-radius:999px;border:1px solid {t['border']};background:transparent;color:{t['muted']};cursor:pointer;font-size:13px;">Stop</button>
</div><script>const txt={safe_json};function sp(){{window.speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(txt);u.rate=1.02;window.speechSynthesis.speak(u)}}</script>""", height=52)


def render_visual_chart(vc: VisualChart, t: dict):
    n = min(len(vc.x_values), len(vc.y_values))
    if n < 2:
        st.caption("Insufficient data points for visualization.")
        return
    xs_raw, ys = vc.x_values[:n], vc.y_values[:n]
    fig = go.Figure()
    if vc.chart_type.lower() == "bar":
        fig.add_trace(go.Bar(x=xs_raw, y=ys, marker_color=t["accent"], marker_line=dict(color=t["accent_2"], width=1.2)))
    else:
        try:
            xs = [float(x) for x in xs_raw]
        except ValueError:
            xs = xs_raw
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines+markers", line=dict(color=t["accent"], width=3, shape="spline"), marker=dict(size=7, color=t["amber"]), fill="tozeroy", fillcolor=t["accent_soft"]))
    fig.update_layout(template=t["plot_template"], paper_bgcolor=t["plot_bg"], plot_bgcolor=t["plot_bg"], xaxis_title=vc.x_label, yaxis_title=vc.y_label, hovermode="x unified", height=305, margin=dict(l=20, r=20, t=20, b=35))
    st.plotly_chart(fig, use_container_width=True)


def render_empty_state(title: str, subtitle: str):
    _, mid, _ = st.columns([1, 2.2, 1])
    with mid:
        with st.container(border=True):
            st.markdown(f"<div style='text-align:center;padding:1.2rem 0.5rem;'><h3>{esc(title)}</h3><p style='opacity:0.78;'>{esc(subtitle)}</p></div>", unsafe_allow_html=True)
            if st.button("Go to Forge Studio", icon=":material/auto_awesome:", type="primary", use_container_width=True):
                st.session_state._pending_workspace = "Forge"
                st.rerun()


# =========================================================
# 5. SESSION STATE, SYNC CALLBACKS & SIDEBAR
# =========================================================
WORKSPACES = ["Forge", "Atlas", "Recall", "Feynman", "Arena", "Audio", "Lab"]
INIT_STATE = {
    "theme_name": "Midnight Aurora", "backdrop_mode": "Neural Constellation + Photo", "cursor_aura": True, "custom_bg_url": "",
    "workspace": "Forge", "workspace_nav": "Forge", "_pending_workspace": None, "_pending_reset": False,
    "_pending_source_text": None, "_pending_forge_mode": None, "_pending_clear_lab": False,
    "academic_level": LEVEL_OPTIONS[0], "discipline": DISCIPLINE_OPTIONS[1], "course_focus": "", "assessment_goal": GOAL_OPTIONS[0],
    "q_count": 6, "arena_diff_mix": "Balanced Mix",
    "model_choice": MODEL_SELECTOR_OPTIONS[0], "last_used_model": "Free Tier Auto",
    "module": None, "source_files": [], "source_text": "", "web_context": "",
    "forge_input_mode": "Notes / Paper Text", "topic_name_draft": "", "extra_focus_draft": "",
    "exam_answers": {}, "exam_submitted": False, "exam_accuracy_pct": 0, "best_exam_accuracy_pct": 0,
    "exam_attempt_num": 1, "exam_set_focus": "", "seen_exam_questions": [],
    "mistake_vault": [], "recovery_drill": None, "recovery_answers": {}, "recovery_submitted": False,
    "recovery_accuracy_pct": 0, "recovery_attempt_num": 1,
    "recall_mastered_pct": 0, "deck_version": 1,
    "feynman_eval": None, "feynman_target_concept": None, "feynman_challenge": None, "seen_feynman_challenges": [],
    "podcast_script": "", "podcast_audio": None, "tutor_messages": [], "_queued_lab_query": None, "atlas_visited": False,
}
for k, v in INIT_STATE.items():
    if k not in st.session_state:
        st.session_state[k] = v

# Pre-widget pending hooks (prevents StreamlitAPIException on widget keys)
if st.session_state._pending_reset:
    kt, kb = st.session_state.theme_name, st.session_state.backdrop_mode
    for k, v in INIT_STATE.items():
        st.session_state[k] = v
    for wk in ("sidebar_q_slider", "arena_q_slider", "forge_source_input", "forge_topic_input", "forge_focus_input", "forge_mode_radio", "lab_prompt_input"):
        st.session_state.pop(wk, None)
    st.session_state.theme_name, st.session_state.backdrop_mode = kt, kb

if st.session_state._pending_source_text is not None:
    txt = st.session_state._pending_source_text
    st.session_state.source_text = txt
    st.session_state.forge_source_input = txt
    st.session_state._pending_source_text = None

if st.session_state._pending_forge_mode is not None:
    st.session_state.forge_input_mode = st.session_state._pending_forge_mode
    st.session_state.forge_mode_radio = st.session_state._pending_forge_mode
    st.session_state._pending_forge_mode = None

if st.session_state._pending_clear_lab:
    st.session_state.lab_prompt_input = ""
    st.session_state._pending_clear_lab = False

if st.session_state.academic_level not in LEVEL_OPTIONS:
    st.session_state.academic_level = LEVEL_OPTIONS[0]
if st.session_state.discipline not in DISCIPLINE_OPTIONS:
    st.session_state.discipline = DISCIPLINE_OPTIONS[1]
if st.session_state.assessment_goal not in GOAL_OPTIONS:
    st.session_state.assessment_goal = GOAL_OPTIONS[0]
if st.session_state.model_choice not in MODEL_SELECTOR_OPTIONS:
    st.session_state.model_choice = MODEL_SELECTOR_OPTIONS[0]
if st.session_state._pending_workspace:
    st.session_state.workspace = st.session_state._pending_workspace
    st.session_state.workspace_nav = st.session_state._pending_workspace
    st.session_state._pending_workspace = None


def sync_q_count(source_key: str):
    """Keeps sidebar and Arena question-count sliders locked in two-way sync."""
    val = int(st.session_state[source_key])
    st.session_state.q_count = val
    for other in ("sidebar_q_slider", "arena_q_slider"):
        if other != source_key:
            st.session_state[other] = val


with st.sidebar:
    st.markdown("### ◈ JADU Studio")
    st.caption("Free-Tier Engine · Academic Profile · Vault")

    with st.expander("Academic Profile", icon=":material/school:", expanded=True):
        level_key = st.selectbox("Academic Level", LEVEL_OPTIONS, index=LEVEL_OPTIONS.index(st.session_state.academic_level))
        st.session_state.academic_level = level_key
        academic_level = LEVEL_MAP[level_key]

        discipline = st.selectbox("Field / Discipline", DISCIPLINE_OPTIONS, index=DISCIPLINE_OPTIONS.index(st.session_state.discipline))
        st.session_state.discipline = discipline

        course_focus = st.text_input("Course / Specialization", value=st.session_state.course_focus, placeholder="e.g., Quantum Mechanics II")
        st.session_state.course_focus = course_focus
        subject_label = course_focus.strip() or discipline

        goal_key = st.selectbox("Goal / Target", GOAL_OPTIONS, index=GOAL_OPTIONS.index(st.session_state.assessment_goal))
        st.session_state.assessment_goal = goal_key
        assessment_goal = GOAL_MAP[goal_key]

        if "sidebar_q_slider" not in st.session_state:
            st.session_state.sidebar_q_slider = int(st.session_state.q_count)
        q_count = st.slider(
            "Default Exam Questions",
            3,
            15,
            key="sidebar_q_slider",
            on_change=sync_q_count,
            args=("sidebar_q_slider",),
        )

    with st.expander("Gemini Free-Tier Engine", icon=":material/tune:", expanded=False):
        model_choice = st.selectbox("Model", MODEL_SELECTOR_OPTIONS, index=MODEL_SELECTOR_OPTIONS.index(st.session_state.model_choice))
        st.session_state.model_choice = model_choice
        thinking_depth = st.select_slider("Reasoning Depth", options=["LOW", "MEDIUM", "HIGH"], value="LOW")
        api_key = resolve_api_key()
        if not api_key:
            api_key = st.text_input("Gemini API Key", type="password")

    with st.expander("Study Vault (Save / Load)", icon=":material/folder:", expanded=False):
        if st.session_state.module is not None:
            safe_name = "".join(c if c.isalnum() else "_" for c in st.session_state.module.title.lower())[:26]
            st.download_button("Save Session (.json)", icon=":material/download:", data=export_vault_json(level_key, discipline, course_focus, goal_key), file_name=f"jadu_{safe_name}.json", mime="application/json", use_container_width=True)
        loaded_vault = st.file_uploader("Load Saved Session (.json)", type=["json"], key="vault_loader")
        if loaded_vault is not None and st.button("Restore Into Studio", use_container_width=True):
            try:
                data = json.loads(loaded_vault.getvalue().decode("utf-8"))
                if data.get("module"):
                    st.session_state.module = sanitize_module(StudyModule.model_validate(data["module"]))
                if data.get("feynman_eval"):
                    st.session_state.feynman_eval = FeynmanEvaluation.model_validate(data["feynman_eval"])
                st.session_state.mistake_vault = data.get("mistake_vault", [])
                st.session_state.podcast_script = data.get("podcast_script", "")
                st.session_state._pending_source_text = data.get("source_text", "")
                st.session_state.seen_exam_questions = data.get("seen_exam_questions", [])
                prof = data.get("profile", {})
                if prof.get("academic_level") in LEVEL_OPTIONS:
                    st.session_state.academic_level = prof["academic_level"]
                if prof.get("discipline") in DISCIPLINE_OPTIONS:
                    st.session_state.discipline = prof["discipline"]
                if prof.get("assessment_goal") in GOAL_OPTIONS:
                    st.session_state.assessment_goal = prof["assessment_goal"]
                st.session_state.course_focus = prof.get("course_focus", "")
                ms = data.get("mastery_state", {})
                if ms:
                    st.session_state.atlas_visited = bool(ms.get("atlas_visited", True))
                    st.session_state.recall_mastered_pct = int(ms.get("recall_mastered_pct", 0))
                    st.session_state.exam_submitted = bool(ms.get("exam_submitted", False))
                    st.session_state.exam_accuracy_pct = int(ms.get("exam_accuracy_pct", 0))
                    st.session_state.best_exam_accuracy_pct = int(ms.get("best_exam_accuracy_pct", st.session_state.exam_accuracy_pct))
                    st.session_state.exam_attempt_num = int(ms.get("exam_attempt_num", 1))
                    st.session_state.recovery_submitted = bool(ms.get("recovery_submitted", False))
                    st.session_state.recovery_accuracy_pct = int(ms.get("recovery_accuracy_pct", 0))
                    st.session_state.tutor_messages = ms.get("tutor_messages", [])
                st.session_state._pending_workspace = "Atlas"
                st.toast("Study Vault restored!")
                st.rerun()
            except Exception as exc:
                st.error(f"Invalid session file: {exc}")

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    if st.button("Reset Workspace", icon=":material/refresh:", use_container_width=True):
        st.session_state._pending_reset = True
        st.rerun()

t = THEMES[st.session_state.theme_name]
active_tab_fg = "#FFFFFF" if t["mode"] == "dark" else t["accent"]
bg_photo = st.session_state.custom_bg_url.strip() or BACKDROP_PHOTOS[st.session_state.theme_name]
use_photo = st.session_state.backdrop_mode in ("Neural Constellation + Photo", "Atmospheric Photo Only")
use_constellation = st.session_state.backdrop_mode in ("Neural Constellation + Photo", "Neural Constellation Only")
bg_before_css = (
    f"background-color:{t['bg_base']};background-image:{t['bg_overlay']},url('{bg_photo}');background-size:cover;background-position:center;"
    if use_photo else f"background-color:{t['bg_base']};background-image:{t['bg_overlay']};"
)


# =========================================================
# 6. ORBITAL GLASS CSS & ATMOSPHERE MOUNT
# =========================================================
st.markdown(f"""<style>
@import url('[https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap](https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap)');
html,body,[class*="css"]{{font-family:'Plus Jakarta Sans',-apple-system,sans-serif!important;color:{t['text']}}}
code,pre,.mono{{font-family:'JetBrains Mono',monospace!important}}
@keyframes auroraFlow{{0%{{background-position:0% 50%}}50%{{background-position:100% 50%}}100%{{background-position:0% 50%}}}}
@keyframes fadeSlideUp{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:translateY(0)}}}}
.stApp{{background:transparent!important;color:{t['text']}}}
.stApp::before{{content:"";position:fixed;inset:0;z-index:-1;{bg_before_css}transform:translateZ(0);pointer-events:none}}
[data-testid="stAppViewContainer"],[data-testid="stMain"]{{position:relative;z-index:1;background:transparent!important}}
header[data-testid="stHeader"]{{background:transparent!important}}footer{{visibility:hidden}}
.block-container{{max-width:1120px;padding-top:1.05rem;padding-bottom:3.5rem}}
::-webkit-scrollbar{{width:7px;height:7px}}::-webkit-scrollbar-thumb{{background:{t['border']};border-radius:999px}}::-webkit-scrollbar-thumb:hover{{background:{t['accent']}}}
[data-testid="stSidebar"]{{background:{t['surface_solid']}!important;z-index:5}}
[data-testid="stSidebar"][aria-expanded="true"]{{width:348px!important;min-width:340px!important;max-width:370px!important;border-right:1px solid {t['border']}!important}}
[data-testid="stSidebar"][aria-expanded="false"]{{min-width:0!important;max-width:0!important;width:0!important;border-right:none!important;overflow:hidden!important}}
[data-testid="stSidebarContent"]{{height:100vh!important;overflow-y:auto!important;overflow-x:hidden!important;padding-bottom:2.5rem!important}}
[data-testid="stSidebarUserContent"]{{padding:.9rem .9rem 2.5rem!important}}
[data-testid="stSidebar"] [data-testid="stExpander"]{{background:{t['surface_alt_solid']}!important;border:1px solid {t['border']}!important;border-radius:18px!important;margin-bottom:.6rem!important;overflow:visible!important}}
[data-testid="stSidebar"] [data-testid="stExpanderDetails"]{{padding:.35rem .72rem .85rem!important}}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] label,[data-testid="stSidebar"] span,[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3,.stMarkdown,.stMarkdown p,.stMarkdown li,label,h1,h2,h3,h4{{color:{t['text']}!important}}
[data-testid="stCaptionContainer"] p{{color:{t['muted']}!important}}
.brand-mark{{font-size:1.32rem;font-weight:800;letter-spacing:-.025em;color:{t['text']};line-height:1.15;display:flex;align-items:center;gap:6px}}
.brand-mark .diamond{{color:{t['accent']};text-shadow:0 0 12px rgba({t['accent_rgb']},.6)}}
.brand-mark span.os{{background:linear-gradient(135deg,{t['accent']},{t['accent_2']});-webkit-background-clip:text;-webkit-text-fill-color:transparent}}
.free-badge{{font-family:'JetBrains Mono',monospace;font-size:.64rem;font-weight:700;padding:2px 8px;border-radius:999px;background:{t['accent_soft']};border:1px solid rgba({t['accent_rgb']},.45);color:{t['accent']};text-transform:uppercase}}
.brand-meta{{font-size:.77rem;color:{t['muted']};margin-top:2px}}
.mpr{{margin-bottom:8px}}.mph{{display:flex;justify-content:space-between;font-size:.79rem;margin-bottom:3px;color:{t['text']}}}
.mpt{{width:100%;height:6px;background:{t['border']};border-radius:999px;overflow:hidden}}.mpf{{height:100%;background:linear-gradient(90deg,{t['accent']},{t['accent_2']});border-radius:999px}}
.forge-hero{{text-align:center;margin:.9rem auto 1.15rem;max-width:720px;animation:fadeSlideUp .42s ease-out}}
.forge-title{{font-size:clamp(2.1rem,4.3vw,3.05rem);font-weight:800;letter-spacing:-.038em;line-height:1.12;margin:0;background:linear-gradient(95deg,{t['accent']} 0%,#60A5FA 35%,{t['accent_2']} 68%,{t['accent']} 100%);background-size:220% auto;-webkit-background-clip:text;-webkit-text-fill-color:transparent;animation:auroraFlow 7s ease infinite}}
.forge-sub{{color:{t['muted']};font-size:.94rem;line-height:1.52;margin-top:.48rem}}
[data-testid="stVerticalBlockBorderWrapper"]{{background:{t['surface']}!important;backdrop-filter:blur({t['blur']});-webkit-backdrop-filter:blur({t['blur']});border:1px solid {t['border']}!important;border-radius:26px!important;padding:1.25rem 1.4rem!important;box-shadow:0 22px 52px rgba(0,0,0,.28),inset 0 1px 0 rgba(255,255,255,.14);transition:border-color .22s ease,box-shadow .22s ease;animation:fadeSlideUp .35s ease-out}}
[data-testid="stVerticalBlockBorderWrapper"]:hover{{border-color:{t['border_hover']}!important;box-shadow:0 24px 58px rgba(0,0,0,.34),0 0 26px rgba({t['accent_rgb']},.14),inset 0 1px 0 rgba(255,255,255,.20)}}

/* === FLOATING WORKSPACE PILL DOCK === */
div[data-testid="stSegmentedControl"],div[data-testid="stButtonGroup"]{{display:flex!important;justify-content:center!important;width:100%!important}}
div[data-testid="stSegmentedControl"]>div,div[data-testid="stButtonGroup"]>div{{background:{t['surface']}!important;backdrop-filter:blur({t['blur']});border:1px solid {t['border']}!important;border-radius:999px!important;padding:4px 5px!important;gap:5px!important;box-shadow:0 12px 30px rgba(0,0,0,.24),inset 0 1px 0 rgba(255,255,255,.12)}}
div[data-testid="stSegmentedControl"] button:not([data-testid*="Active"]):not([aria-pressed="true"]):not([aria-checked="true"]),
div[data-testid="stButtonGroup"] button:not([data-testid*="Active"]):not([aria-pressed="true"]):not([aria-checked="true"]){{
  border-radius:999px!important;border:1px solid transparent!important;background:transparent!important;color:{t['muted']}!important;font-weight:600!important;font-size:.84rem!important;padding:.38rem .96rem!important;min-height:2.18rem!important;transition:all .16s ease!important
}}
div[data-testid="stSegmentedControl"] button:not([data-testid*="Active"]):not([aria-pressed="true"]):not([aria-checked="true"]):hover,
div[data-testid="stButtonGroup"] button:not([data-testid*="Active"]):not([aria-pressed="true"]):not([aria-checked="true"]):hover{{
  color:{t['text']}!important;background:{t['pill_bg']}!important;border-color:{t['border']}!important
}}
div[data-testid="stSegmentedControl"] button[data-testid*="Active"],
div[data-testid="stButtonGroup"] button[data-testid*="Active"],
div[data-testid="stSegmentedControl"] button[aria-pressed="true"],
div[data-testid="stButtonGroup"] button[aria-pressed="true"],
div[data-testid="stSegmentedControl"] button[aria-checked="true"],
div[data-testid="stButtonGroup"] button[aria-checked="true"],
div[data-testid="stButtonGroup"] button[kind="segmented_controlActive"]{{
  border-radius:999px!important;padding:.38rem .96rem!important;min-height:2.18rem!important;font-weight:700!important;font-size:.84rem!important;
  background:linear-gradient(135deg,rgba({t['accent_rgb']},.34),rgba({t['accent2_rgb']},.30))!important;
  color:{active_tab_fg}!important;border:1.5px solid {t['accent']}!important;
  box-shadow:0 0 20px rgba({t['accent_rgb']},.48),inset 0 1px 0 rgba(255,255,255,.38)!important
}}
div[data-testid="stSegmentedControl"] button[data-testid*="Active"] *,
div[data-testid="stButtonGroup"] button[data-testid*="Active"] *,
div[data-testid="stSegmentedControl"] button[aria-pressed="true"] *,
div[data-testid="stButtonGroup"] button[aria-pressed="true"] *,
div[data-testid="stSegmentedControl"] button[aria-checked="true"] *,
div[data-testid="stButtonGroup"] button[aria-checked="true"] *{{color:{active_tab_fg}!important}}

[data-testid="stRadio"] [role="radiogroup"]{{gap:8px!important;flex-wrap:wrap!important}}
[data-testid="stRadio"] [role="radiogroup"]>label{{background:{t['pill_bg']}!important;border:1px solid {t['border']}!important;border-radius:999px!important;padding:.36rem .95rem!important;margin:0!important;transition:all .16s ease!important}}
[data-testid="stRadio"] [role="radiogroup"]>label:has(input:checked){{background:rgba({t['accent_rgb']},.16)!important;border-color:{t['accent']}!important;box-shadow:0 0 14px rgba({t['accent_rgb']},.26)!important}}
[data-testid="stRadio"] [role="radiogroup"]>label>div:first-child{{border-color:{t['accent']}!important}}
[data-testid="stRadio"] [role="radiogroup"]>label:has(input:checked)>div:first-child{{background-color:{t['accent']}!important}}
[data-testid="stCheckbox"]{{display:flex;justify-content:flex-end}}
[data-testid="stCheckbox"] label{{background:{t['pill_bg']}!important;border:1px solid {t['border']}!important;border-radius:999px!important;padding:.34rem .9rem!important;gap:.5rem!important}}
[data-testid="stCheckbox"] label:has(input:checked){{border-color:{t['accent']}!important;background:rgba({t['accent_rgb']},.14)!important}}
[data-testid="stCheckbox"] label:has(input:checked)>div:first-child{{background-color:{t['accent']}!important}}
[data-testid="stTextInput"] [data-baseweb="input"]{{background-color:{t['surface_alt']}!important;border:1px solid {t['border']}!important;border-radius:999px!important;padding:.08rem .35rem!important}}
[data-testid="stTextInput"] [data-baseweb="input"]:focus-within,[data-testid="stTextArea"] [data-baseweb="textarea"]:focus-within{{border-color:{t['accent']}!important;box-shadow:0 0 0 2px rgba({t['accent_rgb']},.24)!important}}
[data-testid="stTextArea"] [data-baseweb="textarea"]{{background-color:{t['surface_alt']}!important;border:1px solid {t['border']}!important;border-radius:18px!important}}
[data-testid="stTextInput"] [data-baseweb="base-input"],[data-testid="stTextInput"] input,[data-testid="stTextArea"] [data-baseweb="base-input"],[data-testid="stTextArea"] textarea{{background:transparent!important;border:none!important;box-shadow:none!important;color:{t['text']}!important;font-size:.93rem!important}}
.stTextArea textarea::placeholder,.stTextInput input::placeholder{{color:{t['muted']}!important;opacity:.85}}
div[data-baseweb="select"]>div{{background-color:{t['surface_alt']}!important;color:{t['text']}!important;border:1px solid {t['border']}!important;border-radius:999px!important;padding-left:.55rem!important;min-height:2.45rem!important;font-size:.88rem!important}}
div[data-baseweb="popover"]>div{{background-color:{t['surface_solid']}!important;border:1px solid {t['border']}!important;border-radius:18px!important;box-shadow:0 18px 46px rgba(0,0,0,.40)!important}}
ul[role="listbox"]{{padding:4px!important}}
ul[role="listbox"] li[role="option"]{{white-space:normal!important;word-break:break-word!important;height:auto!important;min-height:36px!important;line-height:1.35!important;padding:7px 12px!important;border-radius:10px!important;font-size:.87rem!important;color:{t['text']}!important}}
ul[role="listbox"] li[role="option"]:hover{{background:rgba({t['accent_rgb']},.14)!important}}
button[data-testid="stBaseButton-primary"],.stButton button[kind="primary"]{{background:linear-gradient(95deg,{t['accent']} 0%,#3B82F6 48%,{t['accent_2']} 100%)!important;color:#FFFFFF!important;border:1px solid rgba(255,255,255,.30)!important;border-radius:999px!important;font-weight:700!important;font-size:.92rem!important;min-height:2.85rem!important;box-shadow:0 0 28px rgba({t['accent_rgb']},.44),0 8px 20px rgba(0,0,0,.26),inset 0 1px 0 rgba(255,255,255,.48)!important;transition:all .15s ease!important}}
button[data-testid="stBaseButton-primary"]:hover,.stButton button[kind="primary"]:hover{{transform:translateY(-2px)!important;filter:brightness(1.07)!important;box-shadow:0 0 36px rgba({t['accent_rgb']},.65),0 12px 26px rgba(0,0,0,.30)!important}}
button[data-testid="stBaseButton-secondary"],.stButton button[kind="secondary"],[data-testid="stDownloadButton"] button,[data-testid="stPopover"] button{{background:{t['btn_bg']}!important;backdrop-filter:blur(10px);color:{t['text']}!important;border:1px solid {t['border']}!important;border-radius:999px!important;font-weight:600!important;font-size:.84rem!important;min-height:2.52rem!important;padding:.4rem .95rem!important;box-shadow:0 4px 14px rgba(0,0,0,.16),inset 0 1px 0 rgba(255,255,255,.12)!important;transition:all .16s ease!important}}
button[data-testid="stBaseButton-secondary"]:hover,.stButton button[kind="secondary"]:hover,[data-testid="stDownloadButton"] button:hover,[data-testid="stPopover"] button:hover{{background:{t['btn_hover']}!important;border-color:{t['accent']}!important;color:{t['accent']}!important;box-shadow:0 0 18px rgba({t['accent_rgb']},.28)!important;transform:translateY(-1.5px)!important}}
.stTabs [data-baseweb="tab-list"]{{gap:6px;background:{t['surface']};padding:5px;border-radius:999px;border:1px solid {t['border']};width:fit-content}}
.stTabs [data-baseweb="tab"]{{border-radius:999px!important;padding:.42rem 1rem!important;color:{t['muted']}!important;font-weight:600;border:1px solid transparent!important}}
.stTabs [data-baseweb="tab"][aria-selected="true"]{{background:linear-gradient(135deg,rgba({t['accent_rgb']},.30),rgba({t['accent2_rgb']},.28))!important;color:{active_tab_fg}!important;border:1.5px solid {t['accent']}!important;box-shadow:0 0 14px rgba({t['accent_rgb']},.32)!important}}
.stTabs [data-baseweb="tab"][aria-selected="true"] p{{color:{active_tab_fg}!important}}
.stTabs [data-baseweb="tab-highlight"]{{display:none!important}}
[data-testid="stProgressBar"]>div>div>div{{background:linear-gradient(90deg,{t['accent']},{t['accent_2']})!important;border-radius:999px!important}}
.kpi-card{{background:{t['surface']};backdrop-filter:blur({t['blur']});border:1px solid {t['border']};border-radius:22px;padding:.95rem 1.2rem;box-shadow:0 10px 26px rgba(0,0,0,.16);transition:border-color .16s ease,transform .16s ease}}
.kpi-card:hover{{border-color:{t['accent']};transform:translateY(-2px)}}
.kpi-val{{font-family:'JetBrains Mono',monospace;font-size:1.45rem;font-weight:700;color:{t['accent']}}}
.kpi-lbl{{font-size:.72rem;text-transform:uppercase;letter-spacing:.08em;color:{t['muted']};margin-top:2px}}
.os-chip{{font-family:'JetBrains Mono',monospace;font-size:.73rem;padding:.28rem .75rem;border-radius:999px;background:{t['pill_bg']};border:1px solid {t['border']};color:{t['muted']}}}
.prereq-bar{{display:flex;flex-wrap:wrap;align-items:center;gap:.45rem;margin:.5rem 0 1.1rem}}
.callout-amber{{background:{t['amber_soft']};border-left:3px solid {t['amber']};padding:.7rem 1rem;border-radius:0 14px 14px 0;margin-top:.6rem;font-size:.9rem;color:{t['text']}}}
.callout-accent{{background:{t['accent_soft']};border-left:3px solid {t['accent']};padding:.7rem 1rem;border-radius:0 14px 14px 0;margin-top:.6rem;font-size:.9rem;color:{t['text']}}}
.subtle-sep{{height:1px;background:linear-gradient(90deg,transparent,{t['border']},transparent);margin:.45rem 0 .85rem}}
@media(max-width:768px){{.block-container{{padding:.8rem .75rem 3.2rem!important}}[data-testid="stVerticalBlockBorderWrapper"]{{padding:.95rem!important;border-radius:20px!important}}}}
</style>""", unsafe_allow_html=True)

inject_interactive_atmosphere(t, enable_constellation=use_constellation, enable_cursor=st.session_state.cursor_aura)


# =========================================================
# 7. TOP BAR (MASTERY + LIVE FOCUS CLOCK + THEME) & DOCK
# =========================================================
mod: StudyModule | None = st.session_state.module
mastery = compute_mastery_report()
mastery_pct = mastery["total"]

nav_brand, nav_ring, nav_focus, nav_theme = st.columns([2.45, 1.48, 1.15, 1.28], vertical_alignment="center")

with nav_brand:
    hint = f" · {mod.title[:22]}" if mod else ""
    st.markdown(
        f"<div class='brand-mark'><span class='diamond'>◈</span> JADU <span class='os'>OS</span> "
        f"<span class='free-badge'>{esc(st.session_state.last_used_model)}</span></div>"
        f"<div class='brand-meta'>{esc(level_key)} · {esc(subject_label)}{esc(hint)}</div>",
        unsafe_allow_html=True,
    )

with nav_ring:
    ring_svg = svg_circular_ring(mastery_pct, t["accent"], t["accent_2"], t["border"], size=36, stroke=3.2)
    r_c1, r_c2 = st.columns([0.46, 1.24], vertical_alignment="center")
    with r_c1:
        st.markdown(f"<div style='display:flex;justify-content:flex-end;'>{ring_svg}</div>", unsafe_allow_html=True)
    with r_c2:
        with st.popover(f"{mastery_pct}% · {mastery['rank']}", use_container_width=True):
            big_ring = svg_circular_ring(mastery_pct, t["accent"], t["accent_2"], t["border"], size=48, stroke=4.2)
            st.markdown(
                f"<div style='display:flex;align-items:center;gap:12px;margin-bottom:10px;'>{big_ring}"
                f"<div><div style='font-size:1.1rem;font-weight:800;'>{esc(mastery['rank'])} · {mastery_pct}%</div>"
                f"<div style='font-size:0.75rem;color:{t['muted']};'>Weighted Performance Mastery</div></div></div>",
                unsafe_allow_html=True,
            )
            for p_name, pts, max_pts in mastery["pillars"]:
                p_pct = int((pts / max_pts) * 100) if max_pts else 0
                st.markdown(
                    f"<div class='mpr'><div class='mph'><span>{esc(p_name)}</span>"
                    f"<span style='font-family:JetBrains Mono,monospace;color:{t['accent']};'>{pts}/{max_pts}</span></div>"
                    f"<div class='mpt'><div class='mpf' style='width:{p_pct}%;'></div></div></div>",
                    unsafe_allow_html=True,
                )
            st.caption(f"Next step: {mastery['next_label']}")
            if st.button(f"Jump to {mastery['next_ws']} →", key="mastery_next_cta", type="primary", use_container_width=True):
                st.session_state._pending_workspace = mastery["next_ws"]
                st.rerun()

with nav_focus:
    with st.popover("Focus · 25:00", icon=":material/timer:", use_container_width=True):
        render_focus_clock_widget(t)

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
        bg_opts = ["Neural Constellation + Photo", "Neural Constellation Only", "Atmospheric Photo Only", "Minimal Gradient"]
        bg_choice = st.selectbox("Backdrop Style", bg_opts, index=bg_opts.index(st.session_state.backdrop_mode), label_visibility="collapsed")
        if bg_choice != st.session_state.backdrop_mode:
            st.session_state.backdrop_mode = bg_choice
            st.rerun()
        aura_on = st.toggle("Interactive Cursor Aura", value=st.session_state.cursor_aura)
        if aura_on != st.session_state.cursor_aura:
            st.session_state.cursor_aura = aura_on
            st.rerun()
        custom_url = st.text_input("Custom Background URL", value=st.session_state.custom_bg_url, placeholder="Optional https://... image URL")
        if custom_url != st.session_state.custom_bg_url:
            st.session_state.custom_bg_url = custom_url
            st.rerun()
        st.caption("JS constellation & cursor aura run on same-origin hosts; sandboxed embeds use the ambient CSS backdrop.")

st.markdown("<div class='subtle-sep'></div>", unsafe_allow_html=True)

if hasattr(st, "segmented_control"):
    picked_ws = st.segmented_control("Workspace", WORKSPACES, format_func=lambda w: WORKSPACE_META[w], key="workspace_nav", label_visibility="collapsed")
    if picked_ws is None:
        st.session_state._pending_workspace = st.session_state.workspace
        st.rerun()
    st.session_state.workspace = picked_ws
else:
    st.session_state.workspace = st.radio("Workspace", WORKSPACES, format_func=lambda w: WORKSPACE_META[w], key="workspace_nav", horizontal=True, label_visibility="collapsed")


# =========================================================
# WORKSPACE 1: FORGE (PERSISTENT DRAFTS ACROSS TABS)
# =========================================================
if st.session_state.workspace == "Forge":
    st.markdown(
        '<div class="forge-hero"><h1 class="forge-title">What are we mastering today?</h1>'
        '<div class="forge-sub">Drop a paper, lecture notes, voice brief, or topic — JADU builds your interactive Atlas,<br/>3D Recall deck, Feynman defense, and timed exam.</div></div>',
        unsafe_allow_html=True,
    )
    _, center_col, _ = st.columns([0.55, 4.5, 0.55])
    with center_col:
        with st.container(border=True):
            if "forge_mode_radio" not in st.session_state:
                st.session_state.forge_mode_radio = st.session_state.forge_input_mode
            mc1, mc2 = st.columns([2.35, 1.05], vertical_alignment="center")
            with mc1:
                input_mode = st.radio(
                    "Mode",
                    ["Notes / Paper Text", "Topic Name Only"],
                    key="forge_mode_radio",
                    horizontal=True,
                    label_visibility="collapsed",
                )
                st.session_state.forge_input_mode = input_mode
            with mc2:
                use_web = st.toggle(":material/public: Web Grounding", value=False)

            if input_mode == "Topic Name Only":
                if "forge_topic_input" not in st.session_state:
                    st.session_state.forge_topic_input = st.session_state.topic_name_draft
                if "forge_focus_input" not in st.session_state:
                    st.session_state.forge_focus_input = st.session_state.extra_focus_draft
                topic_name = st.text_input(
                    "Topic",
                    key="forge_topic_input",
                    placeholder="e.g., Electric Charges & Fields, Transformer Attention, Black-Scholes PDE",
                    label_visibility="collapsed",
                )
                extra_focus = st.text_input(
                    "Focus",
                    key="forge_focus_input",
                    placeholder="Optional: emphasize proofs, boundary conditions, clinical differentials, or key cases...",
                    label_visibility="collapsed",
                )
                st.session_state.topic_name_draft = topic_name
                st.session_state.extra_focus_draft = extra_focus
                raw_text_input = f"Topic: {topic_name}\nFocus: {extra_focus}" if topic_name.strip() else ""
            else:
                if "forge_source_input" not in st.session_state:
                    st.session_state.forge_source_input = st.session_state.source_text
                raw_text_input = st.text_area(
                    "Source",
                    key="forge_source_input",
                    height=155,
                    label_visibility="collapsed",
                    placeholder="Paste lecture notes, a research abstract, textbook chapter, statute, or derivation here...",
                )
                st.session_state.source_text = raw_text_input

            prev_files = st.session_state.get("forge_uploader") or []
            prev_voice = st.session_state.get("forge_voice")
            tb1, tb2, tb3 = st.columns([1.25, 1.05, 1.65], vertical_alignment="center")
            with tb1:
                with st.popover(f"Files ({len(prev_files)})" if prev_files else "Attach PDF / Image", icon=":material/attach_file:", use_container_width=True):
                    uploaded = st.file_uploader("Academic Files", type=["pdf", "png", "jpg", "jpeg", "webp"], accept_multiple_files=True, key="forge_uploader", label_visibility="collapsed")
            with tb2:
                with st.popover("Voice Ready" if prev_voice is not None else "Voice Brief", icon=":material/mic:", use_container_width=True):
                    voice_note = st.audio_input("Voice Brief", key="forge_voice", label_visibility="collapsed") if hasattr(st, "audio_input") else None
            with tb3:
                forge_clicked = st.button("Forge Study Module", icon=":material/bolt:", type="primary", use_container_width=True)

        st.markdown(f"<div style='text-align:center;font-size:0.78rem;color:{t['muted']};margin:0.85rem 0 0.5rem;'>Try a higher-ed sample</div>", unsafe_allow_html=True)
        p_cols = st.columns(len(DOMAIN_PRESETS))
        for col, (p_lbl, p_data) in zip(p_cols, DOMAIN_PRESETS.items()):
            with col:
                if st.button(p_lbl, icon=p_data["icon"], key=f"preset_{p_lbl}", use_container_width=True):
                    st.session_state.academic_level = p_data["level"]
                    st.session_state.discipline = p_data["discipline"]
                    st.session_state.course_focus = p_data["course"]
                    st.session_state._pending_forge_mode = "Notes / Paper Text"
                    st.session_state._pending_source_text = p_data["text"]
                    st.toast(f"Loaded {p_lbl}")
                    st.rerun()

        if forge_clicked:
            if not api_key:
                st.error("API key missing. Add `GEMINI_KEY` in Streamlit Secrets or enter it in the sidebar.")
            elif not raw_text_input.strip() and not uploaded and not voice_note:
                st.warning("Enter a topic, paste notes, attach a PDF/image, or record a voice brief first.")
            else:
                with st.status("Forging Knowledge Atlas, 3D Recall Deck & Exam Arena...", expanded=True) as status:
                    try:
                        client = get_client(api_key)
                        parts, stored_files = [], []
                        for f in (uploaded or []):
                            raw, mime = f.getvalue(), f.type or "application/octet-stream"
                            stored_files.append((raw, mime, f.name))
                            parts.append(types.Part.from_bytes(data=raw, mime_type=mime))
                        if voice_note is not None:
                            vb = voice_note.getvalue()
                            stored_files.append((vb, "audio/wav", "voice_brief.wav"))
                            parts.append(types.Part.from_bytes(data=vb, mime_type="audio/wav"))

                        web_notes = ""
                        if use_web and raw_text_input.strip():
                            st.write("Running Google Search grounding...")
                            try:
                                gr, _ = generate_resilient(
                                    client,
                                    model_choice,
                                    f"Summarize verified principles and references at {academic_level} level in {subject_label} for: {raw_text_input[:450]}",
                                    use_search=True,
                                )
                                web_notes = gr.text or ""
                            except Exception:
                                st.write("Web grounding busy — continuing with core synthesis...")

                        parts.append(f"""You are a university professor in {subject_label}. Calibrate rigor strictly for {academic_level} targeting {assessment_goal}.
Analyze all provided text, files, audio, and web context and output a complete StudyModule JSON:
1. prerequisites: 3-5 assumed concepts.
2. mind_nodes (6-8) & mind_edges (6-10): logical map using IDs N1..N8 and categories core/principle/concept/pitfall.
3. visual_chart: 'line' with 12-16 accurate numeric points for STEM/quantitative topics, or 'bar' with 5-7 comparative items for qualitative/clinical/legal topics.
4. core_principles: 4-6 key formulas/theorems/frameworks (pure LaTeX without $ if math, else '') with exact scope/limits.
5. concepts: 4-5 deep conceptual breakdowns with real-world/research links and critical pitfalls.
6. flashcards: 6 active-recall flashcards.
7. exam_questions: Exactly {q_count} original MCQs mixing Foundational, Intermediate, and Advanced difficulty with 4 distinct options and valid 0-3 correct_index.
INPUT: {raw_text_input or "(Analyze attached files/audio)"}
WEB CONTEXT: {web_notes[:1800]}""")

                        new_mod, used_m = generate_structured(
                            client, model_choice, parts, StudyModule, depth=thinking_depth, status_logger=st.write
                        )
                        new_mod = sanitize_module(new_mod)

                        st.session_state.module = new_mod
                        st.session_state.source_files = stored_files
                        st.session_state.source_text = raw_text_input
                        st.session_state.web_context = web_notes
                        st.session_state.exam_answers = {}
                        st.session_state.exam_submitted = False
                        st.session_state.exam_accuracy_pct = 0
                        st.session_state.best_exam_accuracy_pct = 0
                        st.session_state.exam_attempt_num = 1
                        st.session_state.exam_set_focus = "Initial forged assessment"
                        st.session_state.seen_exam_questions = [q.question for q in new_mod.exam_questions]
                        st.session_state.mistake_vault = []
                        st.session_state.recovery_drill = None
                        st.session_state.recovery_answers = {}
                        st.session_state.recovery_submitted = False
                        st.session_state.recovery_accuracy_pct = 0
                        st.session_state.recovery_attempt_num = 1
                        st.session_state.recall_mastered_pct = 0
                        st.session_state.deck_version = 1
                        st.session_state.feynman_eval = None
                        st.session_state.feynman_challenge = None
                        st.session_state.seen_feynman_challenges = []
                        st.session_state.podcast_script = ""
                        st.session_state.podcast_audio = None
                        st.session_state.tutor_messages = []
                        st.session_state.atlas_visited = True
                        st.session_state._pending_workspace = "Atlas"

                        status.update(label=f"Module forged via {used_m}!", state="complete", expanded=False)
                        st.toast(f"Ready via {used_m}!")
                        st.rerun()
                    except Exception as e:
                        status.update(label="Forge paused", state="error", expanded=True)
                        st.error(friendly_error_message(e))


# =========================================================
# WORKSPACE 2: ATLAS (HTML-SAFE CALLOUTS + EDGE CASES)
# =========================================================
elif st.session_state.workspace == "Atlas":
    if not mod:
        render_empty_state("Knowledge Atlas", "Forge a topic or upload material to generate its concept graph, chart, and principle matrix.")
    else:
        st.session_state.atlas_visited = True
        tl, tr1, tr2 = st.columns([2.8, 0.95, 0.9], vertical_alignment="center")
        with tl:
            st.markdown(f"## {mod.title}")
            st.caption(mod.executive_brief)
        sf = "".join(c if c.isalnum() else "_" for c in subject_label.lower())[:24]
        with tr1:
            st.download_button("Print Sheet", icon=":material/print:", data=build_printable_html(mod, academic_level, subject_label, assessment_goal), file_name=f"jadu_{sf}_sheet.html", mime="text/html", use_container_width=True)
        with tr2:
            st.download_button("Notes .md", icon=":material/download:", data=build_markdown_export(mod, academic_level, subject_label, assessment_goal), file_name=f"jadu_{sf}_notes.md", mime="text/markdown", use_container_width=True)

        if mod.prerequisites:
            pills = "".join(f"<span class='os-chip'>{esc(p)}</span>" for p in mod.prerequisites)
            st.markdown(f"<div class='prereq-bar'><span style='font-size:.74rem;color:{t['muted']};text-transform:uppercase;'>Prerequisites</span> {pills}</div>", unsafe_allow_html=True)

        for col, val, lbl in zip(st.columns(4), [f"{mod.estimated_read_mins}m", len(mod.core_principles), len(mod.flashcards), f"{mastery_pct}%"], ["Read Time", "Principles", "Recall Cards", f"Mastery · {mastery['rank']}"]):
            col.markdown(f"<div class='kpi-card'><div class='kpi-val'>{esc(val)}</div><div class='kpi-lbl'>{esc(lbl)}</div></div>", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        v1, v2 = st.columns([1.15, 1], gap="large")
        with v1:
            with st.container(border=True):
                st.markdown("#### Concept Dependency Map")
                st.caption("Accent = Core · Amber = Principle · Red = Pitfall")
                try:
                    st.graphviz_chart(build_graphviz_dot(mod, t), use_container_width=True)
                except Exception:
                    for e in mod.mind_edges:
                        st.markdown(f"- `{e.source}` — *{e.relation}* → `{e.target}`")
        with v2:
            with st.container(border=True):
                st.markdown(f"#### {mod.visual_chart.title}")
                render_visual_chart(mod.visual_chart, t)
                st.markdown(f"<div class='callout-accent'><b>Insight:</b> {esc(mod.visual_chart.highlight_note)}</div>", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        ql = st.text_input("Filter Atlas", placeholder="Search formulas, theorems, or concepts...", label_visibility="collapsed").strip().lower()
        fps = [p for p in mod.core_principles if not ql or ql in (p.name + p.core_statement + p.scope_and_limits + p.latex).lower()]
        fcs = [c for c in mod.concepts if not ql or ql in (c.heading + c.summary + c.real_world_or_research_link + c.critical_pitfall).lower()]

        st.markdown(f"### Core Formulas, Theorems & Frameworks ({len(fps)})")
        for i in range(0, len(fps), 2):
            for col, pr in zip(st.columns(2, gap="medium"), fps[i:i + 2]):
                with col:
                    with st.container(border=True):
                        st.markdown(f"**{pr.name}**")
                        if pr.latex.strip():
                            st.latex(clean_latex(pr.latex))
                            with st.expander("Copy LaTeX"):
                                st.code(clean_latex(pr.latex), language="latex")
                        st.markdown(pr.core_statement)
                        st.markdown(f"<div class='callout-amber'><b>Scope & Limits:</b> {esc(pr.scope_and_limits)}</div>", unsafe_allow_html=True)

        ch_l, ch_r = st.columns([2.6, 1.2], vertical_alignment="center")
        with ch_l:
            st.markdown(f"### Conceptual Architecture ({len(fcs)})")
        with ch_r:
            if st.button("+2 Deep Edge Cases", icon=":material/add_circle:", use_container_width=True):
                if not api_key:
                    st.error("API key missing.")
                else:
                    with st.spinner("Generating 2 fresh advanced concepts & edge cases..."):
                        try:
                            existing_heads = "; ".join(c.heading for c in mod.concepts)
                            prompt = (
                                f"For the {academic_level} {subject_label} topic '{mod.title}' ({assessment_goal}), "
                                f"generate 2 brand-new advanced DeepConcept entries covering subtle edge cases, worked applications, "
                                f"or non-obvious extensions. Do NOT repeat any of these existing concepts: {existing_heads}."
                            )
                            batch, um = generate_structured(get_client(api_key), model_choice, prompt, ConceptBatch, depth="LOW")
                            mod.concepts.extend(batch.concepts)
                            st.toast(f"Added {len(batch.concepts)} fresh edge-case concepts via {um}!")
                            st.rerun()
                        except Exception as e:
                            st.error(friendly_error_message(e))

        for idx, cp in enumerate(fcs, 1):
            with st.container(border=True):
                st.markdown(f"#### {idx}. {cp.heading}")
                st.markdown(cp.summary)
                st.markdown(f"<div class='callout-accent'><b>Application & Research:</b> {esc(cp.real_world_or_research_link)}</div>", unsafe_allow_html=True)
                st.markdown(f"<div class='callout-amber'><b>Critical Pitfall:</b> {esc(cp.critical_pitfall)}</div>", unsafe_allow_html=True)
                st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                qa1, qa2, _ = st.columns([1.2, 1.2, 1.6])
                with qa1:
                    if st.button("Defend in Feynman", icon=":material/record_voice_over:", key=f"jf_{idx}", use_container_width=True):
                        st.session_state.feynman_target_concept = cp.heading
                        st.session_state.feynman_challenge = None
                        st.session_state._pending_workspace = "Feynman"
                        st.rerun()
                with qa2:
                    if st.button("Deep-Dive in Lab", icon=":material/science:", key=f"jl_{idx}", use_container_width=True):
                        st.session_state._queued_lab_query = f"Give me a deep-dive explanation and tough edge-case question on '{cp.heading}' in {mod.title}."
                        st.session_state._pending_workspace = "Lab"
                        st.rerun()


# =========================================================
# WORKSPACE 3: 3D RECALL (WITH FRESH CARD GENERATOR)
# =========================================================
elif st.session_state.workspace == "Recall":
    if not mod or not mod.flashcards:
        render_empty_state("3D Active-Recall Deck", "Forge a study module first to generate an interactive 3D flashcard deck.")
    else:
        rc1, rc2, rc3, rc4 = st.columns([2.2, 1.0, 1.0, 0.95], vertical_alignment="center")
        with rc1:
            st.markdown(f"### 3D Active-Recall · {len(mod.flashcards)} Cards")
            st.caption("`Space` flip · `←/→` navigate · `1/2/3` rate mastery.")
        safe_csv = "".join(c if c.isalnum() else "_" for c in mod.title.lower())[:24]

        with rc2:
            add_cards_btn = st.button("+6 New Cards", icon=":material/add_circle:", use_container_width=True)
        with rc3:
            fresh_deck_btn = st.button("Fresh Deck", icon=":material/autorenew:", use_container_width=True)
        with rc4:
            st.download_button("Anki .csv", icon=":material/download:", data=build_anki_csv(mod.flashcards), file_name=f"jadu_{safe_csv}_anki.csv", mime="text/csv", use_container_width=True)

        if add_cards_btn or fresh_deck_btn:
            if not api_key:
                st.error("API key missing.")
            else:
                mode_lbl = "Replacing deck with 8 brand-new flashcards..." if fresh_deck_btn else "Generating 6 fresh, unseen flashcards..."
                with st.spinner(mode_lbl):
                    try:
                        n_cards = 8 if fresh_deck_btn else 6
                        existing_fronts = "\n".join(f"- {c.front[:110]}" for c in mod.flashcards[-25:])
                        prompt = (
                            f"Create {n_cards} brand-new, high-yield {academic_level} {subject_label} active-recall flashcards "
                            f"for '{mod.title}' ({assessment_goal}). Focus on fresh applications, edge cases, derivations, "
                            f"and tricky distinctions. Do NOT repeat or rephrase any of these existing prompts:\n{existing_fronts}"
                        )
                        batch, um = generate_structured(get_client(api_key), model_choice, prompt, FlashcardBatch, depth="LOW")
                        if fresh_deck_btn and batch.flashcards:
                            mod.flashcards = batch.flashcards
                            st.session_state.deck_version += 1
                            st.session_state.recall_mastered_pct = 0
                            st.toast(f"Fresh {len(batch.flashcards)}-card deck ready via {um}!")
                        else:
                            mod.flashcards.extend(batch.flashcards)
                            st.toast(f"Appended {len(batch.flashcards)} new cards via {um}!")
                        st.rerun()
                    except Exception as e:
                        st.error(friendly_error_message(e))

        render_3d_flashcard_deck(mod.flashcards, t, deck_id=f"{safe_csv}_v{st.session_state.deck_version}")

        with st.container(border=True):
            m1, m2, m3 = st.columns([2.1, 1.0, 1.0], vertical_alignment="center")
            with m1:
                lp = st.slider("Sync Recall Mastery to Top Score (+20% max)", 0, 100, int(st.session_state.recall_mastered_pct), step=10)
                if lp != st.session_state.recall_mastered_pct:
                    st.session_state.recall_mastered_pct = lp
                    st.rerun()
            with m2:
                if st.button("Half Mastered (50%)", use_container_width=True):
                    st.session_state.recall_mastered_pct = 50
                    st.rerun()
            with m3:
                if st.button("All Mastered (100%)", type="primary", use_container_width=True):
                    st.session_state.recall_mastered_pct = 100
                    st.toast("Recall deck mastered (+20 pts)!")
                    st.rerun()

        with st.expander("Quick-Scan Full Card List"):
            for i, fc in enumerate(mod.flashcards, 1):
                st.markdown(f"**{i}. [{fc.tag}]** {fc.front}  \n↳ *{fc.back}*")


# =========================================================
# WORKSPACE 4: FEYNMAN LAB (WITH FRESH SCENARIO CHALLENGES)
# =========================================================
elif st.session_state.workspace == "Feynman":
    fh1, fh2 = st.columns([2.6, 1.3], vertical_alignment="center")
    with fh1:
        st.markdown("### Feynman Defense Lab")
        st.caption(f"Explain a concept or defend an unseen applied scenario (text or voice). Standard: **{level_key}**.")
    with fh2:
        if st.button("New Defense Challenge", icon=":material/casino:", use_container_width=True):
            if not api_key:
                st.error("API key missing.")
            else:
                with st.spinner("Crafting an unseen oral-exam defense scenario..."):
                    try:
                        topic_ctx = mod.title if mod else subject_label
                        prev_ch = "\n".join(f"- {x}" for x in st.session_state.seen_feynman_challenges[-10:])
                        prompt = (
                            f"Create ONE fresh, concrete {academic_level} oral-exam / Feynman defense challenge for '{topic_ctx}' "
                            f"({subject_label}, {assessment_goal}). Ask the learner to explain a subtle edge case, paradox, "
                            f"real-world failure mode, or proof step. Avoid repeating:\n{prev_ch or 'None'}"
                        )
                        ch, um = generate_structured(get_client(api_key), model_choice, prompt, DefenseChallenge, depth="LOW")
                        st.session_state.feynman_challenge = ch.model_dump()
                        st.session_state.seen_feynman_challenges.append(ch.prompt_title)
                        st.session_state.feynman_eval = None
                        st.toast(f"Fresh challenge ready via {um}!")
                        st.rerun()
                    except Exception as e:
                        st.error(friendly_error_message(e))

    opts = ([c.heading for c in mod.concepts] + ["Custom Topic"]) if mod else ["Custom Topic"]
    d_idx = opts.index(st.session_state.feynman_target_concept) if st.session_state.feynman_target_concept in opts else 0

    with st.container(border=True):
        active_ch = st.session_state.feynman_challenge
        if active_ch:
            st.markdown(
                f"<div class='callout-accent'><b>Fresh Challenge — {esc(active_ch['prompt_title'])}:</b> "
                f"{esc(active_ch['scenario_prompt'])}</div>",
                unsafe_allow_html=True,
            )
            c_use, c_clr = st.columns([2.5, 0.9], vertical_alignment="center")
            with c_use:
                st.caption("Your written or spoken defense below will be graded directly against this scenario.")
            with c_clr:
                if st.button("Use Concept List Instead", use_container_width=True):
                    st.session_state.feynman_challenge = None
                    st.rerun()
            sel_c = f"{active_ch['prompt_title']}: {active_ch['scenario_prompt']}"
        else:
            sel_c = st.selectbox("Concept to Defend", opts, index=d_idx)
            st.session_state.feynman_target_concept = sel_c
            if sel_c == "Custom Topic":
                sel_c = st.text_input("Custom Concept", placeholder="e.g., Noether's Theorem, Bayesian Updating, Doctrine of Estoppel", label_visibility="collapsed")

        ftxt = st.text_area("Written Defense", height=150, label_visibility="collapsed", placeholder="Explain the core mechanism, assumptions, equations/rules, and boundary cases...")
        fc1, fc2 = st.columns([1.2, 2], vertical_alignment="center")
        with fc1:
            with st.popover("Spoken Defense Ready" if st.session_state.get("f_aud") is not None else "Record Spoken Defense", icon=":material/mic:", use_container_width=True):
                faud = st.audio_input("Record oral defense", key="f_aud", label_visibility="collapsed") if hasattr(st, "audio_input") else None
        with fc2:
            gbtn = st.button("Evaluate My Mastery", icon=":material/science:", type="primary", use_container_width=True)

    if gbtn:
        target_concept = (sel_c or "").strip()
        if not api_key:
            st.error("API key missing.")
        elif not target_concept or (not ftxt.strip() and faud is None):
            st.warning("Specify a concept and provide a written or spoken explanation.")
        else:
            with st.spinner("Evaluating accuracy, clarity, rigor, and completeness..."):
                try:
                    client = get_client(api_key)
                    ep = [types.Part.from_bytes(data=faud.getvalue(), mime_type="audio/wav")] if faud else []
                    ep.append(f"Strict {academic_level} {subject_label} examiner ({assessment_goal}). Target: {target_concept}. Explanation: {ftxt or '(See audio)'}. Score 0-100 on accuracy, clarity, rigor, completeness, list strengths, gaps, examiner deductions, and ideal explanation.")
                    ev_res, um = generate_structured(client, model_choice, ep, FeynmanEvaluation, depth="LOW")
                    st.session_state.feynman_eval = ev_res
                    st.toast(f"Evaluated via {um}!")
                    st.rerun()
                except Exception as e:
                    st.error(friendly_error_message(e))

    ev: FeynmanEvaluation | None = st.session_state.feynman_eval
    if ev:
        st.markdown("<br>", unsafe_allow_html=True)
        avg = int((ev.accuracy_score + ev.clarity_score + ev.rigor_score + ev.completeness_score) / 4)
        rc1, rc2 = st.columns([1, 1.35], gap="large")
        with rc1:
            with st.container(border=True):
                ring = svg_circular_ring(avg, t["accent"], t["accent_2"], t["border"], size=46, stroke=4.2)
                st.markdown(f"<div style='display:flex;align-items:center;gap:12px;margin-bottom:6px;'>{ring}<div><div style='font-size:1.15rem;font-weight:800;'>Grade: {esc(ev.overall_grade)}</div><div style='font-size:.78rem;color:{t['muted']};'>Composite Rigor: {avg}%</div></div></div>", unsafe_allow_html=True)
                radar = go.Figure(go.Scatterpolar(r=[ev.accuracy_score, ev.clarity_score, ev.rigor_score, ev.completeness_score, ev.accuracy_score], theta=["Accuracy", "Clarity", "Rigor", "Completeness", "Accuracy"], fill="toself", line=dict(color=t["accent"], width=2.5), fillcolor=t["accent_soft"]))
                radar.update_layout(template=t["plot_template"], paper_bgcolor=t["plot_bg"], polar=dict(radialaxis=dict(visible=True, range=[0, 100])), height=280, margin=dict(l=30, r=30, t=20, b=20))
                st.plotly_chart(radar, use_container_width=True)
        with rc2:
            with st.container(border=True):
                st.markdown("#### What You Nailed")
                for x in ev.what_you_nailed:
                    st.markdown(f"- {x}")
                st.markdown("#### Gaps & Misconceptions")
                for x in ev.gaps_and_misconceptions:
                    st.markdown(f"- {x}")
                st.markdown(f"<div class='callout-amber'><b>Examiner Deductions:</b> {esc(ev.examiner_deductions)}</div>", unsafe_allow_html=True)
                with st.expander("View Model Academic Explanation"):
                    st.markdown(ev.ideal_explanation)


# =========================================================
# WORKSPACE 5: EXAM ARENA (SYNCED SLIDERS + SAFE GRADING)
# =========================================================
elif st.session_state.workspace == "Arena":
    if not mod:
        render_empty_state("Timed Exam Arena", "Forge a study module first to launch a rubric-scored mock assessment and Mistake Vault.")
    else:
        def launch_fresh_exam(num_qs: int, diff_mix: str):
            if not api_key:
                st.error("API key missing.")
                return
            with st.spinner(f"Generating {num_qs} brand-new, unseen questions ({diff_mix})..."):
                try:
                    avoid_list = "\n".join(f"- {q[:125]}" for q in st.session_state.seen_exam_questions[-30:])
                    concepts_ctx = "; ".join(c.heading for c in mod.concepts)
                    principles_ctx = "; ".join(p.name for p in mod.core_principles)
                    diff_instruction = {
                        "Balanced Mix": "Mix Foundational (~30%), Intermediate (~40%), and Advanced (~30%) questions.",
                        "Foundational": "Focus ~80% on Foundational conceptual clarity and ~20% on Intermediate checks.",
                        "Intermediate": "Focus heavily on Intermediate analytical and applied multi-step problems.",
                        "Advanced / Exam-Hard": "Focus ~80% on Advanced, tricky exam-grade edge cases, derivations, and synthesis.",
                    }.get(diff_mix, "Mix Foundational, Intermediate, and Advanced questions.")

                    prompt = (
                        f"You are an examiner writing Attempt #{st.session_state.exam_attempt_num + 1} for '{mod.title}' "
                        f"({academic_level}, {subject_label}, {assessment_goal}).\n"
                        f"Generate EXACTLY {num_qs} BRAND-NEW, original MCQs with 4 distinct options (no A/B/C/D prefixes), "
                        f"valid correct_index (0-3), difficulty tag, subtopic, and rigorous step-by-step solution.\n"
                        f"{diff_instruction}\n"
                        f"Core Principles: {principles_ctx}\n"
                        f"Concepts: {concepts_ctx}\n"
                        f"Source Notes Excerpt: {st.session_state.source_text[:1400]}\n"
                        f"STRICT ANTI-REPEAT RULE — Do NOT repeat, copy, or lightly reword ANY of these previously asked questions:\n"
                        f"{avoid_list or 'None'}\n"
                        f"Explore fresh sub-angles, numerical variations, conceptual reversals, and real-world applications."
                    )
                    new_set, um = generate_structured(get_client(api_key), model_choice, prompt, ExamSetBatch, depth=thinking_depth)
                    clean_qs = sanitize_exam_questions(new_set.questions)
                    if not clean_qs:
                        raise ValueError("Generated test contained no valid multiple-choice questions.")

                    mod.exam_questions = clean_qs
                    st.session_state.exam_attempt_num += 1
                    st.session_state.exam_set_focus = new_set.set_focus
                    st.session_state.exam_answers = {}
                    st.session_state.exam_submitted = False
                    st.session_state.exam_accuracy_pct = 0
                    for nq in clean_qs:
                        if nq.question not in st.session_state.seen_exam_questions:
                            st.session_state.seen_exam_questions.append(nq.question)
                    st.toast(f"Attempt #{st.session_state.exam_attempt_num}: {len(clean_qs)} fresh questions ready via {um}!")
                    st.rerun()
                except Exception as e:
                    st.error(friendly_error_message(e))

        s1, s2 = st.columns([1.2, 1.2], gap="medium", vertical_alignment="bottom")
        schemes = {"University / Licensing (+1 / 0)": (1.0, 0.0), "Competitive Negative (+4 / -1)": (4.0, -1.0), "Partial Penalty (+1 / -0.25)": (1.0, -0.25), "Strict Penalty (+4 / -2)": (4.0, -2.0)}
        with s1:
            pos_m, neg_m = schemes[st.selectbox("Scoring Rubric", list(schemes.keys()))]
        with s2:
            safe_eid = "".join(c if c.isalnum() else "_" for c in mod.title.lower())
            render_exam_stopwatch(t, exam_id=f"{safe_eid}_a{st.session_state.exam_attempt_num}")

        with st.container(border=True):
            cfg1, cfg2, cfg3 = st.columns([1.3, 1.35, 1.35], vertical_alignment="bottom")
            with cfg1:
                if "arena_q_slider" not in st.session_state:
                    st.session_state.arena_q_slider = int(st.session_state.q_count)
                arena_q_count = st.slider(
                    "Questions for Next Test",
                    3,
                    15,
                    key="arena_q_slider",
                    on_change=sync_q_count,
                    args=("arena_q_slider",),
                )
            with cfg2:
                diff_opts = ["Balanced Mix", "Foundational", "Intermediate", "Advanced / Exam-Hard"]
                diff_mix = st.selectbox("Difficulty Focus", diff_opts, index=diff_opts.index(st.session_state.arena_diff_mix))
                st.session_state.arena_diff_mix = diff_mix
            with cfg3:
                gen_fresh_top = st.button("Generate Fresh Test", icon=":material/autorenew:", use_container_width=True)

            seen_cnt = len(st.session_state.seen_exam_questions)
            focus_note = f" · {st.session_state.exam_set_focus}" if st.session_state.exam_set_focus else ""
            st.caption(f"Attempt #{st.session_state.exam_attempt_num} ({len(mod.exam_questions)} Qs) · {seen_cnt} unique questions tracked (no repeats){focus_note}")

        if gen_fresh_top:
            launch_fresh_exam(arena_q_count, diff_mix)

        exam_qs = sanitize_exam_questions(mod.exam_questions)
        atab, vtab = st.tabs([f"Live Assessment ({len(exam_qs)} Qs)", f"Mistake Vault ({len(st.session_state.mistake_vault)})"])
        labels = ["A", "B", "C", "D"]
        att = st.session_state.exam_attempt_num

        with atab:
            if not exam_qs:
                st.info("No valid questions in this set yet. Click **Generate Fresh Test** above to create one.")
            else:
                for idx, q in enumerate(exam_qs):
                    opts = q.options[:4]
                    ans = max(0, min(q.correct_index, len(opts) - 1))
                    with st.container(border=True):
                        st.markdown(f"**Q{idx + 1}.** `{q.difficulty}` · *{q.subtopic}*  \n\n{q.question}")
                        pick = st.radio(
                            f"Q{idx + 1}",
                            list(range(len(opts))),
                            format_func=lambda i, o=opts: f"{labels[i]}) {o[i]}",
                            index=st.session_state.exam_answers.get(idx, None),
                            key=f"aq_{att}_{idx}",
                            label_visibility="collapsed",
                            disabled=st.session_state.exam_submitted,
                        )
                        if pick is not None:
                            st.session_state.exam_answers[idx] = pick
                        if st.session_state.exam_submitted:
                            ch = st.session_state.exam_answers.get(idx)
                            if ch == ans:
                                st.success(f"Correct (+{pos_m:g}) — {labels[ans]}) {opts[ans]}")
                            elif ch is None:
                                st.warning(f"Skipped (0) — Correct: {labels[ans]}) {opts[ans]}")
                            else:
                                st.error(f"Wrong ({neg_m:g}) — Correct: {labels[ans]}) {opts[ans]}")
                            st.info(f"**Rationale:** {q.solution}")

                if not st.session_state.exam_submitted:
                    if st.button("Submit & Grade Assessment", icon=":material/check_circle:", type="primary", use_container_width=True):
                        st.session_state.exam_submitted = True
                        seen_vault = {m["question"] for m in st.session_state.mistake_vault}
                        hits = 0
                        for idx, q in enumerate(exam_qs):
                            opts = q.options[:4]
                            ans = max(0, min(q.correct_index, len(opts) - 1))
                            if st.session_state.exam_answers.get(idx) == ans:
                                hits += 1
                            elif q.question not in seen_vault:
                                st.session_state.mistake_vault.append({
                                    "subtopic": q.subtopic,
                                    "difficulty": q.difficulty,
                                    "question": q.question,
                                    "correct_option": opts[ans],
                                    "solution": q.solution,
                                })
                        acc_now = int((hits / max(1, len(exam_qs))) * 100)
                        st.session_state.exam_accuracy_pct = acc_now
                        st.session_state.best_exam_accuracy_pct = max(st.session_state.best_exam_accuracy_pct, acc_now)
                        st.toast("Assessment graded — Mastery Score updated!")
                        st.rerun()
                else:
                    b1, b2 = st.columns([2, 1])
                    with b1:
                        if st.button(f"Retake With {arena_q_count} New Questions", icon=":material/bolt:", type="primary", use_container_width=True):
                            launch_fresh_exam(arena_q_count, diff_mix)
                    with b2:
                        if st.button("Retry Same Questions", icon=":material/refresh:", use_container_width=True):
                            st.session_state.exam_submitted, st.session_state.exam_answers, st.session_state.exam_accuracy_pct = False, {}, 0
                            st.rerun()

                    cor = wrg = skp = 0
                    dstat = {"Foundational": [0, 0], "Intermediate": [0, 0], "Advanced": [0, 0]}
                    for idx, q in enumerate(exam_qs):
                        opts = q.options[:4]
                        ans = max(0, min(q.correct_index, len(opts) - 1))
                        ch = st.session_state.exam_answers.get(idx)
                        d = q.difficulty if q.difficulty in dstat else "Intermediate"
                        dstat[d][1] += 1
                        if ch is None:
                            skp += 1
                        elif ch == ans:
                            cor += 1
                            dstat[d][0] += 1
                        else:
                            wrg += 1
                    acc = int((cor / max(1, len(exam_qs))) * 100)
                    st.markdown("<br>", unsafe_allow_html=True)
                    a1, a2, a3 = st.columns(3)
                    a1.markdown(f"<div class='kpi-card'><div class='kpi-val'>{cor*pos_m+wrg*neg_m:g} / {len(exam_qs)*pos_m:g}</div><div class='kpi-lbl'>Attempt #{att} Score</div></div>", unsafe_allow_html=True)
                    a2.markdown(f"<div class='kpi-card' style='display:flex;align-items:center;gap:12px;'>{svg_circular_ring(acc,t['accent'],t['accent_2'],t['border'],44,4.0)}<div><div class='kpi-val'>{acc}%</div><div class='kpi-lbl'>Best: {st.session_state.best_exam_accuracy_pct}%</div></div></div>", unsafe_allow_html=True)
                    a3.markdown(f"<div class='kpi-card'><div class='kpi-val'>{cor}✓ · {wrg}✗ · {skp}–</div><div class='kpi-lbl'>Breakdown</div></div>", unsafe_allow_html=True)
                    c1, c2 = st.columns(2, gap="medium")
                    with c1:
                        dn = go.Figure(go.Pie(labels=["Correct", "Wrong", "Skipped"], values=[cor, wrg, skp], hole=0.62, marker=dict(colors=[t["accent"], t["danger"], t["muted"]])))
                        dn.update_layout(template=t["plot_template"], paper_bgcolor=t["plot_bg"], height=250, margin=dict(t=25, b=10, l=10, r=10), title="Outcome Split")
                        st.plotly_chart(dn, use_container_width=True)
                    with c2:
                        br = go.Figure(go.Bar(x=list(dstat.keys()), y=[int(v[0] / v[1] * 100) if v[1] else 0 for v in dstat.values()], marker_color=[t["accent"], t["amber"], t["danger"]]))
                        br.update_layout(template=t["plot_template"], paper_bgcolor=t["plot_bg"], plot_bgcolor=t["plot_bg"], yaxis=dict(range=[0, 100], title="Accuracy %"), height=250, margin=dict(t=25, b=20, l=20, r=20), title="Accuracy by Complexity")
                        st.plotly_chart(br, use_container_width=True)

        with vtab:
            vault = st.session_state.mistake_vault
            if not vault:
                st.success("Your Mistake Vault is empty.")
            else:
                for i, m in enumerate(vault, 1):
                    with st.expander(f"#{i} [{m['difficulty']}] {m['subtopic']}"):
                        st.markdown(m["question"])
                        st.success(f"**Correct Answer:** {m['correct_option']}")
                        st.markdown(f"**Rationale:** {m['solution']}")
                vc1, vc2, vc3 = st.columns([0.9, 1.7, 0.9], vertical_alignment="bottom")
                with vc1:
                    rec_q_n = st.selectbox("Drill Size", [3, 5, 8], index=0)
                with vc2:
                    if st.button(f"Generate {rec_q_n}-Q Fresh Recovery Drill", icon=":material/bolt:", type="primary", use_container_width=True):
                        if not api_key:
                            st.error("API key missing.")
                        else:
                            with st.spinner(f"Building {rec_q_n} fresh remediation questions..."):
                                try:
                                    weak = ", ".join(sorted({m["subtopic"] for m in vault}))
                                    avoid_r = "\n".join(f"- {q[:110]}" for q in st.session_state.seen_exam_questions[-25:])
                                    prompt_r = (
                                        f"Create EXACTLY {rec_q_n} brand-new {academic_level} {subject_label} remediation MCQs ({assessment_goal}) "
                                        f"targeting these weak subtopics: {weak}. Do NOT repeat any of these previously asked questions:\n{avoid_r}"
                                    )
                                    dr, _ = generate_structured(get_client(api_key), model_choice, prompt_r, RecoveryDrill, depth="LOW")
                                    dr.questions = sanitize_exam_questions(dr.questions)
                                    if not dr.questions:
                                        raise ValueError("Recovery drill returned no valid questions.")
                                    st.session_state.recovery_drill = dr
                                    st.session_state.recovery_attempt_num += 1
                                    st.session_state.recovery_answers, st.session_state.recovery_submitted, st.session_state.recovery_accuracy_pct = {}, False, 0
                                    for nq in dr.questions:
                                        if nq.question not in st.session_state.seen_exam_questions:
                                            st.session_state.seen_exam_questions.append(nq.question)
                                    st.rerun()
                                except Exception as e:
                                    st.error(friendly_error_message(e))
                with vc3:
                    if st.button("Clear Vault", icon=":material/delete:", use_container_width=True):
                        st.session_state.mistake_vault, st.session_state.recovery_drill = [], None
                        st.rerun()

                drill: RecoveryDrill | None = st.session_state.recovery_drill
                r_att = st.session_state.recovery_attempt_num
                if drill and drill.questions:
                    rec_qs = sanitize_exam_questions(drill.questions)
                    st.markdown("---")
                    st.markdown(f"#### Targeted Recovery Drill ({len(rec_qs)} Qs)")
                    st.caption(drill.focus_summary)
                    for idx, q in enumerate(rec_qs):
                        opts = q.options[:4]
                        ans = max(0, min(q.correct_index, len(opts) - 1))
                        with st.container(border=True):
                            st.markdown(f"**R{idx + 1}.** *{q.subtopic}* — {q.question}")
                            pk = st.radio(f"R{idx}", list(range(len(opts))), format_func=lambda i, o=opts: f"{labels[i]}) {o[i]}", index=st.session_state.recovery_answers.get(idx, None), key=f"rq_{r_att}_{idx}", label_visibility="collapsed", disabled=st.session_state.recovery_submitted)
                            if pk is not None:
                                st.session_state.recovery_answers[idx] = pk
                            if st.session_state.recovery_submitted:
                                if st.session_state.recovery_answers.get(idx) == ans:
                                    st.success(f"Mastered! {labels[ans]}) {opts[ans]}")
                                else:
                                    st.error(f"Review again — Correct: {labels[ans]}) {opts[ans]}")
                                st.info(q.solution)
                    if not st.session_state.recovery_submitted and st.button("Check Recovery Drill", use_container_width=True):
                        st.session_state.recovery_submitted = True
                        rh = sum(1 for i, q in enumerate(rec_qs) if st.session_state.recovery_answers.get(i) == max(0, min(q.correct_index, len(q.options[:4]) - 1)))
                        st.session_state.recovery_accuracy_pct = int((rh / max(1, len(rec_qs))) * 100)
                        st.toast(f"Recovery Drill: {st.session_state.recovery_accuracy_pct}%!")
                        st.rerun()


# =========================================================
# WORKSPACE 6: AUDIO SEMINAR
# =========================================================
elif st.session_state.workspace == "Audio":
    if not mod:
        render_empty_state("Audio Seminar Studio", "Forge a study module first to generate spoken audio briefings.")
    else:
        st.markdown(f"### Audio Seminar · {mod.title}")
        with st.container(border=True):
            c1, c2, c3 = st.columns(3)
            aud_lang = c1.selectbox("Language", ["English", "Academic Seminar English", "Hinglish", "Hindi", "Spanish", "French", "German"])
            aud_fmt = c2.selectbox("Format", ["90s Executive Briefing", "Deep-Dive Seminar Explainer", "Key Frameworks & Pitfall Review", "Rapid Oral Quiz (Q&A Pauses)"])
            aud_voice = c3.selectbox("Narrator Voice", ["Kore", "Puck", "Fenrir", "Aoede", "Charon"])
            gen_aud = st.button("Generate Script & Synthesize Voice", icon=":material/graphic_eq:", type="primary", use_container_width=True)

        if gen_aud:
            if not api_key:
                st.error("API key missing.")
            else:
                with st.status("Producing audio briefing...", expanded=True) as status:
                    try:
                        sp = f"Write a spoken audio script (~170 words) for a {academic_level} {subject_label} student ({assessment_goal}). Topic: {mod.title}. Brief: {mod.executive_brief}. Pitfalls: {'; '.join(c.heading + ': ' + c.critical_pitfall for c in mod.concepts)}. Format: {aud_fmt}. Language: {aud_lang}. Output ONLY spoken words (no markdown, no LaTeX symbols)."
                        sr, _ = generate_resilient(get_client(api_key), model_choice, sp, depth="LOW")
                        st.session_state.podcast_script = (sr.text or "").strip()
                        st.session_state.podcast_audio = None
                        try:
                            st.session_state.podcast_audio = synthesize_gemini_tts(api_key, st.session_state.podcast_script, aud_voice, f"articulate {academic_level} lecturer")
                            status.update(label="Studio audio ready!", state="complete", expanded=False)
                        except Exception:
                            status.update(label="Script ready (browser read-aloud active)", state="complete", expanded=False)
                            st.info("Studio TTS busy — use the zero-quota Browser Read-Aloud player below.")
                        st.rerun()
                    except Exception as e:
                        status.update(label="Audio paused", state="error", expanded=True)
                        st.error(friendly_error_message(e))

        if st.session_state.podcast_script:
            st.markdown("<br>", unsafe_allow_html=True)
            with st.container(border=True):
                st.markdown("#### Episode Player")
                if st.session_state.podcast_audio:
                    st.audio(st.session_state.podcast_audio, format="audio/wav")
                    st.download_button("Download Audio (.wav)", icon=":material/download:", data=st.session_state.podcast_audio, file_name="jadu_audio_briefing.wav", mime="audio/wav")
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
        tutor_mode = st.radio("Mode", ["Socratic Coach", "Rigorous Proof / Derivation", "Research Critic"], horizontal=True, label_visibility="collapsed")
    with tc2:
        if st.button("Clear Chat", icon=":material/delete:", use_container_width=True):
            st.session_state.tutor_messages = []
            st.rerun()

    for m in st.session_state.tutor_messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    qps = [
        ("Fresh Problem", "Give me ONE brand-new, unseen practice problem on this topic (different from any earlier problem in this chat). Present the problem clearly and ask me for my first step before revealing the solution."),
        ("First Principles", "Walk me through the core principle of this topic from first principles, highlighting every hidden assumption."),
        ("Counterexample", "Give me a sharp edge case or counterexample where standard intuition for this topic breaks down."),
        ("Mental Model", "Compress the core principles and pitfalls of this topic into a crisp mental model or checklist."),
    ]
    chip_q = None
    for col, (cl, cp) in zip(st.columns(len(qps)), qps):
        if col.button(cl, key=f"lc_{cl}", use_container_width=True):
            chip_q = cp

    with st.container(border=True):
        dtxt = st.text_area(
            "Ask",
            key="lab_prompt_input",
            height=95,
            label_visibility="collapsed",
            placeholder="Ask for a formal proof, clinical differential, legal comparison, code analysis, or stress-test a thesis claim...",
        )
        lc1, lc2, lc3 = st.columns([1.15, 1.15, 1.7], vertical_alignment="center")
        with lc1:
            with st.popover("Image Attached" if st.session_state.get("l_img") is not None else "Attach Image", icon=":material/image:", use_container_width=True):
                dimg = st.file_uploader("Upload image", type=["png", "jpg", "jpeg", "webp"], key="l_img", label_visibility="collapsed")
        with lc2:
            with st.popover("Voice Ready" if st.session_state.get("l_voc") is not None else "Ask by Voice", icon=":material/mic:", use_container_width=True):
                dvoc = st.audio_input("Ask by voice", key="l_voc", label_visibility="collapsed") if hasattr(st, "audio_input") else None
        with lc3:
            send_btn = st.button("Send to Lab", icon=":material/send:", type="primary", use_container_width=True)

    queued_q = st.session_state._queued_lab_query
    if queued_q:
        st.session_state._queued_lab_query = None
    active_q = queued_q or chip_q or (dtxt.strip() if send_btn else "")
    has_media = send_btn and (dimg is not None or dvoc is not None)

    if queued_q or chip_q or send_btn:
        if not api_key:
            st.error("API key missing.")
        elif not active_q and not has_media:
            st.warning("Type a question, click a quick chip, attach an image, or record a voice message.")
        else:
            ulbl = active_q or "[Sent Multimodal Image / Voice Inquiry]"
            st.session_state.tutor_messages.append({"role": "user", "content": ulbl})
            with st.chat_message("user"):
                st.markdown(ulbl)
            with st.chat_message("assistant"):
                try:
                    c_parts = []
                    if has_media and dimg is not None:
                        c_parts.append(types.Part.from_bytes(data=dimg.getvalue(), mime_type=dimg.type or "image/png"))
                    if has_media and dvoc is not None:
                        c_parts.append(types.Part.from_bytes(data=dvoc.getvalue(), mime_type="audio/wav"))
                    ctx = f"Active Module: {mod.title} — {mod.executive_brief}" if mod else "No active module."
                    hist = "\n".join(f"{x['role'].upper()}: {x['content']}" for x in st.session_state.tutor_messages[-6:])
                    rules = {
                        "Socratic Coach": "Act as a Socratic Coach: give 1-2 sharp hints and ask a guiding next-step question instead of giving the final answer immediately.",
                        "Research Critic": "Act as a rigorous peer reviewer: challenge assumptions, point out edge cases or counterexamples, and suggest extensions.",
                    }.get(tutor_mode, "Provide a rigorous step-by-step derivation, proof, or structured analysis using proper LaTeX where quantitative.")
                    c_parts.append(f"You are JADU OS, an elite {academic_level} professor in {subject_label} ({assessment_goal}).\n{rules}\nCONTEXT: {ctx}\nNOTES: {st.session_state.source_text[:2500]}\nHISTORY:\n{hist}\nRespond directly to the latest input.")
                    ans = st.write_stream(stream_resilient(get_client(api_key), model_choice, c_parts, depth="LOW"))
                    st.session_state.tutor_messages.append({"role": "assistant", "content": str(ans or "")})
                    if send_btn:
                        st.session_state._pending_clear_lab = True
                        st.rerun()
                except Exception as e:
                    st.error(friendly_error_message(e))
