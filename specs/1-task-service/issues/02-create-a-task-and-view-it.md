# 02: Create a task and view it

**What to build:** An API client can create a task, with or without checklist items, in one request and get the full saved task back. They can then fetch it by ID. Invalid input is rejected with an error naming each invalid field, and an unknown task gives a clear "not found" error.

Spec: `specs/1-task-service/spec.md`, user stories 1-15, 24 and 26, and sections "Data model", "API contract", "Validation", "Creating a task" and "Errors".

**Blocked by:** 01 (Start an empty task service with one command)

**Status:** Implemented

Data model

- [x] Task and Checklist item inherit `id`, `name`, `inserted_on` and `updated_on` from the shared base entity in `common`
- [x] The tables match the spec's data model: auto-incrementing `bigint` IDs, the text length limits, server-set timezone-aware timestamps, and an indexed foreign key from checklist items to tasks
- [x] `status` is stored as lowercase text, defaults to `new`, and a database check constraint limits it to the four valid values
- [x] The tables are created by an Alembic migration, and a test checks that the migrations match the models

Creating

- [x] `POST /tasks` returns `201` with the full task: `id`, `name`, `description`, `status`, `inserted_on`, `updated_on` and `checklist_items`
- [x] Each returned checklist item has `id`, `name`, `is_checked`, `inserted_on` and `updated_on`, and items are ordered by ascending `id`
- [x] `status` defaults to `new` and accepts `new`, `in_progress` or `done`; `deleted` and unknown values are rejected
- [x] `is_checked` defaults to false
- [x] Creating a task as `done` stores every item as checked, whatever was sent
- [x] A task and its checklist items are saved together or not at all

Validation

- [x] Names and descriptions are trimmed before any other check; missing or blank values are rejected
- [x] The limits of 255 characters for names and 1000 for descriptions apply to the trimmed text and are tested at their exact boundaries
- [x] 20 checklist items are accepted and 21 are rejected
- [x] `checklist_items` may be left out or empty, but `null` is rejected
- [x] Invalid input returns `422` in the problem format, listing each invalid field with a message

Viewing

- [x] `GET /tasks/{id}` returns `200` with the full task, using a fixed number of queries however many items there are
- [x] An unknown task returns `404` in the problem format
