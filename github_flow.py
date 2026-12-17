"""Import one issue or publish a reviewed patch as a draft on the same repo."""

import argparse
import base64
import json
import os
import re
import urllib.request
from pathlib import Path
from lab import db, execute, digest, check


def api(repo, path, data=None, method=None):
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or ".." in repo:
        raise ValueError("Invalid repo")
    headers = {
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
    }
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/repos/" + repo + path,
        None if data is None else json.dumps(data).encode(),
        headers,
        method=method,
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)


def read(repo, file, ref):
    if (
        not re.fullmatch(r"[\w./-]+\.py", file)
        or ".." in file
        or file.startswith(("/", "."))
    ):
        raise ValueError("Invalid path")
    item = api(repo, "/contents/" + file + "?ref=" + ref)
    if item["type"] != "file" or item.get("target") or not item["content"]:
        raise ValueError("Expected regular Python source")
    return base64.b64decode(item["content"]).decode(), item["sha"]


def start(repo, number, file, fn, tests):
    issue = api(repo, f"/issues/{number}")
    if "pull_request" in issue:
        raise ValueError("Expected issue")
    branch = api(repo, "")["default_branch"]
    sha = api(repo, "/commits/" + urllib.parse.quote(branch, safe=""))["sha"]
    src, blob = read(repo, file, sha)
    cases = [json.loads(x) for x in Path(tests).read_text().splitlines() if x.strip()]
    return execute(
        file,
        src,
        fn,
        cases,
        issue["title"] + "\n" + (issue["body"] or ""),
        origin=dict(repo=repo, number=number, branch=branch, sha=sha, blob=blob),
    )


def publish(key, approval):
    with db() as c:
        rows = [
            (stage, json.loads(data))
            for stage, data in c.execute(
                "select stage,data from events where id=? order by rowid", (key,)
            )
        ]
    if (
        not rows
        or rows[-1][0] != "Finish"
        or rows[-1][1]["status"] != "review"
        or not rows[0][1]["origin"]
    ):
        raise ValueError("Need a successful GitHub run")
    first, last = rows[0][1], rows[-1][1]
    o = first["origin"]
    repo, file = o["repo"], first["file"]
    if approval != last["sha"] or digest(last["source"]) != approval:
        raise ValueError("Review the exact patch digest first")
    if not os.getenv("GITHUB_TOKEN"):
        raise ValueError("GITHUB_TOKEN required")
    head = api(repo, "/commits/" + urllib.parse.quote(o["branch"], safe=""))["sha"]
    src, blob = read(repo, file, head)
    if head != o["sha"] or blob != o["blob"] or digest(src) != last["base"]:
        raise ValueError("Stale base. Re-run.")
    if not all(x["ok"] for x in check(last["source"], last["function"], last["tests"])):
        raise ValueError("Replay rejected")
    branch = "codex/agentlab-" + key
    title = f"Proposed repair for #{o['number']}"
    api(repo, "/git/refs", dict(ref="refs/heads/" + branch, sha=head))
    api(
        repo,
        "/contents/" + file,
        dict(
            message=title,
            branch=branch,
            sha=blob,
            content=base64.b64encode(last["source"].encode()).decode(),
        ),
        "PUT",
    )
    print(
        api(
            repo,
            "/pulls",
            dict(
                title=title,
                body=f"AgentLab {key}. Passed {len(last['tests'])} supplied cases. Full repository tests and human review still needed.",
                base=o["branch"],
                head=branch,
                draft=True,
            ),
        )["html_url"]
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    commands = p.add_subparsers(dest="action", required=True)
    run = commands.add_parser("run")
    for arg in ("repo", "number", "file", "fn", "tests"):
        run.add_argument(arg, type=int if arg == "number" else str)
    pr = commands.add_parser("draft")
    pr.add_argument("key")
    pr.add_argument("--approval", required=True)
    args = vars(p.parse_args())
    (start if args.pop("action") == "run" else publish)(**args)
