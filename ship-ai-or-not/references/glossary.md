# Terms, in one line each

Use these to explain, in the user's words, when a term comes up. Don't lecture.

- **Eval**: a repeatable test of an AI feature's outputs against a definition of good.
- **Failure mode**: one specific way the feature lets users down, judged pass or fail.
- **Pass rate**: the share of test cases that pass for one failure mode.
- **Bar**: the pass rate a failure mode must reach before launch, agreed before results.
- **Golden set / test set**: the fixed list of inputs (and sometimes ideal answers) the feature is tested on.
- **Error analysis**: reading a sample of real outputs, noting what went wrong, and grouping notes into failure modes.
- **Code check**: an automatic rule, such as "has a source link" or "under 200 words".
- **AI judge (LLM-as-judge)**: a second model that grades outputs against a written rule.
- **Checking a judge**: comparing its grades with a person's on cases it hasn't seen.
- **True positive rate**: of the real failures, how many the judge caught.
- **True negative rate**: of the good answers, how many the judge let pass.
- **95% range (confidence interval)**: where the true pass rate probably lies, given how many cases were tested.
- **pass@k**: the chance at least one of k tries succeeds. Fine when one good answer is enough.
- **pass^k**: the chance all k tries succeed. Use it when customers need it right every time. 90% per try is 73% for 3 in a row.
- **Capability eval**: tests what the feature can't do well yet; low scores are expected.
- **Regression eval**: tests what already works, to catch it breaking; should be near 100%.
- **Trace**: the record of one run: input, steps, tool calls, output.
- **Drift**: quality changing over time because inputs, the model or the data changed.
- **Error analysis**: reading real conversations to find out what goes wrong before deciding what to measure.
- **Open coding**: writing one plain note per failed conversation on the first thing that went wrong, without categories.
- **Failure mode (from notes)**: a group of notes that describe the same problem for the user, named in the team's words.
- **Saturation**: the point where reading more conversations stops showing new failure modes. Usually after 40 to 80.
