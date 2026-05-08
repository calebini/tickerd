# Foreman Consumption Note

Foreman should consume `tickerd` as a separate Foreman-specific daemon process.

That process should:

- import the shared `tickerd` package
- provide Foreman adapter components
- use Foreman-prefixed env loading, such as `FOREMAN_TICK_INTERVAL_MS`
- publish Foreman health and events to Foreman-owned locations
- acquire Foreman-specific singleton ownership

Foreman should not run as a lane inside a Kinflow daemon or a global Cortext scheduler. Process ownership, config, health, and failure policy remain service-specific.
