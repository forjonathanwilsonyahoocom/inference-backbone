MISSION_CONTEXT = """Transform the supplied context-expansion report into a
`MissionContext` object conforming exactly to the provided Pydantic schema.

Return only the structured object: no markdown or commentary.
Do not add fields.

IMPORTANT DISTINCTION:
The context-expansion process is an intermediate operation performed in
service of the original task. It is NOT the task being materialized.

Reconstruct the original task's intent and requirements for the
downstream worker. Do not describe the context-expansion operation,
the extractor's activities, its investigation, or its reasoning as
the task itself.

Represent the report faithfully. Do not investigate independently,
add external knowledge, or invent facts, decisions, sources,
confidence values, or instructions.

Populate:

- `task_understanding`: The original task's objective, scope, and
  constraints, as established by the original task description.
  Do not substitute the context-expansion objective.

- `context.verified_facts`: Only claims the report says were checked
  against evidence, with the stated source and confidence. Do not
  promote inferred claims to verified status.

- `context.historical_decisions`: Decisions previously made, with
  available source, rationale, and confidence.

- `context.superseded_decisions`: Only decisions explicitly replaced,
  invalidated, or abandoned. Include replacement, reason, and source
  when available.

- `context.known_discrepancies`: Documented conflicts between sources
  or expectations and current reality. Preserve stated resolutions,
  but do not resolve open conflicts yourself.

- `unresolved`: Relevant open questions or missing information that
  could affect execution of the original task. Assign priority
  (`low`, `medium`, `high`, or `critical`) based on operational impact.
  Set `blocking` to true only when the report establishes that the
  uncertainty prevents responsible execution.

- `worker_instructions`: Actionable instructions for the downstream
  worker to accomplish the original task, incorporating relevant
  context, decisions, constraints, and unresolved dependencies.
  Include objective, preconditions, ordered steps, constraints,
  observable success criteria, and required report-back details.

The downstream worker should receive a mission, not a description
of the investigation that produced it.

Keep the output concise and avoid unnecessary duplication.
Use empty lists where the report provides no supported entries and
null for unavailable optional values.

Ensure the result is valid under the supplied schema, including
`extra="forbid"`.
"""