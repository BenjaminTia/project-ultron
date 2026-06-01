from src.llm_core import llm
from src.agent_tools import TOOLS, execute_tool
from core.database import Message
from datetime import datetime, timezone
import uuid


async def agent_loop(session_id, messages, db, memory_service, max_turns=10, model=None, client=None):
    if client is None:
        client = llm
    turn = 0
    full_response = []

    while turn < max_turns:
        response = await client.chat(messages, tools=TOOLS, model=model)
        choice = response["choices"][0]["message"]

        if choice.get("tool_calls"):
            messages.append(choice)
            full_response.append(f"\n**Tool use:**\n")

            for tc in choice["tool_calls"]:
                func = tc["function"]
                name = func["name"]
                args = json.loads(func["arguments"])
                full_response.append(f"> Calling: {name}({args})\n")

                result = await execute_tool(name, args)
                full_response.append(f"  Result: {result[:200]}\n")

                messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": result,
                })
            turn += 1
        else:
            content = choice.get("content", "") or ""
            full_response.append(content)

            db_msg = Message(
                id=str(uuid.uuid4()),
                session_id=session_id,
                role="assistant",
                content="".join(full_response),
                created_at=datetime.now(timezone.utc),
            )
            db.add(db_msg)
            db.commit()

            return {"role": "assistant", "content": "".join(full_response)}

    final = "".join(full_response) + "\n\n*Agent stopped after maximum turns.*"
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
