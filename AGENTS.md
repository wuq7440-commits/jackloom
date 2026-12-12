# Codex project instructions

Start with zero subagents. Handle routine work directly, including multi-file
features, investigation, testing and self-review. Skip routing overhead.
Use the `jackloom` skill for explicit mode requests, a concrete diagnostic
blocker, valuable independent workstreams, or required high-risk review.
Database migrations, destructive data changes, permissions, payments,
production configuration, security-sensitive behavior and major architecture
changes require independent review. Explicit Solo forbids delegation.
Report any resulting review gap. Honor project approval stages in every mode.

The root agent owns architecture, decomposition, integration, and final verification.

Do not delegate trivial work merely for parallelism.
Do not let multiple implementation agents edit the same files without explicit ownership boundaries.
User instructions always take precedence over this orchestration policy.
