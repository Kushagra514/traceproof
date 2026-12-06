# How TraceProof works (read this before the meet)

**One sentence:** when the shop breaks, TraceProof tells you which part broke and shows the proof; Gemini suggests, code decides, a human approves any fix.

## The 6 steps (in the code)
1. **Collect** (`collect/`): read the cluster with `kubectl`, read-only. Every command is saved so anyone can re-run it.
2. **Narrow** (`narrow.py`): shrink thousands of log lines to a small brief: which services have errors, when errors began, what changed.
3. **Redact** (`redact.py`): remove emails, IPs, keys before anything goes to Gemini.
4. **Propose** (`agent.py`): Gemini reads the brief and says "maybe X broke, run check Y". It can only pick from our list of checks.
5. **Check** (`checks/`): our own code runs the check and sets the label: *confirmed*, *ruled out* or *inconclusive*. Gemini never sets a label.
6. **Explain + fix** (`agent.py`, `remediate.py`): Gemini writes the summary; every sentence must point at proof (evidence id) or it is removed. The fix is tried as a dry run, and only runs after a human clicks Approve.

## Why judges should trust it
- Gemini cannot change the cluster. The investigator account can only read (we tested: it cannot delete or read secrets).
- Every claim has a command you can re-run.
- A fault that changed *after* the errors began is ruled out (the decoy test, F12).
- Without Gemini, the checks still find the cause (fallback).

## Questions to be ready for
- *What if Gemini lies?* It cannot set labels, and claims without evidence are deleted.
- *What if the AI is down?* The checks run in code and still name the cause.
- *Is it safe?* Read-only account; writes only through Approve; dry run first; audit log.
- *What is new?* Evidence-first RCA: the proof, not just an answer, plus a decoy test and a benchmark.
