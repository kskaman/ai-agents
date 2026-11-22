# Task Operator backlog

## Chapter 5 - The Agent Loop

- [x] Tools: `calculate`, `get_weather` (stub), `count_characters`
- [x] `execute_tool` dispatcher that returns errors as strings
- [x] `react_loop` with Thought / Action / Observation output and `max_iterations`
- [x] Unit tests with a fake client (`tests/unit/agent/test_react_loop.py`)
- [x] Split into `agent/`, `brain/`, `tools/`, `config/` packages
- [x] Chat CLI with memory between turns (`python -m task_operator`)
- [ ] Live run: watch a multi-tool task end to end
- [ ] Stream answers word by word in the chat
- [x] Architecture + chat-turn diagrams in `docs/` (kept current via `update-diagrams`)
- [ ] Exercise: add a `read_file(path)` tool, limited to the project folder
- [ ] Boundary test: question that needs no tool
- [ ] Boundary test: ambiguous task
- [ ] Boundary test: `max_iterations=2` on a multi-step task
- [ ] Boundary test: broken calculator (always raises); see how the model recovers

## Chapter 6 - Structured Outputs and Contracts

- [x] Pydantic args models per tool (`CalculateArgs`, `WeatherArgs`, `CountArgs`);
      each `SCHEMA` is generated from its model
- [x] Validation before execution in `execute_tool` (bad args never reach the function)
- [x] `contracts/`: `AgentResult` (answer + confidence), `build_submit_tool()` with `$defs` inlined
- [x] Loop returns a validated model; ends only on a valid `submit_result`
- [x] Invalid submit -> `is_error` feedback; plain text -> redirect; no result -> `NoValidResultError`
- [x] Chat prints the answer plus confidence and tools used
- [x] Typed tool results (`CalculationResult`, `CityWeather`, `CharacterCount`); `execute_tool`
      returns a `ToolRun`, the loop returns an `AgentRun` (tools used + data come from the shell)
- [ ] Native structured outputs: `output_config.format` for the final answer, `strict: true`
      tools (strip unsupported constraints; keep Pydantic as the final check)
- [ ] Plan / review contracts (`AnalysisPlan`, `QualityCheck`): deferred to Chapter 8
- [ ] Live run: watch a validation error get fixed by the model
- [ ] Exercise: add a `haiku` field to `AgentResult`; see the model fill it
- [ ] Exercise: `CodeReviewResult` contract passed as `output_model`
- [ ] Exercise: measure Ch 5 vs Ch 6 over 10 runs (valid outputs, retries, cost)
