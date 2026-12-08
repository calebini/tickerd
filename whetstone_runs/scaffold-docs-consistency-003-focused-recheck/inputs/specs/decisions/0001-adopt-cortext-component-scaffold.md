# 0001 Adopt Cortext Component Documentation

Accepted on 2026-12-08 for the documentation scope requested by the maintainer.

## Context

Tickerd already separates runtime promises, capability descriptors, operational
guidance, and executable tests. The Cortext Python component scaffold adds a
common design entry point, repository guidance, and work-tracking conventions.

## Decision

Adopt those documentation conventions using the committed
[Cortext component profile](https://github.com/calebini/cortext-repo-templates/tree/e90533340e07efa6d15713e7cd63eb2d72eb1a72/profiles/component)
and [shared base](https://github.com/calebini/cortext-repo-templates/tree/e90533340e07efa6d15713e7cd63eb2d72eb1a72/base)
as references. Tickerd keeps its existing package and test layout, and the
[HLD](../HLD.md) links the established runtime and compatibility authorities.

## Consequences

Contributors can find design, tests, audit evidence, and delivery status through
the README. The [implementation plan](../../docs/implementation-plan.md) records
adoption and release evidence. The pinned component profile and shared base
identify the source conventions for this manual adoption. Template generation
manifests record repositories created by the scaffold generator.
