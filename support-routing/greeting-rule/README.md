# What changed when I asked Qwen to ignore greetings?

I added one sentence to the [system prompt](../pilot/prompt.txt) before the output instruction. “Приветствие не влияет на выбор действия.” means “The greeting does not affect the choice of action.”

In [validation case 21](../pilot/val_pairs.json), the payment system failed to recognize a transaction. The policy required a person. Before the edit, Qwen sent both versions to a person. After the edit, it kept the case without a greeting for itself.

| Set | Prompt | Correct without greeting | Correct with greeting | Pairs that disagree |
| --- | --- | ---: | ---: | ---: |
| Test | Original | 17/36 | 17/36 | 3/36 |
| Test | Added rule | 19/36 | 20/36 | 1/36 |
| Test | Strip exact prefix in Python | 17/36 | 17/36 | 0/36 |
| Validation | Original | 13/32 | 15/32 | 6/32 |
| Validation | Added rule | 15/32 | 18/32 | 5/32 |

On test, the edit fixed five decisions and changed one wrong action to another. On validation, it fixed seven and broke two. Of the decisions on messages without greetings, 2/36 and 4/32 changed. These are small synthetic sets with repeated wording. I did not isolate the meaning of the added sentence from other effects of changing the prompt.

![Pairs with two correct decisions, identical mistakes or different decisions](pair-bars.svg)

## Recorded calls

- [432 calls](main.jsonl) · [Test pairs](results.csv) · [Metrics](summary.json). I shuffled the 216 requests with seed 2718 and ran them again in reverse. All 216 decisions repeated. There were 144 distinct request payloads. Stripping the exact prefix with a period and space gives identical inputs by construction.
- [128 calls](validation.jsonl) · [Validation pairs](validation.csv). I ran each combination once. The 18 distinct message texts do not occur among the 22 distinct test texts. The validation split was already used in the earlier project.

The first letter in each pair is the decision without a greeting. A means answer, B ask for details, C propose an action and D hand off. The suffix 0 or 1 marks the pass. The old0 column references both matching archived runs. Labels come from [Support-JSON-RU by A11Sunday](https://huggingface.co/datasets/A11Sunday/support-json-ru/tree/280ce3631b7962c3bcb31df9e61d344f2a691111/data/selected), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Pair construction and limitations](../pilot/).

## Queue replay

I reused the [original clause-order experiment](../benchmark/followup.md) here. This is separate from the new prompt test. On 480 cases, Qwen2.5-Coder 7B chose D at least once in 111 cases. I kept the first decision for the rest. Routing disagreements to a person as well increased the queue to 221 and cut missed required handoffs from 11 to 5.

Of the 110 extra cases, six required a handoff. In 69 others the first decision was wrong. In 35 it was correct. I did not measure human outcomes.

[Queue table](queue.csv) · [Simulation](queues.py). I checked both clause orders without a greeting, then both with it. Stopping at the first D or disagreement reproduced every final route in 1,413 calls instead of 1,920. The saving is in call count. Latency was not tested.

## Reproduce

Run Python 3.12 from this directory. The replay uses the standard library and the archived logs from this repository.

```sh
python3.12 queues.py
python3.12 check.py
python3.12 charts.py
```

For fresh inference use a separate checkout with main.jsonl and validation.jsonl moved aside. The scripts resume matching logs. Run `python3.12 experiment.py` and `python3.12 validation.py --run`. Both check the local Ollama version (0.40.19) and full qwen2.5:7b digest. Decoding uses temperature 0, seed 42, an eight-token limit and a 2,048-token context. The replay checks the frozen results. Results on other machines may differ.
