# Three tries, one suggestion

For the command `git diff README`, the broken function returns `git diff README --staged`. It should put the option before the filename. Qwen suggested the original return statement three times. Each time the patch validator rejected it because nothing changed.

That distinction matters when budgeting model calls. Three calls bought zero new patches for this bug. A next experiment would compare retries with a search over distinct edits, holding the number of sandbox runs fixed.

## What happened on five BugsInPy functions

I gave Qwen2.5-Coder 3B a numbered function, a short description, visible examples and a failing case. It could replace one line per attempt, with up to three attempts per function. **None of the five repairs passed the visible cases.** All five upstream fixes passed both sets of checks.

| BugsInPy ID | Original passing visible cases | Model attempts clearing visible cases | Upstream fix, all cases |
| --- | ---: | ---: | ---: |
| thefuck-31 | 1/2 | 0/3 | 5/5 |
| thefuck-32 | 2/3 | 0/3 | 7/7 |
| tqdm-1 | 1/2 | 0/3 | 5/5 |
| youtube-dl-28 | 2/3 | 0/3 | 7/7 |
| youtube-dl-29 | 1/2 | 0/3 | 6/6 |

The command matcher shows a different failure. Checking whether `'ls' in command.script` accepts `false`. Changing the flag logic still leaves that mistake. A test with a command that happens to contain those two letters caught it.

## How to check the result

After [setup](CONTRIBUTING.md), run `python field.py`. It fetches the [pinned functions](sources.json), checks their hashes, runs the upstream controls and replays the [recorded edits](field-results.json) in WebAssembly. Replay needs network access and no model. To replace the local trace with a fresh run, install the Ollama model `qwen2.5-coder:3b` and run `python field.py --generate`.

I chose small functions from [BugsInPy](https://github.com/soarsmu/BugsInPy/tree/11c5f1eea954a42132cfd06bf257766a7963e0fd) and wrote examples after inspecting fixes. The harness uses lightweight substitutes for project dependencies, including a progress wrapper. The date parser gets a larger execution budget for Python date parsing. Extra examples are checked only after visible success, so no model attempt reached them.

This is a development study on isolated functions. It cannot establish repository-level repair rates. The earlier [QuixBugs experiment](RESULTS.md) used different tasks, models and search strategies, so its 8/10 result is not directly comparable.
