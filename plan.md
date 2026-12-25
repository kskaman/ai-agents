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
- [x] Exercise: add a `read_file(path)` tool, limited to the project folder (done in Ch 7)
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

## Chapter 7 - Tools and Function Calling

- [x] `Tool` + `ToolRegistry`: one `register()` per tool in `tools/catalog.py`;
      schema, validation and dispatch come from it
- [x] Descriptions rewritten as prompts (returns / when / when not / limits / examples)
- [x] `SandboxConfig`: allowed folders (`TASK_OPERATOR_ALLOWED_DIRS`, default: current
      folder), resolve-then-compare path check, `.env` / `.env.*` / `.git` blocked
- [x] File tools: `read_file` (truncated + marked), `list_directory`, `count_lines`
- [x] `ToolError`: errors written for the model (missing file lists the folder)
- [x] A tool that returns no typed result is recorded as an error
- [x] Tags: `react_loop(..., tags=[...])` offers and runs only those tools
- [ ] Add `TASK_OPERATOR_ALLOWED_DIRS=` to `.env.example` (by hand: Claude can't edit it)
- [x] `shell_command` tool: read-only `git status` / `git log` / `git ls-files`, allowlisted
      flags, path checks, list-form `subprocess.run`, timeout, working dir. No `git diff` /
      `git grep`: they print file contents, which would get around the `.env` block
- [x] HTML docs for Ch 7 in `docs/`: new overview page (`index.html`, replaces the README)
      and updated diagrams
- [ ] Next: `web_search` tool - needs a real search API first (no fake results)
- [ ] Exercise: run the book's queries (list files + types, summarize the largest
      Python file, total lines of code)
- [ ] Exercise: point `TASK_OPERATOR_ALLOWED_DIRS` at a safe folder; check denied/allowed reads
- [ ] Exercise: replace a description with "Search for things." and compare tool choices
- [ ] Exercise: error recovery - ask for a file that doesn't exist and watch the model fix the path

## Guide - Build an AI agent from scratch (`docs/book/`)

- [x] Chapters 1-6: why, shell and core, loop, contracts, tools, pipelines (inspired by book Ch 3-8)
- [x] Diagrams: sources in `docs/diagrams/book-*.json`, exported to `docs/book/images/`
- [x] Chapter 7: saving work and resuming a pipeline (inspired by book Ch 9)
- [x] Chapter 8: memory across jobs, and shortening a long conversation (inspired by book Ch 10)
- [x] Chapter 9: one complete agent, a code reviewer whose quotes are checked (inspired by book Ch 11)
- [ ] Run `review_project.py` from Chapter 9 with the real model on a small folder (costs money)
- [x] Chapter 10: a second agent that checks the first, and scoring it (inspired by book Ch 12)
- [x] Chapter 11: several agents working at once (inspired by book Ch 13)
- [x] Chapter 12: letting an agent change things, and when it must ask first
- [x] Chapter 13: testing an agent whose answers vary (exact tests, recordings, an exam)
- [x] Chapter 14, the last: running unattended - retries, a monthly limit, a note every morning (inspired by book Ch 16-18)
- Rebuild the page from `docs/book/` after editing a chapter:
  `pandoc [0-9]*.md -f gfm -s --toc --toc-depth=1 --embed-resources --css style.css --metadata title="Build an AI agent from scratch" --metadata subtitle="A hands-on guide" --metadata lang=en -o book.html`

## Chapter 8 - Designing the Execution Model

- [ ] Not started in Task Operator: `Step` / `Pipeline`, a system prompt per step

## Chapter 9 - State Management

- [ ] Not started in Task Operator: needs the Ch 8 pipeline first, then saved step results and resume
- [ ] Save the chat `history` so a conversation can continue after `/exit`

## Chapter 10 - Memory That Works

- [ ] Not started in Task Operator: memory between chats (person-approved cards), shorten old tool results in the chat history

## Chapter 11 - First Agent End to End

- [ ] Not started in Task Operator: needs the Ch 8-10 pieces; the quote check and a spending limit are worth carrying over

## Chapter 12 - From One Agent to Many

- [ ] Not started in Task Operator: score a single agent first, then decide whether a second one earns its cost

## Chapter 13 - Orchestration Patterns

- [ ] Not started in Task Operator: only worth it once there are steps that can run side by side
