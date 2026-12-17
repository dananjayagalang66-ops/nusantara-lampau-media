"""Gemini TTS narration. Usage: python3 tts.py script.txt out.wav [voice] [model]
Key read from $GEMINI_API_KEY or ~/.nl/gemini_key. Output: 24 kHz mono WAV.
"""
import base64, json, os, sys, time, urllib.request, wave

def key():
    k = os.environ.get("GEMINI_API_KEY")
    if not k:
        k = open(os.path.expanduser("~/.nl/gemini_key")).read().strip()
    return k

STYLE = "You are a calm, deep-voiced Indonesian documentary narrator. Read the user text aloud exactly as written, in Indonesian, with dramatic pauses at each full stop. Do not read these instructions."

def tts(text, out, voice="Charon", model="gemini-3.8-flash-tts"):
    body = {"contents": [{"parts": [{"text": text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    for attempt in range(4):
        req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "x-goog-api-key": key()})
        try:
            d = json.load(urllib.request.urlopen(req, timeout=300)); break
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:400]
            if e.code in (429, 500, 503) and attempt < 3:
                time.sleep(20 * (attempt + 1)); continue
            sys.exit(f"TTS error {e.code}: {msg}")
    pcm = base64.b64decode(d["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)

if __name__ == "__main__":
    tts(open(sys.argv[1]).read(), sys.argv[2], *(sys.argv[3:5]))
