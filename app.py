from flask import Flask, request
import requests
import os
import uuid
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2 import service_account

app = Flask(__name__)

BOT_TOKEN = "8617693102:AAHsFey4VX2qz3O2f-uvv-6XEjcwFCQkY4s"
TG_API = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

SCOPES = ["https://www.googleapis.com/auth/drive.file"]

creds = service_account.Credentials.from_service_account_file(
    "service.json", scopes=SCOPES
)

drive = build("drive", "v3", credentials=creds)


def send(chat_id, text):
    requests.get(TG_API, params={"chat_id": chat_id, "text": text})


def download(url, path):
    r = requests.get(url, stream=True)
    with open(path, "wb") as f:
        for chunk in r.iter_content(1024 * 1024):
            f.write(chunk)


def upload(file_path, name):
    file_metadata = {"name": name}

    media = MediaFileUpload(file_path, resumable=True)

    file = drive.files().create(
        body=file_metadata,
        media_body=media,
        fields="id"
    ).execute()

    file_id = file["id"]

    drive.permissions().create(
        fileId=file_id,
        body={"type": "anyone", "role": "reader"}
    ).execute()

    return f"https://drive.google.com/file/d/{file_id}/view"


@app.route("/", methods=["POST"])
def webhook():

    data = request.json

    if "message" not in data:
        return "ok"

    msg = data["message"]
    chat_id = msg["chat"]["id"]
    url = msg["text"]

    file_id = str(uuid.uuid4())
    path = f"/tmp/{file_id}"

    try:
        send(chat_id, "⬇️ Download started")

        download(url, path)

        send(chat_id, "☁️ Uploading to Drive...")

        link = upload(path, file_id)

        send(chat_id, f"✅ Done:\n{link}")

        os.remove(path)

    except Exception as e:
        send(chat_id, f"❌ Error:\n{e}")

    return "ok"