# Project Ultron 🚀

**Your personal AI agentic workspace** — built for Benjamin.

> ⚠️ **Ongoing Project** — This is actively being developed. Features, APIs, and architecture are subject to change.

## Overview

Project Ultron is a self-hosted AI workspace that combines chat, agentic tool use, email management, calendar sync (CalDAV), and persistent memory into a single web application. It supports any OpenAI-compatible LLM provider (OpenAI, Ollama, vLLM, llama.cpp, DeepSeek, OpenRouter, etc.).

## Features

- **Multi-Provider LLM Support** — Add any number of AI providers, enable/disable them, and switch models on the fly
- **Chat + Agent Modes** — Standard conversational chat or autonomous agent mode with tool calling
- **Tool-Using Agent** — Web search, Python execution, file read/write, cross-session memory
- **Web Search** — Dedicated web search tab powered by DuckDuckGo
- **Email Management** — Connect IMAP/SMTP accounts, fetch, compose, and AI-draft replies
- **Calendar Sync** — CalDAV (iCloud-compatible) calendar integration
- **Persistent Memory** — Keyword-based memory that persists across conversations
- **File Uploads** — Image/document upload with inline preview and multimodal LLM support
- **Themes** — Dark (default), Gray, Silver, Black, Neon Red
- **Settings UI** — Inline-editable provider cards, auto-save on changes

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.14+, FastAPI, Uvicorn |
| Database | SQLite via SQLAlchemy |
| LLM Client | Custom OpenAI-compatible client with tool calling |
| Frontend | Vanilla JS, CSS (no build step) |
| Email | imaplib, smtplib (stdlib) |
| Calendar | caldav + icalendar |

## Getting Started

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/project-ultron.git
cd project-ultron

# Install dependencies
pip install -r requirements.txt

# Copy and edit environment config
cp .env.example .env
# Edit .env with your LLM provider settings

# Run the server
python -m uvicorn app:app --host 127.0.0.1 --port 7000 --reload
```

Open **http://127.0.0.1:7000** in your browser.

## Configuration

### Environment Variables (`.env`)

| Variable | Description | Default |
|----------|-------------|---------|
| `HOST` | Server bind address | `127.0.0.1` |
| `PORT` | Server port | `7000` |
| `DATABASE_URL` | SQLite database path | `sqlite:///data/ultron.db` |
| `LLM_BASE_URL` | Default LLM API base URL | `http://localhost:11434/v1` |
| `LLM_API_KEY` | Default LLM API key | `` |
| `LLM_MODEL` | Default LLM model name | `qwen2.5:7b` |

### Adding Providers

In **Settings → AI Providers**:
1. Click **+ Add Provider**
2. Enter a name, select a provider URL from the dropdown (or enter a custom one)
3. Add an API key if required
4. Click **Add Provider**
5. The card appears with auto-save — toggle it on, click **↻** to fetch models, and select one

## Project Structure

```
ultron/
├── app.py                  # FastAPI entry point
├── core/
│   ├── config.py           # Pydantic settings
│   ├── database.py         # SQLAlchemy models
│   └── auth.py             # Simple auth middleware
├── src/
│   ├── llm_core.py         # OpenAI-compatible LLM client
│   ├── chat_processor.py   # Chat orchestrator
│   ├── agent_loop.py       # Multi-turn agent loop
│   ├── agent_tools.py      # Tool implementations
│   └── memory.py           # Cross-session memory service
├── routes/                 # API route handlers
├── services/               # Business logic (email, calendar, settings)
├── static/                 # Frontend (vanilla JS + CSS)
│   ├── index.html
│   ├── app.js
│   └── style.css
└── requirements.txt
```

## Roadmap

- [ ] Streaming responses
- [ ] Conversation branching / editing
- [ ] File export (PDF, Markdown)
- [ ] Multi-user support
- [ ] Plugin system
- [ ] Improved web search with scraped content
- [ ] Voice input

## License

MIT
