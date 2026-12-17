# 05: Edit a task and its checklist

**What to build:** An API client can save a whole edit form in one request: the task's name, description and status, plus adding, renaming, checking, unchecking and removing checklist items. The edit either succeeds completely or changes nothing. Locked tasks cannot be edited until they are reopened.

Spec: `specs/1-task-service/spec.md`, user stories 10-15 and 27-32, and sections "Validation", "Editing a task", "Update times" and "Concurrent edits".

**Blocked by:** 03 (Change a task's status, delete it and restore it)

**Status:** Implemented

Editing fields

- [x] `PUT /tasks/{id}` requires `name`, `description` and `status`, and returns `200` with the full task
- [x] Any of the four statuses is accepted; `deleted` has the same effect as `DELETE` once the edit is saved
- [x] Text follows the same trimming, blank and length rules as creating a task
- [x] An unknown task returns `404`

Editing the checklist

- [x] If `checklist_items` is left out, the checklist is not changed; `null` is rejected with `422`
- [x] If it is sent, it is the complete new checklist: items with an `id` are updated, items without one are added, existing items missing from the list are permanently removed, and an empty list removes every item
- [x] `is_checked` defaults to false for an added item; if it is left out for an existing item, the item keeps its current value
- [x] An `id` that does not belong to this task, or that appears twice, returns `422`
- [x] 20 checklist items are accepted and 21 are rejected
- [x] Setting the status to `done` checks every item after the checklist changes are applied
- [x] Checking every item does not change the task's status
- [x] Any rejected edit leaves the task and its checklist unchanged

Locked tasks

- [x] `PUT` on a done or deleted task returns `409` and changes nothing, even if the request would reopen the task or contains no real change
- [x] `PUT` works again after the task is moved to `new` or `in_progress` with `PATCH`

Update times and concurrency

- [x] The task's `updated_on` changes on every successful `PUT`, including when only the checklist changed
- [x] A checklist item's `updated_on` changes only when that item changes
- [x] Writes to one task are applied one after another, so an edit cannot slip into a task that has just become done; otherwise the last save wins, with no version check
