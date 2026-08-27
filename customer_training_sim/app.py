"""Landscaping "difficult customer" training simulator -- backend.

A tiny Flask server that role-plays a confusing/demanding landscaping customer
so prospective employees can practice handling calls. Trainees talk to (or type
to) the customer in the browser; this server relays the conversation to Claude
using the persona prompts in personas.py.

It does NOT place phone calls. The trainee is the one who initiates contact, in
their own browser, on purpose -- that's the whole point of a practice tool.

Run:
    export ANTHROPIC_API_KEY=sk-ant-...
    pip install -r requirements.txt
    python app.py
    # then open http://localhost:5000
"""

import os

import anthropic
from flask import Flask, jsonify, request, send_from_directory

import personas

# claude-opus-5 is the default per Anthropic guidance; override with MODEL env.
MODEL = os.environ.get("MODEL", "claude-opus-5")
# Roleplay is chat-like and latency-sensitive, so keep effort low for snappy,
# short phone-call replies. Bump to "medium"/"high" if you want richer answers.
EFFORT = os.environ.get("EFFORT", "low")

app = Flask(__name__, static_folder="static")

_client = None


class AICallError(Exception):
    """Any reason we couldn't get a reply from Claude (bad/missing key, API
    error, network). Carries a user-friendly message for the UI."""


def get_client():
    """Construct the Anthropic client lazily so the server can boot and serve
    the UI even before ANTHROPIC_API_KEY is set; the key is only needed once an
    AI call actually happens."""
    global _client
    if _client is None:
        _client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the env
    return _client


def _text_from(response):
    return "".join(b.text for b in response.content if b.type == "text").strip()


def _create(**kwargs):
    """Call the Messages API, normalizing failures to AICallError.

    A missing/unresolvable key surfaces from the SDK as a TypeError at request
    build time, so we translate that into a clear 'set ANTHROPIC_API_KEY' hint
    rather than letting it 500."""
    try:
        return get_client().messages.create(**kwargs)
    except TypeError as exc:
        app.logger.error("Auth not configured: %s", exc)
        raise AICallError(
            "AI is not configured. Set ANTHROPIC_API_KEY in the server "
            "environment and restart."
        ) from exc
    except anthropic.APIError as exc:
        app.logger.exception("Claude call failed")
        raise AICallError(f"AI call failed: {exc}") from exc


def _customer_reply(persona_id, history):
    """Ask Claude for the customer's next line given the conversation so far.

    history is a list of {"role": "user"|"assistant", "content": str}, where
    "user" is the trainee and "assistant" is the customer.
    """
    persona = personas.get_persona(persona_id)
    response = _create(
        model=MODEL,
        max_tokens=400,
        system=persona["prompt"],
        output_config={"effort": EFFORT},
        messages=history,
    )
    return _text_from(response)


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/personas")
def list_personas():
    """Expose the persona list + opening lines to the UI."""
    return jsonify({
        "default": personas.DEFAULT_PERSONA,
        "personas": {
            pid: {"label": p["label"], "opening": p["opening"]}
            for pid, p in personas.PERSONAS.items()
        },
    })


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True) or {}
    persona_id = data.get("persona", personas.DEFAULT_PERSONA)
    history = data.get("history", [])
    if not isinstance(history, list):
        return jsonify({"error": "history must be a list"}), 400
    try:
        reply = _customer_reply(persona_id, history)
    except AICallError as exc:
        return jsonify({"error": str(exc)}), 502
    return jsonify({"reply": reply})


@app.route("/api/debrief", methods=["POST"])
def debrief():
    """Step out of character and give the trainee a short coaching debrief."""
    data = request.get_json(force=True) or {}
    history = data.get("history", [])
    if not history:
        return jsonify({"debrief": "No call to review yet."})

    transcript = "\n".join(
        f"{'TRAINEE' if m['role'] == 'user' else 'CUSTOMER'}: {m['content']}"
        for m in history
    )
    try:
        response = _create(
            model=MODEL,
            max_tokens=600,
            system=personas.DEBRIEF_PROMPT,
            output_config={"effort": "medium"},
            messages=[{"role": "user", "content": transcript}],
        )
    except AICallError as exc:
        return jsonify({"error": str(exc)}), 502
    return jsonify({"debrief": _text_from(response)})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=True)
