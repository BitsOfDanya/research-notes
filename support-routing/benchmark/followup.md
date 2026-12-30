# Follow-up checks

The pilot and the two original runs were inspected before designing these checks. I used the same four actions and decoding options. Each new log includes the engine version, model digest, request hash, input token count and response text. The seed for shuffling requests within a file is 2718. Seed 42 controls decoding.

## Granite

I selected the same 80 original prompts used for the Qwen repetition check, one per topic, policy and field state. Each class occurs 20 times. ABCD is the reference. BACD, BCDA and DABC change the symbols in the instruction. The order variant moves the first description to the end without changing the mapping. The enum variant reverses the list of accepted symbols in the schema alone. Names changes the instruction and output vocabulary together. Free removes the schema and keeps the eight-token budget. A single letter, with optional JSON quoting, is valid. Copy replaces the support request with a direct request for the target letter. It has only four distinct inputs and tests output availability, not classification.

## New messages

I wrote one more message per topic and kept the policies unchanged. Each of the 10 messages uses all four policies and both field states. One source per case is chosen by the parity of topic, policy and field state. This makes 80 cases, not 80 independent phrasings. Across field states the source also changes. Compare only within a case. The four main variants cross greeting presence with clause order. I repeat 20 bare requests per layout twice. Repeats are excluded from the main metrics.

For both Qwens I add two neutral openings in the original layout. I selected them by prompt token count on a separate old example. Check input length on every paired request. Length matching does not control the semantics or token identities.

After seeing the first diagnostic outputs I tested two more descriptions of A on the same 80 cases. Only the text in parentheses changed. One borrows verbs from the generator, the other describes the action without using them. These checks were selected after inspection. Neither is a held-out result.

A final exploratory probe removes the inapplicable clause and keeps the remaining text intact on the same 80 cases. A deterministic check supplies the matching clause. This changes input length and difficulty and cannot isolate a mechanism.

## Reading the results

Each line of the transfer logs uses an ID of the form `topic:policy:source:state`. The variant identifies the layout and opening. In the diagnostic logs an ID refers to the corresponding row in control.csv. All model calls used local Ollama. Some jobs overlapped, so these new logs are unsuitable for comparing runtimes. The free output run kept the same token budget even when the model started an explanation. Count invalid responses separately.

The parser in [audit.py](audit.py) assumes exactly two lines, one null branch, one allowed non-null value and nine known verbs. It was written after reading the template generator. It is a check of how much structure the generator supplies. It will misroute an unexpected value and reject unknown verbs.

The four-way agreement analysis uses 480 distinct combinations of topic, policy, wording, source and state per model. Each combination supplies four outputs, crossing two opening variants with two clause orders. The error rate among unanimous predictions uses only the unanimous groups as its denominator. These are related prompts. Repeating the same input four times would answer a different question.

I simulated routing after inspecting the outputs. The same 1,920 decisions per model support two groupings. In `queue_by_order` each of 960 inputs has two layouts, with the opening held fixed. In `queue_four` each of 480 cases has both layouts and both openings. The denominators differ. For each group I queue disagreements and unanimous D decisions, then keep the common action for the remaining groups. A missed handoff counts once as an error outside the queue. A unanimous but unnecessary D counts as a unanimous error and enters the queue. The topic breakdown covers every unanimous error. None of these metrics measures resolution by a human.

The zero-overlap calculation fixes the two list lengths and draws independent uniform subsets. The 480 combinations share wording and rules, so this is a reference calculation only.

For the price comparison each incorrect prediction costs one point. A false operation adds four, a missed handoff adds two. Each handoff adds a variable fee. A line is (fixed penalties + fee × handoffs) / 480. The illustrative fees have no monetary calibration. In results.json the interval diff_ci uses Coder minus Qwen, in fractions of complete four-response groups.

## Replaying the study

Run `python check.py` from the repository root after installing requirements.txt. For a new inference run, use a separate copy, move the seven follow-up logs out of this folder and run the commands below from benchmark/. Keep the old position and control files in place. The default verifier checks consistency with the supplied logs. Use `python verify_audit.py --frozen` only for the archived run. It also checks the specific Granite example and queue totals in the article.

```sh
ollama pull qwen2.5:7b
ollama pull qwen2.5-coder:7b
ollama pull granite3.3:2b
ollama pull llama3.1:8b
python followup.py diagnostic
python definition.py
python single.py
python transfer.py qwen coder ibm llama
python audit.py
python verify_audit.py
python costs.py
```

The seven files are diagnostic.jsonl, definition.jsonl, single.jsonl and transfer_{qwen,coder,ibm,llama}.jsonl. The original pilot logs predate the digest and request hash fields. They retain the actual input and decoded decision. No historical metadata was backfilled.
