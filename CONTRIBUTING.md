# Try to break a passing patch

Run [the lab](https://charanneelam123-dot.github.io/agentlab/), expand a passing trial and look for an input it handles incorrectly. Check the task specification first. Negative inputs, for example, may be outside a function's contract.

[Submit a small counterexample](https://github.com/charanneelam123-dot/agentlab/issues/new?template=repair-report.yml) with the expected answer and how you derived it. Keep private source and credentials out of reports.

For a code change, start with a failing regression test. Use Python 3.12 in a virtual environment and run these commands from the repository root.

~~~sh
python -m pip install -r requirements.txt
python setup_runtime.py
python -m unittest
python verify.py
~~~

Keep new evaluation cases separate from model prompts and training examples. If a counterexample changes a published result, preserve the original run and explain the difference. Run candidate code only in the sandbox.
