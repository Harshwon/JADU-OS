-items: center; justify-content: center;
}}
.time-txt {{
font-family: 'JetBrains Mono', monospace; font-size: 27px; font-weight: 800;
letter-spacing: 0.02em; color: {t['text']}; line-height: 1.1;
}}
.mode-lbl {{
font-size: 10px; letter-spacing: 0.1em; text-transform: uppercase;
color: {t['accent']}; margin-top: 3px; font-weight: 700;
}}
.actions {{ display: flex; gap: 7px; justify-content: center; margin-bottom: 10px; }}
.btn-main {{
flex: 1.4; padding: 8px 12px; border-radius: 999px; border: none;
background: linear-gradient(95deg, {t['accent']}, {t['accent_2']});
color: #fff; font-weight: 700; font-size: 12px; cursor: pointer;
box-shadow: 0 4px 14px {t['accent_soft']};
}}
.btn-sec {{
padding: 8px 11px; border-radius: 999px; border: 1px solid {t['border']};
background: transparent; color: {t['text']}; font-weight: 600; font-size: 12px; cursor: pointer;
}}
.btn-sec:hover {{ border-color: {t['accent']}; color: {t['accent']}; }}
.stats {{
display: flex; justify-content: space-between; align-items: center;
padding-top: 9px; border-top: 1px solid {t['border']};
font-size: 11px; color: {t['muted']}; font-family: 'JetBrains Mono', monospace;
}}
.chime-btn {{
padding: 3px 9px; border-radius: 999px; border: 1px solid {t['border']};
background: transparent; color: {t['muted']}; font-size: 10px; font-weight: 700; cursor: pointer;
}}
.chime-btn.on {{ color: {t['accent']}; border-color: {t['accent']}; background: {t['accent_soft']}; }}





25m
50m
5m
Watch

        <div class="ring-stage">
          <svg width="136" height="136" viewBox="0 0 136 136">
            <defs>
              <linearGradient id="clkGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="{t['accent']}"/>
                <stop offset="100%" stop-color="{t['accent_2']}"/>
              </linearGradient>
            </defs>
            <circle cx="68" cy="68" r="58" fill="none" stroke="{t['border']}" stroke-width="6"/>
            <circle id="ringArc" cx="68" cy="68" r="58" fill="none" stroke="url(#clkGrad)"
                    stroke-width="6" stroke-linecap="round" stroke-dasharray="364.42" stroke-dashoffset="0"
                    style="transition: stroke-dashoffset 0.35s linear;"/>
          </svg>
          <div class="ring-center">
            <div class="time-txt" id="timeTxt">25:00</div>
            <div class="mode-lbl" id="modeLbl">FOCUS</div>
          </div>
        </div>

        <div class="actions">
          <button class="btn-main" id="toggleBtn" onclick="toggleRun()">Start Focus</button>
          <button class="btn-sec" onclick="resetCurrent()">Reset</button>
        </div>

        <div class="stats">
          <span id="statTxt">0 blocks · 0m</span>
          <button class="chime-btn on" id="chimeBtn" onclick="toggleChime()">🔔 Chime On</button>
        </div>
      </div>

      <script>
        const KEY = 'jadu_focus_clock_v1';
        const CIRC = 364.42;
        const store = (() => {{
          try {{ return window.parent.localStorage; }} catch (e) {{ return window.localStorage; }}
        }})();

        function defaultState() {{
          return {{ mode: 'focus', totalSecs: 1500, remaining: 1500, running: false, endTime: 0, startTime: 0, sessions: 0, totalMins: 0, chime: true }};
        }}
        function load() {{
          try {{
            const raw = store.getItem(KEY);
            return raw ? {{ ...defaultState(), ...JSON.parse(raw) }} : defaultState();
          }} catch (e) {{ return defaultState(); }}
        }}
        function save(s) {{
          try {{ store.setItem(KEY, JSON.stringify(s)); }} catch (e) {{}}
        }}
        function fmt(sec) {{
          const s = Math.max(0, Math.floor(sec));
          return String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0');
        }}
        function playChime() {{
          try {{
            const AC = window.AudioContext || window.webkitAudioContext;
            if (!AC) return;
            const ctx = new AC();
            [523.25, 659.25, 783.99].forEach((f, i) => {{
              const o = ctx.createOscillator(), g = ctx.createGain();
              o.frequency.value = f;
              const t0 = ctx.currentTime + i * 0.13;
              g.gain.setValueAtTime(0.001, t0);
              g.gain.exponentialRampToValueAtTime(0.14, t0 + 0.03);
              g.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.48);
              o.connect(g); g.connect(ctx.destination);
              o.start(t0); o.stop(t0 + 0.5);
            }});
          }} catch (e) {{}}
        }}

        function setMode(mode, secs) {{
          const s = load();
          s.mode = mode;
          s.totalSecs = secs;
          s.remaining = secs;
          s.running = false;
          s.endTime = 0;
          s.startTime = 0;
          save(s);
          draw();
        }}

        function toggleRun() {{
          const s = load();
          if (s.running) {{
            if (s.mode === 'stopwatch') {{
              s.remaining = Math.floor((Date.now() - s.startTime) / 1000);
            }} else {{
              s.remaining = Math.max(0, Math.ceil((s.endTime - Date.now()) / 1000));
            }}
            s.running = false;
          }} else {{
            if (s.mode === 'stopwatch') {{
              s.startTime = Date.now() - (s.remaining || 0) * 1000;
            }} else {{
              if (s.remaining <= 0) s.remaining = s.totalSecs || 1500;
              s.endTime = Date.now() + s.remaining * 1000;
            }}
            s.running = true;
          }}
          save(s);
          draw();
        }}

        function resetCurrent() {{
          const s = load();
          s.running = false;
          s.remaining = s.mode === 'stopwatch' ? 0 : (s.totalSecs || 1500);
          s.endTime = 0;
          s.startTime = 0;
          save(s);
          draw();
        }}

        function toggleChime() {{
          const s = load();
          s.chime = !s.chime;
          save(s);
          draw();
        }}

        function draw() {{
          const s = load();
          let cur = s.remaining;
          if (s.running) {{
            if (s.mode === 'stopwatch') {{
              cur = Math.floor((Date.now() - s.startTime) / 1000);
            }} else {{
              cur = Math.max(0, Math.ceil((s.endTime - Date.now()) / 1000));
              if (cur <= 0) {{
                s.running = false;
                s.remaining = 0;
                if (s.mode === 'focus' || s.mode === 'deep') {{
                  s.sessions = (s.sessions || 0) + 1;
                  s.totalMins = (s.totalMins || 0) + Math.round((s.totalSecs || 1500) / 60);
                }}
                save(s);
                if (s.chime) playChime();
              }}
            }}
          }}

          document.getElementById('timeTxt').textContent = fmt(cur);
          const lblMap = {{ focus: 'FOCUS', deep: 'DEEP WORK', break: 'BREAK', stopwatch: 'STOPWATCH' }};
          document.getElementById('modeLbl').textContent = s.running ? '● ' + (lblMap[s.mode] || 'FOCUS') : (lblMap[s.mode] || 'FOCUS');
          document.getElementById('toggleBtn').textContent = s.running ? 'Pause' : (cur > 0 && cur < s.totalSecs && s.mode !== 'stopwatch' ? 'Resume' : 'Start');

          let frac = 1;
          if (s.mode === 'stopwatch') {{
            frac = (cur % 60) / 60;
          }} else if (s.totalSecs > 0) {{
            frac = cur / s.totalSecs;
          }}
          document.getElementById('ringArc').setAttribute('stroke-dashoffset', (CIRC * (1 - Math.max(0, Math.min(1, frac)))).toFixed(2));

          ['focus', 'deep', 'break', 'stopwatch'].forEach((m) => {{
            document.getElementById('m_' + m).classList.toggle('active', s.mode === m);
          }});

          document.getElementById('statTxt').textContent = `${{s.sessions || 0}} blocks · ${{s.totalMins || 0}}m`;
          const cb = document.getElementById('chimeBtn');
          cb.classList.toggle('on', s.chime !== false);
          cb.textContent = s.chime !== false ? '🔔 Chime On' : '🔕 Muted';
        }}

        draw();
        setInterval(draw, 350);
      </script>
    </body>
    </html>
    """,
    height=296,
)
def render_exam_stopwatch(t: dict, exam_id: str = "default"):
"""Persistent Exam Arena Clock (Stopwatch or 10m/20m Countdown) that survives quiz radio clicks."""
safe_id = json.dumps(f"jadu_exam_clock_{exam_id[:28]}")
components.html(
f"""




* {{ box-sizing: border-box; font-family: 'JetBrains Mono', monospace; }}
body {{ margin: 0; padding: 0; background: transparent; color: {t['text']}; }}
.bar {{
display: flex; align-items: center; justify-content: space-between; gap: 8px;
background: {t['surface_alt_solid']}; border: 1px solid {t['border']};
border-radius: 999px; padding: 6px 14px;
}}
.time {{ font-size: 17px; font-weight: 800; color: {t['accent']}; min-width: 58px; text-align: center; }}
.time.warn {{ color: {t['danger']}; }}
.grp {{ display: flex; gap: 4px; align-items: center; }}
button {{
padding: 4px 10px; border-radius: 999px; border: 1px solid {t['border']};
background: transparent; color: {t['text']}; font-size: 11px; font-weight: 700; cursor: pointer;
}}
button.primary {{
border: none; background: linear-gradient(135deg, {t['accent']}, {t['accent_2']}); color: #fff;
}}
button.chip {{ padding: 3px 7px; font-size: 10px; color: {t['muted']}; }}
button.chip.active {{ color: {t['accent']}; border-color: {t['accent']}; background: {t['accent_soft']}; }}





UP
10m
20m

00:00

Start
Reset



const KEY = {safe_id};
const store = (() => {{
try {{ return window.parent.localStorage; }} catch (e) {{ return window.localStorage; }}
}})();
function def() {{ return {{ mode: 'sw', total: 0, val: 0, running: false, t0: 0, tEnd: 0 }}; }}
function load() {{
try {{ const r = store.getItem(KEY); return r ? {{ ...def(), ...JSON.parse(r) }} : def(); }}
catch (e) {{ return def(); }}
}}
function save(s) {{ try {{ store.setItem(KEY, JSON.stringify(s)); }} catch (e) {{}} }}
function fmt(sec) {{
const s = Math.max(0, Math.floor(sec));
return String(Math.floor(s/60)).padStart(2,'0') + ':' + String(s%60).padStart(2,'0');
}}
function pickMode(m, total) {{
const s = {{ mode: m, total, val: m === 'sw' ? 0 : total, running: false, t0: 0, tEnd: 0 }};
save(s); draw();
}}
function swToggle() {{
const s = load();
if (s.running) {{
s.val = s.mode === 'sw' ? Math.floor((Date.now() - s.t0) / 1000) : Math.max(0, Math.ceil((s.tEnd - Date.now()) / 1000));
s.running = false;
}} else {{
if (s.mode === 'sw') {{ s.t0 = Date.now() - (s.val || 0) * 1000; }}
else {{ if (s.val <= 0) s.val = s.total; s.tEnd = Date.now() + s.val * 1000; }}
s.running = true;
}}
save(s); draw();
}}
function swReset() {{
const s = load();
s.running = false;
s.val = s.mode === 'sw' ? 0 : s.total;
save(s); draw();
}}
function draw() {{
const s = load();
let cur = s.val;
if (s.running) {{
if (s.mode === 'sw') cur = Math.floor((Date.now() - s.t0) / 1000);
else {{
cur = Math.max(0, Math.ceil((s.tEnd - Date.now()) / 1000));
if (cur <= 0) {{ s.running = false; s.val = 0; save(s); }}
}}
}}
const el = document.getElementById('sw');
el.textContent = fmt(cur);
el.classList.toggle('warn', s.mode !== 'sw' && cur > 0 && cur <= 60);
document.getElementById('swBtn').textContent = s.running ? 'Pause' : 'Start';
['sw', '10', '20'].forEach(k => document.getElementById('c_' + k).classList.toggle('active', s.mode === k));
}}
draw();
setInterval(draw, 400);



""",
height=46,
)

def render_3d_flashcard_deck(cards: list[FlashcardItem], t: dict, deck_id: str = "default"):
cards_json = json.dumps([c.model_dump() for c in cards]).replace("</", "<\/")
safe_deck_key = json.dumps(f"jadu_deck_{deck_id[:32]}")
components.html(
f"""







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




1 / 1

Mastered: 0
All Cards
Shuffle




TOPICPROMPT

Click card or press Space to flip


TOPICANSWER

Rate confidence · 1 Again · 2 Good · 3 Mastered




← Prev
Flip Card
Next →

1 · Again
2 · Good
3 · Mastered


const DECK_KEY = {safe_deck_key};
const store = (() => {{
try {{ return window.parent.localStorage; }} catch (e) {{ return window.localStorage; }}
}})();
let savedStatuses = {{}};
try {{ savedStatuses = JSON.parse(store.getItem(DECK_KEY) || '{{}}'); }} catch (e) {{}}

        const allCards = {cards_json}.map((c, i) => ({{ ...c, _id: i, status: savedStatuses[i] || 'new' }}));
        let activeIndices = allCards.map((_, i) => i);
        let pos = 0, flipped = false, onlyUnmastered = false;

        function persistStatuses() {{
          try {{
            const out = {{}};
            allCards.forEach((c, i) => {{ out[i] = c.status; }});
            store.setItem(DECK_KEY, JSON.stringify(out));
          }} catch (e) {{}}
        }}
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
            document.getElementById('frontBody').textContent = 'Every card in this deck is mastered! Log 100% below to update your Mastery Score.';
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
          persistStatuses();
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
def render_browser_tts_button(script_text: str, t: dict):
safe_json = json.dumps(script_text).replace("</", "<\/")
components.html(
f"""


Instant Browser Read-Aloud (Zero Quota)


Stop



const txt = {safe_json};
function speakNow() {{ window.speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(txt); u.rate = 1.02; window.speechSynthesis.speak(u); }}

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
f"{title}"
f"{subtitle}",
unsafe_allow_html=True,
)
if st.button("Go to Forge Studio", icon=":material/auto_awesome:", type="primary", use_container_width=True):
st.session_state._pending_workspace = "Forge"
st.rerun()

=========================================================
6. SESSION STATE & CROSS-WORKSPACE NAVIGATION
=========================================================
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
"model_choice": MODEL_SELECTOR_OPTIONS[0],
"last_used_model": "Free Tier Auto",
"module": None,
"source_files": [],
"source_text": "",
"web_context": "",
"exam_answers": {},
"exam_submitted": False,
"exam_accuracy_pct": 0,
"mistake_vault": [],
"recovery_drill": None,
"recovery_answers": {},
"recovery_submitted": False,
"recovery_accuracy_pct": 0,
"recall_mastered_pct": 0,
"feynman_eval": None,
"feynman_target_concept": None,
"podcast_script": "",
"podcast_audio": None,
"tutor_messages": [],
"_queued_lab_query": None,
"atlas_visited": False,
}
for k, v in INIT_STATE.items():
if k not in st.session_state:
st.session_state[k] = v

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

=========================================================
7. SIDEBAR — FREE-TIER STUDIO DRAWER
=========================================================
with st.sidebar:
st.markdown("### ◈ JADU Studio")
st.caption("Free-Tier Engine · Academic Profile · Study Vault")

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

    q_count = st.slider("Assessment Questions", 4, 8, 5)

with st.expander("Gemini Free-Tier Engine", icon=":material/tune:", expanded=False):
    model_choice = st.selectbox(
        "Model",
        options=MODEL_SELECTOR_OPTIONS,
        index=MODEL_SELECTOR_OPTIONS.index(st.session_state.model_choice),
        help="Strictly Free-Tier models. Auto-failover switches seamlessly if one model hits a 503 traffic spike.",
    )
    st.session_state.model_choice = model_choice

    thinking_depth = st.select_slider(
        "Reasoning Depth",
        options=["LOW", "MEDIUM", "HIGH"],
        value="LOW",
        help="LOW is fastest and most reliable on Free Tier; use MEDIUM/HIGH for complex derivations.",
    )
    api_key = resolve_api_key()
    if not api_key:
        api_key = st.text_input("Gemini API Key", type="password", help="Kept only in memory for this session.")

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
            ms = data.get("mastery_state", {})
            if ms:
                st.session_state.atlas_visited = bool(ms.get("atlas_visited", True))
                st.session_state.recall_mastered_pct = int(ms.get("recall_mastered_pct", 0))
                st.session_state.exam_submitted = bool(ms.get("exam_submitted", False))
                st.session_state.exam_accuracy_pct = int(ms.get("exam_accuracy_pct", 0))
                st.session_state.recovery_submitted = bool(ms.get("recovery_submitted", False))
                st.session_state.recovery_accuracy_pct = int(ms.get("recovery_accuracy_pct", 0))
                st.session_state.tutor_messages = ms.get("tutor_messages", [])
            st.session_state._pending_workspace = "Atlas"
            st.toast("Study Vault & Mastery progress restored!")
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

=========================================================
8. LUMINOUS ORBITAL GLASS CSS (v4.6)
=========================================================
st.markdown(
f"""

@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600;700&display=swap');

html, body, [class*="css"] {{
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    color: {t['text']};
}}
code, pre, .mono {{ font-family: 'JetBrains Mono', monospace !important; }}

@keyframes auroraFlow {{
    0% {{ background-position: 0% 50%; }}
    50% {{ background-position: 100% 50%; }}
    100% {{ background-position: 0% 50%; }}
}}

@keyframes fadeSlideUp {{
    from {{ opacity: 0; transform: translateY(8px); }}
    to {{ opacity: 1; transform: translateY(0); }}
}}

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

/* === SIDEBAR === */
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

/* High-contrast text */
.stMarkdown, .stMarkdown p, .stMarkdown li, label, h1, h2, h3, h4 {{
    color: {t['text']} !important;
}}
[data-testid="stCaptionContainer"] p {{
    color: {t['muted']} !important;
}}

/* Brand & Animated Hero */
.brand-mark {{
    font-size: 1.32rem;
    font-weight: 800;
    letter-spacing: -0.025em;
    color: {t['text']};
    line-height: 1.15;
    display: flex;
    align-items: center;
    gap: 6px;
}}
.brand-mark .diamond {{
    color: {t['accent']};
    text-shadow: 0 0 12px rgba({t['accent_rgb']}, 0.6);
}}
.brand-mark span.os {{
    background: linear-gradient(135deg, {t['accent']}, {t['accent_2']});
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}}
.free-badge {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.64rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 999px;
    background: {t['accent_soft']};
    border: 1px solid rgba({t['accent_rgb']}, 0.45);
    color: {t['accent']};
    letter-spacing: 0.04em;
    text-transform: uppercase;
}}
.brand-meta {{ font-size: 0.77rem; color: {t['muted']}; margin-top: 2px; }}

.mastery-pillar-row {{ margin-bottom: 8px; }}
.mastery-pillar-head {{
    display: flex;
    justify-content: space-between;
    font-size: 0.79rem;
    margin-bottom: 3px;
    color: {t['text']};
}}
.mastery-pillar-track {{
    width: 100%;
    height: 6px;
    background: {t['border']};
    border-radius: 999px;
    overflow: hidden;
}}
.mastery-pillar-fill {{
    height: 100%;
    background: linear-gradient(90deg, {t['accent']}, {t['accent_2']});
    border-radius: 999px;
}}

.forge-hero {{
    text-align: center;
    margin: 0.9rem auto 1.15rem auto;
    max-width: 720px;
    animation: fadeSlideUp 0.42s ease-out;
}}
.forge-title {{
    font-size: clamp(2.1rem, 4.3vw, 3.05rem);
    font-weight: 800;
    letter-spacing: -0.038em;
    line-height: 1.12;
    margin: 0;
    background: linear-gradient(95deg, {t['accent']} 0%, #60A5FA 35%, {t['accent_2']} 68%, {t['accent']} 100%);
    background-size: 220% auto;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: auroraFlow 7s ease infinite;
}}
.forge-sub {{
    color: {t['muted']};
    font-size: 0.94rem;
    line-height: 1.52;
    margin-top: 0.48rem;
}}

/* Frosted Orbital Glass Cards */
[data-testid="stVerticalBlockBorderWrapper"] {{
    position: relative;
    background: {t['surface']} !important;
    backdrop-filter: blur({t['blur']});
    -webkit-backdrop-filter: blur({t['blur']});
    border: 1px solid {t['border']} !important;
    border-radius: 26px !important;
    padding: 1.25rem 1.4rem !important;
    box-shadow: 0 22px 52px rgba(0, 0, 0, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.14);
    transition: border-color 0.22s ease, box-shadow 0.22s ease, transform 0.22s ease;
    animation: fadeSlideUp 0.35s ease-out;
}}
[data-testid="stVerticalBlockBorderWrapper"]:hover {{
    border-color: {t['border_hover']} !important;
    box-shadow: 0 24px 58px rgba(0, 0, 0, 0.34), 0 0 26px rgba({t['accent_rgb']}, 0.14), inset 0 1px 0 rgba(255, 255, 255, 0.20);
}}

/* === CENTERED FLOATING WORKSPACE PILL DOCK === */
div[data-testid="stSegmentedControl"],
div[data-testid="stButtonGroup"] {{
    display: flex !important;
    justify-content: center !important;
    width: 100% !important;
}}
div[data-testid="stSegmentedControl"] > div,
div[data-testid="stButtonGroup"] > div {{
    background: {t['surface']} !important;
    backdrop-filter: blur({t['blur']});
    -webkit-backdrop-filter: blur({t['blur']});
    border: 1px solid {t['border']} !important;
    border-radius: 999px !important;
    padding: 4px 5px !important;
    gap: 5px !important;
    box-shadow: 0 12px 30px rgba(0, 0, 0, 0.24), inset 0 1px 0 rgba(255, 255, 255, 0.12);
}}
div[data-testid="stSegmentedControl"] button,
div[data-testid="stButtonGroup"] button {{
    border-radius: 999px !important;
    border: 1px solid transparent !important;
    background: transparent !important;
    color: {t['muted']} !important;
    font-weight: 600 !important;
    font-size: 0.84rem !important;
    padding: 0.38rem 0.96rem !important;
    min-height: 2.18rem !important;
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
    background: linear-gradient(135deg, rgba({t['accent_rgb']}, 0.28) 0%, rgba({t['accent2_rgb']}, 0.26) 100%) !important;
    color: {'#FFFFFF' if t['mode'] == 'dark' else t['text']} !important;
    border: 1.5px solid {t['accent']} !important;
    box-shadow: 0 0 20px rgba({t['accent_rgb']}, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.38) !important;
}}
button[data-testid="stBaseButton-segmented_controlActive"] p,
button[data-testid="stBaseButton-segmented_controlActive"] span {{
    color: {'#FFFFFF' if t['mode'] == 'dark' else t['text']} !important;
}}

/* === TACTILE PILL RADIO CONTROLS === */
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

/* === CLEAN SINGLE-BORDER PILL INPUTS & DROPDOWNS === */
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
ul[role="listbox"] {{ padding: 4px !important; }}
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

/* === LUMINOUS PILL BUTTON SYSTEM === */
button[data-testid="stBaseButton-primary"],
.stButton button[kind="primary"] {{
    background: linear-gradient(95deg, {t['accent']} 0%, #3B82F6 48%, {t['accent_2']} 100%) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(255, 255, 255, 0.30) !important;
    border-radius: 999px !important;
    font-weight: 700 !important;
    font-size: 0.92rem !important;
    letter-spacing: 0.01em !important;
    min-height: 2.85rem !important;
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.22);
    box-shadow: 0 0 28px rgba({t['accent_rgb']}, 0.44), 0 8px 20px rgba(0, 0, 0, 0.26), inset 0 1px 0 rgba(255, 255, 255, 0.48) !important;
    transition: transform 0.14s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.16s ease, filter 0.14s ease !important;
}}
button[data-testid="stBaseButton-primary"]:hover,
.stButton button[kind="primary"]:hover {{
    transform: translateY(-2px) !important;
    filter: brightness(1.07) !important;
    box-shadow: 0 0 36px rgba({t['accent_rgb']}, 0.65), 0 12px 26px rgba(0, 0, 0, 0.30), inset 0 1px 0 rgba(255, 255, 255, 0.58) !important;
}}
button[data-testid="stBaseButton-primary"]:active,
.stButton button[kind="primary"]:active {{
    transform: translateY(0px) scale(0.985) !important;
}}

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
    min-height: 2.52rem !important;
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
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.16), inset 0 1px 0 rgba(255, 255, 255, 0.10);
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

Mount GPU cursor aura, constellation canvas & persistent background focus clock daemon
inject_interactive_atmosphere(t, enable_constellation=use_constellation, enable_cursor=st.session_state.cursor_aura)

=========================================================
9. ORBITAL TOP BAR + PERFORMANCE MASTERY + LIVE FOCUS CLOCK
=========================================================
mod: StudyModule | None = st.session_state.module
mastery = compute_mastery_report()
mastery_pct = mastery["total"]

nav_brand, nav_ring, nav_focus, nav_theme = st.columns([2.45, 1.48, 1.15, 1.28], vertical_alignment="center")

with nav_brand:
active_topic_hint = f" · {mod.title[:22]}" if mod else ""
st.markdown(
f"◈ JADU OS "
f"{html.escape(st.session_state.last_used_model)}"
f"{html.escape(level_key)} · {html.escape(subject_label)}{html.escape(active_topic_hint)}",
unsafe_allow_html=True,
)

with nav_ring:
ring_svg = svg_circular_ring(mastery_pct, t["accent"], t["accent_2"], t["border"], size=36, stroke=3.2)
r_c1, r_c2 = st.columns([0.46, 1.24], vertical_alignment="center")
with r_c1:
st.markdown(f"{ring_svg}", unsafe_allow_html=True)
with r_c2:
with st.popover(f"{mastery_pct}% · {mastery['rank']}", use_container_width=True):
big_ring = svg_circular_ring(mastery_pct, t["accent"], t["accent_2"], t["border"], size=48, stroke=4.2)
st.markdown(
f"{big_ring}"
f"{mastery['rank']} · {mastery_pct}%"
f"<div style='font-size:0.75rem;color:{t['muted']};'>Weighted Performance Mastery",
unsafe_allow_html=True,
)
for p_name, pts, max_pts, _ in mastery["pillars"]:
p_pct = int((pts / max_pts) * 100) if max_pts else 0
st.markdown(
f""
f"{html.escape(p_name)}"
f"<span style='font-family:JetBrains Mono,monospace;color:{t['accent']};'>{pts}/{max_pts}"
f""
f"",
unsafe_allow_html=True,
)
st.markdown("", unsafe_allow_html=True)
st.caption(f"Next best step: {mastery['next_label']}")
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
st.markdown("", unsafe_allow_html=True)

Centered Floating Pill Workspace Dock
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

=========================================================
WORKSPACE 1: FORGE (ORBITAL UNIFIED COMPOSER)
=========================================================
if st.session_state.workspace == "Forge":
st.markdown(
"""

What are we mastering today?
Drop a paper, lecture notes, voice brief, or topic — JADU builds your interactive Atlas,


3D Recall deck, Feynman defense, and timed exam.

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
                placeholder="e.g., Electric Charges & Fields, Transformer Attention, Black-Scholes PDE",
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
            st.error("API key missing. Add `GEMINI_KEY` in Streamlit Secrets or open the left sidebar (`>>`) under **Gemini Free-Tier Engine**.")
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
                        st.write("Analyzing voice brief...")
                        v_bytes = voice_note.getvalue()
                        stored_files.append((v_bytes, "audio/wav", "voice_brief.wav"))
                        parts.append(types.Part.from_bytes(data=v_bytes, mime_type="audio/wav"))

                    web_notes = ""
                    if use_web and raw_text_input.strip():
                        st.write("Running Google Search grounding...")
                        try:
                            g_resp, _ = generate_resilient(
                                client,
                                model_choice,
                                contents=f"Summarize verified core principles and key references at {academic_level} level in {subject_label} for: {raw_text_input[:450]}",
                                use_search=True,
                            )
                            web_notes = g_resp.text or ""
                        except Exception:
                            st.write("Web grounding temporarily busy — continuing with core synthesis...")
                            web_notes = ""

                    forge_prompt = f"""
You are a distinguished university professor and domain specialist in {subject_label}.
Calibrate all depth, terminology, mathematical rigor, and analytical nuance strictly for:

Academic Level: {academic_level}

Primary Goal: {assessment_goal}

Analyze all provided inputs (text, attached PDFs/images, voice brief, and web context) and generate a complete StudyModule JSON.

Strict guidelines:

prerequisites: 3-5 foundational concepts assumed at the {academic_level} level.

mind_nodes (6-8 nodes) & mind_edges (6-10 edges): Map logical dependencies from core foundations -> principles/theorems -> applications -> pitfalls. Use IDs N1..N8 and categories core/principle/concept/pitfall.

visual_chart: Build ONE genuinely informative chart for this topic:

If quantitative/STEM, use chart_type='line' with 12-16 accurate numeric (x_values as numeric strings, y_values as floats) points showing a key relationship or curve.

If qualitative/clinical/legal/historical/business, use chart_type='bar' with 5-7 meaningful comparative categories and numeric values.

core_principles: 4-6 key formulas, theorems, statutes, algorithms, or analytical frameworks. Provide pure LaTeX (without outer $ or $$) when mathematical, or '' when non-mathematical. State exact scope/assumptions/limits.

concepts: 4-5 high-depth conceptual breakdowns with real-world/research connections and critical pitfalls.

flashcards: 6 sharp active-recall flashcards testing definitions, proofs, edge cases, and intuition.

exam_questions: Exactly {q_count} original MCQs calibrated to {academic_level} & {assessment_goal}, mixing Foundational, Intermediate, and Advanced difficulty, with 4 distinct options and valid correct_index (0-3).

LEARNER INPUT:
{raw_text_input if raw_text_input.strip() else "(Analyze attached files/audio)"}

VERIFIED WEB CONTEXT:
{web_notes[:1800]}
"""
parts.append(forge_prompt)

                    resp, used_model = generate_resilient(
                        client,
                        model_choice,
                        contents=parts,
                        depth=thinking_depth,
                        schema=StudyModule,
                        status_logger=st.write,
                    )
                    new_mod = resp.parsed if resp.parsed is not None else StudyModule.model_validate_json(resp.text)

                    st.session_state.module = new_mod
                    st.session_state.source_files = stored_files
                    st.session_state.source_text = raw_text_input
                    st.session_state.web_context = web_notes
                    st.session_state.exam_answers = {}
                    st.session_state.exam_submitted = False
                    st.session_state.exam_accuracy_pct = 0
                    st.session_state.mistake_vault = []
                    st.session_state.recovery_drill = None
                    st.session_state.recovery_answers = {}
                    st.session_state.recovery_submitted = False
                    st.session_state.recovery_accuracy_pct = 0
                    st.session_state.recall_mastered_pct = 0
                    st.session_state.feynman_eval = None
                    st.session_state.podcast_script = ""
                    st.session_state.podcast_audio = None
                    st.session_state.tutor_messages = []
                    st.session_state.atlas_visited = True
                    st.session_state._pending_workspace = "Atlas"

                    status.update(label=f"Module forged with {used_model}!", state="complete", expanded=False)
                    st.toast(f"Study Module ready via {used_model}!")
                    st.rerun()
                except Exception as e:
                    status.update(label="Forge paused", state="error", expanded=True)
                    st.error(friendly_error_message(e))
=========================================================
WORKSPACE 2: KNOWLEDGE ATLAS
=========================================================
elif st.session_state.workspace == "Atlas":
if not mod:
render_empty_state("Knowledge Atlas", "Forge a topic or upload material to generate its concept graph, interactive chart, and principle matrix.")
else:
st.session_state.atlas_visited = True
top_l, top_r1, top_r2 = st.columns([2.8, 0.95, 0.9], vertical_alignment="center")
with top_l:
st.markdown(f"## {mod.title}")
st.caption(mod.executive_brief)
safe_fname = "".join(c if c.isalnum() else "" for c in subject_label.lower())[:24]
with top_r1:
st.download_button(
"Print Sheet",
icon=":material/print:",
data=build_printable_html(mod, academic_level, subject_label, assessment_goal),
file_name=f"jadu{safe_fname}sheet.html",
mime="text/html",
use_container_width=True,
)
with top_r2:
st.download_button(
"Notes .md",
icon=":material/download:",
data=build_markdown_export(mod, academic_level, subject_label, assessment_goal),
file_name=f"jadu{safe_fname}_notes.md",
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
        (k4, f"{mastery_pct}%", f"Mastery · {mastery['rank']}"),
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

            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
            qa1, qa2, _ = st.columns([1.2, 1.2, 1.6])
            with qa1:
                if st.button("Defend in Feynman", icon=":material/record_voice_over:", key=f"jump_feyn_{idx}", use_container_width=True):
                    st.session_state.feynman_target_concept = cp.heading
                    st.session_state._pending_workspace = "Feynman"
                    st.rerun()
            with qa2:
                if st.button("Deep-Dive in Lab", icon=":material/science:", key=f"jump_lab_{idx}", use_container_width=True):
                    st.session_state._queued_lab_query = f"Give me a deep-dive explanation and a tough edge-case question on '{cp.heading}' within {mod.title}."
                    st.session_state._pending_workspace = "Lab"
                    st.rerun()
=========================================================
WORKSPACE 3: 3D ACTIVE-RECALL FLASHCARD DECK
=========================================================
elif st.session_state.workspace == "Recall":
if not mod or not mod.flashcards:
render_empty_state("3D Active-Recall Deck", "Forge a study module first to generate an interactive 3D flashcard deck with spaced confidence ratings.")
else:
rc1, rc2 = st.columns([3.2, 1], vertical_alignment="center")
with rc1:
st.markdown(f"### 3D Active-Recall · {mod.title}")
st.caption("Click the card or press Space to flip, ←/→ to navigate, and 1/2/3 to rate mastery. Progress persists automatically.")
with rc2:
safe_csv = "".join(c if c.isalnum() else "" for c in mod.title.lower())[:24]
st.download_button(
"Export Anki (.csv)",
icon=":material/download:",
data=build_anki_csv(mod.flashcards),
file_name=f"jadu{safe_csv}_anki.csv",
mime="text/csv",
use_container_width=True,
)

    render_3d_flashcard_deck(mod.flashcards, t, deck_id=safe_csv)

    with st.container(border=True):
        m_c1, m_c2, m_c3 = st.columns([2.1, 1.0, 1.0], vertical_alignment="center")
        with m_c1:
            logged_pct = st.slider(
                "Sync Recall Mastery to Top Score (+20% max)",
                min_value=0,
                max_value=100,
                step=10,
                value=int(st.session_state.recall_mastered_pct),
            )
            if logged_pct != st.session_state.recall_mastered_pct:
                st.session_state.recall_mastered_pct = logged_pct
                st.rerun()
        with m_c2:
            if st.button("Half Mastered (50%)", use_container_width=True):
                st.session_state.recall_mastered_pct = 50
                st.toast("Recall mastery synced: 50%")
                st.rerun()
        with m_c3:
            if st.button("All Mastered (100%)", type="primary", use_container_width=True):
                st.session_state.recall_mastered_pct = 100
                st.toast("Recall deck mastered (+20% mastery)!")
                st.rerun()

    with st.expander("Quick-Scan Full Card List"):
        for idx, fc in enumerate(mod.flashcards, 1):
            st.markdown(f"**{idx}. [{fc.tag}]** {fc.front}  \n↳ *{fc.back}*")
=========================================================
WORKSPACE 4: FEYNMAN DEFENSE LAB
=========================================================
elif st.session_state.workspace == "Feynman":
st.markdown("### Feynman Defense Lab")
st.caption(f"Teach a concept back in your own words (text or voice). Jadu evaluates rigor at the {level_key} standard and updates your Mastery Score.")

concept_options = [c.heading for c in mod.concepts] if mod else ["Custom Topic"]
if mod:
    concept_options.append("Custom Topic")

default_idx = 0
if st.session_state.feynman_target_concept in concept_options:
    default_idx = concept_options.index(st.session_state.feynman_target_concept)

with st.container(border=True):
    selected_concept = st.selectbox("Concept to Defend", concept_options, index=default_idx)
    st.session_state.feynman_target_concept = selected_concept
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
resp, used_m = generate_resilient(
client,
model_choice,
contents=eval_parts,
depth="LOW",
schema=FeynmanEvaluation,
)
st.session_state.feynman_eval = resp.parsed or FeynmanEvaluation.model_validate_json(resp.text)
st.toast(f"Evaluated via {used_m} — Mastery Score updated!")
st.rerun()
except Exception as e:
st.error(friendly_error_message(e))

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
=========================================================
WORKSPACE 5: EXAM ARENA & MISTAKE VAULT
=========================================================
elif st.session_state.workspace == "Arena":
if not mod:
render_empty_state("Timed Exam Arena", "Forge a study module first to launch a rubric-scored mock assessment, analytics dashboard, and Mistake Vault.")
else:
s_col1, s_col2 = st.columns([1.25, 1.15], gap="medium", vertical_alignment="bottom")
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
safe_exam_id = "".join(c if c.isalnum() else "_" for c in mod.title.lower())
render_exam_stopwatch(t, exam_id=safe_exam_id)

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
                    c_hits = 0
                    for idx, q in enumerate(mod.exam_questions):
                        ans = max(0, min(q.correct_index, len(q.options[:4]) - 1))
                        chosen = st.session_state.exam_answers.get(idx)
                        if chosen == ans:
                            c_hits += 1
                        elif q.question not in existing_qs:
                            st.session_state.mistake_vault.append({
                                "subtopic": q.subtopic,
                                "difficulty": q.difficulty,
                                "question": q.question,
                                "correct_option": q.options[ans],
                                "solution": q.solution,
                            })
                    st.session_state.exam_accuracy_pct = int((c_hits / max(1, len(mod.exam_questions))) * 100)
                    st.toast("Assessment graded — Mastery Score updated!")
                    st.rerun()
        with b2:
            if st.session_state.exam_submitted:
                if st.button("Retake Assessment", icon=":material/refresh:", use_container_width=True):
                    st.session_state.exam_submitted = False
                    st.session_state.exam_answers = {}
                    st.session_state.exam_accuracy_pct = 0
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
            acc = int((correct / max(1, len(mod.exam_questions))) * 100)
            acc_ring = svg_circular_ring(acc, t["accent"], t["accent_2"], t["border"], size=44, stroke=4.0)

            st.markdown("<br>", unsafe_allow_html=True)
            a1, a2, a3 = st.columns(3)
            a1.markdown(f"<div class='kpi-card'><div class='kpi-val'>{total_score:g} / {max_score:g}</div><div class='kpi-lbl'>Total Score</div></div>", unsafe_allow_html=True)
            a2.markdown(
                f"<div class='kpi-card' style='display:flex;align-items:center;gap:12px;'>{acc_ring}"
                f"<div><div class='kpi-val'>{acc}%</div><div class='kpi-lbl'>Overall Accuracy</div></div></div>",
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
                                resp, _ = generate_resilient(
                                    client,
                                    model_choice,
                                    contents=f"Create 3 fresh {academic_level} {subject_label} remediation MCQs calibrated for {assessment_goal} targeting these exact weak subtopics: {weak_topics}. Include rigorous solutions.",
                                    depth="LOW",
                                    schema=RecoveryDrill,
                                )
                                st.session_state.recovery_drill = resp.parsed or RecoveryDrill.model_validate_json(resp.text)
                                st.session_state.recovery_answers = {}
                                st.session_state.recovery_submitted = False
                                st.session_state.recovery_accuracy_pct = 0
                            except Exception as e:
                                st.error(friendly_error_message(e))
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
                        r_hits = sum(
                            1 for idx, q in enumerate(drill.questions)
                            if st.session_state.recovery_answers.get(idx) == max(0, min(q.correct_index, len(q.options[:4]) - 1))
                        )
                        st.session_state.recovery_accuracy_pct = int((r_hits / max(1, len(drill.questions))) * 100)
                        st.toast(f"Recovery Drill scored {st.session_state.recovery_accuracy_pct}%!")
                        st.rerun()
=========================================================
WORKSPACE 6: AUDIO SEMINAR STUDIO
=========================================================
elif st.session_state.workspace == "Audio":
if not mod:
render_empty_state("Audio Seminar Studio", "Forge a study module first to generate spoken audio briefings powered by Gemini 3.8 TTS.")
else:
st.markdown(f"### Audio Seminar · {mod.title}")
st.caption("Convert your module into a spoken briefing powered by Gemini 3.8 Flash-Lite TTS (Free Tier).")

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

Output ONLY the exact words to be spoken aloud. No markdown symbols, no stage directions, no bullet symbols, no LaTeX backslashes.

Verbalize equations or technical notation naturally in spoken prose.
"""
s_resp, _ = generate_resilient(client, model_choice, contents=script_prompt, depth="LOW")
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
                  except Exception:
                      status.update(label="Script ready (browser read-aloud active)", state="complete", expanded=False)
                      st.info("Studio TTS is temporarily busy — use the zero-quota Browser Read-Aloud player below.")
                  st.rerun()
              except Exception as e:
                  status.update(label="Audio generation paused", state="error", expanded=True)
                  st.error(friendly_error_message(e))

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
=========================================================
WORKSPACE 7: SOCRATIC & RESEARCH LAB
=========================================================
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

queued_query = st.session_state._queued_lab_query
if queued_query:
    st.session_state._queued_lab_query = None

active_query = queued_query or triggered_chip_text or (doubt_text.strip() if send_doubt else "")
has_media = send_doubt and (doubt_img is not None or doubt_voice is not None)

if queued_query or triggered_chip_text or send_doubt:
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

                answer = st.write_stream(stream_resilient(client, model_choice, c_parts, depth="LOW"))
                st.session_state.tutor_messages.append({"role": "assistant", "content": answer})
            except Exception as e:
                st.error(friendly_error_message(e))
