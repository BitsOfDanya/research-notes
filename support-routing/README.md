# Can a greeting change a support decision?

I sent the same 36 requests to Qwen2.5 7B with and without “Добрый день.” Both runs scored 17/36. One decision improved, one broke, and one changed from one wrong action to another.

The model could answer, ask for details, propose an operation or hand the case to a person. All requests were synthetic and written in Russian. No operation ran.

## The shortcut

In my [first set](benchmark/cases.csv), a missing value always meant “ask for details”. A [Python function](benchmark/control.py) using only missingness and source scored 300/480. I wrote it after inspecting the labels.

For the [control](benchmark/control.csv), I kept everything except the policy fixed across four queries. Each action was correct exactly once. A deterministic classifier that ignores the policy must score 25%.

| Method | First set | Control | All four policies correct |
| --- | ---: | ---: | ---: |
| Python | 300/480 | 240/960 | 0/240 |
| Qwen2.5 7B | 315/480 | 574/960 | 27/240 |
| Qwen2.5-Coder 7B | 330/480 | 664/960 | 52/240 |

The control has 10 topics and 30 base messages. It also changes the task from interpreting thresholds to choosing between two explicit branches. The score difference between sets cannot isolate the effect of removing the shortcut.

![Decisions changed by a greeting in 480 matched pairs per model](greetings.svg)

Qwen2.5 sent 52 cases to a person. All 52 required a handoff, but another 188 required one too. Checking the human queue alone would miss every one of those errors.

There is one more confound. When the matching clause came first, Qwen2.5 scored 341/480 and Coder scored 394/480. When it came second, the scores were 233/480 and 270/480. Clause order was fixed within each topic. To isolate position, I would repeat each request with the clauses reversed.

## Reproduce

From this directory, `python paired.py` compares the two greetings using only the standard library. [Control metrics](benchmark/control_results.json) include confusion matrices, results by topic and exact matches across source changes. [Mappings](benchmark/mappings.csv) separate the 24 label assignments from four orders of the action descriptions. Both include the original order.

For fresh inference, install Ollama, pull `qwen2.5:7b` and `qwen2.5-coder:7b`, then run one of these standalone scripts.

```sh
python benchmark/reproduce.py
python benchmark/reproduce_control.py
```

The first script makes 140 calls on a seven-day cutoff. The second makes 1,920 calls and prints correct rows, complete policy groups, complete fact/greeting groups and greeting flips. I used Ollama 0.40.19, temperature 0, seed 42 and a 2,048-token context. [Request settings](benchmark/run.py) include the model digests. Other builds may give different answers.

[Source data and retrieval notes](pilot/) · [System prompt](pilot/prompt.txt) · [Checks against the recorded calls](benchmark/verify_control.py)
