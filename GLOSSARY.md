# Task Management

Tracking units of work and the steps that make them up.

## Language

**Task**:
A unit of work with a name, a description and a **Status**. A task has zero or more **Checklist item**s.
_Avoid_: to-do, ticket

**Checklist item**:
A single named step that belongs to exactly one **Task** and is either checked or unchecked. It starts unchecked.
_Avoid_: subtask, step

**Status**:
Where a **Task** is in its lifecycle: exactly one of `new`, `in_progress`, `done` or `deleted`. A task starts as `new` unless another status is chosen, and can move from any status to any other.
_Avoid_: state, condition

**Done task**:
A **Task** whose **Status** is `done`. Marking a task as done checks all of its **Checklist item**s; checking every item does not by itself make a task done. A done task is a **Locked task**.
_Avoid_: completed task, finished task

**Deleted task**:
A **Task** whose **Status** is `deleted`. Its record is kept, its **Checklist item**s stay as they were, and it can be restored by moving it to another status. A deleted task is a **Locked task**.
_Avoid_: cancelled task, archived task, removed task

**Locked task**:
A **Done task** or **Deleted task**. Only its **Status** can change; everything else, including its **Checklist item**s, can be edited only after it moves to `new` or `in_progress`.
_Avoid_: closed task, read-only task
