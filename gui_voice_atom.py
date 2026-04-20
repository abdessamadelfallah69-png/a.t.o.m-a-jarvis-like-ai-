import tkinter as tk
import threading
import ollama
import json
import os
import asyncio
import edge_tts
import subprocess
import webbrowser
import psutil
import speech_recognition as sr

# ---------------- MEMORY ----------------
MEMORY_FILE = "memory.json"

def load_memory():
    try:
        if os.path.exists(MEMORY_FILE):
            with open(MEMORY_FILE, "r") as f:
                return json.load(f)
    except:
        pass
    return []

def save_memory():
    try:
        with open(MEMORY_FILE, "w") as f:
            json.dump(history, f)
    except:
        pass

history = load_memory()

# ---------------- SYSTEM ----------------
SYSTEM_PROMPT = """
You are A.T.O.M JARVIS OS.
You help with apps, gaming, and system tasks.
Be fast and natural.
"""

# ---------------- VOICE OUTPUT ----------------
VOICE = "en-GB-RyanNeural"

async def speak(text):
    try:
        tts = edge_tts.Communicate(text, VOICE)
        await tts.save("voice.mp3")
        os.system("mpg123 voice.mp3")
    except:
        pass

def talk(text):
    threading.Thread(target=lambda: asyncio.run(speak(text)), daemon=True).start()

# ---------------- VOICE INPUT ----------------
recognizer = sr.Recognizer()

listening = False
voice_active = False

def listen_hold():
    global listening

    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source)
        chunks = []

        while listening:
            try:
                audio = recognizer.listen(source, timeout=1, phrase_time_limit=1)
                chunks.append(audio)
            except:
                pass

    if not chunks:
        return ""

    try:
        full_audio = sr.AudioData(
            b"".join([c.get_raw_data() for c in chunks]),
            chunks[0].sample_rate,
            chunks[0].sample_width
        )
        return recognizer.recognize_google(full_audio).lower()
    except:
        return ""

def handle_voice():
    global voice_active

    if voice_active:
        return

    voice_active = True

    text = listen_hold()

    if "hey atom" in text:
        text = text.replace("hey atom", "").strip()

    if text.strip():
        process(text)

    voice_active = False

# ---------------- COMMANDS ----------------
def open_app(app):
    try:
        subprocess.Popen([app])
        return f"Opening {app}"
    except:
        return f"Can't open {app}"

def browse(query):
    webbrowser.open(f"https://www.google.com/search?q={query}")
    return f"Searching {query}"

def close_lag_apps():
    for proc in psutil.process_iter(['name']):
        try:
            name = proc.info['name']
            if name and any(x in name.lower() for x in ["chrome","firefox","code","discord"]):
                proc.terminate()
        except:
            pass
    return "Lag apps closed"

def gaming_mode():
    os.system("pactl set-sink-volume @DEFAULT_SINK@ 80%")
    subprocess.Popen(["steam"])
    subprocess.Popen(["discord"])
    return "Gaming mode activated"

def start_recording():
    try:
        subprocess.Popen(["obs"])
        return "OBS started"
    except:
        try:
            subprocess.Popen(["flatpak", "run", "com.obsproject.Studio"])
            return "OBS started (flatpak)"
        except:
            return "OBS not found"

def ranked_prep():
    close_lag_apps()
    gaming_mode()
    start_recording()
    return "Ranked prep complete"

def handle_commands(text):
    if "gaming mode" in text:
        return gaming_mode()
    if "ranked" in text:
        return ranked_prep()
    if "record" in text:
        return start_recording()
    if "open" in text:
        return open_app(text.replace("open", "").strip())
    if "browse" in text:
        return browse(text.replace("browse", "").strip())
    if "close lag" in text:
        return close_lag_apps()
    return None

# ---------------- AI ----------------
def ask_ai(text):
    try:
        res = ollama.chat(
            model="llama3.2:latest",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": text}
            ],
            options={
                "num_ctx": 4096,
                "num_predict": 300,
                "temperature": 0.7
            }
        )
        return res.get("message", {}).get("content", "...")
    except:
        return "AI ERROR"

# ---------------- UI ----------------
root = tk.Tk()
root.title("A.T.O.M JARVIS OS v4")
root.geometry("1000x600")
root.configure(bg="#05070d")

chat = tk.Text(root, bg="#0a0f1a", fg="#00ff88")
chat.pack(fill="both", expand=True)

entry = tk.Entry(root, bg="#0a0f1a", fg="white")
entry.pack(fill="x")

crt = tk.Label(root, text="JARVIS READY", bg="black", fg="#00ff66")
crt.pack(fill="x")

def update(text):
    crt.config(text=text)

# ---------------- PROCESS ----------------
def process(text):
    chat.insert(tk.END, "YOU: " + text + "\n")

    cmd = handle_commands(text)

    if cmd:
        chat.insert(tk.END, "A.T.O.M: " + cmd + "\n\n")
        update(cmd)
        talk(cmd)
        return

    reply = ask_ai(text)

    chat.insert(tk.END, "A.T.O.M: " + reply + "\n\n")
    update(reply)
    talk(reply)

# ---------------- KEY HANDLING ----------------
def on_key_press(event):
    global listening

    if event.keysym.lower() == "v" and not listening:
        listening = True
        update("🎤 Listening...")

        threading.Thread(target=handle_voice, daemon=True).start()

def on_key_release(event):
    global listening

    if event.keysym.lower() == "v":
        listening = False
        update("🛑 Stopped")

root.bind("<KeyPress-v>", on_key_press)
root.bind("<KeyRelease-v>", on_key_release)

# ---------------- SEND ----------------
def send():
    text = entry.get()
    entry.delete(0, tk.END)
    threading.Thread(target=process, args=(text,), daemon=True).start()

root.bind("<Return>", lambda e: send())

root.mainloop()