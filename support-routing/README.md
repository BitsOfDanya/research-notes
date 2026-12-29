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

## Does clause order matter?

I swapped the two conditional lines for every control request. The common instruction, customer text, fact, source, label mapping and expected action stayed fixed. Each row below covers the same 960 paired inputs. First and second refer to the position of the applicable clause.

| Model | Correct first | Correct second | Gap (pp) | Changed decisions | Same wrong action |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5 7B | 669 | 504 | +17.2 | 345 | 163 |
| Coder 7B | 762 | 590 | +17.9 | 307 | 102 |
| Granite 3.3 2B | 443 | 464 | -2.2 | 214 | 358 |

Qwen2.5 got 217 cases right only with the matching clause first and 52 only with it second. Another 76 changed between two wrong actions. Among the 615 cases where both answers agreed, 163 were wrong.

![Difference in correct decisions by topic when the applicable clause moves from second to first](benchmark/position.svg)

Putting the applicable clause first improved the score in 8/10 topics for Qwen2.5, 9/10 for Coder and 2/10 for Granite. For Qwen2.5, video quality gained 40 correct decisions while file format lost nine. Which clause applies depends on the input. A fixed reordering cannot put the correct clause first for everyone.

I also compared two static templates after looking at the first run. Both are available without knowing which condition applies. Each score below uses one recorded decision per pair.

| Condition placed first | Qwen2.5 | Coder | Granite |
| --- | ---: | ---: | ---: |
| Missing value | 546 | 731 | 445 |
| Known value | 627 | 621 | 462 |

### Which cases changed after a greeting?

Coder changed its action on 22 of the 480 greeting pairs in the original layout and 20 in the reversal. The sets were disjoint. Adding the greeting increased correct decisions by eight in the original layout and reduced them by six when I reversed the clauses. For example, filter [the paired rows](benchmark/position.csv) to model `coder` and IDs `1:3:1:0:0:0` and `1:3:1:0:0:1` to inspect a language request that needed a handoff.

| Model | Original only | Reversed only | Both layouts | Neither |
| --- | ---: | ---: | ---: | ---: |
| Qwen2.5 7B | 36 | 32 | 3 | 409 |
| Coder 7B | 22 | 20 | 0 | 438 |
| Granite 3.3 2B | 54 | 39 | 35 | 352 |

This overlap check is exploratory. Of the 80 unchanged requests per Qwen build, 79 matched their original answers for Qwen2.5 and all 80 matched for Coder. Granite's original and reversed requests ran back to back with alternating presentation order. The model sizes differ. These tests measure sensitivity within a particular build and task set.

[Protocol and timing](benchmark/clause_order.md) · [Paired decisions](benchmark/position.csv) · [Metrics by topic, state and action](benchmark/position.json)

## Reproduce

From this directory, `python paired.py` compares the two greetings using only the standard library. [Control metrics](benchmark/control_results.json) include confusion matrices, results by topic and exact matches across source changes. [Mappings](benchmark/mappings.csv) separate the 24 label assignments from four orders of the action descriptions. Both include the original order.

For fresh inference, install Ollama, pull `qwen2.5:7b` and `qwen2.5-coder:7b`, then run one of these standalone scripts.

```sh
python benchmark/reproduce.py
python benchmark/reproduce_control.py
```

The first script makes 140 calls on a seven-day cutoff. The second makes 1,920 calls and prints correct rows, complete policy groups, complete fact/greeting groups and greeting flips. I used Ollama 0.40.19, temperature 0, seed 42 and a 2,048-token context. [Request settings](benchmark/run.py) include the model digests. Other builds may give different answers.

To verify the order comparison from recorded responses, run the following from this directory with Python 3.12. No local model is required.

```sh
python benchmark/position.py
python benchmark/verify_position.py
python benchmark/plot_position.py
```

For a fresh run in a separate copy, move the two `swapped_*.jsonl` files, two `repeat_*.jsonl` files and `granite.jsonl` outside `benchmark/`. Keep the original control logs for pairing. Install `granite3.3:2b` in Ollama alongside the Qwen builds. Run `python benchmark/clause_order.py` and then `python benchmark/granite.py` before recalculating the metrics. Runners resume from matching request hashes. The frozen logs are the reference for the tests.

[Source data and retrieval notes](pilot/) · [System prompt](pilot/prompt.txt) · [Checks against the recorded calls](benchmark/verify_control.py)
