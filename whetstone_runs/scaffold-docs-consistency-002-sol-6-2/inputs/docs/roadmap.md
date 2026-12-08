# Tickerd Roadmap

These are deployment follow-ups recorded for v0.3.0. Use the
[implementation plan](implementation-plan.md) to track any item selected for work.

- **Clean Linux validation.** Build and install the wheel from the v0.3.0 source
  revision in a fresh environment. Check the declared minimum Python 3.11 and
  the target deployment version. Exercise real signal handling, file locks, and
  file-backed health and event sinks. Record the checked revision, environment,
  and results in the implementation plan.
- **Ownership and event retention in the deployment.** Check the target
  ownership backend and file paths for two observations from the independent
  review. A runner that loses its lease may still attempt terminal health
  publication, and a process that fails to acquire ownership may still emit a
  terminal event. Assess whether either path shares a health file or rotating
  event log with a live owner in the intended topology.
