"""Stdio smoke test: spawn server.py as a subprocess, speak MCP JSON-RPC
over stdin/stdout, and verify initialize, tools/list, and a real tool call.
Logs go to stderr (not stdout) so the protocol stays clean.
"""

import json
import subprocess
import sys

SERVER = "./server.py"
VENV_PY = "./.venv/bin/python"


def send(proc, payload):
    proc.stdin.write(json.dumps(payload) + "\n")
    proc.stdin.flush()
    line = proc.stdout.readline()
    assert line, "no response from server"
    return json.loads(line)


def main():
    proc = subprocess.Popen(
        [VENV_PY, SERVER],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        init = send(proc, {
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "smoke-test", "version": "1.0"},
            },
        })
        assert "result" in init, init
        print("initialize OK:", init["result"]["serverInfo"])

        # Notification (no id) — the server sends no response, so don't read one.
        proc.stdin.write(json.dumps(
            {"jsonrpc": "2.0", "method": "notifications/initialized"}
        ) + "\n")
        proc.stdin.flush()

        tools = send(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [t["name"] for t in tools["result"]["tools"]]
        print("tools:", names)
        assert set(names) == {
            "search_tickets", "get_ticket", "triage_ticket",
            "draft_reply", "create_ticket", "escalate_ticket",
        }, names

        call = send(proc, {
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "triage_ticket", "arguments": {"ticket_id": "NW-1001"}},
        })
        text = call["result"]["content"][0]["text"]
        data = json.loads(text)
        print("triage NW-1001:", data)
        assert data["category"] == "billing"
        assert data["recommendation"] == "answer"

        call = send(proc, {
            "jsonrpc": "2.0", "id": 4, "method": "tools/call",
            "params": {"name": "create_ticket", "arguments": {
                "subject": "Smoke test", "description": "x",
                "customer_name": "Smoke Tester"}},
        })
        data = json.loads(call["result"]["content"][0]["text"])
        assert data["dry_run"] is True, data
        print("create dry-run guardrail OK")

        resources = send(proc, {"jsonrpc": "2.0", "id": 5, "method": "resources/list"})
        uris = [r["uri"] for r in resources["result"]["resources"]]
        print("resources:", uris)
        assert "tickets://list" in uris and "kb://articles" in uris

        print("STDIO SMOKE TEST PASSED")
    finally:
        proc.stdin.close()
        proc.wait(timeout=10)
        stderr = proc.stderr.read()
        # Logs must be on stderr, and must include the tool calls we made.
        assert "tool_call name=triage_ticket" in stderr, stderr[-2000:]
        assert "tool_call name=create_ticket" in stderr, stderr[-2000:]
        print("stderr logging OK (last lines):")
        print("\n".join(stderr.strip().splitlines()[-3:]))


if __name__ == "__main__":
    sys.exit(main())
