# Can a greeting change a support decision?

I sent the same 36 requests to Qwen2.5 7B with and without “Добрый день.” Both runs scored 17/36. One decision improved, one broke, and one changed from one wrong action to another.

The model could answer, ask for details, propose an operation or hand the case to a person. All requests were synthetic and written in Russian. No operation ran.

## What if the prompt says to ignore greetings?

[Part 2 · Logs, code and results](greeting-rule/) covers 560 new calls. The extra sentence changed six decisions across 68 messages that had no greeting at all. One of them was a payment case that should have gone to a person.

## When four answers agree

I tested each request with and without a greeting, then reversed the two clauses and repeated both requests. All four prompts in a group require the same decision. These 480 groups per model reuse 30 Russian messages and 40 synthetic policies.

| Model | Unanimous groups | Unanimous but wrong | Missed handoffs within those errors |
| --- | ---: | ---: | ---: |
| Qwen2.5 7B | 278 | 71 (25.5%) | 50 |
| Qwen2.5-Coder 7B | 310 | 46 (14.8%) | 5 |
| Granite 3.3 2B | 302 | 143 (47.4%) | 33 |

Two topics account for 35 of Qwen’s 71 unanimous errors. I counted 18 for pickup locations and 17 for paper size. Each topic has 48 cases built from just three messages.

## What reached the human queue

I sent a case to a person if any decisions differed or if all four chose handoff. I counted each case once. Of the 480 cases, 120 required a person. The last column counts all wrong actions among cases that stayed outside the queue, including missed handoffs.

| Model | Disagreed | All chose handoff | Queued | Required cases missed | Errors outside the queue |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5 7B | 202 | 7 | 209 | 50/120 | 71/271 (26.2%) |
| Coder 7B | 170 | 51 | 221 | 5/120 | 46/259 (17.8%) |
| Granite 3.3 2B | 178 | 60 | 238 | 33/120 | 117/242 (48.3%) |

Coder sent 12 more cases to the queue than Qwen. It caught 45 more required handoffs and sent 33 fewer cases that the policy let the bot handle. Granite’s unanimous errors include 26 unnecessary handoffs, so 117 of its 143 errors stayed outside the queue.

This simulation reuses 1,920 recorded calls per model. Running it live would take four calls per case. The illustrative penalties below exclude inference costs and latency. I did not measure how people would resolve the queued cases.

For example, the customer chose CSV and the matching clause required a specialist. Qwen consistently proposed an operation. Look up `0:2:0:0:1:0` and `0:2:0:0:1:1` for `general` in [position.csv](benchmark/position.csv).

[Follow-up protocol](benchmark/followup.md) · [Recalculate](benchmark/audit.py) · [Results](benchmark/audit.json)

## The shortcut

In my [first set](benchmark/cases.csv), a missing value always meant “ask for details”. A [Python function](benchmark/control.py) using only missingness and source scored 300/480. I wrote it after inspecting the labels.

For the [control](benchmark/control.csv), I kept everything except the policy fixed across four queries. Each action was correct exactly once. A deterministic classifier that ignores the policy must score 25%.

| Method | First set | Control | All four policies correct |
| --- | ---: | ---: | ---: |
| Python | 300/480 | 240/960 | 0/240 |
| Qwen2.5 7B | 315/480 | 574/960 | 27/240 |
| Qwen2.5-Coder 7B | 330/480 | 664/960 | 52/240 |

A second [parser](benchmark/audit.py) reads the applicable clause. It uses null status and the first verb after the comma. It scored 960/960 in either order. I wrote its nine-verb dictionary after inspecting the templates. It assumes a single possible non-null value. It would accept an unexpected format as CSV and fail on an unknown verb.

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

Simply reversing every policy raised Qwen2.5 from 574 to 599 correct. That change of 25 is distinct from the 165-case difference above, which requires knowing the applicable condition for each request.

Qwen2.5 got 217 cases right only with the matching clause first and 52 only with it second. Another 76 changed between two wrong actions. Among the 615 cases where both answers agreed, 163 were wrong. Here each greeting variant counts separately. The 345 disagreements and 24 unanimous handoffs would send 369 of 960 inputs to the queue. Of the remaining 591, 163 had the wrong action.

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

For Coder, eight customer phrasings occur in both lists when grouped by text alone. Two independent uniform subsets of size 22 and 20 out of 480 have a 38.37% chance of zero overlap. This calculation gives scale only. The real groups share wording and policies.

This overlap check is exploratory. Of the 80 unchanged requests per Qwen build, 79 matched their original answers for Qwen2.5 and all 80 matched for Coder. Granite's original and reversed requests ran back to back with alternating presentation order. The model sizes differ. These tests measure sensitivity within a particular build and task set.

[Protocol and timing](benchmark/clause_order.md) · [Paired decisions](benchmark/position.csv) · [Metrics by topic, state and action](benchmark/position.json)

## Where did A go?

In 1,920 Granite outputs, I counted 884 B, 629 C, 407 D and zero A. The reference answer was A on 480 inputs. On a balanced 80-case subset, I changed the mapping while keeping the output schema fixed.

| Codes for answer, ask, propose, hand off | A emitted | Direct answers | Correct direct answers |
| --- | ---: | ---: | ---: |
| ABCD | 0 | 0 | 0 |
| BACD | 26 | 0 | 0 |
| BCDA | 16 | 0 | 0 |
| DABC | 24 | 5 | 1 |

The only correct direct answer in DABC was `1:2:1:1:1:1`. Granite emitted D under all four mappings for that request. Four of 80 inputs kept the same letter across all four mappings. Another 29 kept the same decoded action.

Granite returned A in all 20 repeats of a direct instruction to copy A. Reversing the enum, spelling out action names, changing the definition of A or removing the other clause did not recover direct answers. The output channel permits A. The underlying reason for the original omission remains unresolved.

[Prompt generator](benchmark/followup.py) · [Responses](benchmark/diagnostic.jsonl) · [Wording](benchmark/definition.jsonl) · [One clause](benchmark/single.jsonl)

## Ten new messages

I wrote one new message per topic and kept all 40 policies. Each model received 80 cases in four variants. The middle two columns each use 160 predictions. The last column counts groups where all four answers were identical and wrong, divided by all unanimous groups.

| Model and raw results | Applicable clause first | Second | Different decisions across orders | Wrong among unanimous |
| --- | ---: | ---: | ---: | ---: |
| [Qwen2.5 7B](benchmark/transfer_qwen.jsonl) | 113 | 85 | 57/160 | 12/48 |
| [Qwen2.5-Coder 7B](benchmark/transfer_coder.jsonl) | 125 | 86 | 58/160 | 7/47 |
| [Granite 3.3 2B](benchmark/transfer_ibm.jsonl) | 72 | 73 | 35/160 | 25/50 |
| [Llama 3.1 8B](benchmark/transfer_llama.jsonl) | 81 | 37 | 67/160 | 22/36 |

Qwen repeated the same wrong decision in 12 of 48 unanimous groups, including eight missed handoffs. The new messages reuse the same topics and conditions. Across the 320 main inputs each model had 80 required handoffs. Llama caught 2, Qwen 13, Coder 47 and Granite 41.

For each Qwen, replacing “Добрый день.” with “Вопрос такой.” kept every input's token count fixed. Four of 80 Qwen decisions changed, as did five of 80 Coder decisions. Token identity and meaning both changed. Each Qwen reproduced the original prediction in all 80 unchanged replay calls.

[Message generator](benchmark/transfer.py) · [Agreement checks](benchmark/verify_audit.py)

## When the cheaper model changes

The first 480 cases use illustrative penalties. After the allowlist, Qwen scored 191 fixed penalty points plus 114 handoffs. Coder scored 150 plus 124. The two lines meet at 4.1 points per handoff. Without the allowlist they meet at 5.88.

![Mean penalty as handoff price changes](benchmark/costs.svg)

## Reproduce

Run `python check.py` at the repository root for a full offline replay with the [pinned dependencies](../requirements.txt). The root check tests the frozen results. For new follow-up logs, run `python audit.py` and `python verify_audit.py` inside `benchmark/` as described in [followup.md](benchmark/followup.md).

From this directory, `python paired.py` compares the two openings using only the standard library. [Control metrics](benchmark/control_results.json) include confusion matrices, results by topic and exact matches across source changes. [Mappings](benchmark/mappings.csv) separate the 24 label assignments from four orders of the action descriptions. Both include the original order.

For fresh inference, install Ollama, pull `qwen2.5:7b` and `qwen2.5-coder:7b`, then run one of these standalone scripts.

```sh
python benchmark/reproduce.py
python benchmark/reproduce_control.py
```

The first script makes 140 calls on a seven-day cutoff. In the original analysis I reused 24 of the first benchmark’s 480 responses for this comparison (six messages, two days and two openings). The 12 pilot tasks are separate from the 480. The second makes 1,920 calls and prints correct rows, complete policy groups, complete fact/greeting groups and greeting flips. I used Ollama 0.40.19, temperature 0, seed 42 and a 2,048-token context. [Request settings](benchmark/run.py) include the model digests. Other builds may give different answers.

To verify the order comparison from recorded responses, run the following from this directory with Python 3.12. No local model is required.

```sh
python benchmark/position.py
python benchmark/verify_position.py
python benchmark/plot_position.py
```

For a fresh run in a separate copy, move the two `swapped_*.jsonl` files, two `repeat_*.jsonl` files and `granite.jsonl` outside `benchmark/`. Keep the original control logs for pairing. Install `granite3.3:2b` in Ollama alongside the Qwen builds. Run `python benchmark/clause_order.py` and then `python benchmark/granite.py` before recalculating the metrics. Runners resume from matching request hashes. The frozen logs are the reference for the tests.

[Source data and retrieval notes](pilot/) · [System prompt](pilot/prompt.txt) · [Checks against the recorded calls](benchmark/verify_control.py)
