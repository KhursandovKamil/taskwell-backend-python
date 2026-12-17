# 03: Change a task's status, delete it and restore it

**What to build:** An API client can move a task between any two statuses with one small request, so a dashboard card can be dragged to another column. They can delete a task without losing its record, inspect it, and restore it by changing its status.

Spec: `specs/1-task-service/spec.md`, user stories 25 and 33-41, and sections "Changing status", "Deleting a task", "Update times" and "Concurrent edits". ADR 0003 applies.

**Blocked by:** 02 (Create a task and view it)

**Status:** ready-for-agent

Changing status

- [ ] `PATCH /tasks/{id}/status` accepts only `status` and returns `200` with the full task
- [ ] A task can move from any status to any other, including from `done` and `deleted`
- [ ] Moving to `done` checks every checklist item; moving to any other status leaves the items as they are
- [ ] A reopened done task still has its items checked
- [ ] An unknown status returns `422`, and an unknown task returns `404`

Deleting and restoring

- [ ] `DELETE /tasks/{id}` returns `204` with no body, sets the status to `deleted`, and leaves the checklist items as they were
- [ ] Deleting an already deleted task returns `204` and does not change `updated_on`
- [ ] Deleting an unknown task returns `404`
- [ ] A deleted task can still be fetched by its ID
- [ ] A deleted task can be restored with `PATCH`, and its checklist progress is intact

Update times and concurrency

- [ ] The task's `updated_on` changes on every successful `PATCH`, and when `DELETE` changes the status
- [ ] A checklist item's `updated_on` changes only when that item changes, so items that were already checked keep theirs when the task becomes done
- [ ] Writes to one task are applied one after another, in a way that the edit endpoint (ticket 05) can reuse
