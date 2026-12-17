# One PostgreSQL server, one database per service

All services use a single PostgreSQL container, `taskwell_v2`, and each service owns its own database inside it, starting with `task_db` for task-service. This keeps each service's data separate without running a database server per service. The cost is a shared point of failure: if the server is down or overloaded, every service is affected. Because services have separate databases, one service cannot join to or hold foreign keys into another's tables.

## Considered Options

- **One PostgreSQL container per service**: full isolation of failures and versions, but more containers to run and configure.
- **One database shared by all services**: allows joins across services, but ties their schemas together.
