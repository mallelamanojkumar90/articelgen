# AI Article Generator

A Flask web app and CLI workflow that uses configurable AI providers to research, write, review, and export articles as Markdown.

## Features

- Multi-stage research, writing, and review workflow
- Responsive web UI with live progress updates over Server-Sent Events
- CLI support through `main.py`
- Markdown download and clipboard copy from the web UI
- Groq, OpenRouter, and OpenAI provider support through compatible APIs
- Environment-based API key configuration

## Requirements

- Python 3.8+
- An API key from Groq, OpenRouter, or OpenAI

## Local Setup

```bash
git clone https://github.com/mallelamanojkumar90/articelgen.git
cd articelgen
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
# source .venv/bin/activate

pip install -r requirements.txt
```

Create a `.env` file in the project root. Choose one provider:

### Groq

```env
AI_PROVIDER=groq
GROQ_API_KEY=your_groq_key
GROQ_MODEL=openai/gpt-oss-120b
LLM_MAX_TOKENS=1024
```

### OpenRouter

```env
AI_PROVIDER=openrouter
OPENROUTER_API_KEY=your_openrouter_key
OPENROUTER_MODEL=meta-llama/llama-3.3-70b-instruct
LLM_MAX_TOKENS=2048
```

### OpenAI

```env
AI_PROVIDER=openai
OPENAI_API_KEY=your_openai_key
OPENAI_MODEL=gpt-4o-mini
LLM_MAX_TOKENS=2048
```

If `AI_PROVIDER` is omitted, the app automatically chooses OpenRouter, then Groq, then OpenAI based on which key is present.

Set `OPENROUTER_MODEL` in `.env` (or pass optional `provider` and `model` fields to `POST /api/generate`) to use any OpenRouter model.

## API Endpoints

- `GET /api/models` — Returns live OpenRouter models (`?free_only=true`, `?refresh=true`) and provider defaults
- `POST /api/generate` — Starts article generation with `{ "topic": "...", "provider": "openrouter", "model": "..." }`
- `GET /api/status/<task_id>` — Server-Sent Events progress stream
- `GET /api/task/<task_id>` — Task metadata including selected `provider` and `model`
- `GET /api/download/<task_id>` — Download generated Markdown article

## Run

Start the web UI:

```bash
python app.py
```

Open `http://127.0.0.1:5000` and enter a topic. For the CLI:

```bash
python main.py
```

## Project Structure

```text
app.py                 Flask server and API endpoints
main.py                Provider-aware AI workflow and CLI entry point
templates/index.html   Web UI markup
static/                CSS and JavaScript assets
requirements.txt       Python dependencies
render.yaml            Render deployment configuration
```

## Deployment

The included `render.yaml` configures a Render web service. Add the provider API key and matching `AI_PROVIDER` environment variable in Render. Do not commit `.env` or API keys.

```bash
git add .
git commit -m "Configure article generator providers"
git push origin main
```

## Troubleshooting

- `model_not_found`: use a model returned by the provider's model list and confirm the key has access.
- `rate_limit_exceeded`: lower `LLM_MAX_TOKENS`, wait for the provider window to reset, or use a higher-limit key.
- `ModuleNotFoundError`: activate `.venv` and run `pip install -r requirements.txt`.
- Generation tasks are stored in memory and are lost when the process restarts.

## Security

Keep API keys in environment variables. If a key is ever exposed in chat, logs, or source control, revoke it and create a replacement.

## License

This project is available for educational and commercial use.
