import json
import time
import urllib.request
import os


def ask(prompt, model=None, limit=160, schema="json"):
    model = model or os.getenv("LAB_MODEL", "llama3.2")
    body = dict(
        model=model,
        prompt=prompt,
        stream=False,
        format=schema,
        options=dict(seed=42, temperature=0, num_predict=limit),
    )
    start = time.monotonic()
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        d = json.load(resp)
    try:
        answer = json.loads(d["response"])
    except ValueError:
        answer = {}
    return answer if isinstance(answer, dict) else {}, dict(
        model=model,
        seconds=round(time.monotonic() - start, 3),
        input=d.get("prompt_eval_count", 0),
        output=d.get("eval_count", 0),
    )
