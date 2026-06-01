from src.llm_core import llm, LLMClient
from src.memory import MemoryService
from sqlalchemy.orm import Session
from core.database import Message
from datetime import datetime, timezone
import uuid
import base64
import os


SYSTEM_PROMPT = """You are Ultron, an AI assistant created for Benjamin. You are helpful, capable, and direct.

You have access to tools that let you:
- Search the web for current information
- Read and write files
- Run Python code
- Remember things about Benjamin across conversations

Use your tools when they would help. Be concise but thorough."""

AGENT_SYSTEM_PROMPT = """You are Ultron, an AI agent created for Benjamin. You are a proactive agent that can use tools to accomplish tasks.

You have access to tools that let you:
- Search the web for current information
- Read and write files
- Run Python code
- Remember things about Benjamin across conversations

When given a task, think step by step and use the right tools. Report your progress clearly."""


def _build_multimodal_content(text: str, files: list[dict] = None) -> list | str:
    if not files:
        return text
    parts = [{"type": "text", "text": text}]
    for f in files:
        if f.get("is_image"):
            path = f.get("path", "")
            if os.path.exists(path):
                with open(path, "rb") as img:
                    b64 = base64.b64encode(img.read()).decode("utf-8")
                    ext = os.path.splitext(path)[1].lstrip(".") or "png"
                    parts.append({
                        "type": "image_url",
                        "image_url": {"url": f"data:image/{ext};base64,{b64}"},
                    })
        else:
            path = f.get("path", "")
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8", errors="replace") as fh:
                    content = fh.read()
                parts.append({
                    "type": "text",
                    "text": f"\n--- File: {f.get('filename', 'unknown')} ---\n{content[:5000]}\n--- End file ---\n",
                })
    return parts


def _get_llm(provider_id: str = None):
    if provider_id:
        return LLMClient.from_provider_id(provider_id)
    return llm


async def process_chat(
    session_id: str,
    message: str,
    history: list,
    is_agent: bool,
    db: Session,
    memory_service: MemoryService,
    model: str = None,
    provider_id: str = None,
    files: list[dict] = None,
):
    client = _get_llm(provider_id)
    system = AGENT_SYSTEM_PROMPT if is_agent else SYSTEM_PROMPT

    memories = await memory_service.search(message)
    memory_context = ""
    if memories:
        memory_context = "\nRelevant memories:\n" + "\n".join(f"- {m}" for m in memories)

    messages = [{"role": "system", "content": system + memory_context}]
    for h in history[-20:]:
        messages.append({"role": h.role, "content": h.content})

    user_content = _build_multimodal_content(message, files)
    messages.append({"role": "user", "content": user_content})

    db_msg = Message(
        id=str(uuid.uuid4()),
        session_id=session_id,
        role="user",
        content=message,
        created_at=datetime.now(timezone.utc),
    )
    db.add(db_msg)
    db.commit()

    if is_agent:
        return await _run_agent(session_id, messages, db, memory_service, model, client)

    from src.agent_tools import TOOLS
    response = await client.chat(messages, tools=TOOLS, model=model)
    choice = response["choices"][0]["message"]

    if choice.get("tool_calls"):
        return await _run_tool_calls(session_id, messages, choice, db, model, client)

    content = choice.get("content", "") or ""

    db_msg = Message(
        id=str(uuid.uuid4()),
        session_id=session_id,
        role="assistant",
        content=content,
        created_at=datetime.now(timezone.utc),
    )
    db.add(db_msg)
    db.commit()

    return {"role": "assistant", "content": content}


async def _run_tool_calls(session_id, messages, choice, db, model=None, client=None):
    from src.agent_tools import execute_tool
    import json

    if client is None:
        client = llm

    messages.append(choice)
    full_response = []

    for tc in choice["tool_calls"]:
        func = tc["function"]
        name = func["name"]
        args = json.loads(func["arguments"])
        full_response.append(f"> **{name}**: {args}\n\n")

        result = await execute_tool(name, args)
        full_response.append(f"  {result[:500]}\n\n")

        messages.append({
            "role": "tool",
            "tool_call_id": tc["id"],
            "content": result,
        })

    response = await client.chat(messages, model=model)
    content = response["choices"][0]["message"].get("content", "") or ""
    full_response.append(content)

    final = "".join(full_response)
    db_msg = Message(
        id=str(uuid.uuid4()),
        session_id=session_id,
        role="assistant",
        content=final,
        created_at=datetime.now(timezone.utc),
    )
    db.add(db_msg)
    db.commit()

    return {"role": "assistant", "content": final}


async def _run_agent(session_id, messages, db, memory_service, model=None, client=None):
    from src.agent_loop import agent_loop
    return await agent_loop(session_id, messages, db, memory_service, model=model, client=client)
