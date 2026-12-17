# What changed when the model chose the edit?

Llama selected working repairs on six tasks. Trying the first available edit at each step solved two. Both methods saw the same candidate generator and had three attempts. The difference came from gcd, balanced parentheses, longest increasing subsequence and maximum subarray sum.

| Strategy | Supplied tests | Also passed 20 new cases | First attempt¹ | Median seconds² | Model tokens |
|---|---:|---:|---:|---:|---:|
| Original Llama | 0/10 | 0/10 | 0/10 | 27.7 | 8,325 |
| Numbered Llama | 1/10 | 1/10 | 1/10 | 14.1 | 7,922 |
| First available | 2/10 | 2/10 | 1/10 | 3.9 | 0 |
| Llama ranking | 6/10 | 6/10 | 2/10 | 15.7 | 11,019 |
| Qwen ranking | 4/10 | 4/10 | 3/10 | 11.1 | 10,660 |
| Llama replay + search | 8/10 | 8/10 | 2/10 | 2.5 | 0 |

¹ One proposal and both test sets passed. ² Times include local queueing, exclude extra validation and come from overlapping runs. The hybrid replays saved decisions, so its time and tokens exclude inference. Hardware cost was not measured.

| Function | Original | Numbered | First | Llama | Qwen | Hybrid |
|---|---|---|---|---|---|---|
| bitcount | limit | limit | pass | pass | pass | pass |
| find_in_sorted | miss | miss | miss | miss | miss | pass |
| gcd | miss | miss | miss | pass | miss | pass |
| get_factors | miss | miss | miss | miss | miss | miss |
| is_valid_parenthesization | miss | miss | miss | pass | pass | pass |
| levenshtein | limit | limit | miss | miss | miss | miss |
| lis | miss | miss | miss | pass | pass | pass |
| max_sublist_sum | miss | miss | miss | pass | miss | pass |
| pascal | miss | miss | miss | miss | miss | pass |
| quicksort | miss | pass | pass | pass | pass | pass |

## How to read the results

The original prompt requested an old/new pair. Numbering lines and constraining JSON produced one passing patch. Both early versions stopped when the baseline ran out of fuel. Later versions let the agent attempt a repair after fuel exhaustion and still require a full successful replay. Baseline regressions are unknown in that case. The first-available control is the closest comparison for the ranking runs.

The ranking prompt includes the function, a failing example or budget signal and up to 18 proposed edits. The model picks one index at a time. Used edits leave the pool. Candidate rules were developed on these tasks. The fallback explores up to 28 edits after three ranked attempts, sometimes retrying rejected choices. Its two extra wins were binary search and Pascal’s triangle. The additional search costs more executions.

Two failures remained. The two identical empty-list returns in get_factors make a line-only patch ambiguous. The recursive edit-distance task exceeds the instruction budget on a long input. A larger model alone cannot fix these design constraints.

## Limits

This is a development benchmark on ten selected QuixBugs exercises. Public examples may appear in model training data. The deterministic extra cases test new inputs to familiar functions. They do not establish performance on unseen projects. Only accepted patches receive those checks. No training or fine-tuning took place.

A separate [historical diagnostic](BASELINE.md) matched 1 of 100 developer edits exactly. It used a different task and was not rerun with the ranking pipeline. No project-level BugsInPy solve rate is claimed.

## Evidence

See [recorded proposals](docs/), [candidate rules](mutate.py), [extra case generators](holdout.py) and [offline verifier](verify.py). Model identifiers from Ollama were llama3.2 a80c4f17acd5 and qwen2.5-coder:3b f72c60cabf62. Both ran locally at temperature zero and seed 42.