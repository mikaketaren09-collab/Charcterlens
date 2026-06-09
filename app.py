import streamlit as st
import re
from collections import defaultdict, Counter

# ── Page config ──────────────────────────────────────────────
st.set_page_config(
    page_title="CharacterLens",
    page_icon="🔍",
    layout="centered"
)

# ── CSS ───────────────────────────────────────────────────────
st.markdown("""
<style>
    [data-testid="stAppViewContainer"] { background-color: #0e1117; }
    .app-title { font-size: 2.4rem; font-weight: 900; color: #e2b96f; letter-spacing: 1px; }
    .app-sub   { color: #90a4ae; font-size: 0.95rem; margin-bottom: 0.5rem; }
    .trait-card {
        background: #1a2332;
        border-left: 4px solid #e2b96f;
        border-radius: 10px;
        padding: 1rem 1.4rem;
        margin-bottom: 0.8rem;
    }
    .trait-pill {
        display: inline-block;
        padding: 4px 14px;
        border-radius: 20px;
        font-size: 0.82rem;
        font-weight: 700;
        margin: 3px 3px 3px 0;
    }
    .positive { background: #1b3a2a; color: #81c784; border: 1px solid #388e3c; }
    .negative { background: #3a1a1a; color: #ef9a9a; border: 1px solid #c62828; }
    .neutral  { background: #1a2a3a; color: #90caf9; border: 1px solid #1565c0; }
    .evidence-box {
        background: #111820;
        border-radius: 6px;
        padding: 0.6rem 1rem;
        margin-top: 0.5rem;
        color: #78909c;
        font-size: 0.85rem;
        font-style: italic;
    }
    .score-bar-fill {
        height: 8px;
        border-radius: 4px;
        background: linear-gradient(90deg, #e2b96f, #f9a825);
        margin-top: 4px;
    }
    .footer { color: #37474f; font-size: 0.78rem; text-align: center; margin-top: 3rem; }
</style>
""", unsafe_allow_html=True)

# ── Trait Lexicon ─────────────────────────────────────────────
# Each trait maps to trigger keywords found in text descriptions of a character
TRAIT_LEXICON = {
    # Positive traits
    "Brave / Courageous":    ("positive", ["brave", "courage", "courageous", "fearless", "bold", "daring", "heroic", "valiant", "gallant", "unafraid", "faced", "confronted", "stood up", "risked"]),
    "Intelligent / Clever":  ("positive", ["intelligent", "clever", "smart", "brilliant", "sharp", "genius", "wise", "astute", "perceptive", "cunning", "quick-witted", "logical", "analytical", "deduced", "reasoned", "calculated"]),
    "Kind / Compassionate":  ("positive", ["kind", "compassionate", "gentle", "caring", "warm", "generous", "tender", "sympathetic", "empathetic", "loving", "nurturing", "helped", "comforted", "consoled", "gave"]),
    "Loyal / Devoted":       ("positive", ["loyal", "devoted", "faithful", "dedicated", "steadfast", "committed", "trustworthy", "reliable", "stood by", "never left", "always there"]),
    "Determined / Persistent":("positive",["determined", "persistent", "stubborn", "relentless", "tenacious", "resolute", "never gave up", "refused to quit", "kept going", "persevered", "driven"]),
    "Honest / Truthful":     ("positive", ["honest", "truthful", "sincere", "candid", "frank", "straightforward", "direct", "open", "transparent", "told the truth", "never lied"]),
    "Confident":             ("positive", ["confident", "self-assured", "assertive", "certain", "decisive", "secure", "composed", "poised"]),
    "Curious / Inquisitive": ("positive", ["curious", "inquisitive", "questioning", "investigative", "exploring", "wondered", "sought to know", "fascinated", "interested"]),
    "Ambitious":             ("positive", ["ambitious", "driven", "goal-oriented", "aspiring", "motivated", "striving", "reaching for"]),
    "Charismatic / Charming":("positive", ["charming", "charismatic", "magnetic", "captivating", "persuasive", "likable", "attractive", "enchanting"]),

    # Negative traits
    "Arrogant / Prideful":   ("negative", ["arrogant", "proud", "prideful", "conceited", "vain", "haughty", "superior", "condescending", "dismissive", "looked down", "sneered"]),
    "Cowardly":              ("negative", ["coward", "cowardly", "fearful", "timid", "afraid", "scared", "retreated", "fled", "ran away", "backed down", "avoided"]),
    "Selfish / Greedy":      ("negative", ["selfish", "greedy", "self-centered", "narcissistic", "egotistic", "inconsiderate", "took", "kept for himself", "kept for herself", "refused to share"]),
    "Deceptive / Manipulative":("negative",["deceptive", "manipulative", "cunning", "scheming", "lied", "deceived", "tricked", "manipulated", "betrayed", "falsified", "pretended"]),
    "Impulsive / Reckless":  ("negative", ["impulsive", "reckless", "hasty", "careless", "rushed", "acted without thinking", "rash", "irresponsible"]),
    "Cruel / Ruthless":      ("negative", ["cruel", "ruthless", "heartless", "merciless", "brutal", "cold-blooded", "sadistic", "vicious", "harsh", "punished", "tortured"]),
    "Jealous / Envious":     ("negative", ["jealous", "envious", "resentful", "bitter", "covetous", "grudging", "resented", "envied"]),

    # Neutral / complex traits
    "Reserved / Introverted":("neutral",  ["reserved", "quiet", "introverted", "withdrawn", "silent", "solitary", "private", "distant", "kept to himself", "kept to herself", "rarely spoke"]),
    "Mysterious / Enigmatic":("neutral",  ["mysterious", "enigmatic", "secretive", "unknown", "hidden", "obscure", "unpredictable", "puzzling", "inscrutable"]),
    "Emotional / Sensitive": ("neutral",  ["emotional", "sensitive", "expressive", "passionate", "intense", "felt deeply", "cried", "wept", "overcome", "moved"]),
    "Rational / Cold":       ("neutral",  ["rational", "logical", "cold", "detached", "unemotional", "calculated", "objective", "analytical", "stoic"]),
    "Rebellious":            ("neutral",  ["rebellious", "defiant", "disobedient", "resistant", "refused", "challenged", "went against", "opposed", "broke the rules"]),
}

# ── Core Functions ────────────────────────────────────────────
def extract_character_sentences(text, character_name):
    """Extract sentences that mention the character."""
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    name_parts = character_name.lower().split()
    relevant = []
    for s in sentences:
        sl = s.lower()
        if any(part in sl for part in name_parts):
            relevant.append(s)
    return relevant

def analyze_traits(sentences, min_evidence=1):
    """Score each trait based on keyword hits in relevant sentences."""
    combined = ' '.join(sentences).lower()
    trait_results = []

    for trait, (valence, keywords) in TRAIT_LEXICON.items():
        hits = []
        for kw in keywords:
            pattern = rf'\b{re.escape(kw)}\b'
            matches = re.findall(pattern, combined)
            if matches:
                hits.extend(matches)

        if len(hits) >= min_evidence:
            # Find evidence sentences
            evidence = []
            for s in sentences:
                sl = s.lower()
                if any(re.search(rf'\b{re.escape(kw)}\b', sl) for kw in keywords):
                    evidence.append(s[:160])
                    if len(evidence) >= 2:
                        break

            trait_results.append({
                'trait': trait,
                'valence': valence,
                'score': len(hits),
                'keywords_found': list(set(hits))[:5],
                'evidence': evidence
            })

    # Sort by score descending
    trait_results.sort(key=lambda x: x['score'], reverse=True)
    return trait_results

def get_valence_emoji(valence):
    return {'positive': '🟢', 'negative': '🔴', 'neutral': '🔵'}.get(valence, '⚪')

# ── UI ────────────────────────────────────────────────────────
st.markdown('<div class="app-title">🔍 CharacterLens</div>', unsafe_allow_html=True)
st.markdown('<div class="app-sub">AI-Assisted Character Trait Identifier for Literary Texts — paste any novel excerpt and detect personality traits of any character.</div>', unsafe_allow_html=True)
st.markdown("---")

# ── Input Section ─────────────────────────────────────────────
col1, col2 = st.columns([2, 1])
with col1:
    character_name = st.text_input("👤 Character name", placeholder="e.g. Hamlet, Gatsby, Elizabeth, Atticus...")
with col2:
    sensitivity = st.selectbox("Sensitivity", ["Normal (≥2 hits)", "High (≥1 hit)", "Strict (≥3 hits)"])

sensitivity_map = {"Normal (≥2 hits)": 2, "High (≥1 hit)": 1, "Strict (≥3 hits)": 3}
min_hits = sensitivity_map[sensitivity]

text_input = st.text_area(
    "📖 Paste your novel text here:",
    height=220,
    placeholder="Paste any passage, chapter, or excerpt from a novel. The longer the text, the more accurate the analysis..."
)

analyze_btn = st.button("🔍 Analyze Character", use_container_width=True, type="primary")

# ── Results ───────────────────────────────────────────────────
if analyze_btn:
    if not character_name.strip():
        st.warning("Please enter a character name.")
    elif not text_input.strip():
        st.warning("Please paste some text.")
    elif len(text_input.split()) < 20:
        st.warning("Text is too short. Please paste a longer passage for accurate analysis.")
    else:
        with st.spinner(f"Analyzing {character_name}..."):
            sentences = extract_character_sentences(text_input, character_name)
            
            if not sentences:
                st.error(f"No sentences mentioning **{character_name}** were found. Check the spelling or try a different name.")
            else:
                trait_results = analyze_traits(sentences, min_evidence=min_hits)

                st.success(f"Found **{len(sentences)}** sentence(s) mentioning **{character_name}**.")

                if not trait_results:
                    st.info("No strong personality traits detected. Try lowering sensitivity to 'High (≥1 hit)' or paste a longer text.")
                else:
                    # ── Trait Summary Pills ───────────────────
                    st.markdown(f"### 🧠 Character Profile: *{character_name}*")

                    pos_traits = [r for r in trait_results if r['valence'] == 'positive']
                    neg_traits = [r for r in trait_results if r['valence'] == 'negative']
                    neu_traits = [r for r in trait_results if r['valence'] == 'neutral']

                    # Summary pills
                    all_pills = ""
                    for r in trait_results[:8]:
                        css = r['valence']
                        all_pills += f'<span class="trait-pill {css}">{get_valence_emoji(r["valence"])} {r["trait"].split("/")[0].strip()}</span>'
                    st.markdown(all_pills, unsafe_allow_html=True)

                    st.markdown("---")

                    # ── Metrics ───────────────────────────────
                    mc1, mc2, mc3, mc4 = st.columns(4)
                    mc1.metric("Total Traits", len(trait_results))
                    mc2.metric("🟢 Positive", len(pos_traits))
                    mc3.metric("🔴 Negative", len(neg_traits))
                    mc4.metric("🔵 Complex", len(neu_traits))

                    st.markdown("---")

                    # ── Detailed Results ──────────────────────
                    tab1, tab2, tab3 = st.tabs([f"🟢 Positive ({len(pos_traits)})", f"🔴 Negative ({len(neg_traits)})", f"🔵 Complex ({len(neu_traits)})"])

                    def render_traits(trait_list):
                        if not trait_list:
                            st.info("No traits in this category detected.")
                            return
                        max_score = max(r['score'] for r in trait_list) if trait_list else 1
                        for r in trait_list:
                            bar_pct = int((r['score'] / max_score) * 100)
                            kw_str = ", ".join(f"`{k}`" for k in r['keywords_found'])
                            st.markdown(f"""
                            <div class="trait-card">
                                <b style="color:#e2b96f; font-size:1rem">{get_valence_emoji(r['valence'])} {r['trait']}</b>
                                <span style="color:#546e7a; font-size:0.8rem; margin-left:10px">Score: {r['score']}</span>
                                <div style="background:#0e1117; border-radius:4px; margin-top:6px;">
                                    <div class="score-bar-fill" style="width:{bar_pct}%;"></div>
                                </div>
                                <p style="color:#78909c; font-size:0.82rem; margin:8px 0 4px 0;">
                                    <b>Keywords detected:</b> {', '.join(r['keywords_found'])}
                                </p>
                            </div>
                            """, unsafe_allow_html=True)
                            if r['evidence']:
                                with st.expander(f"📄 Evidence ({len(r['evidence'])} sentence(s))"):
                                    for ev in r['evidence']:
                                        st.markdown(f'<div class="evidence-box">"{ev}..."</div>', unsafe_allow_html=True)

                    with tab1:
                        render_traits(pos_traits)
                    with tab2:
                        render_traits(neg_traits)
                    with tab3:
                        render_traits(neu_traits)

                    # ── Interpretation ────────────────────────
                    st.markdown("---")
                    st.markdown("### 📝 Literary Interpretation")

                    dominant = trait_results[0]['trait'] if trait_results else "—"
                    if len(pos_traits) > len(neg_traits):
                        overall = "**predominantly positive**, suggesting a heroic or sympathetic role in the narrative"
                    elif len(neg_traits) > len(pos_traits):
                        overall = "**predominantly negative**, suggesting an antagonistic or morally complex role"
                    else:
                        overall = "**ambivalent and complex**, suggesting a multi-dimensional character arc"

                    st.markdown(f"""
                    Based on the textual evidence, **{character_name}** appears {overall}.
                    The most strongly evidenced trait is **{dominant}** (score: {trait_results[0]['score']}).
                    This analysis is based on {len(sentences)} sentence(s) directly referencing the character.

                    > ⚠️ *This tool provides computational support for literary analysis. Human interpretation
                    remains essential for understanding irony, subtext, and narrative context.*
                    """)

# ── Footer ────────────────────────────────────────────────────
st.markdown("---")
st.markdown('<div class="footer">CharacterLens · Mika Rafael Ketaren (NIM: 2233220013) · Class VI-C · FBS UNIMED · 2026</div>', unsafe_allow_html=True)
