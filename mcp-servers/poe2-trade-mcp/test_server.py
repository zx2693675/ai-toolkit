"""Simple integration test for the MCP server"""
import json
import subprocess
import sys
import time
import os

SERVER_DIR = os.path.dirname(os.path.abspath(__file__))

proc = subprocess.Popen(
    [sys.executable, '-X', 'utf8', '-u', '-m', 'server'],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    cwd=SERVER_DIR,
    text=True,
)

def send(msg: dict) -> str:
    """Send JSON-RPC message and read next line"""
    proc.stdin.write(json.dumps(msg) + '\n')
    proc.stdin.flush()
    time.sleep(0.5)
    # Read one line
    line = proc.stdout.readline()
    return line.strip()

# Initialize
resp = send({
    "jsonrpc": "2.0", "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-03-26",
        "capabilities": {},
        "clientInfo": {"name": "test", "version": "1.0"}
    }
})
print("Init:", resp[:200] if len(resp) > 200 else resp)

# Notify initialized
proc.stdin.write(json.dumps({
    "jsonrpc": "2.0",
    "method": "notifications/initialized",
    "params": {}
}) + '\n')
proc.stdin.flush()

# List tools
resp = send({
    "jsonrpc": "2.0", "id": 2,
    "method": "tools/list",
    "params": {}
})
print("\nTools:", resp[:500] if len(resp) > 500 else resp)

# Call get_currency_prices
resp = send({
    "jsonrpc": "2.0", "id": 3,
    "method": "tools/call",
    "params": {"name": "get_currency_prices", "arguments": {"league": "Standard"}}
})
import re
# Extract text content from the response
if resp:
    try:
        data = json.loads(resp)
        if 'result' in data:
            content = data['result'].get('content', [])
            for c in content:
                if c.get('type') == 'text':
                    print("\nCurrency Prices:\n" + c['text'][:400])
    except json.JSONDecodeError:
        print("\nCurrency Prices response:", resp[:400])

proc.terminate()
print("\nTest complete!")
