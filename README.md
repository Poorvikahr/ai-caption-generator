# ai-caption-generator (Flask)

Minimal Flask backend with a single endpoint: `POST /generate`

## Run

1. `pip install -r requirements.txt`
2. `python app.py`

Server: `http://localhost:5000` (listens on `0.0.0.0:5000`)

Stop with `Ctrl+C`.

## Request

`POST /generate` with JSON:

```json
{
  "topic": "coffee",
  "tone": "funny",
  "platform": "instagram"
}
```

## Response

```json
{
  "caption": "I came, I saw, I coffeeed.",
  "hashtags": ["#coffee", "#..."],
  "hook": "Wait for it..."
}
```

## Frontend UI

Open `index.html` in a browser to use the single-page UI.

If your browser blocks `fetch` when opened via `file://`, serve the folder with a simple static server (example: `python -m http.server 8000`) and open `http://localhost:8000`.

