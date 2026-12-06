"""Lists chat models available to your Groq key.  Usage: python list_models.py"""
import os, requests

key = os.getenv("GROQ_API_KEY", "")
if not key:
    raise SystemExit("Set GROQ_API_KEY first:  set GROQ_API_KEY=your_key")

r = requests.get("https://api.groq.com/openai/v1/models",
                 headers={"Authorization": f"Bearer {key}"}, timeout=30)
if not r.ok:
    raise SystemExit(f"Error {r.status_code}: {r.text[:300]}")

models = sorted(m["id"] for m in r.json()["data"]
                if not any(x in m["id"].lower() for x in ("whisper", "tts", "guard", "embed", "orpheus")))
print("Available chat models:\n")
for m in models:
    print("  ", m)
print("\nPick a SMALL one (e.g. contains '8b' or 'instant') and a LARGE one (e.g. contains '70b' or 'versatile'), then:")
print("  set SMALL_MODEL=<small name>")
print("  set LARGE_MODEL=<large name>")
