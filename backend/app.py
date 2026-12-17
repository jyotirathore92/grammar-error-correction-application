"""Web layer: routes, validation and error handling. Contains no NLP logic."""
from pathlib import Path

from flask import Flask, abort, jsonify, request
from werkzeug.exceptions import BadRequest, HTTPException, RequestEntityTooLarge

from backend.nlp.preprocess import split_sentences

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"

MAX_CHARACTERS = 2000  # Checking this much text takes about 30 seconds.
# In bytes. An emoji can take 12 bytes in escaped JSON, so 2,000 need about 24 KB.
MAX_BODY_BYTES = 32 * 1024
TOO_LONG = f"The text is too long. The limit is {MAX_CHARACTERS:,} characters."


def read_text():
    """Return the "text" value of the current request, or abort with a clear message.

    abort() raises an exception, so nothing after it runs. The handlers below
    turn that exception into the JSON reply.
    """
    if not request.is_json:
        abort(415, "Send the text as JSON, with Content-Type: application/json.")
    try:
        data = request.get_json()
    except RequestEntityTooLarge:
        abort(413, TOO_LONG)
    except BadRequest:
        abort(400, "The request body is not valid JSON.")

    if not isinstance(data, dict):
        abort(400, 'Send a JSON object, such as {"text": "Your sentence."}.')
    text = data.get("text")
    if not isinstance(text, str):
        abort(400, 'The "text" field is missing or is not text.')
    if not text.strip():
        abort(400, "Please enter some text to check.")
    if len(text) > MAX_CHARACTERS:
        abort(413, TOO_LONG)
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        abort(400, "The text contains a character that cannot be read.")
    return text


def register_error_handlers(app):
    """Make every failure return {"error": "message"}."""

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        """Handle abort() and Flask's own errors, such as 404 for an unknown URL."""
        return jsonify(error=error.description), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        """Handle bugs: full details go to the server log, never to the user."""
        app.logger.exception("Unexpected error")
        return jsonify(error="Something went wrong on the server. Please try again."), 500


def create_app(engine=None):
    """Build the app around a grammar engine.

    The engine is passed in, like constructor injection in Spring, so tests can
    supply a fake one. It must stay optional: the "flask run" command calls this
    function without arguments.
    """
    if engine is None:
        # Imported only here, because it loads PyTorch, which tests with a fake engine
        # do not need. Run without --debug: its reloader would load the models twice.
        from backend.nlp.hybrid_engine import HybridEngine
        engine = HybridEngine.load()

    # static_url_path="" serves frontend files from the root, e.g. /style.css.
    app = Flask(__name__, static_folder=FRONTEND, static_url_path="")
    # Flask rejects a larger body before parsing it.
    app.config["MAX_CONTENT_LENGTH"] = MAX_BODY_BYTES
    register_error_handlers(app)

    @app.get("/")
    def index():
        """Serve the web page. Gives a 404 if frontend/ is missing."""
        return app.send_static_file("index.html")

    @app.get("/health")
    def health():
        """Report that the server is running, without touching the engine."""
        return jsonify(status="ok")

    @app.post("/correct")
    def correct():
        """Correct the submitted text, one sentence at a time."""
        sentences = split_sentences(read_text())
        results = [engine.correct(sentence).to_dict() for sentence in sentences]
        return jsonify(results=results)

    return app
