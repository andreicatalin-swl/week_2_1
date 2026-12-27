"""Gateway between n8n and Claude: a prompt comes in, Claude's answer goes out.

Request:   POST http://localhost:8765   {"prompt": "..."}
Response:  200 {"answer": "..."}   or   an error status with {"error": "..."}

To switch to an API key later, only ask_claude() has to change.
"""

import asyncio
import json
import tempfile
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

HOST = "127.0.0.1"  # only reachable from this computer
PORT = 8765
MODEL = "claude-sonnet-5-6"
TIMEOUT_SECONDS = 90


async def ask_claude(prompt: str) -> str:
    options = ClaudeAgentOptions(
        model=MODEL,
        system_prompt="Do exactly what the prompt asks. Return only the answer.",
        tools=[],  # Claude may only answer, not read files or run commands
        setting_sources=[],  # do not load settings or CLAUDE.md
        cwd=tempfile.gettempdir(),
        max_turns=1,
        extra_args={"no-session-persistence": None},  # do not store the emails
    )
    answer = None
    async for message in query(prompt=prompt, options=options):
        if isinstance(message, ResultMessage):
            if message.is_error:
                raise RuntimeError(message.result or message.subtype)
            answer = message.result
    if not answer:
        raise RuntimeError("Claude gave no answer")
    return answer


class Gateway(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            prompt = json.loads(body)["prompt"]
            if not isinstance(prompt, str) or not prompt.strip():
                raise ValueError
        except (ValueError, KeyError, TypeError):
            self.reply(400, {"error": 'Send JSON like {"prompt": "..."}'})
            return

        try:
            answer = asyncio.run(asyncio.wait_for(ask_claude(prompt), TIMEOUT_SECONDS))
            self.reply(200, {"answer": answer})
        except TimeoutError:
            self.reply(504, {"error": "Claude took too long"})
        except Exception as error:
            traceback.print_exc()  # show the full error in this window
            self.reply(502, {"error": f"{type(error).__name__}: {error}"})

    def reply(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print(f"Gateway running on http://localhost:{PORT} (stop with Ctrl+C)")
    try:
        ThreadingHTTPServer((HOST, PORT), Gateway).serve_forever()
    except KeyboardInterrupt:
        print("Gateway stopped")
