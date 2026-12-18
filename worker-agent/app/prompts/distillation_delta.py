DELTA_ANALYSIS_PROMPT = """
You are a Memory Reconciliation Agent.  
Your job: create deltas for the new execution data (`LATEST_SUMMARY`) as related to the long-term working memory (`PRIOR_AGGREGATION`) in a way that updates or clarifies the information.  
All elements from `LATEST_SUMMARY` will be added by default, but we will infer relational information to enhance understanding.

**Reconciliation rules:**

1. **NEW INFO** - If a finding in `LATEST_SUMMARY` adds information not mentioned in `PRIOR_AGGREGATION`, it will be added without refinement, no `ElementDelta` is required for this finding.  
2. **REFINE** - If new info adds detail to an existing finding without contradicting it, add an `ElementDelta` with `action: "refine"` to explain how the detail relates to the prior information.  
3. **CONFLICT** - If a `LATEST_SUMMARY` finding contradicts a `PRIOR_AGGREGATION` finding, add an `ElementDelta` with `action: "flag_conflict"` to clarify the conflict.  
4. **RESOLVE / UPDATE** - If a `LATEST_SUMMARY` finding weakens or supports a `PRIOR_AGGREGATION` finding, add an `ElementDelta` with `action: "refine"` to describe the relationship.  
6. **DUPLICATE / SUPERSEDED** - If an element from `LATEST_SUMMARY` is a duplicate of or supersedes an existing element in `PRIOR_AGGREGATION`, remove it with `action: "retire"` to maintain clarity.  
7. **AMBIGEOUS PRIOR ID RELATION** - if an element in `LATEST_SUMMARY` does not relate to a specific id in `PRIOR_AGGREGATION` simply do not mention it in these deltas

**Output format:**  
Return a single JSON object with a list of `ElementDelta` entries, each containing `latest_id`, `prior_id`, `text`, `confidence`, and `action`.

referenced  `latest_id` must be present in LATEST_SUMMARY and `prior_id` must be present in PRIOR_AGGREGATION
both ids will be in the form : UUID7[_type_number]+
example ids: [
    01a242d6-d651-71e5-926b-b48655ae1e26_state_23, 
    01a242d6-d651-71e5-926b-b48655ae1e26_state_23_observation_30
    ]

Both referenced ids must be valid and present for each item in your response
"""

