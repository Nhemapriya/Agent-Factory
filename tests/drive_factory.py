"""Drive the factory agent the way the demo does (no UI): one chat turn per request."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "studio"))
from agent_factory.agent import root_agent  # noqa: E402
from google.adk.runners import InMemoryRunner  # noqa: E402
from google.genai import types  # noqa: E402


async def main(paths):
    runner = InMemoryRunner(agent=root_agent, app_name="agent_factory")
    session = await runner.session_service.create_session(app_name="agent_factory", user_id="demo")
    for p in paths:
        msg = "Please build this agent:\n\n" + Path(p).read_text()
        print(f"\n### USER: build {Path(p).name}")
        async for ev in runner.run_async(user_id="demo", session_id=session.id,
                                         new_message=types.Content(role="user", parts=[types.Part(text=msg)])):
            for part in (ev.content.parts if ev.content else []):
                if part.function_call:
                    print(f"  -> {part.function_call.name}({', '.join(part.function_call.args)})")
                elif part.function_response:
                    r = part.function_response.response or {}
                    print(f"  <- {part.function_response.name}: "
                          f"{r.get('verdict') or r.get('gate') or r.get('status') or r.get('path') or list(r)[:3]}")
                elif part.text and ev.author == "agent_factory":
                    print("  FACTORY:", part.text.strip()[:600].replace("\n", "\n           "))


asyncio.run(main(sys.argv[1:]))
