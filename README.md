# Research validation lab

A result is only interpretable if you can establish what the system knew when it made a decision. This demo uses invented measurements to show point-in-time checks, duplicate detection and a failed sample gate.

## My role

In Champion and Strategy Developer, I directed work on collecting research evidence, using information available before the decision and keeping evaluation criteria fixed. I specified read-only inputs and an unchanged baseline. Implementation was AI-assisted. The small Python and SQLite example here is newly written for the portfolio, with no strategy rules, instrument or account data.

```mermaid
flowchart LR
    Input[Synthetic observation] --> Time{Available at decision time?}
    Time -->|No| Reject[Reject observation]
    Time -->|Yes| Ledger[SQLite decision record]
    Ledger --> Gate{Predeclared sample minimum met?}
    Gate -->|No| Stop[Record insufficient sample]
    Gate -->|Yes| Continue[Eligible for further evaluation]
```

## Run and verify

Python 3.11 or later. The standard library is the only dependency.

```bash
python -B demo.py
python -B -m unittest discover -s tests -v
```

The demonstration rejects one future observation and records two unique decisions. The synthetic minimum is three, so the result is `insufficient_sample`. Seven tests cover lagged feature invariance, future and naïve time rejection, idempotent retries, conflicting IDs, update/delete protection and the sample boundary.

The original engineering audit separately ran 22 point-in-time feature tests, 34 sampled decision-ledger tests and 12 replay-analysis tests. A separate governance verifier reproduced the recorded decision to close an evaluation that missed its sample gate. These historical verification counts apply to the original components. The tests here independently exercise the simplified public example.

## Boundaries and next steps

The ledger lives in memory. SQLite triggers prevent ordinary updates and deletes through this schema and provide no protection against a privileged database owner. The demo checks sample eligibility and carries no evidence about market returns, execution, model performance or statistical significance. A useful extension would add restart tests against a temporary persisted ledger and a versioned evidence schema using synthetic inputs.
