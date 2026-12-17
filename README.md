<div align="center">

# ◈ JADU OS

### Multimodal AI Study Studio built with Streamlit & Gemini

[![Open in Streamlit](https://img.shields.io/badge/Launch%20App-jaduos.streamlit.app-22D3EE?style=for-the-badge&logo=streamlit&logoColor=white)](https://jaduos.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Gemini API](https://img.shields.io/badge/Google-Gemini%20API-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![License: MIT](https://img.shields.io/badge/License-MIT-10B981?style=for-the-badge)](LICENSE)

*Drop a research paper, lecture notes, PDF, image, voice brief, or topic name — JADU OS compiles an interactive Knowledge Atlas, 3D Active-Recall deck, Feynman oral defense lab, anti-repeat timed exam, audio seminar, and Socratic tutor in one workspace.*

**[🚀 Launch Live App](https://jaduos.streamlit.app/)** · **[🐛 Report Bug](https://github.com/Harshwon/JADU-OS/issues)** · **[✨ Request Feature](https://github.com/Harshwon/JADU-OS/issues)**

</div>

---

<!-- Add a screenshot of your Atlas or Forge workspace to docs/preview.png and uncomment:
[![JADU OS Preview](docs/preview.png)](https://jaduos.streamlit.app/)
-->

## Live Demo

Try JADU OS directly in your browser without any local setup:

👉 **[https://jaduos.streamlit.app/](https://jaduos.streamlit.app/)**

---

## Workspaces

| Workspace | Purpose | Key Capabilities |
| :--- | :--- | :--- |
| **Forge** | Multimodal Ingestion | Paste notes, enter a topic, upload PDFs/images, or record a voice brief. Supports optional Google Search grounding and 4 built-in higher-ed presets (Transformers, Black-Scholes PDE, Cardiac Physiology, Judicial Review). |
| **Atlas** | Structured Knowledge Map | Interactive Graphviz concept dependency map, Plotly data/curve visualizations, searchable LaTeX principles with scope/limits, `+2 Deep Edge Cases` generator, printable KaTeX cheat sheet (`.html`), and Markdown notes (`.md`). |
| **Recall** | 3D Active-Recall Deck | Flip-card study deck with KaTeX math rendering, keyboard navigation (`Space`, `←/→`, `1/2/3`), persistent mastery ratings, anti-repeat `+6 New Cards` / `Fresh Deck` generators, and Anki `.csv` export. |
| **Feynman** | Written & Oral Defense | Defend module concepts or unseen generated scenarios via text or voice recording. Graded on a 4-axis Plotly radar chart (Accuracy, Clarity, Rigor, Completeness) with examiner deductions and a model explanation. |
| **Arena** | Timed Mock Exam & Vault | Non-repeating MCQ generator (3–15 questions) with difficulty targeting, scoring rubrics (`+1/0`, `+4/-1`, `+1/-0.25`, `+4/-2`), persistent stopwatch/countdown clock (`UP`, `10m`, `20m`, `30m`), Mistake Vault, and Recovery Drills. |
| **Audio** | Seminar Briefings | Multi-language spoken scripts (English, Hinglish, Hindi, Spanish, French, German) synthesized via Gemini TTS (`.wav` download) with a zero-quota browser read-aloud fallback. |
| **Lab** | Socratic & Research Chat | Streaming multimodal tutor (text, image, voice) switchable between **Socratic Coach**, **Rigorous Proof / Derivation**, and **Research Critic**, paired with quick-prompt chips. |

---

## Architecture & UX Highlights

- **Resilient Free-Tier Failover:** Automatically cycles through `gemini-3.5-flash-lite` → `gemini-3.8-flash` → `gemini-4-hydrogen` on `429`/`503` errors or malformed JSON, validating every structured payload against Pydantic schemas inside the retry loop.
- **Weighted 100-Point Mastery Ring:** Tracks live progression across Atlas (15 pts), 3D Recall (20 pts), Exam Arena + Recovery Drills (35 pts), Feynman Defense (20 pts), and Audio/Lab inquiry (10 pts), ranking sessions from **Novice** to **Master**.
- **Academic Calibration:** Adapts rigor and terminology across academic levels (*High School* through *PhD* and *Medical/Law/Pro*), 10 disciplines, custom courses, and exam targets (*University Finals, Research, GRE/GATE/JEE/MCAT, USMLE/CFA/Bar*).
- **Portable Study Vault:** Export and restore full sessions (module, mastery scores, Feynman grading, Mistake Vault, audio transcript, and chat history) as a single `.json` file.
- **Orbital Glass UI & Focus Clock:** Five curated dark/light themes (*Midnight Aurora, Obsidian Emerald, Solarized Espresso, Ivory Monograph, Nordic Frost*), an interactive neural constellation backdrop, and a persistent Pomodoro/Stopwatch focus clock in the top bar.

---

## Quick Start (Local Development)

### 1. Clone the repository

```bash
git clone [https://github.com/Harshwon/JADU-OS.git](https://github.com/Harshwon/JADU-OS.git)
cd JADU-OS
```

### 2. Create a virtual environment & install dependencies

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure your Gemini API key

Get a free key from [Google AI Studio](https://aistudio.google.com/apikey), then choose one of the three options below:

**Option A — Streamlit Secrets (recommended)**
Create `.streamlit/secrets.toml`:

```toml
GEMINI_KEY = "your_gemini_api_key_here"
```

**Option B — Environment Variable**

```bash
# macOS / Linux
export GEMINI_API_KEY="your_gemini_api_key_here"

# Windows PowerShell
$env:GEMINI_API_KEY="your_gemini_api_key_here"
```

**Option C — In-App Sidebar**
Launch the app without a preset key and paste it directly into **Sidebar → Gemini Free-Tier Engine**.

### 4. Run JADU OS

```bash
streamlit run app.py
```

---

## Deploy Your Own Instance on Streamlit Cloud

1. Fork or push this repository to GitHub.
2. Open [share.streamlit.io](https://share.streamlit.io/) and click **New app**.
3. Select your repository, branch `main`, and main file path `app.py`.
4. Under **Advanced settings → Secrets**, add:
   ```toml
   GEMINI_KEY = "your_gemini_api_key_here"
   ```
5. Click **Deploy**.

---

## Project Structure

```text
JADU-OS/
├── .devcontainer/        # Dev container setup for Codespaces / VS Code
├── .streamlit/           # Streamlit theme config & local secrets.toml (gitignored)
├── app.py                # Main JADU OS application (v4.9)
├── requirements.txt      # Python dependencies
├── LICENSE               # MIT License
└── README.md             # Project documentation
```

---

## Requirements

Core packages expected in `requirements.txt`:

```text
streamlit>=1.40.0
google-genai
pydantic>=2.0.0
plotly
```

---

## License

Distributed under the [MIT License](LICENSE).
