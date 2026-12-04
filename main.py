
import os
import requests
from flask import Flask, request
from openai import OpenAI

app = Flask(__name__)

TELEGRAM_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
OPENAI_KEY = os.environ["OPENAI_API_KEY"]

client = OpenAI(api_key=OPENAI_KEY)

TG_URL = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"

bot_info = requests.get(
    f"{TG_URL}/getMe", timeout=20
).json()

BOT_ID = bot_info["result"]["id"]
BOT_USERNAME = bot_info["result"]["username"].lower()

def send_message(chat_id, text, reply_id=None):
    data = {
        "chat_id": chat_id,
        "text": text[:4000]
    }
    if reply_id:
        data["reply_to_message_id"] = reply_id

    requests.post(
        f"{TG_URL}/sendMessage",
        json=data,
        timeout=30
    )

def ask_ai(question):
    response = client.responses.create(
        model="gpt-4.1-mini",
        instructions=(
            "Ты RB_bot, дружелюбный AI-помощник "
            "группы Четвертак. Отвечай на русском языке, "
            "понятно, вежливо и по существу."
        ),
        input=question
    )
    return response.output_text

@app.route("/")
def home():
    return "RB_bot is running!"

@app.route("/webhook", methods=["POST"])
def webhook():
    update = request.json or {}
    message = update.get("message", {})

    if not message or "text" not in message:
        return "OK"

    chat_id = message["chat"]["id"]
    text = message["text"].strip()
    reply_id = message["message_id"]

    if text.startswith("/start"):
        send_message(
            chat_id,
            "Привет! Я RB_bot. Напиши /ask и свой вопрос.",
            reply_id
        )
        return "OK"

    if text.startswith("/ask"):
        question = text[4:].strip()
    else:
        is_reply = (
            message.get("reply_to_message", {})
            .get("from", {})
            .get("id") == BOT_ID
        )

        is_mention = f"@{BOT_USERNAME}" in text.lower()

        if not is_reply and not is_mention:
            return "OK"

        question = text.replace(
            f"@{BOT_USERNAME}", ""
        ).strip()

    if not question:
        send_message(chat_id, "Напиши свой вопрос.", reply_id)
        return "OK"

    try:
        answer = ask_ai(question)
        send_message(chat_id, answer, reply_id)
    except Exception:
        send_message(
            chat_id,
            "Извини, произошла ошибка. Попробуй ещё раз.",
            reply_id
        )

    return "OK"

if os.getenv("RENDER_EXTERNAL_URL"):
    requests.post(
        f"{TG_URL}/setWebhook",
        json={
            "url": os.getenv("RENDER_EXTERNAL_URL") + "/webhook"
        },
        timeout=20
    )
