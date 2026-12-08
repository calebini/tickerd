# Tickerd Roadmap

These are deployment follow-ups recorded for v0.3.0. Use the
[implementation plan](implementation-plan.md) to track any item selected for work.

- **Validate the target deployment environment.** Use the
  [Python 3.11 Linux evidence](implementation-plan.md#linux-validation) as the
  baseline. Repeat the wheel, signal, and file-lock checks if the deployment
  uses a different Python version, architecture, or storage setup.
- **Ownership and event retention in the deployment.** Check the target
  ownership backend and file paths for two observations from the independent
  review. A runner that loses its lease may still attempt terminal health
  publication, and a process that fails to acquire ownership may still emit a
  terminal event. Assess whether either path shares a health file or rotating
  event log with a live owner in the intended topology.
