# scraped.acquire.report

The acquisition subagent’s contract: bounded effort in, a report (never a payload) out.

Two mechanical pieces the acquisition subagent (and anything else driving the
ladder in a loop) builds on:

- `AcquisitionBudget` — numeric stop rules bounded by steps, failures **and** wall
  clock. Every attempt goes through one context manager, so every failure path
  (a raised challenge, a robots refusal, a timeout, a bug) increments the *same*
  counter. A ceiling with holes in it — some failures counted, others not — is the
  known bug class this closes.
- `AcquisitionReport` — what comes back: a required `stopped_reason`, claims each
  marked `Validated? YES/PARTIAL/NO`, artifact *paths* (the bytes are in the store),
  a self-critique, and a hard word budget. Returning a summary rather than page text
  is also a security control: scraped content is hostile input, and it never
  crosses into the caller’s context.

```pycon
>>> budget = AcquisitionBudget(StopRules(max_steps=2))
>>> with budget.attempt("probe"):
...     pass
>>> with budget.attempt("fetch"):
...     raise ValueError("boom")
>>> budget.steps, budget.failures, budget.stopped_reason
(2, 1, 'max_steps')
```

### Module Attributes

| [`DEFAULT_WORD_BUDGET`](#scraped.acquire.report.DEFAULT_WORD_BUDGET)   | long enough for a table of claims and a critique, short enough that nobody is tempted to paste page text into it.   |
|------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------|

### Functions

| [`report_json_schema`](#scraped.acquire.report.report_json_schema)()   | JSON schema of `AcquisitionReport.to_dict`, for an agent's return contract.   |
|-------------------------------------------------------------------------|-------------------------------------------------------------------------------|

### Classes

| [`StopRules`](#scraped.acquire.report.StopRules)([max_steps, max_failures, max_seconds])   | Numeric ceilings on one acquisition job.                                      |
|------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------|
| [`AcquisitionBudget`](#scraped.acquire.report.AcquisitionBudget)([rules, clock, steps, ...])       | Counts steps, failures and elapsed time against `StopRules`.                  |
| [`Validated`](#scraped.acquire.report.Validated)(\*values)                                 | Whether a claim was checked against the captured bytes.                       |
| [`Claim`](#scraped.acquire.report.Claim)(text[, validated, evidence])                  | One finding, with how far it was validated and where its evidence is on disk. |
| [`SelfCritique`](#scraped.acquire.report.SelfCritique)([gaps, skipped_steps, ...])            | What the report does not cover, and why it might be wrong.                    |
| [`AcquisitionReport`](#scraped.acquire.report.AcquisitionReport)(stopped_reason[, claims, ...])    | What the acquisition subagent returns.                                        |

### Exceptions

| [`BudgetExhausted`](#scraped.acquire.report.BudgetExhausted)   | Raised by `AcquisitionBudget.attempt` when a stop rule has already fired.   |
|--------------------------------------------------------------------|-----------------------------------------------------------------------------|

### *class* scraped.acquire.report.AcquisitionBudget(rules=StopRules(), clock=<built-in function monotonic>, steps=0, failures=0, errors=list(), \_stopped=None, \_started=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Counts steps, failures and elapsed time against `StopRules`.

Use `attempt` for every unit of work. It counts the step before running it and
counts a failure for *any* exception, whatever its type, so there is exactly
one place a failure can be recorded. Exceptions are swallowed by default (the
loop goes on to its next move) and kept in `errors`; pass `reraise=True` to
propagate after counting.

```pycon
>>> clock = iter([0.0, 0.0, 400.0]).__next__
>>> b = AcquisitionBudget(StopRules(max_seconds=300), clock=clock)
>>> with b.attempt("probe"):
...     pass
>>> b.stopped_reason
'max_seconds'
```

#### attempt(label, `*`, reraise=False)

Run one step under the budget. Raises `BudgetExhausted` if already stopped.

* **Return type:**
  [`Iterator`](https://docs.python.org/3/library/typing.html#typing.Iterator)[[`None`](https://docs.python.org/3/builtins/constants.html#None)]

#### clock()

monotonic() -> float

Monotonic clock, cannot go backward.

#### record_failure(label, error)

The single place a failure is counted.

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### stop(reason)

Stop for a caller-given reason (e.g. `"done"`, `"challenge"`).

* **Return type:**
  [`None`](https://docs.python.org/3/builtins/constants.html#None)

#### *property* stopped_reason *: [str](https://docs.python.org/3/builtins/stdtypes.html#str) | [None](https://docs.python.org/3/builtins/constants.html#None)*

Why the job stopped, or None while it may continue.

### *class* scraped.acquire.report.AcquisitionReport(stopped_reason, claims=(), artifacts=(), critique=SelfCritique(), word_budget=400)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What the acquisition subagent returns. Never a payload: paths to artifacts.

```pycon
>>> r = AcquisitionReport(
...     stopped_reason="done",
...     claims=[Claim("listing data is in __NEXT_DATA__", "YES", ["runs/a.json"])],
...     artifacts=["runs/a.json"],
... )
>>> r.check() is r
True
>>> print(r.to_markdown().splitlines()[0])
**Stopped:** done
```

#### check()

Raise ValueError if the report breaks its contract; return it otherwise.

* **Return type:**
  [`AcquisitionReport`](#scraped.acquire.report.AcquisitionReport)

#### *classmethod* from_budget(budget, \*\*kwargs)

Build a report whose `stopped_reason` comes from the budget that ran the job.

* **Return type:**
  [`AcquisitionReport`](#scraped.acquire.report.AcquisitionReport)

### *exception* scraped.acquire.report.BudgetExhausted

Bases: [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

Raised by `AcquisitionBudget.attempt` when a stop rule has already fired.

### *class* scraped.acquire.report.Claim(text, validated=Validated.NO, evidence=())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One finding, with how far it was validated and where its evidence is on disk.

### scraped.acquire.report.DEFAULT_WORD_BUDGET *= 400*

long enough for a table of claims and a
critique, short enough that nobody is tempted to paste page text into it.

* **Type:**
  Default hard word budget for a report

### *class* scraped.acquire.report.SelfCritique(gaps=(), skipped_steps=(), assumptions=(), staleness_risk='')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

What the report does not cover, and why it might be wrong.

### *class* scraped.acquire.report.StopRules(max_steps=12, max_failures=3, max_seconds=300.0)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Numeric ceilings on one acquisition job. All three bind; the first hit wins.

### *class* scraped.acquire.report.Validated(\*values)

Bases: [`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)

Whether a claim was checked against the captured bytes.

### scraped.acquire.report.report_json_schema()

JSON schema of `AcquisitionReport.to_dict`, for an agent’s return contract.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)
