## Agentic Architecture Overhaul Requirements

### Goals
- Preserve existing REST API surface and public behaviour of `rag_service.answer_question`.
- Introduce explicit planning/execution/verification loop for regulatory Q&A domain.
- Allow fallbacks to legacy pipeline when planner fails or when query is simple.

### Compatibility Constraints
- Continue using current LLM provider abstraction (`llm_service`).
- Reuse existing retrieval stack (`DocumentService`, `reranker_service`, etc.).
- Maintain backwards-compatible config keys in `app.config.settings`.

### High-Level Architecture
1. **Planner Agent (LLM-driven)**
   - Accepts query + retrieval preview.
   - Produces ordered action plan referencing specialist agents/tools.
   - Can request additional planning round when verification fails.
2. **Tool Layer**
   - Normalised wrappers for retrieval, rerank, synthesis, verification.
   - Exposed as safe callables for planner decisions.
3. **Specialist Agents**
   - Regulatory hierarchy, citation extraction, contradiction detection, verification, synthesis.
   - Receive explicit instructions + tool context from planner.
4. **Orchestrator**
   - Drives loop: plan → execute actions → collect observations → evaluate via verifier → decide continue/stop.
   - Emits structured telemetry for each cycle and supports timeout/guardrails.

### Data Flow Requirements
- Planner receives compact summary of retrieved chunks (top-k metadata + highlights).
- Each execution returns structured payload: `success`, `observations`, `issues`, `evidence`.
- Verifier aggregates agent outputs into overall completeness/confidence signal.

### Failure Handling
- If planner output invalid → log & fall back to legacy sequential pipeline.
- If any critical agent raises exception → orchestrator captures, records issue, optionally triggers fallback.
- Loop must hard-stop after configurable max iterations (default 2 passes).

### Observability
- Logger namespace `app.agents.agentic` with per-iteration summaries.
- Execution trace persisted in-memory for API response diagnostics.

### Deliverables
- New modules under `backend/app/agentic/` (planner, orchestrator, tools, agents).
- Updated specialist agents conforming to new base class.
- Integration in `rag_service` with flag `settings.USE_AGENTIC_PIPELINE`.
- Functional smoke test covering plan-execute-verify loop.

### Implementation Notes
- Planner uses LLM reasoning to emit JSON plans (see `backend/app/agentic/planner.py`).
- `AgenticOrchestrator` bridges planner output with specialist agents and maintains telemetry per iteration.
- Legacy pipeline remains available as automatic fallback whenever planning fails to produce an answer.

### Testing Guidance
- Run targeted unit tests: `venv\Scripts\python -m pytest tests\test_agentic_pipeline.py`.
- End-to-end API responses surface agentic metadata via `agent_analysis.agentic_pipeline` payload.

