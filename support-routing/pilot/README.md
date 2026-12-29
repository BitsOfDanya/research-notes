# Support-JSON-RU pilot

The pilot uses [Support-JSON-RU by A11Sunday](https://huggingface.co/datasets/A11Sunday/support-json-ru/tree/280ce3631b7962c3bcb31df9e61d344f2a691111/data/selected), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This attribution also covers excerpts in the benchmark logs and tables.

I grouped requests by scenario, kept the neutral text, removed the greeting for the paired version and retained the task fields. The reference action comes from the dataset. The 108 test records are marked `human_reviewed: false`.

[Pairs](pairs.json) contains 36 cases and 22 distinct messages. [Summary](summary.json) includes the context ablations and nearest-neighbour results. Run `python verify.py` here to check the saved results.

To rebuild the retrieval inputs, put the selected train, validation and test Parquet files in the parent directory. Run `python cases.py` with PyArrow. [The retrieval script](search.py) expects locally cached model revisions and requires PyTorch, Transformers, Hugging Face Hub, safetensors and scikit-learn. Cached predictions are enough for the repository checks.

The [cutoff pilot](fresh.json) and the two synthetic benchmarks use separately written policies.

The first pilot saved decoded actions and input strings. Future qwen.py runs also save the Ollama version, model digest, request hash, raw output and completion status. The historical results have not been relabelled. Use a fresh copy without the old qwen*.jsonl logs for new calls.
