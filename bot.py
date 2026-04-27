import os
import asyncio
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
import google.generativeai as genai
import requests
from PIL import Image
from io import BytesIO

# Ambil dari Environment Variables di Render
SLACK_BOT_TOKEN = os.environ.get("SLACK_BOT_TOKEN")
SLACK_APP_TOKEN = os.environ.get("SLACK_APP_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

app = App(token=SLACK_BOT_TOKEN)
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')   # atau gemini-1.5-flash-8b untuk lebih hemat

TRIGGER_KEYWORDS = ["5r", "audit 5r", "cek 5r", "#5r", "evaluasi 5r", "5r audit"]

def is_5r_trigger(text: str) -> bool:
    if not text:
        return False
    return any(kw in text.lower() for kw in TRIGGER_KEYWORDS)

@app.event("message")
async def handle_message(event, say, client):
    text = event.get("text", "")
    files = event.get("files", [])
    images = [f for f in files if f.get("mimetype", "").startswith("image/")]

    if len(images) < 2 or not is_5r_trigger(text):
        return

    await say(text="🔄 Sedang menganalisis foto-foto 5R Anda...", thread_ts=event["ts"])

    image_parts = []
    for file in images:
        try:
            file_info = await client.files_info(file=file["id"])
            url = file_info["file"]["url_private_download"]
            headers = {"Authorization": f"Bearer {SLACK_BOT_TOKEN}"}
            response = requests.get(url, headers=headers)
            img = Image.open(BytesIO(response.content))
            image_parts.append(img)
        except Exception as e:
            print(f"Error download gambar: {e}")

    if not image_parts:
        await say(text="❌ Maaf, gagal memproses gambar.", thread_ts=event["ts"])
        return

    prompt = """
Anda adalah auditor profesional 5R (Ringkas, Rapi, Resik, Rawat, Rajin).
Analisis semua foto secara detail dan obyektif dengan nada positif & membangun.

Struktur respons:
1. **Ringkasan Umum**  
2. **Evaluasi per 5R** (Ringkas, Rapi, Resik, Rawat, Rajin)  
3. **Kekuatan** (poin positif)  
4. **Area Perbaikan & Saran Praktis** (prioritas tinggi dulu)  
5. **Skor keseluruhan 5R (1-10)** + rekomendasi selanjutnya

Gunakan bahasa Indonesia yang sopan, ramah, dan memotivasi tim.
"""

    try:
        response = model.generate_content([prompt] + image_parts)
        analysis = response.text

        await say(
            text=f"✅ *Analisis 5R Selesai*\n\n{analysis}",
            thread_ts=event["ts"]
        )
    except Exception as e:
        await say(text=f"❌ Terjadi kesalahan analisis: {str(e)}", thread_ts=event["ts"])

if __name__ == "__main__":
    handler = SocketModeHandler(app, SLACK_APP_TOKEN)
    handler.start()
