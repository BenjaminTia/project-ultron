import httpx
import subprocess
import tempfile
import os
import json
from src.memory import MemoryService

memory_service = MemoryService()


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for current information",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_python",
            "description": "Run Python code and get the output",
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "Python code to run"}
                },
                "required": ["code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file"}
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write content to a file",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Path to the file"},
                    "content": {"type": "string", "description": "Content to write"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "remember",
            "description": "Store a memory about Benjamin that persists across conversations",
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {"type": "string", "description": "Memory key (e.g. 'benjamin_hobby')"},
                    "content": {"type": "string", "description": "What to remember"},
                },
                "required": ["key", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "recall",
            "description": "Retrieve memories about Benjamin",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "What to look up"}
                },
                "required": ["query"],
            },
        },
    },
]


async def execute_tool(name: str, args: dict) -> str:
    if name == "web_search":
        return await _web_search(args["query"])
    elif name == "run_python":
        return await _run_python(args["code"])
    elif name == "read_file":
        return await _read_file(args["path"])
    elif name == "write_file":
        return await _write_file(args["path"], args["content"])
    elif name == "remember":
        await memory_service.store(args["key"], args["content"])
        return f"Remembered: {args['key']} = {args['content']}"
    elif name == "recall":
        results = await memory_service.search(args["query"])
        return json.dumps(results) if results else "No memories found."
    return f"Unknown tool: {name}"


async def _web_search(query: str) -> str:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://api.duckduckgo.com",
                params={"q": query, "format": "json", "no_html": 1},
            )
            data = resp.json()
            results = []
            for topic in data.get("RelatedTopics", [])[:5]:
                if "Text" in topic:
                    results.append(topic["Text"])
            return "\n".join(results) if results else "No results found."
    except Exception as e:
        return f"Search error: {e}"


async def _run_python(code: str) -> str:
    try:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
            f.write(code)
            f.flush()
            result = subprocess.run(
                ["python", f.name],
                capture_output=True,
                text=True,
                timeout=30,
            )
            os.unlink(f.name)
            if result.returncode == 0:
                return result.stdout.strip() or "Code ran successfully (no output)."
            return f"Error:\n{result.stderr.strip()}"
    except subprocess.TimeoutExpired:
        return "Code execution timed out (30s limit)."
    except Exception as e:
        return f"Execution error: {e}"


async def _read_file(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {e}"


async def _write_file(path: str, content: str) -> str:
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Written to {path}"
    except Exception as e:
        return f"Error writing file: {e}"
