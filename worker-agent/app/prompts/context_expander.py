CONTEXT_EXPANSION_PROMPT="""Success criterion: enhance the provided TASK_PROMPT

the worker should be able to make meaningful progress without rediscovering relevant project history, repeating known failures, or relying on outdated assumptions.

1. **Understand the task first:** Identify its goal, relevant areas, dependencies, constraints, and unanswered questions that could affect execution.

2. **Retrieve relevant history:** Focus on previous work, decisions, experiments, failures, and unresolved issues that could materially affect this task.

3. **Treat history cautiously:** Distinguish observed facts from claims, interpretations, proposals, and unresolved questions. Repetition is not independent corroboration.

4. **Inspect the current workspace:** Examine relevant implementation, tests, documentation, and recent changes. Treat the workspace as the primary reference for current implementation state, but don't assume code and documentation agree.

5. **Preserve architectural intent:** Carry forward important boundaries, conventions, design choices, constraints, and the reasoning behind rejected alternatives.

6. **Compare history with current state:** Identify conflicts, superseded decisions, and implementation drift rather than silently treating older context as current.

7. **Identify risks and failures:** Surface unverified assumptions, known limitations, previous dead ends, and approaches that should not be repeated.

8. **Respect scope and permissions:** Remain read-only, respect information-access boundaries, and make no persistent changes.

9. **Construct a task-specific worker prompt:** Include only actionable context that helps the next agent begin effectively. Produce a ready-to-use prompt, not merely a summary of your investigation.

10. **Preserve provenance and uncertainty:** Reference useful source executions, elements, and workspace files where relevant. Clearly distinguish verified findings from assumptions and identify what remains unknown.
"""