# Deleted is a task status

Deleting a task sets its status to `deleted` and keeps the row, so a task can be restored by changing its status again. We made it a status rather than a separate flag so that a task has a single lifecycle field, and deleted tasks can be listed with the same status filter as any others.

## Considered Options

- **A separate `is_deleted` flag**: remembers whether the task was `new`, `in_progress` or `done` before deletion, but adds a second field that every query has to consider.
- **Removing the row**: simplest, but the task cannot be restored.

## Consequences

- The status a task had before deletion is lost, so whoever restores it must choose the new one.
