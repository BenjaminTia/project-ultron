<div align="center">
  <h1>Project Ultron</h1>
  <p><strong>A self-hosted AI agentic workspace with multi-provider LLM support, tool-using agents, email, and calendar integration.</strong></p>
  <p>
    <a href="#features">Features</a> •
    <a href="#quick-start">Quick Start</a> •
    <a href="#configuration">Configuration</a> •
    <a href="#project-structure">Structure</a> •
    <a href="#roadmap">Roadmap</a>
  </p>
  <p>
    <img src="https://img.shields.io/badge/python-3.14+-blue" alt="Python">
    <img src="https://img.shields.io/badge/license-MIT-green" alt="License">
    <img src="https://img.shields.io/badge/status-ongoing-yellow" alt="Status">
  </p>
</div>

> **⚠️ Ongoing Project** — Actively developed. Features, APIs, and architecture are subject to change.

## Features

- **Multi-Provider LLM** — Add any number of OpenAI-compatible providers (Ollama, OpenAI, Anthropic, DeepSeek, Groq, OpenRouter, vLLM, llama.cpp) and switch between them on the fly
- **Chat & Agent Modes** — Standard conversational chat or autonomous agent mode with tool calling
- **Tool-Using Agent** — Web search via DuckDuckGo, Python code execution, file read/write, cross-session memory recall
- **Dedicated Web Search** — Separate search tab for quick web lookups
- **Email Management** — Connect IMAP/SMTP accounts, fetch messages, compose replies, and use AI-powered draft generation
- **Calendar Sync** — CalDAV-compatible (iCloud, etc.) calendar integration with event listing
- **Persistent Memory** — Keyword-based memory system that persists across sessions
- **File Uploads** — Image and document upload with inline preview and multimodal LLM support
- **Configurable Themes** — Dark (default), Gray, Silver, Black, Neon Red
- **Inline Settings UI** — Provider cards with auto-save, searchable model selectors, and one-click toggles

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.14+, FastAPI, Uvicorn |
| Database | SQLite via SQLAlchemy |
| LLM Client | Custom OpenAI-compatible client with function/tool calling |
| Frontend | Vanilla JavaScript, CSS (no build step required) |
| Email | imaplib, smtplib (stdlib) |
| Calendar | caldav + icalendar |
| Web Search | DuckDuckGo Instant Answer API |

## Quick Start

```bash
# Clone the repository
git clone https://github.com/BenjaminTia/project-ultron.git
cd project-ultron

# Install dependencies
pip install -r requirements.txt

# Configure your environment
cp .env.example .env
# Edit .env with your preferred LLM provider settings

# Launch the server
python -m uvicorn app:app --host 127.0.0.1 --port 7000 --reload
```

Open **http://127.0.0.1:7000** in your browser.

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `HOST` | Server bind address | `127.0.0.1` |
| `PORT` | Server port | `7000` |
| `DATABASE_URL` | SQLite database path | `sqlite:///data/ultron.db` |
| `LLM_BASE_URL` | Default LLM API base URL | `http://localhost:11434/v1` |
| `LLM_API_KEY` | Default LLM API key | — |
| `LLM_MODEL` | Default LLM model name | `qwen2.5:7b` |

### Adding LLM Providers

Navigate to **Settings → AI Providers**:

1. Click **+ Add Provider**
2. Enter a name and select a provider URL from the dropdown (or enter a custom endpoint)
3. Provide an API key if required by the provider
4. Click **Add Provider**
5. Toggle the provider on, click **↻** to fetch available models, and select one
6. Changes auto-save — no explicit save button needed

Providers can be enabled, disabled, or deleted at any time. Models from enabled providers appear grouped in the chat toolbar model selector, which supports text-based filtering.

## Project Structure

```
ultron/
├── app.py                   # FastAPI application entry point
├── core/
│   ├── config.py            # Pydantic-based environment configuration
│   ├── database.py          # SQLAlchemy ORM models and session management
│   └── auth.py              # Optional HTTP authentication middleware
├── src/
│   ├── llm_core.py          # OpenAI-compatible LLM client with streaming
│   ├── chat_processor.py    # Chat/agent request orchestrator
│   ├── agent_loop.py        # Multi-turn autonomous agent loop
│   ├── agent_tools.py       # Tool implementations (web search, code exec, file I/O, memory)
│   └── memory.py            # Keyword-based cross-session memory service
├── routes/                  # FastAPI route handlers
│   ├── chat.py              # Chat, health, and memory endpoints
│   ├── sessions.py          # Session CRUD
│   ├── agents.py            # Model listing, tool discovery
│   ├── providers.py         # LLM provider management
│   ├── settings.py          # Key-value settings
│   ├── calendar.py          # CalDAV account and event management
│   ├── email.py             # IMAP/SMTP email operations
│   └── upload.py            # File upload handling
├── services/                # Business logic layer
│   ├── settings_service.py  # Persistent key-value store
│   ├── calendar_service.py  # CalDAV sync logic
│   └── email_service.py     # Email fetch, send, and AI draft
├── static/                  # Frontend assets (vanilla HTML/CSS/JS)
│   ├── index.html
│   ├── app.js
│   └── style.css
├── data/                    # Runtime data (gitignored)
│   └── uploads/             # Uploaded files
├── requirements.txt
├── .env.example
└── .gitignore
```

## Roadmap

- [ ] Streaming chat responses
- [ ] Conversation branching and message editing
- [ ] Export conversations (PDF, Markdown)
- [ ] Multi-user support with workspace isolation
- [ ] Plugin / tool system for extending agent capabilities
- [ ] Enhanced web search with full-page content scraping
- [ ] Voice input support

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
