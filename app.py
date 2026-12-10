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
# 2. REFINED 5-THEME STUDIO ENGINE
# =========================================================
THEMES = {
    "Midnight Aurora": {
        "mode": "dark",
        "swatch": "#38BDF8",
        "bg_css": (
            "background: radial-gradient(ellipse 80% 50% at 50% -10%, rgba(99, 102, 241, 0.22), transparent 65%), "
            "radial-gradient(ellipse 55% 40% at 90% 15%, rgba(56, 189, 248, 0.14), transparent 60%), "
            "linear-gradient(180deg, #070A14 0%, #0B1020 100%); background-attachment: fixed;"
        ),
        "surface": "rgba(15, 22, 42, 0.68)",
        "surface_solid": "#0F162A",
        "surface_alt": "#16203A",
        "border": "rgba(148, 163, 184, 0.15)",
        "border_hover": "rgba(56, 189, 248, 0.42)",
        "text": "#F1F5F9",
        "muted": "#94A3B8",
        "accent": "#38BDF8",
        "accent_2": "#818CF8",
        "accent_soft": "rgba(56, 189, 248, 0.14)",
        "amber": "#F472B6",
        "amber_soft": "rgba(244, 114, 182, 0.12)",
        "danger": "#FB7185",
        "plot_template": "plotly_dark",
        "plot_bg": "rgba(15,22,42,0)",
        "dot_bg": "#0F162A",
        "dot_font": "#F1F5F9",
        "dot_edge": "#64748B",
        "blur": "20px",
    },
    "Obsidian Emerald": {
        "mode": "dark",
        "swatch": "#10B981",
        "bg_css": (
            "background: radial-gradient(ellipse 75% 45% at 50% -10%, rgba(16, 185, 129, 0.15), transparent 65%), "
            "#090B0E; background-attachment: fixed;"
        ),
        "surface": "rgba(18, 21, 27, 0.88)",
        "surface_solid": "#12151B",
        "surface_alt": "#1A1E27",
        "border": "rgba(255, 255, 255, 0.08)",
        "border_hover": "rgba(16, 185, 129, 0.42)",
        "text": "#F3F5F8",
        "muted": "#8F98A8",
        "accent": "#10B981",
        "accent_2": "#34D399",
        "accent_soft": "rgba(16, 185, 129, 0.13)",
        "amber": "#F59E0B",
        "amber_soft": "rgba(245, 158, 11, 0.12)",
        "danger": "#EF4444",
        "plot_template": "plotly_dark",
        "plot_bg": "rgba(18,21,27,0)",
        "dot_bg": "#12151B",
        "dot_font": "#F3F5F8",
        "dot_edge": "#64748B",
        "blur": "14px",
    },
    "Solarized Espresso": {
        "mode": "dark",
        "swatch": "#EAB308",
        "bg_css": (
            "background: radial-gradient(ellipse 75% 45% at 50% -10%, rgba(234, 179, 8, 0.11), transparent 65%), "
            "#14110F; background-attachment: fixed;"
        ),
        "surface": "rgba(28, 23, 20, 0.90)",
        "surface_solid": "#1C1714",
        "surface_alt": "#26201B",
        "border": "rgba(245, 239, 230, 0.09)",
        "border_hover": "rgba(234, 179, 8, 0.42)",
        "text": "#F5EFE6",
        "muted": "#A89B8C",
        "accent": "#EAB308",
        "accent_2": "#F59E0B",
        "accent_soft": "rgba(234, 179, 8, 0.14)",
        "amber": "#FB923C",
        "amber_soft": "rgba(251, 146, 60, 0.12)",
        "danger": "#F87171",
        "plot_template": "plotly_dark",
        "plot_bg": "rgba(28,23,20,0)",
        "dot_bg": "#1C1714",
        "dot_font": "#F5EFE6",
        "dot_edge": "#8A7C6E",
        "blur": "12px",
    },
    "Ivory Monograph": {
        "mode": "light",
        "swatch": "#0F766E",
        "bg_css": (
            "background: radial-gradient(ellipse 75% 40% at 50% 0%, rgba(15, 118, 110, 0.06), transparent 65%), "
            "#F7F4ED; background-attachment: fixed;"
        ),
        "surface": "rgba(255, 255, 255, 0.94)",
        "surface_solid": "#FFFFFF",
        "surface_alt": "#EFEBE2",
        "border": "rgba(23, 25, 30, 0.10)",
        "border_hover": "rgba(15, 118, 110, 0.40)",
        "text": "#17191E",
        "muted": "#5E6472",
        "accent": "#0F766E",
        "accent_2": "#0D9488",
        "accent_soft": "rgba(15, 118, 110, 0.10)",
        "amber": "#C2410C",
        "amber_soft": "rgba(194, 65, 12, 0.09)",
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
        "bg_css": (
            "background: radial-gradient(ellipse 75% 40% at 50% 0%, rgba(37, 99, 235, 0.08), transparent 65%), "
            "#F3F6FA; background-attachment: fixed;"
        ),
        "surface": "rgba(255, 255, 255, 0.92)",
        "surface_solid": "#FFFFFF",
        "surface_alt": "#EBF0F7",
        "border": "rgba(15, 23, 42, 0.09)",
        "border_hover": "rgba(37, 99, 235, 0.40)",
        "text": "#0F172A",
        "muted": "#475569",
        "accent": "#2563EB",
        "accent_2": "#0284C7",
        "accent_soft": "rgba(37, 99, 235, 0.10)",
        "amber": "#D97706",
        "amber_soft": "rgba(217, 119, 6, 0.09)",
        "danger": "#E11D48",
        "plot_template": "plotly_white",
        "plot_bg": "rgba(255,255,255,0)",
        "dot_bg": "#FFFFFF",
        "dot_font": "#0F172A",
        "dot_edge": "#64748B",
        "blur": "14px",
    },
}

DOMAIN_PRESETS = {
    "Transformer Attention": {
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
        "level": "Medical / Law / Professional",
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
        "level": "Medical / Law / Professional",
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

def build_graphviz_dot(module: StudyModule, t: dict) -> str:
    palette = {
        "core": (t["accent"], "#FFFFFF"),
        "principle": (t["amber"], "#FFFFFF"),
        "concept": (t["surface_alt"], t["dot_font"]),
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
  .card {{ border: 1px solid #d4d4d8; border-radius: 8px; padding: 12px 14px; break-inside: avoid; }}
  .label {{ font-weight: 700; margin-bottom: 6px; }}
  .eq {{ margin: 8px 0; text-align: center; }}
  .meta {{ font-size: 13px; color: #3f3f46; }}
  .trap {{ margin-top: 6px; font-size: 13px; background: #fef3c7; padding: 6px 8px; border-left: 3px solid #d97706; }}
  @media print {{ body {{ margin: 0; max-width: 100%; }} button {{ display:none; }} }}
</style>
</head>
<body>
  <div class="head">
    <div>
      <h1>{esc(module.title)}</h1>
      <div class="meta">{esc(level)} • {esc(subject)} • {esc(goal)} • JADU OS</div>
    </div>
    <button onclick="window.print()" style="padding:6px 12px;cursor:pointer;">Print / Save PDF</button>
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
        "jadu_version": "3.5",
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
# 4. INTERACTIVE CLIENT-SIDE WIDGETS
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
          .pill {{ font-family: monospace; font-size: 12px; padding: 4px 10px; border-radius: 999px;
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
            border-radius: 22px; padding: 28px 34px;
            display: flex; flex-direction: column; justify-content: space-between; align-items: center; text-align: center;
            border: 1px solid {t['border']};
            box-shadow: 0 18px 40px rgba(0,0,0,0.18);
          }}
          .front {{ background: {t['surface_solid']}; }}
          .back {{ background: {t['surface_alt']}; transform: rotateY(180deg); border-color: {t['accent']}; }}
          .face-head {{ width: 100%; display: flex; justify-content: space-between; font-size: 11px; letter-spacing: 0.1em;
                        text-transform: uppercase; color: {t['muted']}; font-family: monospace; }}
          .face-body {{ font-size: 19px; font-weight: 600; line-height: 1.55; max-width: 720px; overflow-y: auto; max-height: 180px; padding: 4px; }}
          .face-foot {{ font-size: 11px; color: {t['muted']}; }}
          .controls {{ display: flex; gap: 8px; margin-top: 16px; flex-wrap: wrap; justify-content: center; }}
          button {{
            padding: 9px 14px; border-radius: 10px; border: 1px solid {t['border']};
            background: {t['surface_solid']}; color: {t['text']}; font-weight: 600; font-size: 13px;
            cursor: pointer; transition: all 0.15s ease;
          }}
          button:hover {{ border-color: {t['accent']}; color: {t['accent']}; transform: translateY(-1px); }}
          button.primary {{ background: linear-gradient(135deg, {t['accent']}, {t['accent_2']}); color: #fff; border: none; }}
          button.primary:hover {{ opacity: 0.92; color: #fff; }}
          button.rate-hard {{ border-color: {t['danger']}; color: {t['danger']}; }}
          button.rate-good {{ border-color: {t['amber']}; color: {t['amber']}; }}
          button.rate-easy {{ border-color: {t['accent']}; color: {t['accent']}; }}
          .kbd {{ font-family: monospace; font-size: 11px; padding: 2px 5px; border-radius: 4px; border: 1px solid {t['border']}; opacity: 0.85; }}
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
        <div style="font-family:'JetBrains Mono',monospace;background:{t['surface_alt']};border:1px solid {t['border']};
                    border-radius:12px;padding:12px;color:{t['text']};text-align:center;">
          <div style="font-size:10px;letter-spacing:0.12em;text-transform:uppercase;color:{t['muted']};margin-bottom:4px;">
            POMODORO FOCUS
          </div>
          <div id="clock" style="font-size:28px;font-weight:700;letter-spacing:0.04em;color:{t['accent']};">25:00</div>
          <div style="display:flex;gap:6px;margin-top:8px;justify-content:center;">
            <button onclick="toggleTimer()" id="btnToggle"
              style="flex:1;padding:6px;border-radius:8px;border:none;background:{t['accent']};color:#fff;font-weight:700;cursor:pointer;font-size:11px;">
              START
            </button>
            <button onclick="resetTimer(25)"
              style="padding:6px 8px;border-radius:8px;border:1px solid {t['border']};background:transparent;color:{t['text']};cursor:pointer;font-size:11px;">
              25m
            </button>
            <button onclick="resetTimer(50)"
              style="padding:6px 8px;border-radius:8px;border:1px solid {t['border']};background:transparent;color:{t['text']};cursor:pointer;font-size:11px;">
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
        height=118,
    )

def render_exam_stopwatch(t: dict):
    components.html(
        f"""
        <div style="font-family:'JetBrains Mono',monospace;display:flex;align-items:center;justify-content:space-between;
                    background:{t['surface_alt']};border:1px solid {t['border']};border-radius:10px;padding:8px 14px;color:{t['text']};">
          <span style="font-size:11px;color:{t['muted']};letter-spacing:0.08em;">⏱ CLOCK</span>
          <span id="sw" style="font-size:18px;font-weight:700;color:{t['amber']};">00:00</span>
          <div style="display:flex;gap:6px;">
            <button onclick="swToggle()" id="swBtn" style="padding:4px 10px;border-radius:6px;border:none;background:{t['accent']};color:#fff;font-size:11px;font-weight:700;cursor:pointer;">Start</button>
            <button onclick="swReset()" style="padding:4px 10px;border-radius:6px;border:1px solid {t['border']};background:transparent;color:{t['text']};font-size:11px;cursor:pointer;">Reset</button>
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
        height=54,
    )

def render_browser_tts_button(script_text: str, t: dict):
    safe_json = json.dumps(script_text).replace("</", "<\\/")
    components.html(
        f"""
        <div style="display:flex;gap:8px;font-family:system-ui,sans-serif;">
          <button onclick="speakNow()" style="flex:1;padding:10px 14px;border-radius:10px;border:1px solid {t['border']};
                  background:{t['surface_alt']};color:{t['text']};font-weight:600;cursor:pointer;font-size:13px;">
            🔊 Instant Browser Read-Aloud (Zero Quota)
          </button>
          <button onclick="window.speechSynthesis.cancel()" style="padding:10px 14px;border-radius:10px;border:1px solid {t['border']};
                  background:transparent;color:{t['muted']};cursor:pointer;font-size:13px;">
            ⏹ Stop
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
            st.markdown(f"<div style='text-align:center;padding:1.2rem 0.5rem;'><h3>{title}</h3><p style='opacity:0.75;'>{subtitle}</p></div>", unsafe_allow_html=True)
            if st.button("Go to Forge Studio →", type="primary", use_container_width=True):
                st.session_state._pending_workspace = "Forge"
                st.rerun()


# =========================================================
# 5. SESSION STATE & CRASH-PROOF NAVIGATION
# =========================================================
WORKSPACES = ["Forge", "Atlas", "Recall", "Feynman", "Arena", "Audio", "Lab"]

LEVEL_OPTIONS = [
    "Undergraduate (B.S. / B.Tech / B.A.)",
    "Master's / Graduate",
    "Doctoral / Research (PhD)",
    "Medical / Law / Professional",
    "High School / Pre-University",
    "Independent / Self-Learner",
]

DISCIPLINE_OPTIONS = [
    "Physics & Engineering",
    "Computer Science & AI",
    "Mathematics & Statistics",
    "Chemistry & Materials",
    "Biology & Medicine",
    "Economics & Finance",
    "Law & Public Policy",
    "Humanities & Philosophy",
    "History & Social Sciences",
    "Custom / Interdisciplinary",
]

GOAL_OPTIONS = [
    "University Exams (Midterms / Finals)",
    "Research Paper & Literature Mastery",
    "Graduate / Competitive (GRE / GATE / GMAT / MCAT / JEE)",
    "Professional Licensing (USMLE / CFA / CPA / Bar)",
    "Deep First-Principles Mastery",
]

INIT_STATE = {
    "theme_name": "Midnight Aurora",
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

if st.session_state._pending_workspace:
    st.session_state.workspace = st.session_state._pending_workspace
    st.session_state.workspace_nav = st.session_state._pending_workspace
    st.session_state._pending_workspace = None


# =========================================================
# 6. SIDEBAR — CLEAN ACCORDION DRAWER (COLLAPSED BY DEFAULT)
# =========================================================
with st.sidebar:
    st.markdown("### ◈ JADU Studio Controls")
    st.caption("Configure your profile, AI engine, or saved study sessions.")

    with st.expander("🎓 Academic Profile", expanded=True):
        academic_level = st.selectbox(
            "Academic Level",
            LEVEL_OPTIONS,
            index=LEVEL_OPTIONS.index(st.session_state.academic_level),
        )
        st.session_state.academic_level = academic_level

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

        assessment_goal = st.selectbox(
            "Goal / Target",
            GOAL_OPTIONS,
            index=GOAL_OPTIONS.index(st.session_state.assessment_goal),
        )
        st.session_state.assessment_goal = assessment_goal
        q_count = st.slider("Assessment Questions", 4, 10, 5)

    with st.expander("⚡ Gemini AI Engine", expanded=False):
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

    with st.expander("💾 Study Vault (Save / Load)", expanded=False):
        if st.session_state.module is not None:
            vault_json = export_vault_json(academic_level, discipline, course_focus, assessment_goal)
            safe_name = "".join(c if c.isalnum() else "_" for c in st.session_state.module.title.lower())[:26]
            st.download_button(
                "⬇️ Save Session (.json)",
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
                st.session_state.course_focus = prof.get("course_focus", "")
                st.session_state._pending_workspace = "Atlas"
                st.toast("Study Vault restored!", icon="📂")
                st.rerun()
            except Exception as exc:
                st.error(f"Invalid session file: {exc}")

    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("↺ Reset Workspace", use_container_width=True):
        keep_theme = st.session_state.theme_name
        for k, v in INIT_STATE.items():
            st.session_state[k] = v
        st.session_state.theme_name = keep_theme
        st.rerun()

t = THEMES[st.session_state.theme_name]


# =========================================================
# 7. MINIMAL EDITORIAL + GLASS DESIGN SYSTEM CSS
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

    .stApp {{
        {t['bg_css']}
        color: {t['text']};
    }}

    header[data-testid="stHeader"] {{ background: transparent !important; }}
    footer {{ visibility: hidden; }}

    .block-container {{
        max-width: 1140px;
        padding-top: 1.25rem;
        padding-bottom: 4.5rem;
    }}

    /* Wider, cleaner sidebar so text never truncates */
    [data-testid="stSidebar"] {{
        min-width: 325px !important;
        background: {t['surface_solid']} !important;
        border-right: 1px solid {t['border']};
    }}
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {{
        color: {t['text']} !important;
    }}

    /* High-contrast text across both dark and light themes */
    .stMarkdown, .stMarkdown p, .stMarkdown li, label, h1, h2, h3, h4 {{
        color: {t['text']} !important;
    }}
    [data-testid="stCaptionContainer"] p {{
        color: {t['muted']} !important;
    }}

    /* Refined brand & hero typography */
    .brand-mark {{
        font-size: 1.35rem;
        font-weight: 800;
        letter-spacing: -0.03em;
        color: {t['text']};
        line-height: 1.1;
    }}
    .brand-mark span {{
        background: linear-gradient(135deg, {t['accent']}, {t['accent_2']});
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }}
    .brand-meta {{
        font-size: 0.78rem;
        color: {t['muted']};
        margin-top: 2px;
    }}

    .forge-hero {{
        text-align: center;
        margin: 1.4rem auto 1.6rem auto;
        max-width: 680px;
    }}
    .forge-title {{
        font-size: clamp(1.9rem, 4vw, 2.75rem);
        font-weight: 800;
        letter-spacing: -0.035em;
        line-height: 1.12;
        margin: 0;
        color: {t['text']};
    }}
    .forge-title span {{
        background: linear-gradient(135deg, {t['accent']}, {t['accent_2']});
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }}
    .forge-sub {{
        color: {t['muted']};
        font-size: 0.96rem;
        margin-top: 0.55rem;
    }}

    /* Subtle elevated surfaces (no harsh borders) */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: {t['surface']} !important;
        backdrop-filter: blur({t['blur']});
        -webkit-backdrop-filter: blur({t['blur']});
        border: 1px solid {t['border']} !important;
        border-radius: 20px !important;
        padding: 1.25rem 1.35rem !important;
        box-shadow: 0 12px 34px rgba(0, 0, 0, 0.10);
        transition: border-color 0.2s ease, box-shadow 0.2s ease;
    }}
    [data-testid="stVerticalBlockBorderWrapper"]:hover {{
        border-color: {t['border_hover']} !important;
    }}

    /* Clean inputs & selects */
    .stTextArea textarea, .stTextInput input {{
        background-color: {t['surface_alt']} !important;
        color: {t['text']} !important;
        border: 1px solid {t['border']} !important;
        border-radius: 14px !important;
        font-size: 0.96rem !important;
        line-height: 1.6 !important;
    }}
    .stTextArea textarea::placeholder, .stTextInput input::placeholder {{
        color: {t['muted']} !important;
        opacity: 0.85;
    }}
    .stTextArea textarea:focus, .stTextInput input:focus {{
        border-color: {t['accent']} !important;
        box-shadow: 0 0 0 2px {t['accent_soft']} !important;
    }}
    div[data-baseweb="select"] > div {{
        background-color: {t['surface_alt']} !important;
        color: {t['text']} !important;
        border-color: {t['border']} !important;
        border-radius: 11px !important;
    }}
    div[data-baseweb="popover"] > div {{
        background-color: {t['surface_solid']} !important;
        border: 1px solid {t['border']} !important;
        border-radius: 16px !important;
    }}

    /* Primary & secondary buttons */
    .stButton > button[kind="primary"] {{
        background: linear-gradient(135deg, {t['accent']} 0%, {t['accent_2']} 100%) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        min-height: 2.75rem;
        box-shadow: 0 6px 20px {t['accent_soft']};
        transition: transform 0.15s ease, opacity 0.15s ease;
    }}
    .stButton > button[kind="primary"]:hover {{
        transform: translateY(-1px);
        opacity: 0.94;
    }}

    .stButton > button[kind="secondary"],
    .stDownloadButton > button,
    [data-testid="stPopover"] > button {{
        background: {t['surface']} !important;
        color: {t['text']} !important;
        border: 1px solid {t['border']} !important;
        border-radius: 11px !important;
        font-weight: 600 !important;
        font-size: 0.86rem !important;
        transition: all 0.15s ease;
    }}
    .stButton > button[kind="secondary"]:hover,
    .stDownloadButton > button:hover,
    [data-testid="stPopover"] > button:hover {{
        border-color: {t['accent']} !important;
        color: {t['accent']} !important;
    }}

    /* KPI cards & subtle callouts */
    .kpi-card {{
        background: {t['surface']};
        border: 1px solid {t['border']};
        border-radius: 15px;
        padding: 0.9rem 1.1rem;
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
        font-size: 0.74rem;
        padding: 0.25rem 0.65rem;
        border-radius: 999px;
        background: {t['surface_alt']};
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
        padding: 0.65rem 0.9rem;
        border-radius: 0 10px 10px 0;
        margin-top: 0.55rem;
        font-size: 0.9rem;
        color: {t['text']};
    }}
    .callout-accent {{
        background: {t['accent_soft']};
        border-left: 3px solid {t['accent']};
        padding: 0.65rem 0.9rem;
        border-radius: 0 10px 10px 0;
        margin-top: 0.55rem;
        font-size: 0.9rem;
        color: {t['text']};
    }}

    .section-divider {{
        height: 1px;
        background: {t['border']};
        margin: 0.45rem 0 1.1rem 0;
    }}

    @media (max-width: 768px) {{
        .block-container {{ padding: 0.9rem 0.75rem 3.5rem 0.75rem !important; }}
        [data-testid="stVerticalBlockBorderWrapper"] {{ padding: 0.9rem !important; border-radius: 16px !important; }}
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# 8. SLIM TOP NAVIGATION BAR (ZERO CLUTTER)
# =========================================================
mod: StudyModule | None = st.session_state.module
short_level = academic_level.split("(")[0].strip()

stages = [
    ("Module Forged", mod is not None),
    ("Atlas Explored", st.session_state.atlas_visited),
    ("Arena Assessed", st.session_state.exam_submitted),
    ("Feynman Defended", st.session_state.feynman_eval is not None),
]
mastery_pct = int((sum(done for _, done in stages) / len(stages)) * 100)

nav_brand, nav_spacer, nav_mastery, nav_focus, nav_theme = st.columns([2.6, 0.8, 0.95, 0.75, 0.85], vertical_alignment="center")

with nav_brand:
    active_topic_hint = f" · {mod.title[:30]}" if mod else ""
    st.markdown(
        f"<div class='brand-mark'>◈ JADU <span>OS</span></div>"
        f"<div class='brand-meta'>{html.escape(short_level)} · {html.escape(subject_label)}{html.escape(active_topic_hint)}</div>",
        unsafe_allow_html=True,
    )

with nav_mastery:
    with st.popover(f"◎ {mastery_pct}%", use_container_width=True):
        st.markdown("##### Session Mastery")
        st.progress(mastery_pct / 100)
        for lbl, done in stages:
            st.markdown(f"{'✅' if done else '○'} {lbl}")
        st.caption("Open the left sidebar (`>`) to adjust academic profile, AI model, or Save/Load Vault.")

with nav_focus:
    with st.popover("⏱️ Focus", use_container_width=True):
        render_pomodoro_widget(t)

with nav_theme:
    with st.popover("🎨 Theme", use_container_width=True):
        st.markdown("##### Studio Theme")
        for t_name, t_cfg in THEMES.items():
            prefix = "● " if t_name == st.session_state.theme_name else "○ "
            if st.button(f"{prefix}{t_name}", key=f"theme_pick_{t_name}", use_container_width=True):
                st.session_state.theme_name = t_name
                st.rerun()

st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)

# Clean centered Workspace Dock
if hasattr(st, "segmented_control"):
    picked_ws = st.segmented_control(
        "Workspace",
        options=WORKSPACES,
        key="workspace_nav",
        label_visibility="collapsed",
    )
    active_ws = picked_ws if picked_ws else st.session_state.workspace
    st.session_state.workspace = active_ws
else:
    active_ws = st.radio(
        "Workspace",
        options=WORKSPACES,
        key="workspace_nav",
        horizontal=True,
        label_visibility="collapsed",
    )
    st.session_state.workspace = active_ws


# =========================================================
# WORKSPACE 1: FORGE (UNIFIED CENTERED COMPOSER)
# =========================================================
if st.session_state.workspace == "Forge":
    st.markdown(
        f"""
        <div class="forge-hero">
          <h1 class="forge-title">What are we <span>mastering</span> today?</h1>
          <div class="forge-sub">Drop a paper, lecture notes, voice brief, or topic — JADU builds your interactive Atlas, 3D Recall deck, Feynman defense, and timed exam.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, center_col, _ = st.columns([0.55, 4.4, 0.55])
    with center_col:
        with st.container(border=True):
            mode_c1, mode_c2 = st.columns([2.4, 1], vertical_alignment="center")
            with mode_c1:
                input_mode = st.radio(
                    "Mode",
                    ["Notes / Paper Text", "Topic Name Only"],
                    horizontal=True,
                    label_visibility="collapsed",
                )
            with mode_c2:
                use_web = st.toggle("🌐 Web Grounding", value=False)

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
                    height=185,
                    label_visibility="collapsed",
                    placeholder="Paste lecture notes, a research abstract, textbook chapter, statute, or derivation here...",
                )

            # Integrated Composer Bottom Bar (Attachments + Voice + Primary CTA above the fold!)
            prev_files = st.session_state.get("forge_uploader") or []
            prev_voice = st.session_state.get("forge_voice")
            file_lbl = f"📎 Files ({len(prev_files)})" if prev_files else "📎 Attach PDF / Image"
            voice_lbl = "🎙️ Voice ✓" if prev_voice is not None else "🎙️ Voice Brief"

            tb1, tb2, tb3 = st.columns([1.25, 1.05, 1.7], vertical_alignment="center")
            with tb1:
                with st.popover(file_lbl, use_container_width=True):
                    st.caption("Upload research papers (PDF), slides, or handwritten notes.")
                    uploaded = st.file_uploader(
                        "Academic Files",
                        type=["pdf", "png", "jpg", "jpeg", "webp"],
                        accept_multiple_files=True,
                        key="forge_uploader",
                        label_visibility="collapsed",
                    )
            with tb2:
                with st.popover(voice_lbl, use_container_width=True):
                    if hasattr(st, "audio_input"):
                        st.caption("Record a spoken summary or research brief.")
                        voice_note = st.audio_input("Voice Brief", key="forge_voice", label_visibility="collapsed")
                    else:
                        voice_note = None
                        st.caption("Requires Streamlit >= 1.40")
            with tb3:
                forge_clicked = st.button("⚡ Forge Study Module", type="primary", use_container_width=True)

        # Compact Ghost Preset Pills underneath (zero truncation, zero box clutter)
        st.markdown(
            f"<div style='text-align:center;font-size:0.78rem;color:{t['muted']};margin:1.1rem 0 0.55rem 0;'>Try a higher-ed sample</div>",
            unsafe_allow_html=True,
        )
        p_cols = st.columns(len(DOMAIN_PRESETS))
        for col, (p_label, p_data) in zip(p_cols, DOMAIN_PRESETS.items()):
            with col:
                if st.button(p_label, key=f"preset_{p_label}", use_container_width=True):
                    st.session_state.academic_level = p_data["level"]
                    st.session_state.discipline = p_data["discipline"]
                    st.session_state.course_focus = p_data["course"]
                    st.session_state.source_text = p_data["text"]
                    st.toast(f"Loaded {p_label}", icon="⚡")
                    st.rerun()

        if forge_clicked:
            if not api_key:
                st.error("API key missing. Add `GEMINI_KEY` in Streamlit Secrets or open the left sidebar (`>`) under **Gemini AI Engine**.")
            elif not raw_text_input.strip() and not uploaded and not voice_note:
                st.warning("Enter a topic, paste notes, attach a PDF/image, or record a voice brief first.")
            else:
                with st.status("⚡ Forging Knowledge Atlas, 3D Recall Deck & Exam Arena...", expanded=True) as status:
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

                        status.update(label="✅ Module forged!", state="complete", expanded=False)
                        st.toast("Study Module ready!", icon="◈")
                        st.rerun()
                    except Exception as e:
                        status.update(label="❌ Forge failed", state="error", expanded=True)
                        st.error(f"Error: {e}")


# =========================================================
# WORKSPACE 2: KNOWLEDGE ATLAS
# =========================================================
elif st.session_state.workspace == "Atlas":
    if not mod:
        render_empty_state("Knowledge Atlas", "Forge a topic or upload material to generate its concept graph, interactive chart, and principle matrix.")
    else:
        st.session_state.atlas_visited = True
        top_l, top_r1, top_r2 = st.columns([2.8, 0.95, 0.85], vertical_alignment="center")
        with top_l:
            st.markdown(f"## {mod.title}")
            st.caption(mod.executive_brief)
        safe_fname = "".join(c if c.isalnum() else "_" for c in subject_label.lower())[:24]
        with top_r1:
            st.download_button(
                "🖨️ Print Sheet",
                data=build_printable_html(mod, academic_level, subject_label, assessment_goal),
                file_name=f"jadu_{safe_fname}_sheet.html",
                mime="text/html",
                use_container_width=True,
            )
        with top_r2:
            st.download_button(
                "📝 Notes .md",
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
        search_q = st.text_input("Filter Atlas", placeholder="🔍 Filter formulas, theorems, or concepts...", label_visibility="collapsed")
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
# WORKSPACE 4: FEYNMAN LAB (UNIFIED CLEAN DEFENSE STUDIO)
# =========================================================
elif st.session_state.workspace == "Feynman":
    st.markdown("### Feynman Defense Lab")
    st.caption(f"Teach a concept back in your own words (text or voice). Jadu evaluates rigor at the **{short_level}** standard.")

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
        f_aud_lbl = "🎙️ Spoken Defense ✓" if prev_f_audio is not None else "🎙️ Record Spoken Defense"

        fc1, fc2 = st.columns([1.15, 2], vertical_alignment="center")
        with fc1:
            with st.popover(f_aud_lbl, use_container_width=True):
                if hasattr(st, "audio_input"):
                    feynman_audio = st.audio_input("Record oral defense", key="feynman_audio_rec", label_visibility="collapsed")
                else:
                    feynman_audio = None
                    st.caption("Requires Streamlit >= 1.40")
        with fc2:
            grade_btn = st.button("🔬 Evaluate My Mastery", type="primary", use_container_width=True)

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
                    st.toast("Feynman evaluation ready!", icon="🔬")
                except Exception as e:
                    st.error(f"Evaluation error: {e}")

    ev: FeynmanEvaluation | None = st.session_state.feynman_eval
    if ev:
        st.markdown("<br>", unsafe_allow_html=True)
        r_col1, r_col2 = st.columns([1, 1.35], gap="large")
        with r_col1:
            with st.container(border=True):
                st.markdown(f"#### Mastery Grade: `{ev.overall_grade}`")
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
                    height=295,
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
                    "University / Licensing Standard (+1 / 0)",
                    "Competitive Negative (+4 / -1 — GATE / JEE / NEET)",
                    "Partial Penalty (+1 / -0.25)",
                    "Strict Penalty (+4 / -2)",
                ],
            )
            scheme_map = {
                "University / Licensing Standard (+1 / 0)": (1.0, 0.0),
                "Competitive Negative (+4 / -1 — GATE / JEE / NEET)": (4.0, -1.0),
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
                    if st.button("Submit & Grade Assessment", type="primary", use_container_width=True):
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
                        st.toast("Assessment graded!", icon="🎯")
                        st.rerun()
            with b2:
                if st.session_state.exam_submitted:
                    if st.button("Retake Assessment", use_container_width=True):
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

                st.markdown("<br>", unsafe_allow_html=True)
                a1, a2, a3 = st.columns(3)
                a1.markdown(f"<div class='kpi-card'><div class='kpi-val'>{total_score:g} / {max_score:g}</div><div class='kpi-lbl'>Total Score</div></div>", unsafe_allow_html=True)
                a2.markdown(f"<div class='kpi-card'><div class='kpi-val'>{acc}%</div><div class='kpi-lbl'>Attempt Accuracy</div></div>", unsafe_allow_html=True)
                a3.markdown(f"<div class='kpi-card'><div class='kpi-val'>{correct}✓ · {wrong}✗ · {skipped}–</div><div class='kpi-lbl'>Breakdown</div></div>", unsafe_allow_html=True)

                ch1, ch2 = st.columns(2, gap="medium")
                with ch1:
                    donut = go.Figure(go.Pie(
                        labels=["Correct", "Wrong", "Skipped"],
                        values=[correct, wrong, skipped],
                        hole=0.58,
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
                    if st.button("⚡ Generate 3-Question Recovery Drill", type="primary", use_container_width=True):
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
                    if st.button("Clear Vault", use_container_width=True):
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

            gen_audio_btn = st.button("🎙️ Generate Script & Synthesize Voice", type="primary", use_container_width=True)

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
                            status.update(label="✅ Studio audio ready!", state="complete", expanded=False)
                        except Exception as tts_err:
                            status.update(label="⚠️ Script ready (browser read-aloud active)", state="complete", expanded=False)
                            st.warning(f"Gemini TTS note: {tts_err}. Use the Instant Browser Read-Aloud player below.")
                    except Exception as e:
                        status.update(label="❌ Audio generation failed", state="error", expanded=True)
                        st.error(f"Error: {e}")

        if st.session_state.podcast_script:
            st.markdown("<br>", unsafe_allow_html=True)
            with st.container(border=True):
                st.markdown("#### Episode Player")
                if st.session_state.podcast_audio:
                    st.audio(st.session_state.podcast_audio, format="audio/wav")
                    st.download_button(
                        "⬇️ Download Audio (.wav)",
                        data=st.session_state.podcast_audio,
                        file_name="jadu_audio_briefing.wav",
                        mime="audio/wav",
                    )
                render_browser_tts_button(st.session_state.podcast_script, t)
                with st.expander("Read Transcript"):
                    st.write(st.session_state.podcast_script)


# =========================================================
# WORKSPACE 7: SOCRATIC & RESEARCH LAB (UNIFIED COMPOSER)
# =========================================================
elif st.session_state.workspace == "Lab":
    st.markdown("### Socratic & Research Lab")

    tc1, tc2 = st.columns([2.2, 0.55], vertical_alignment="center")
    with tc1:
        tutor_mode = st.radio(
            "Interaction Mode",
            ["Socratic Coach", "Rigorous Proof / Derivation", "Research Critic"],
            horizontal=True,
            label_visibility="collapsed",
        )
    with tc2:
        if st.button("Clear Chat", use_container_width=True):
            st.session_state.tutor_messages = []
            st.rerun()

    for m in st.session_state.tutor_messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    # Subtle quick-prompt chips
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
        l_img_lbl = "📷 Image ✓" if prev_l_img is not None else "📷 Attach Image"
        l_voice_lbl = "🎙️ Voice ✓" if prev_l_voice is not None else "🎙️ Ask by Voice"

        lc1, lc2, lc3 = st.columns([1.1, 1.1, 1.8], vertical_alignment="center")
        with lc1:
            with st.popover(l_img_lbl, use_container_width=True):
                doubt_img = st.file_uploader("Upload diagram / problem", type=["png", "jpg", "jpeg", "webp"], key="lab_img", label_visibility="collapsed")
        with lc2:
            with st.popover(l_voice_lbl, use_container_width=True):
                doubt_voice = st.audio_input("Ask by voice", key="lab_voice", label_visibility="collapsed") if hasattr(st, "audio_input") else None
        with lc3:
            send_doubt = st.button("Send to Lab →", type="primary", use_container_width=True)

    active_query = triggered_chip_text if triggered_chip_text else (doubt_text.strip() if send_doubt else "")
    has_media = send_doubt and (doubt_img is not None or doubt_voice is not None)

    if triggered_chip_text or send_doubt:
        if not api_key:
            st.error("API key missing.")
        elif not active_query and not has_media:
            st.warning("Type a question, click a quick chip, attach an image, or record a voice message.")
        else:
            user_label = active_query if active_query else "📎 [Sent Multimodal Image / Voice Inquiry]"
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