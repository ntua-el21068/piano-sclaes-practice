import random
import json
import os
import streamlit as st
import streamlit.components.v1 as components

# --- DATA STRUCTURES & SETUP ---
RECORD_FILE = "tempo_records.json"

# Load saved tempos so you don't lose progress between sessions
def load_records():
    if os.path.exists(RECORD_FILE):
        with open(RECORD_FILE, "r") as f:
            return json.load(f)
    return {}

def save_records(records):
    with open(RECORD_FILE, "w") as f:
        json.dump(records, f)

# Initialize Session States
if 'records' not in st.session_state:
    st.session_state.records = load_records()
if 'current_target' not in st.session_state:
    st.session_state.current_target = None
if 'session_score' not in st.session_state:
    st.session_state.session_score = 0

TONES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
SCALES = []
for tone in TONES:
    SCALES.append({"tone": tone, "type": "Major"})
    SCALES.append({"tone": tone, "type": "Minor (Harmonic)"})
    SCALES.append({"tone": tone, "type": "Minor (Melodic)"})

SCALE_TECHNIQUES = ["Root Position", "3rds", "6ths", "10ths"]
ARPEGGIOS_FOR_MAJOR = ["Arpeggio", "Major 7th Arpeggio"]
ARPEGGIOS_FOR_MINOR = ["Arpeggio", "Diminished 7th Arpeggio"]

# --- UI SETUP ---
st.set_page_config(page_title="Piano Practice Pro", page_icon="🎹", layout="centered")

# --- SIDEBAR: METRONOME & SCORE ---
with st.sidebar:
    st.title("🔥 Session Stats")
    st.metric(label="Practice Streak Score", value=st.session_state.session_score)
    
    st.markdown("---")
    st.title("⏱️ Metronome")
    # Custom HTML/JS Metronome injected into the sidebar
    # We use HTML so it runs in the browser via Web Audio API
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
            osc.frequency.value = 800; // Pitch of the click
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
    st.caption("*Note: Web browsers may pause the metronome when you generate a new scale to save memory. Just hit Play again!*")

# --- MAIN APP ---
st.title("🎹 Piano Practice Pro")
st.write("Generate a target, start the metronome, and log your clean tempos to build your score!")

tab1, tab2 = st.tabs(["Scales", "Arpeggios"])

# Function to handle generation
def generate_target(is_scale=True):
    base_scale = random.choice(SCALES)
    if is_scale:
        tech = random.choice(SCALE_TECHNIQUES)
        target = f"{base_scale['tone']} {base_scale['type']} - {tech}"
    else:
        tone = base_scale["tone"]
        if "Major" in base_scale["type"]:
            arpeggio_type = random.choice(ARPEGGIOS_FOR_MAJOR)
            target = f"{tone} Major - {arpeggio_type}"
        else:
            arpeggio_type = random.choice(ARPEGGIOS_FOR_MINOR)
            target = f"{tone} Minor - {arpeggio_type}"
            
    st.session_state.current_target = target

with tab1:
    if st.button("🎲 Generate Random Scale", type="primary", use_container_width=True):
        generate_target(is_scale=True)

with tab2:
    if st.button("🎲 Generate Random Arpeggio", type="primary", use_container_width=True):
        generate_target(is_scale=False)

st.markdown("---")

# --- PRACTICE TRACKING & SCORING ---
if st.session_state.current_target:
    target = st.session_state.current_target
    st.subheader("Currently Practicing:")
    st.success(f"🎵 **{target}**")
    
    # Check if we have a past record for this target
    personal_best = st.session_state.records.get(target, "None yet")
    st.info(f"🏆 Personal Best (Clean Tempo): **{personal_best} BPM**")
    
    st.write("### Log your session")
    col1, col2 = st.columns([2, 1])
    
    with col1:
        achieved_bpm = st.number_input("What BPM did you play cleanly?", min_value=40, max_value=240, value=120, step=5)
    
    with col2:
        st.write("") # Spacer
        st.write("") # Spacer
        if st.button("✅ Log Tempo & Score", use_container_width=True):
            # Update records
            current_record = st.session_state.records.get(target, 0)
            if current_record == "None yet" or achieved_bpm > int(current_record):
                st.session_state.records[target] = achieved_bpm
                save_records(st.session_state.records)
                st.toast(f"New Personal Best for {target}!", icon="🎉")
            else:
                st.toast("Solid practice logged!", icon="💪")
            
            # Increase Session Score
            st.session_state.session_score += 1
            st.rerun() # Refresh the UI to update the score in the sidebar
else:
    st.info("Hit a generate button above to start your practice session!")
