import random
import json
import os
import streamlit as st
import streamlit.components.v1 as components

# --- DATA STRUCTURES & SETUP ---
DB_FILE = "practice_db.json"

# Load the database
def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r") as f:
            return json.load(f)
    return {}

def save_db(db):
    with open(DB_FILE, "w") as f:
        json.dump(db, f)

# Initialize Session States
if 'db' not in st.session_state:
    st.session_state.db = load_db()
if 'current_target' not in st.session_state:
    st.session_state.current_target = None
if 'session_score' not in st.session_state:
    st.session_state.session_score = 0

TONES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
SCALES_BASE = []
for tone in TONES:
    SCALES_BASE.append({"tone": tone, "type": "Major"})
    SCALES_BASE.append({"tone": tone, "type": "Minor (Harmonic)"})
    SCALES_BASE.append({"tone": tone, "type": "Minor (Melodic)"})

SCALE_TECHNIQUES = ["Root Position", "3rds", "6ths", "10ths"]
ARPEGGIOS_FOR_MAJOR = ["Arpeggio", "Major 7th Arpeggio"]
ARPEGGIOS_FOR_MINOR = ["Arpeggio", "Diminished 7th Arpeggio"]

# Generate full lists for the directories
ALL_SCALES_TARGETS = [f"{s['tone']} {s['type']} - {tech}" for s in SCALES_BASE for tech in SCALE_TECHNIQUES]
ALL_ARPEGGIOS_TARGETS = []
for s in SCALES_BASE:
    tone = s["tone"]
    if "Major" in s["type"]:
        for arp in ARPEGGIOS_FOR_MAJOR:
            ALL_ARPEGGIOS_TARGETS.append(f"{tone} Major - {arp}")
    else:
        for arp in ARPEGGIOS_FOR_MINOR:
            ALL_ARPEGGIOS_TARGETS.append(f"{tone} Minor - {arp}")

# Remove duplicates from arpeggios (since harmonic/melodic share the same arpeggios usually)
ALL_ARPEGGIOS_TARGETS = sorted(list(set(ALL_ARPEGGIOS_TARGETS)))


# --- UI SETUP ---
st.set_page_config(page_title="Piano Practice Pro", page_icon="🎹", layout="centered")

# --- SIDEBAR: METRONOME & SCORE ---
with st.sidebar:
    st.title("🔥 Session Stats")
    st.metric(label="Practice Streak Score", value=st.session_state.session_score)
    
    st.markdown("---")
    st.title("⏱️ Metronome")
    metronome_html = """
    <div style="text-align: center; font-family: sans-serif; color: white; background-color: #262730; padding: 20px; border-radius: 10px;">
        <h3 style="margin-top:0;">BPM: <span id="bpm-val">120</span></h3>
        <input type="range" id="bpm" min="40" max="240" value="120" style="width: 100%; margin-bottom: 15px;">
        <br>
        <button id="play-btn" onclick="toggle()" style="padding: 10px 20px; font-weight: bold; background-color: #FF4B4B; color: white; border: none; border-radius: 5px; cursor: pointer;">Play / Stop</button>
    </div>
    <script>
        let audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        let isPlaying = false;
        let timerID;
        let bpm = 120;
        
        document.getElementById('bpm').oninput = function() {
            bpm = this.value;
            document.getElementById('bpm-val').innerText = bpm;
        }
        
        function playClick() {
            let osc = audioCtx.createOscillator();
            let gainNode = audioCtx.createGain();
            osc.connect(gainNode);
            gainNode.connect(audioCtx.destination);
            osc.frequency.value = 800; 
            gainNode.gain.setValueAtTime(1, audioCtx.currentTime);
            gainNode.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + 0.1);
            osc.start();
            osc.stop(audioCtx.currentTime + 0.1);
        }
        
        function schedule() {
            if(isPlaying) {
                playClick();
                timerID = setTimeout(schedule, 60000 / bpm);
            }
        }
        
        function toggle() {
            isPlaying = !isPlaying;
            let btn = document.getElementById('play-btn');
            if(isPlaying) {
                if (audioCtx.state === 'suspended') audioCtx.resume();
                btn.style.backgroundColor = '#00CC66';
                schedule();
            } else {
                btn.style.backgroundColor = '#FF4B4B';
                clearTimeout(timerID);
            }
        }
    </script>
    """
    components.html(metronome_html, height=200)
    
    st.markdown("---")
    st.title("💾 Data Backup")
    st.write("Streamlit Cloud resets occasionally. Download your data to keep it safe!")
    db_json = json.dumps(st.session_state.db, indent=4)
    st.download_button(label="Download Backup (.json)", data=db_json, file_name="practice_db_backup.json", mime="application/json")


# --- HELPER FUNCTION: DISPLAY STATS & NOTES ---
def display_target_dashboard(target_name):
    # Ensure target exists in DB
    if target_name not in st.session_state.db:
        st.session_state.db[target_name] = {"bpm": 0, "notes": ""}
        
    target_data = st.session_state.db[target_name]
    
    st.subheader(f"🎵 {target_name}")
    
    col_score, col_notes = st.columns([1, 1])
    with col_score:
        pb = target_data["bpm"] if target_data["bpm"] > 0 else "None yet"
        st.info(f"🏆 High Score: **{pb} BPM**")
        
    with col_notes:
        # The Popover for Greek Notes
        with st.popover("📝 Παρατηρήσεις"):
            st.write(f"**Notes for {target_name}**")
            new_notes = st.text_area("Write your notes here:", value=target_data["notes"], height=150, key=f"note_{target_name}")
            if st.button("Save Notes", key=f"save_{target_name}"):
                st.session_state.db[target_name]["notes"] = new_notes
                save_db(st.session_state.db)
                st.toast("Παρατηρήσεις saved!", icon="✅")

# --- MAIN APP ---
st.title("🎹 Piano Practice Pro")

# 4 Tabs for organization
tab_rand_scale, tab_rand_arp, tab_all_scales, tab_all_arps = st.tabs([
    "🎲 Rand Scale", "🎲 Rand Arp", "📚 All Scales", "📚 All Arps"
])

# Function to handle random generation
def generate_target(is_scale=True):
    if is_scale:
        st.session_state.current_target = random.choice(ALL_SCALES_TARGETS)
    else:
        st.session_state.current_target = random.choice(ALL_ARPEGGIOS_TARGETS)

with tab_rand_scale:
    if st.button("Generate Random Scale", type="primary", use_container_width=True):
        generate_target(is_scale=True)
        
with tab_rand_arp:
    if st.button("Generate Random Arpeggio", type="primary", use_container_width=True):
        generate_target(is_scale=False)

# Render Random Practice Session UI (Shows under the random tabs)
if st.session_state.current_target:
    st.markdown("---")
    target = st.session_state.current_target
    
    # Display the dashboard (Title, High score, Notes popover)
    display_target_dashboard(target)
    
    # Session Logging
    st.write("### Log your session")
    col1, col2 = st.columns([2, 1])
    with col1:
        achieved_bpm = st.number_input("What BPM did you play cleanly?", min_value=40, max_value=240, value=120, step=5, key="bpm_input")
    with col2:
        st.write("") # Spacer
        st.write("") # Spacer
        if st.button("✅ Log Tempo", use_container_width=True):
            current_pb = st.session_state.db[target]["bpm"]
            if achieved_bpm > current_pb:
                st.session_state.db[target]["bpm"] = achieved_bpm
                save_db(st.session_state.db)
                st.toast(f"New Personal Best!", icon="🎉")
            else:
                st.toast("Solid practice logged!", icon="💪")
            
            st.session_state.session_score += 1
            st.rerun()

# --- DIRECTORY TABS ---
with tab_all_scales:
    st.header("📚 Scales Directory")
    # Searchable dropdown
    selected_scale = st.selectbox("Search or select a scale to view/edit:", [""] + ALL_SCALES_TARGETS)
    if selected_scale:
        st.markdown("---")
        display_target_dashboard(selected_scale)
        st.write(f"*(Any notes saved here will automatically load when you roll {selected_scale} in the randomizer)*")

with tab_all_arps:
    st.header("📚 Arpeggios Directory")
    # Searchable dropdown
    selected_arp = st.selectbox("Search or select an arpeggio to view/edit:", [""] + ALL_ARPEGGIOS_TARGETS)
    if selected_arp:
        st.markdown("---")
        display_target_dashboard(selected_arp)
        st.write(f"*(Any notes saved here will automatically load when you roll {selected_arp} in the randomizer)*")
