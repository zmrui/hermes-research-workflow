---
name: paper-task-state-migration
description: Use when migrating legacy paper-summary task state.
version: 1.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [research, migration, state]
    related_skills: [paper-summary]
---

# Paper-summary state migration routing

## When to Use

Use when an existing paper-summary task must move from legacy shared state to a
stable task-local root, or when recovering a task after that migration.

Load `research/paper-summary`, then its
`references/task-state-migration.md` reference with skill_view before acting.
That class-level skill owns the authoritative migration and resume procedure;
this entry retains the existing migration trigger without duplicating its rules.

Apply the parent skill's standing ownership and authorization gates: execute and
verify an explicitly requested migration, keep processing paused until separately
authorized, and retain old state as backup. Do not resume corpus work during a
skill-library review or treat successful migration as publication in a reader.
