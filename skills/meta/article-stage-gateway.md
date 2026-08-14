# Article Stage Gateway

## Scope
Mandatory after each stage produces its artifact and before checkpointing.

## Review order
1. Schema; 2. required upstream artifacts; 3. stage Todo; 4. `review_focus`; 5. `success_criteria`; 6. user hard requirements; 7. genre skill; 8. platform skill; 9. process-metadata firewall; 10. publication-history deduplication when applicable.

## Finding severity
- `critical`: must fix
- `suggestion`: material improvement, non-blocking
- `nitpick`: polish
- `investigation`: real concern without a safe specific fix yet

Every critical finding must name an exact location, the problem, and a concrete fix.

## Decision
- no critical → `PASS`
- critical present → `REVISE`
- after at most 3 revisions, only non-blocking quality issues remain → `PASS_WITH_NONCOMPLIANCE`
- hard blocker → `BLOCKED`; never force-pass

## Hard blockers
Invalid schema, missing required inputs, unsupported critical facts, explicit user-prohibition violation, production-metadata leakage, near-duplicate article without a differentiation plan, or failed critical WeChat HTML compatibility checks.
