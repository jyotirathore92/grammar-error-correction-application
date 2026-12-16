"""DEVELOPMENT STUB - not part of the submission.

Serves frontend/ and returns canned replies from POST /correct, so the page can
be built before the real NLP backend exists. It does not check any grammar.
"""
import re
import time
from pathlib import Path

from flask import Flask, jsonify, request

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"

SLOW_SECONDS = 5

# static_url_path="" serves files from the root, so "style.css" in the HTML works.
app = Flask(__name__, static_folder=FRONTEND, static_url_path="")

# sentence -> edits, in order: (start, end, replacement, category, explanation)
CANNED_EDITS = {
    "She go to college every day.": [
        (4, 6, "goes", "Subject-verb agreement",
         "A singular subject (She) needs a singular verb."),
    ],
    "He have bought an university book.": [
        (3, 7, "has", "Subject-verb agreement",
         "A singular subject (He) needs 'has'."),
        (15, 17, "a", "Article/determiner",
         "'University' starts with a 'y' sound, so it takes 'a'."),
    ],
    "I bought new laptop.": [
        (9, 9, "a ", "Article/determiner",
         "A singular countable noun needs an article."),
    ],
    "She discussed about the research proposal.": [
        (14, 20, "", "Preposition",
         "'Discuss' takes a direct object, without 'about'."),
    ],
    # The emoji is one character in Python but two in a JavaScript string.
    "😀 She have a laptop.": [
        (6, 10, "has", "Subject-verb agreement",
         "A singular subject (She) needs 'has'."),
    ],
}


def build_result(sentence):
    """Build one contract result; sentences we don't know count as correct."""
    errors, corrected, position = [], "", 0
    for start, end, replacement, category, why in CANNED_EDITS.get(sentence, []):
        errors.append({"start": start, "end": end, "original": sentence[start:end],
                       "replacement": replacement, "category": category,
                       "explanation": why})
        corrected += sentence[position:start] + replacement
        position = end
    corrected += sentence[position:]
    # dict.fromkeys removes duplicates but, unlike set(), keeps the order.
    categories = dict.fromkeys(error["category"] for error in errors)
    return {"original": sentence, "corrected": corrected,
            "error_category": ", ".join(categories) or "No error",
            "has_error": bool(errors), "errors": errors}


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.post("/correct")
def correct():
    # silent=True gives None for a missing or malformed JSON body.
    body = request.get_json(silent=True)
    text = body.get("text") if isinstance(body, dict) else None
    if not isinstance(text, str) or not text.strip():
        return jsonify(error="Please enter some text."), 400

    # Special inputs that let us test the page's error handling.
    command = text.strip()
    if command == "trigger 500":
        return jsonify(error="The grammar model failed (simulated)."), 500
    if command == "trigger html":
        return "<h1>This is not JSON</h1>"
    if command == "trigger slow":
        time.sleep(SLOW_SECONDS)

    # Split on whitespace that follows . ! or ? (good enough for a stub).
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    return jsonify(results=[build_result(s) for s in sentences])


if __name__ == "__main__":
    app.run(port=5001, debug=True)
