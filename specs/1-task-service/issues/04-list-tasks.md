# 04: List tasks with a status filter and paging

**What to build:** An API client can list tasks newest first, filter them by one status to fill a dashboard column, and move through pages knowing how many tasks match. Deleted tasks stay out of the list unless the client asks for them.

Spec: `specs/1-task-service/spec.md`, user stories 16-23, and sections "Listing tasks" and "Data model".

**Blocked by:** 03 (Change a task's status, delete it and restore it)

**Status:** Implemented

- [x] `GET /tasks` returns `200` with `items`, `total`, `page` and `size`
- [x] Tasks are sorted by `inserted_on`, newest first, with `id` descending to break ties
- [x] Without `status`, the list contains every task except deleted ones
- [x] `status` takes one value and works for all four statuses, including `deleted`; an unknown status returns `422`
- [x] `page` starts at 0 and defaults to 0; a negative page returns `422`
- [x] `size` accepts 1 to 200 and defaults to 200; 0 and 201 return `422`
- [x] One shared constant in `common` sets both the default and the maximum size, and the page schema is also in `common`
- [x] `total` counts every task matching the filter, not just those on the page
- [x] A page past the end returns empty `items` with the correct `total`
- [x] Listed tasks do not include checklist items, and the list never loads them
- [x] An Alembic migration adds an index that supports filtering by status and sorting newest first, and the migrations still match the models
