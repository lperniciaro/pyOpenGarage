# Landscaping Customer Trainer 🌿

A small practice tool for onboarding landscaping-company employees. New hires get
on a simulated phone call with a **difficult customer** played by an AI, and
practice staying calm, asking clarifying questions, and figuring out what the
customer actually needs underneath the confusion or the demands.

The trainee talks (or types) in their browser and the customer talks back out
loud. When the call is over, they get a short coaching **debrief**.

> **What this is not:** it does not dial phone numbers or call anyone. The
> trainee starts the practice call themselves, in their own browser. That's
> deliberate — this is a role-play trainer, not an outbound calling system.

## The three customer types

Pick one before starting a call:

| Mode | Behavior |
|------|----------|
| **Incoherent** | Rambles, contradicts itself, mixes up details. The trainee has to dig out the real request. |
| **Demanding** | Impatient, wants it now/cheap/perfect, pushes for unrealistic promises. The trainee has to hold their ground. |
| **Mixed** | Swings between both. |

## The "brain" is just a prompt you can edit

Everything the customer does comes from the prompts in **`personas.py`**. To
change a customer's personality, or add a new one, edit that file — you never
touch `app.py`. Each persona is a short description of how the customer behaves;
the AI fills in the rest. Add your own by copying a block into the `PERSONAS`
dict.

## Setup

```bash
cd customer_training_sim
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

export ANTHROPIC_API_KEY=sk-ant-...   # your Anthropic API key
python app.py
```

Then open <http://localhost:5000>, pick a customer type, and click **Start call**.

### Voice

Voice input (the mic button) uses the browser's built-in speech recognition,
which works in **Chrome and Edge**. In other browsers the mic is disabled but
you can still type — the customer's replies are still read aloud everywhere that
supports speech synthesis.

## Configuration

Set these environment variables before `python app.py` if you want to change
defaults:

| Variable | Default | Purpose |
|----------|---------|---------|
| `ANTHROPIC_API_KEY` | — | **Required.** Your Anthropic API key. |
| `MODEL` | `claude-opus-5` | Which Claude model to use. |
| `EFFORT` | `low` | Reasoning effort for customer replies (`low` keeps them snappy; try `medium`/`high` for richer answers). |
| `PORT` | `5000` | Port for the local server. |

## Files

- `app.py` — the Flask server (serves the UI, relays chat to Claude).
- `personas.py` — **the editable customer personalities and debrief prompt.**
- `static/index.html` — the browser UI (voice + text, all self-contained).
- `requirements.txt` — Python dependencies.
