# Services share a common package in one repository

The backend grows one service at a time, starting with `services/task-service`. All services live in this repository and share base classes, constants and utilities through a top-level `common` package, so that conventions such as the base entity and pagination limits are defined once. The cost is coupling: a change to `common` affects every service that uses it.

## Considered Options

- **Each service fully self-contained**: services can change independently, but the same base classes and constants are copied into each one and drift apart.
