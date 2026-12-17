# Task service

Status: Implemented

Terms in this spec follow `GLOSSARY.md`. Decisions recorded in `docs/adr/` apply:

- 0001: services share a common package in one repository
- 0002: one PostgreSQL server, one database per service
- 0003: deleted is a task status

## Problem Statement

I want to keep track of my tasks and the steps inside each one, but there is no backend to store or manage them. I am building that backend from scratch, one service at a time, so I need a first service that is complete enough to run and try out, and a repository layout that later services can join without rework.

## Solution

A task service with a JSON API for creating, listing, viewing, editing and deleting tasks together with their checklist items, backed by PostgreSQL.

One Docker Compose command starts everything, and the API can also run directly on the developer's machine. The endpoints can be tried from Postman. A seed script fills the database with 500 realistic tasks, and a separate command runs the automated tests.

## User Stories

### Creating tasks

1. As an API client, I want to create a task with a name and a description, so that the work is recorded.
2. As an API client, I want a new task to start as `new` when I send no status, so that I don't have to state the usual case.
3. As an API client, I want to create a task as `in_progress` or `done`, so that I can record work that has already started or finished.
4. As an API client, I want creating a task as `deleted` to be rejected, so that no task is deleted from the moment it exists.
5. As an API client, I want to create a task with its checklist items in one request, so that the whole task is saved together.
6. As an API client, I want to create a task without checklist items, so that simple tasks stay simple.
7. As an API client, I want checklist items to start unchecked unless I say otherwise, so that the usual case needs no extra input.
8. As an API client, I want every item checked when I create a task as `done`, so that a done task is always consistent.
9. As an API client, I want the created task returned with its ID, timestamps and checklist items, so that I can use it without a second request.

### Validation

10. As an API client, I want leading and trailing spaces removed from names and descriptions, so that stored text is clean.
11. As an API client, I want a missing or blank name or description to be rejected, so that every task is understandable.
12. As an API client, I want text that is too long to be rejected with a clear message, so that nothing is silently cut off.
13. As an API client, I want an unknown status to be rejected, so that tasks only hold valid statuses.
14. As an API client, I want more than 20 checklist items on a task to be rejected, so that checklists stay a reasonable size.
15. As an API client, I want validation errors to name each invalid field, so that I can show the problem in the right place.

### Viewing tasks

16. As an API client, I want to list tasks newest first, so that recent work is easy to find.
17. As an API client, I want deleted tasks left out of the list by default, so that I only see relevant work.
18. As an API client, I want to filter the list by one status, so that I can fill each dashboard column.
19. As an API client, I want to list deleted tasks by asking for `status=deleted`, so that I can find one to restore.
20. As an API client, I want to choose the page and page size, so that I can move through many tasks.
21. As an API client, I want up to 200 tasks when I send no paging parameters, so that the simplest request is useful.
22. As an API client, I want the total number of matching tasks, so that I can show how many pages there are.
23. As an API client, I want the list to leave out checklist items, so that it stays fast.
24. As an API client, I want to fetch one task with all its checklist items, so that I can show its details.
25. As an API client, I want to fetch a deleted task by its ID, so that I can inspect it before restoring it.
26. As an API client, I want a clear "not found" error for an unknown task, so that I can tell it apart from other failures.

### Editing tasks

27. As an API client, I want to edit all of a task's fields in one request, so that an edit form can be saved at once.
28. As an API client, I want to add, rename, check, uncheck and remove checklist items while editing a task, so that the checklist reflects the real steps.
29. As an API client, I want the checklist left alone when I don't send one, so that I can edit a task without resending its items.
30. As an API client, I want an item ID that belongs to another task to be rejected, so that I can't change the wrong task.
31. As an API client, I want editing a done or deleted task to be rejected, so that a locked task can't change by accident.
32. As an API client, I want a task's update time to change whenever the task or its checklist is edited, so that I can see when it last changed.

### Changing status

33. As an API client, I want to change only a task's status, so that moving a card on the dashboard needs one small request.
34. As an API client, I want to move a task between any two statuses, so that mistakes are easy to correct.
35. As an API client, I want every checklist item checked when a task becomes done, so that I don't have to check them one by one.
36. As an API client, I want checking every item to leave the task's status alone, so that I decide when a task is done.
37. As an API client, I want to reopen a done task and find its items still checked, so that nothing changes unexpectedly.

### Deleting and restoring tasks

38. As an API client, I want to delete a task without losing its record, so that I can restore it later.
39. As an API client, I want a deleted task's checklist items left as they were, so that a restored task keeps its progress.
40. As an API client, I want deleting an already deleted task to succeed without changing anything, so that repeating the request is safe.
41. As an API client, I want to restore a deleted task by changing its status, so that I don't need a separate restore feature.

### Running and developing

42. As a developer, I want one Compose command to start the database, apply migrations and start the API, so that setup is quick.
43. As a developer, I want to run the API on my machine against the Compose database, so that I can change code and see results quickly.
44. As a developer, I want my data kept when containers restart, so that I don't lose what I created.
45. As a developer, I want to import the API description into Postman, so that I don't have to build each request by hand.
46. As a developer, I want health endpoints, so that Docker and I can tell whether the service is ready.
47. As a developer, I want to load 500 realistic tasks, so that I can try the API with believable data.
48. As a developer, I want every seed run to leave exactly 500 tasks, so that I can always return to a known state.
49. As a developer, I want one command that runs every test in the project and another for a single service, so that I can check my work at the right scope.
50. As a developer, I want shared base classes and constants in one package, so that the next service follows the same conventions.

## Implementation Decisions

### Repository layout

- The repository is one uv workspace with a single lock file. It contains a top-level `common` package and `services/task-service`.
- The Compose file is at the repository root. The service's Dockerfile is inside the service directory and builds from the repository root, because it needs `common` and the lock file.
- `common` holds only what several services will share: the base entity, the base response schema, the pagination constant and page schema, and the error types with their handlers. Anything specific to tasks stays in the service.
- The service has three layers. Routers validate and delegate, services own business rules and transactions, and repositories own queries.

### Technology

- Python 3.14, FastAPI, Uvicorn, Pydantic, async SQLAlchemy, Alembic, PostgreSQL 18, and uv for dependencies.

### Data model

- The base entity has `id`, `name`, `inserted_on` and `updated_on`. Task and Checklist item both inherit from it.
- `id` is an auto-incrementing `bigint`.
- `name` is required, at most 255 characters, and does not have to be unique.
- `inserted_on` and `updated_on` are timezone-aware and set by the server, never by the client.
- `tasks` adds:
  - `description`: required, at most 1000 characters
  - `status`: required, default `new`
- `checklist_items` adds:
  - `task_id`: required foreign key to `tasks`, indexed
  - `is_checked`: required, default false
- `status` is stored as text holding the lowercase API value. A database check constraint limits it to `new`, `in_progress`, `done` and `deleted`.
- The tasks table has an index that supports filtering by status and sorting newest first.
- The database schema is created and changed only through Alembic migrations.

### API contract

| Method and path | Purpose | Success |
|---|---|---|
| `POST /tasks` | Create a task, optionally with checklist items | `201` with the full task |
| `GET /tasks` | List tasks without checklist items | `200` with a page |
| `GET /tasks/{id}` | Get one task with its checklist items | `200` with the full task |
| `PUT /tasks/{id}` | Edit all fields of a task | `200` with the full task |
| `PATCH /tasks/{id}/status` | Change only the status | `200` with the full task |
| `DELETE /tasks/{id}` | Set the status to `deleted` | `204` with no body |

- JSON field names match the column names.
- A full task has `id`, `name`, `description`, `status`, `inserted_on`, `updated_on` and `checklist_items`.
- A checklist item has `id`, `name`, `is_checked`, `inserted_on` and `updated_on`.
- Checklist items are returned in the order they were added, which is by ascending `id`.
- There are no separate endpoints for checklist items.

### Validation

- Text is trimmed before any other check. Blank values are then rejected, and the length limits apply to the trimmed text.
- A task has at most 20 checklist items after any create or edit.
- `checklist_items` may be left out or empty, but not `null`.

### Creating a task

- `name` and `description` are required. `status` is optional and accepts `new`, `in_progress` or `done`.
- Each checklist item needs a `name`. `is_checked` is optional and defaults to false.
- Creating a task as `done` stores every item as checked, whatever was sent.

### Listing tasks

- `status` is optional and takes one value. Without it, the list contains every task except deleted ones.
- `page` starts at 0 and defaults to 0.
- `size` is from 1 to 200 and defaults to 200. A single shared constant in `common` sets both the default and the maximum.
- Tasks are sorted by `inserted_on`, newest first, with `id` descending to break ties.
- The response has `items`, `total`, `page` and `size`. `total` counts every task matching the filter. A page past the end has empty `items`.
- The list never loads checklist items. Fetching one task loads its items with a fixed number of queries, however many items there are.

### Editing a task

- `PUT` requires `name`, `description` and `status`. Any of the four statuses is accepted.
- `PUT` on a locked task returns `409` and changes nothing. This applies even if the request would also reopen the task or contains no real change. The task must first be moved to `new` or `in_progress` with `PATCH`.
- If `checklist_items` is left out, the checklist is not changed. If it is sent, it is the complete new checklist:
  - an item with an `id` updates that existing item
  - an item without an `id` is added
  - an existing item missing from the list is permanently removed
  - an empty list removes every item
- `is_checked` defaults to false for an added item. If it is left out for an existing item, the item keeps its current value.
- An `id` that does not belong to this task, or that appears twice, returns `422` and changes nothing.
- Setting the status to `done` checks every item after the checklist changes are applied.
- The whole edit succeeds or fails together.

### Changing status

- `PATCH` accepts only `status` and works from any status to any other, including on locked tasks.
- Moving to `done` checks every item. Moving to any other status leaves the items as they are.
- Checking every item never changes the task's status.

### Deleting a task

- `DELETE` sets the status to `deleted` and keeps the task and its checklist items.
- Deleting an already deleted task returns `204` and does not change `updated_on`.

### Update times

- A task's `updated_on` changes on every successful `PUT` and `PATCH`, including when only the checklist changed, and when `DELETE` changes the status.
- A checklist item's `updated_on` changes only when that item changes.

### Concurrent edits

- If two clients edit the same task, the last save wins. There is no version check.
- Writes to one task are applied one after another, so the locking and done rules hold even when requests arrive together. For example, an edit can't slip into a task that has just become done.

### Errors

- Every error uses the RFC 9457 problem format: `type`, `title`, `status` and `detail`. Validation errors also list each invalid field with a message.
- `404` is for an unknown task, `409` for editing a locked task, and `422` for invalid input.
- Unexpected failures return `500` without internal details, and the details are logged.

### Health

- `GET /health/live` returns `200` while the process is running.
- `GET /health/ready` returns `200` when the database answers, otherwise `503`.

### Docker and configuration

- Compose runs three things in order: PostgreSQL, a one-off migration job, then the API. Each waits for the previous one to be ready or finished.
- PostgreSQL uses the official `postgres:18-alpine` image in a container named `taskwell_v2`, on host port 5432, with a named volume for its data.
- First startup creates the `task_db` database and a database user that owns it. The service connects as that user, not as the server administrator.
- Each later service adds its own database and user to the same server, and no service's user can connect to another service's database.
- The API is on host port 8000. Its container has no fixed name.
- The API image runs as a non-root user and contains no tests or development dependencies. Compose does not run tests.
- Settings come from environment variables. An example environment file is committed, and real passwords are not.
- The API can also run outside Docker with uv and Uvicorn, using the PostgreSQL container.

### Seed data

- `tools/feed_tasks.sql` is run by hand and never runs automatically.
- Each run first removes all tasks and checklist items and restarts their IDs from 1, then creates exactly 500 tasks. It runs in one transaction, so a failure leaves the previous data in place.
- Each task has a random 5 to 10 checklist items.
- Tasks read as if real people wrote them, mixing work and personal topics. They are built from about 50 handwritten kinds of task, each with its own description and matching checklist steps, and about 10 realistic variations.
- All 500 names are unique. No name or description contains a counter or placeholder text such as "Task 1".
- All four statuses appear. Creation dates are spread over the last six months, and no update time is earlier than its creation time or in the future.
- The data follows the same rules as the API: every item on a done task is checked, and new tasks have mostly unchecked items.

### Documentation

- A short README covers starting with Docker, running locally, running the migrations, loading the seed data, running the tests, and importing the API description into Postman from `/openapi.json`.

## Testing Decisions

- **What makes a good test:** it sends a request and checks what a client can observe, which is the status code, the response body and what later requests return. It does not check internal calls, class structure or SQL text, so the code can be reorganised without rewriting tests.
- **One seam:** tests go through the HTTP API, with the app running in-process against a real PostgreSQL. Routers, services, repositories, models and `common` are all covered through it. There are no tests with a mocked service, repository or session.
- **Database:** the test run starts its own temporary PostgreSQL container and builds the schema with the Alembic migrations. It never connects to the developer's `task_db`. Docker must be running on the machine.
- **Isolation:** each test creates the data it needs and does not depend on test order.
- **What to cover:**
  - each endpoint's success case and its `404`, `409` and `422` cases
  - trimming, blank values and length limits at their exact boundaries
  - 20 checklist items accepted and 21 rejected, on create and on edit
  - the checklist rules for `PUT`: add, change, remove, leave out, empty list, duplicate `id`, and an `id` from another task
  - a rejected edit leaves the task and its checklist unchanged
  - `done` checks every item through `POST`, `PUT` and `PATCH`
  - `PUT` is rejected on done and deleted tasks, and works again after they are reopened
  - deleting, deleting again, and restoring
  - the list's default filter, each status filter, sorting, paging, totals and absence of checklist items
  - when `updated_on` changes and when it does not
  - both health endpoints, including readiness when the database is unavailable
- **Two checks outside the API**, using the same temporary database:
  - the migrations match the models
  - running the seed script twice leaves exactly 500 tasks that follow the seed rules above
- **Commands:** `uv run pytest` from the root runs every test in the project. `uv run --package task-service pytest services/task-service` runs one service's tests.
- **Prior art:** none, because the repository has no code yet. These tests set the pattern for later services.

## Out of Scope

- CI/CD pipelines
- The API gateway, which will have its own spec under `services/apigateway`
- Any service other than the task service
- Authentication, users and task ownership: anyone who can reach the API can see and change every task
- The frontend, including showing `new` as "To do" and `name` as "Title"
- Separate endpoints for checklist items, and reordering them
- Text search, other filters and other sort orders
- Permanently removing tasks
- Detecting conflicting edits
- Caching, messaging and notifications

## Further Notes

- All six tickets in `issues/` are implemented.
- Host port 5432 must be free before Compose starts. If another PostgreSQL is using it, the developer stops it first.
- The API in Docker and the API run locally both use port 8000, so only one can run at a time.
- The seed script deletes everything in `task_db`, including tasks created by hand. The README must say so.
- PostgreSQL runs its first-startup scripts only on an empty volume. When a second service is added, its database must be created by hand or the volume recreated.
- These details were not discussed and were chosen while writing the spec:
  - restarting IDs from 1 on each seed run
  - keeping an existing item's `is_checked` value when `PUT` leaves it out
  - returning the full task from `PUT` and `PATCH`
  - accepting `deleted` as a status in `PUT`, with the same effect as `DELETE` once the edit is saved
