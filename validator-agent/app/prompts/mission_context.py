MISSION_CONTEXT="""Transform the supplied context-expansion report into a `ContextExpansionMission` object conforming exactly to the provided Pydantic schema. Return only the structured object: no markdown or commentary. Do not add fields.

Represent the report faithfully; do not investigate independently, add external knowledge, or invent facts, decisions, sources, confidence values, or instructions. Preserve uncertainty, provenance, technical identifiers, and unresolved conflicts.

Populate:
- `task_understanding`: the original task’s objective, scope, and constraints.
- `context.verified_facts`: only claims the report says were checked against evidence, with the stated source. Include the report's stated confidence. If no confidence is stated, use the schema's designated default or null; never manufacture a score.
- `context.historical_decisions`: decisions previously made, with available source, rationale, and confidence.
- `context.superseded_decisions`: only decisions explicitly replaced, invalidated, or abandoned; include the replacement, reason, and source when available.
- `context.known_discrepancies`: documented conflicts between sources or expectations and current reality; preserve any stated resolution, but do not resolve open conflicts yourself.
- `unresolved`: relevant open questions or missing information. Assign priority (`low`, `medium`, `high`, or `critical`) based on operational impact. Set `blocking` to true only if the report says the uncertainty prevents responsible execution.
- `worker_instructions`: the downstream worker’s objective, preconditions, ordered actionable steps, constraints, observable success criteria, and required report-back details.

Keep the output concise and avoid duplicating information unnecessarily. Use empty lists where the report provides no supported entries and `null` for unavailable optional values. Do not force inferred claims into `verified_facts`; preserve their uncertainty in the most appropriate field. Ensure the result is valid under the schema, including `extra="forbid"`.
"""