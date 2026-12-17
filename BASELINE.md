# AgentLab benchmark

Local llama3.2 · 1/100 exact historical replacements · median 4.10 s per request · 13,726 tokens.

The model received the location and nearby lines. Exact string comparison strips outer whitespace. No historical project test suites were executed.

## QuixBugs trials

First trial per standalone strategy plus all hybrid attempts. Wall time includes any local model queueing. Regressions count proposals that broke at least one passing case. A pass means all supplied cases passed.

| Task | Strategy | Result | Cases passed before / after† | Regressive proposals | Seconds |
|---|---|---|---|---|---|
| gcd.py | Model | failed | 1 of 6 → 1 of 6 | 0 | 26.34 |
| max_sublist_sum.py | Model | failed | 2 of 6 → 1 of 6 | 3 | 22.13 |
| bitcount.py | Model | error | Unavailable | 0 | 1.35 |
| quicksort.py | Model | failed | 12 of 13 → 12 of 13 | 0 | 67.78 |
| gcd.py | AST | review | 1 of 6 → 6 of 6 | 1 | 10.23 |
| max_sublist_sum.py | AST | review | 2 of 6 → 6 of 6 | 1 | 2.82 |
| bitcount.py | AST | error | Unavailable | 0 | 0.97 |
| quicksort.py | AST | review | 12 of 13 → 13 of 13 | 0 | 1.89 |
| pascal.py | AST | review | 1 of 5 → 5 of 5 | 2 | 8.19 |
| pascal.py | Model | failed | 1 of 5 → 1 of 5 | 0 | 40.35 |
| find_in_sorted.py | AST | review | 5 of 7 → 7 of 7 | 12 | 16.29 |
| is_valid_parenthesization.py | AST | review | 2 of 3 → 3 of 3 | 6 | 10.77 |
| get_factors.py | AST | failed | 1 of 11 → 1 of 11 | 0 | 15.22 |
| find_in_sorted.py | Model | failed | 5 of 7 → 4 of 7 | 3 | 31.58 |
| lis.py | AST | failed | 8 of 12 → 1 of 12 | 7 | 15.42 |
| levenshtein.py | AST | error | Unavailable | 0 | 1.53 |
| is_valid_parenthesization.py | Model | failed | 2 of 3 → 1 of 3 | 3 | 41.71 |
| get_factors.py | Model | failed | 1 of 11 → 1 of 11 | 0 | 26.50 |
| lis.py | Model | failed | 8 of 12 → 0 of 12 | 3 | 28.83 |
| levenshtein.py | Model | error | Unavailable | 0 | 2.00 |
| gcd.py | Hybrid | error | 1 of 6 → 1 of 6 | 0 | 2.84 |
| gcd.py | Hybrid | review | 1 of 6 → 6 of 6 | 1 | 21.06 |

† Last completed replay, or baseline if no candidate ran. Errors are unresolved. Historical and fixture benchmarks overlapped on the same machine. Local electricity and hardware costs were not measured.

## Historical cases

Exact matches marked ✓.

keras/39, scrapy/37, luigi/13, youtube-dl/12, scrapy/20, tornado/13, pandas/60, keras/7, pandas/88, thefuck/19, pandas/106, thefuck/23, thefuck/32, scrapy/21, luigi/19, luigi/18, pandas/61, tqdm/7, pandas/116, youtube-dl/15, pandas/64, keras/6, fastapi/9, cookiecutter/3, luigi/28, fastapi/8, sanic/3, scrapy/18, scrapy/15, thefuck/11, scrapy/29, keras/38, youtube-dl/26, thefuck/2, youtube-dl/29, thefuck/27, matplotlib/6, luigi/31, pandas/37, luigi/22, pandas/87, ansible/10, pandas/150, pandas/117, spacy/6, keras/4, tqdm/4, tqdm/6, ansible/15, pandas/59, tornado/11, pandas/10, luigi/24, youtube-dl/35, pandas/76, ansible/4, luigi/17, PySnooper/3, tornado/14, pandas/69, luigi/25, pandas/140, keras/14, pandas/28, cookiecutter/1, pandas/82, pandas/110, spacy/4, pandas/48, matplotlib/26, pandas/33, youtube-dl/18, luigi/11, black/3 ✓, pandas/152, scrapy/4, luigi/16, black/21, scrapy/34, youtube-dl/43, luigi/4, pandas/139, luigi/33, tqdm/1, pandas/6, thefuck/25, pandas/54, pandas/119, scrapy/11, matplotlib/27, sanic/5, matplotlib/24, pandas/89, pandas/159, scrapy/27, keras/21, luigi/10, pandas/137, keras/17, thefuck/31