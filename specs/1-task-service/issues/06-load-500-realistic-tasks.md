# 06: Load 500 realistic tasks

**What to build:** A developer runs one script by hand and the database holds exactly 500 believable tasks with checklists, whatever was there before. They can run it again at any time to return to a known state.

Spec: `specs/1-task-service/spec.md`, user stories 47-48, and sections "Seed data", "Testing Decisions" and "Further Notes".

**Blocked by:** 02 (Create a task and view it)

**Status:** ready-for-agent

Running the script

- [ ] `tools/feed_tasks.sql` is run by hand and never runs automatically
- [ ] Each run removes all tasks and checklist items, restarts their IDs from 1, and creates exactly 500 tasks
- [ ] It runs in one transaction, so a failure leaves the previous data in place

The data

- [ ] Each task has a random 5 to 10 checklist items
- [ ] Tasks read as if real people wrote them, mixing work and personal topics, built from about 50 handwritten kinds of task with about 10 realistic variations each
- [ ] Each kind of task has its own description and matching checklist steps
- [ ] All 500 names are unique, and no name or description contains a counter or placeholder text such as "Task 1"
- [ ] All four statuses appear
- [ ] Creation dates are spread over the last six months, and no update time is earlier than its creation time or in the future
- [ ] Every item on a done task is checked, and new tasks have mostly unchecked items

Tests and documentation

- [ ] A test using the temporary database runs the script twice and checks that exactly 500 tasks remain and that they follow the rules above that can be checked automatically
- [ ] The README explains how to load the seed data and warns that the script deletes everything in `task_db`, including tasks created by hand
