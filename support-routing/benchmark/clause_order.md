# Clause order protocol

I noticed a first-clause advantage in control_results.json after looking at the control run. The comparisons below use the same synthetic tasks.

For each Qwen build I keep all 960 original decisions, reverse only the two conditional lines in every request and collect 960 more decisions. The shared trust statement stays first. The model build, Ollama version, system instruction, four labels, greeting, facts, expected answer and decoding settings stay fixed. I reuse the initial run, so the two orders are recorded at different times. I repeat 80 original requests per model after the reversal as a stability check. The deterministic sample in clause_order.py spans each topic, policy and field state once. Repeats do not enter the main scores.

Primary comparison within each model: pair each input with its reversal and score the two outcomes by the position of the applicable clause. Report correct in both, only first, only second, neither, and the percentage-point gap. Count action changes separately, including wrong-to-wrong changes. Also show variation across ten topics, accuracy by state, missed handoffs and greeting changes. No assumption of 960 independent clients. For timing, use the median and nearest-rank p95 of recorded Ollama total_duration, rounded to milliseconds. Show the initial and reversal runs separately. Latencies include cache and loading effects.

The pre-existing comparison with a Python rule that never reads policy is invariant to line order. Any additional model family will be reported separately.

For the additional family I use IBM Granite 3.3 2B, one original and one reversal for all 960 inputs. I interleave the two versions and alternate which one runs first using the parity of policy, wording, source and greeting indices. Each order of presentation covers 480 inputs. I keep the same constrained output and decoding options. This is a separate replication at a different model size. I do not use it to infer a size effect or to compare hardware speed.

For context I resample ten topics with replacement 10,000 times, retaining all 96 paired observations in each sampled topic. The interval uses the 250th and 9,750th sorted draws with seed 42. It describes sensitivity to topic mix within this synthetic design. The reported timing is from an Apple M3 Pro with 18 GB of unified memory. Runs are sequential. The first Qwen reversal overlapped a model download. I also count identical wrong answers after inspection as a check on whether agreement alone can certify correctness.

After inspecting the general Qwen run, I evaluated a fixed layout that can be used without knowing the active branch. For each request I select the observed response for the version that always places the missing-value condition first. The alternative always places the known-value condition first. Both use the same paired calls. This comparison is exploratory.

The greeting overlap analysis was added after both Qwen runs. Within each model, join the two greeting variants in each order using the first five ID fields (topic, policy, wording, source, state). A change means different actions, even when both are wrong. Compare the sets of changed pairs across orders. This is a descriptive follow-up with 480 paired cases per model.
