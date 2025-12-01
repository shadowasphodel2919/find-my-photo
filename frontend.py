from flask import Flask, render_template, request, redirect, url_for, jsonify
import requests
import subprocess
import os

app = Flask(__name__)

FASTAPI_URL = "http://localhost:8000"   # your backend
INDEX_SCRIPT = "drive_Stream_indexed_service_account.py"


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/run-index", methods=["POST"])
def run_index():
    folder_id = request.form.get("folder_id")
    if not folder_id:
        return jsonify({"error": "Folder ID is required"}), 400

    # Run your existing indexing script in background
    try:
        subprocess.Popen(
            ["python", INDEX_SCRIPT, "--folder-id", folder_id],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        return jsonify({"status": "started", "message": "Indexing started in background"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/search", methods=["POST"])
def search():
    file = request.files.get("image")
    if not file:
        return jsonify({"error": "Image required"}), 400
    
    files = {"file": (file.filename, file.stream, file.mimetype)}
    res = requests.post(f"{FASTAPI_URL}/search", files=files)

    try:
        return jsonify(res.json())
    except:
        return jsonify({"error": "Backend error", "raw": res.text})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
