# app.py
import streamlit as st
import random
from collections import Counter
import datetime
import hashlib
import json
import requests
import os

# ---------------- Colors ----------------
COLORS = {
    "empty": "#e0e0e0",
    "green": "#6aaa64",
    "yellow": "#c9b458",
    "gray": "#bdbdbd",
    "text": "#22223b",
}

# ---------------- Config ----------------
ROWS = 6
COLS = 5
WORDS_FILE = "words_5.txt"
STATS_FILE = "wordle_stats.json"

# ---------------- Word Lists ----------------
FALLBACK_WORDS = [
    "about","other","which","their","there","apple","grape","mango","peach","berry",
    "lemon","melon","chair","table","plant","glass","stone","flame","cloud","dream",
    "crash","trace","place","spare","share","stare","crate","slate","brave","blink",
    "pride","drive","bring","sling","sugar","cider","orbit","vivid","cabin","knock",
    "rinse","smile","snack","track","video","zesty","quick","jazzy","fuzzy","piano"
]

def load_words(filename=WORDS_FILE):
    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            return [w.strip().lower() for w in f if len(w.strip())==5 and w.strip().isalpha()]
    return FALLBACK_WORDS

WORDS = load_words()

# ---------------- Word Scoring ----------------
def score_guess(guess, target):
    result = [0]*5
    counts = Counter(target)
    for i in range(5):
        if guess[i]==target[i]:
            result[i]=2
            counts[guess[i]] -= 1
    for i in range(5):
        if result[i]==0 and counts.get(guess[i],0)>0:
            result[i]=1
            counts[guess[i]] -=1
    return result

def get_daily_word(words):
    today = datetime.date.today().isoformat()
    idx = int(hashlib.sha256(today.encode()).hexdigest(),16) % len(words)
    return words[idx]

def get_definition(word):
    try:
        url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{word}"
        resp = requests.get(url, timeout=5)
        data = resp.json()
        if isinstance(data,list) and "meanings" in data[0]:
            meanings = data[0]["meanings"]
            if meanings and "definitions" in meanings[0]:
                return meanings[0]["definitions"][0].get("definition","")
        return "No definition found."
    except:
        return "No definition found."

# ---------------- Stats ----------------
def load_stats():
    if os.path.exists(STATS_FILE):
        with open(STATS_FILE,"r") as f:
            return json.load(f)
    return {}

def save_stats(stats):
    with open(STATS_FILE,"w") as f:
        json.dump(stats,f)

def get_player_stats(stats, player):
    return stats.get(player, {"games":0,"wins":0,"streak":0,"max_streak":0})

def update_stats(stats, player, win):
    s = stats.get(player, {"games":0,"wins":0,"streak":0,"max_streak":0})
    s["games"] += 1
    if win:
        s["wins"] += 1
        s["streak"] += 1
        if s["streak"] > s["max_streak"]:
            s["max_streak"] = s["streak"]
    else:
        s["streak"] = 0
    stats[player] = s
    save_stats(stats)
    return s

# ---------------- Streamlit App ----------------
st.set_page_config(page_title="Wordle Python", layout="centered")
st.title("🎯 Wordle — Python Streamlit")

# ---------------- Session State ----------------
if "player" not in st.session_state:
    st.session_state.player = st.text_input("Enter your player name:", value="Player")
if "daily_mode" not in st.session_state:
    st.session_state.daily_mode = False
if "hard_mode" not in st.session_state:
    st.session_state.hard_mode = False
if "target" not in st.session_state:
    st.session_state.target = get_daily_word(WORDS) if st.session_state.daily_mode else random.choice(WORDS)
if "guesses" not in st.session_state:
    st.session_state.guesses = []
if "current_guess" not in st.session_state:
    st.session_state.current_guess = ""
if "stats" not in st.session_state:
    st.session_state.all_stats = load_stats()
    st.session_state.stats = get_player_stats(st.session_state.all_stats, st.session_state.player)

# ---------------- Functions ----------------
def reset_game():
    st.session_state.guesses = []
    st.session_state.current_guess = ""
    st.session_state.target = get_daily_word(WORDS) if st.session_state.daily_mode else random.choice(WORDS)

def submit_guess():
    guess = st.session_state.current_guess.lower()
    if len(guess)!=5:
        st.warning("Word must be 5 letters!")
        return
    if guess not in WORDS:
        st.warning("Word not in list!")
        return
    if guess in st.session_state.guesses:
        st.warning("Already guessed!")
        return
    st.session_state.guesses.append(guess)
    marks = score_guess(guess, st.session_state.target)
    if guess == st.session_state.target:
        st.success(f"🎉 Correct! The word is {st.session_state.target.upper()}")
        defn = get_definition(st.session_state.target)
        st.info(f"Meaning: {defn}")
        update_stats(st.session_state.all_stats, st.session_state.player, True)
    elif len(st.session_state.guesses) >= 6:
        st.error(f"💀 Out of tries! Answer: {st.session_state.target.upper()}")
        defn = get_definition(st.session_state.target)
        st.info(f"Meaning: {defn}")
        update_stats(st.session_state.all_stats, st.session_state.player, False)
    st.session_state.current_guess = ""

def display_board():
    for r in range(6):
        cols = st.columns(5)
        if r < len(st.session_state.guesses):
            guess = st.session_state.guesses[r]
            marks = score_guess(guess, st.session_state.target)
            for c, ch in enumerate(guess):
                color = COLORS["green"] if marks[c]==2 else COLORS["yellow"] if marks[c]==1 else COLORS["gray"]
                cols[c].markdown(f"<div style='background-color:{color};text-align:center;padding:10px;color:white;font-weight:bold'>{ch.upper()}</div>", unsafe_allow_html=True)
        elif r == len(st.session_state.guesses):
            for c in range(5):
                ch = st.session_state.current_guess[c].upper() if c < len(st.session_state.current_guess) else ""
                cols[c].markdown(f"<div style='background-color:{COLORS['empty']};text-align:center;padding:10px'>{ch}</div>", unsafe_allow_html=True)
        else:
            for c in range(5):
                cols[c].markdown(f"<div style='background-color:{COLORS['empty']};text-align:center;padding:10px'></div>", unsafe_allow_html=True)

# ---------------- Controls ----------------
col1, col2, col3 = st.columns([1,2,1])
with col1:
    if st.button("🎮 New Game"):
        reset_game()
with col2:
    st.checkbox("Daily Mode", value=st.session_state.daily_mode, key="daily_mode", on_change=reset_game)
with col3:
    st.checkbox("Hard Mode", value=st.session_state.hard_mode, key="hard_mode")

st.text_input("Type your guess:", key="current_guess", max_chars=5, on_change=submit_guess)
display_board()

# ---------------- Stats ----------------
with st.expander("📊 Your Stats & Leaderboard"):
    player_stats = get_player_stats(st.session_state.all_stats, st.session_state.player)
    st.write(f"Games Played: {player_stats['games']}, Wins: {player_stats['wins']}, Current Streak: {player_stats['streak']}, Max Streak: {player_stats['max_streak']}")
    leaderboard = sorted(st.session_state.all_stats.items(), key=lambda x: x[1].get("max_streak",0), reverse=True)
    st.write("🏆 Leaderboard (Best Streaks)")
    for i, (p, s) in enumerate(leaderboard[:10],1):
        st.write(f"{i}. {p}: Max Streak {s['max_streak']} | Wins: {s['wins']} | Games: {s['games']}")
