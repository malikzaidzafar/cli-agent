import requests
import json
import os
from dotenv import load_dotenv
from runner import run_command, read_file, write_file, rename_file, search_text

load_dotenv()

api_key = os.getenv("API_KEY")

if not api_key:
    raise Exception("API_KEY not set")

MAX_STEPS = 10

TOOLS = {
    "list_files": {
        "fn": lambda args: run_command("ls -l"),
        "description": "List all files in the current directory"
    },
    "current_dir": {
        "fn": lambda args: run_command("pwd"),
        "description": "Get the current working directory path"
    },
    "read_file": {
        "fn": lambda args: read_file(args.get("path", "")),
        "description": "Read the contents of a file. Requires arg: path"
    },
    "write_file": {
        "fn": lambda args: write_file(args.get("path", ""), args.get("content", "")),
        "description": "Write text to a file. Requires args: path, content"
    },
    "rename_file": {
        "fn": lambda args: rename_file(args.get("src", ""), args.get("dst", "")),
        "description": "Rename or move a file. Requires args: src (current path), dst (new path)"
    },
    "search_text": {
        "fn": lambda args: search_text(args.get("pattern", ""), args.get("path", ".")),
        "description": "Search for text across files. Requires arg: pattern. Optional arg: path"
    },
    "get_system_info": {
        "fn": lambda args: run_command("uname -a && free -h && df -h"),
        "description": "Get OS, memory, and disk usage information"
    },
    "run_shell": {
        "fn": lambda args: run_command(args.get("cmd", "")),
        "description": "Run a shell command. Requires arg: cmd"
    },
}

def build_tool_list():
    return "\n".join(f"- {name}: {info['description']}" for name, info in TOOLS.items())

def ask_llm(messages):
    response = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        json={
            "model": "llama-3.1-8b-instant",
            "messages": messages,
            "response_format": {"type": "json_object"}
        }
    )

    raw_content = response.json()["choices"][0]["message"]["content"]
    parsed = json.loads(raw_content)

    if isinstance(parsed, list):
        parsed = parsed[0] if parsed else {"tool": None, "args": {}, "done": True}

    return parsed

def run_agent(user_prompt):
    cwd = os.getcwd()

    system_msg = f"""You are a coding agent. The current working directory is: {cwd}
    When referencing files, always use full absolute paths based on that directory.
    You have access to these tools:
    {build_tool_list()}

    Always respond with ONLY valid JSON in one of these two formats:
    - To call a tool: {{"tool": "tool_name", "args": {{}}, "done": false}}
    - When the task is complete: {{"tool": null, "args": {{}}, "done": true}}"""

    messages = [
        {"role": "system", "content": system_msg},
        {"role": "user", "content": user_prompt}
    ]

    history = []

    for step in range(1, MAX_STEPS + 1):
        print(f"\nStep {step}: thinking...")

        decision = ask_llm(messages)

        messages.append({"role": "assistant", "content": json.dumps(decision)})

        if decision.get("done"):
            print("Agent finished the task.")
            return history

        tool_name = decision.get("tool")
        args = decision.get("args", {})

        if tool_name not in TOOLS:
            print(f"Unknown tool requested: {tool_name}")
            break

        print(f"Running tool: {tool_name} | args: {args}")
        result = TOOLS[tool_name]["fn"](args)
        tool_output = result.get("stdout") or result.get("error", "no output")

        messages.append({"role": "user", "content": f"Tool result for {tool_name}: {tool_output}"})

        history.append({"step": step, "tool": tool_name, "args": args, "result": tool_output})
        print(f"Output: {tool_output}")

    return history

run_agent("show me the files and also read agent.py")
