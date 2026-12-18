# AgentLab

**Can a small language model pick a better patch than a fixed search order?**

[Explore the interactive repairs](https://charanneelam123-dot.github.io/agentlab/) · [Read the experiment](RESULTS.md) · [Replay the accepted patches](verify.py)

[Five real bug reports and why the model missed them](FIELD_NOTES.md) · [Contribute a counterexample](CONTRIBUTING.md)

## Run an actual repair

[Open the live lab](https://charanneelam123-dot.github.io/agentlab/). Select gcd and click **Run repair**. Expand any trial to inspect the change, then try First available with the same edit limit.

The browser executes Python via Pyodide 0.27.7 in a disposable Web Worker. It generates edits using the same mutation and patch validation code as the local workflow. A small logistic regression model ranks them by features of the changed tokens. Each task has a separate model trained on labeled proposals from the other nine tasks. This is a development demo on familiar exercises. It does not run the local Ollama models or LangGraph server.

A new run replays candidate code against the supplied tests, then checks the first passing candidate on 20 extra examples. The worker has a 90-second timeout and a 12,000-line execution limit per input. Only packaged source runs. No user code, credentials or application server required. The first run fetches the Python runtime from jsDelivr. Rebuild the worker inputs with `python bundle.py` after changing fixtures, candidate rules or training traces.

## Recorded experiment


I started with a simple idea. Give a local model a broken function and a failing example, then ask for a one-line fix. Llama 3.2 solved **0 of 10** exercises. When I gave it a menu of possible edits, it solved **6 of 10**. Trying the first available edit from the same menu solved **2 of 10**.

| Approach | Tasks passing the supplied tests and 20 additional cases each |
|---|---|
| Original Llama prompt | ░░░░░░░░░░ 0/10 |
| Numbered lines and structured output | █░░░░░░░░░ 1/10 |
| First available edit, three attempts | ██░░░░░░░░ 2/10 |
| Llama ranks edits, three attempts | ██████░░░░ 6/10 |
| Replay Llama choices, then search | ████████░░ 8/10 |

The final two wins came from extra deterministic search. These are ten selected exercises used during development. See the [full comparison](RESULTS.md) for Qwen, execution limits and the separate historical diagnostic.

### A repair you can inspect

The original greatest-common-divisor function kept the second argument unchanged. For equal inputs it kept calling itself until Python stopped it.

```diff
- return gcd(a % b, b)
+ return gcd(b, a % b)
```

The corrected version passes six supplied examples and twenty additional pairs checked against Python’s math.gcd. The [trace](docs/ranked.json) includes failed attempts on the other tasks too.

### How a run works

```mermaid
flowchart LR
    A[Issue + failing cases] --> B[Reproduce in WASI]
    B --> C[Generate candidate edits]
    C --> D[Local model selects one]
    D --> E[Replay in a fresh sandbox]
    E -->|Failure| C
    E -->|Budget reached| F[Bounded search]
    F --> G[Review or reject]
    E -->|All pass| G
    G -->|Human approval| H[Draft PR]
```

LangGraph coordinates the repair loop. Python AST checks narrow what can change. Wasmtime isolates each test batch. FastAPI displays the SQLite event history. GitHub publishing is a separate CLI command.


## Start from this directory

Python 3.12, Ollama and an internet connection for initial installation are required. On Windows PowerShell run

    py -3.12 -m venv .venv
    .\.venv\Scripts\python -m pip install -r requirements.txt
    .\.venv\Scripts\python setup_runtime.py
    ollama pull llama3.2
    .\.venv\Scripts\python -m unittest
    .\.venv\Scripts\python -m uvicorn server:app --host 127.0.0.1 --port 8726

Visit http://127.0.0.1:8726. A clean install starts with empty history. Choose gcd and click Run repair. The dashboard uses three model attempts then up to 28 syntax-based substitutions. For CLI runs use python lab.py gcd quicksort from the activated environment. LAB_ATTEMPTS=0 selects search only. LAB_MODEL and LAB_RETRY_MODEL select local Ollama models. Pass fallback=False to lab.execute for a model-only experiment.

## Flow and trust boundary

LangGraph selects the named function and nearby functions by term overlap. Baseline execution must reproduce a failure. Each proposed edit must match a unique line inside the target function. The host compares returned values against expected results. Failures go back to the model, then to bounded mutation search. SQLite records runs, timings, token counts, rejection reasons and diffs. Runs are independent. This is a workflow with one generative model and deterministic tools.

CPython runs in Wasmtime with a read-only standard library, no inherited environment or network sockets, 128 MiB linear memory, output limits and a fuel budget per batch. This prototype targets small self-contained pure functions accepting JSON arguments. It does not run full repositories or arbitrary dependencies. A malicious program could fake output. Use trusted examples only. Keep the server on loopback. Local lab.db can contain private code, issue text and examples.

## GitHub workflow

Use a repository you control. Supply a top-level function name and one JSON pair per line, e.g. [[35,21],7]. The issue number, file and cases are supplied by the operator.

    python github_flow.py run OWNER/REPO 42 math_helpers.py gcd fixtures/gcd.json

Inspect the latest diff, repository, issue, test results and Finish SHA in the console. Only after human approval, with a narrowly scoped GITHUB_TOKEN available, the following command creates a branch and draft PR.

    python github_flow.py draft RUN_ID --approval FULL_SHA256

This checks the base commit and blob again and replays the tests before writing. The draft action is untested against live GitHub. A failed API call may leave a branch. No auto-merge. Fixture runs cannot publish.

## Reproduce the experiment

First run `python verify.py` to reconstruct successful edits from the checked-in traces and validate them without an LLM. The script checks patch hashes and both test sets. Use the project environment for all commands.

To regenerate the trials in a fresh checkout, install both models. Tags can change. The tested identifiers are in [RESULTS.md](RESULTS.md).

    ollama pull qwen2.5-coder:3b
    python trial.py original
    python trial.py numbered
    python control.py
    python trial.py ranked
    python trial.py coder
    python hybrid.py
    python evidence.py original numbered control ranked coder hybrid
    python summary.py
    python verify.py

The hybrid run replays saved Llama choices from ranked.db before trying additional edits. Timings for that run exclude model calls. Trials keep their databases locally. Use an empty checkout for a new experiment.



## Evidence

Ten fixtures from [QuixBugs](https://github.com/jkoppel/QuixBugs/tree/4257f44b0ff1181dedaedee6a447e133219fcebf) include their MIT license. Two baseline execution errors are retained. Results use public tests, without a hidden suite. The historical diagnostic uses a separate checkout.

    git clone https://github.com/soarsmu/BugsInPy
    git -C BugsInPy checkout 11c5f1eea954a42132cfd06bf257766a7963e0fd
    python historical.py BugsInPy
    python report.py

The historical script orders patch paths by SHA-256 and selects 100 patches with one removed line followed by one to three additions. It supplies nearby context and the marked old line without the expected replacement. Other hunks can exist. Exact replacement is a strict diagnostic, not a functional solve rate. The script resumes from historical.jsonl. Use a fresh directory for a different model. The model tag may change. Hardware, scheduling and cache state affect timings.


## License

Original project code is available under the [MIT License](LICENSE). The QuixBugs examples in [fixtures](fixtures/) and their bundled copies in the browser demo retain the [original copyright and MIT notice](fixtures/LICENSE).
