# What is Task Operator and how do I run it? {#task-operator}

Task Operator is a Python agent you chat with in the terminal. The model chooses the next step; **our code decides what is allowed to run**.

- The model can only ask for a tool. The code checks each request before running it.
- File tools stay inside the allowed folders and never open secrets.
- A turn ends only when the model submits an answer that fits the contract.

@answer scope="Chapters 5 to 7 of Building Agentic Systems"
@meta locale=en
@source catalog title="Tool catalog" path=task_operator/tools/catalog.py lines=20:116
@source registry title="Tool registry" path=task_operator/tools/registry.py lines=83:128
@source sandbox title="Sandbox" path=task_operator/tools/sandbox.py lines=71:96
@source shell title="Shell tool" path=task_operator/tools/shell.py lines=20:103
@source loop title="Agent loop" path=task_operator/agent/react_loop.py lines=57:164
@source config title="Settings" path=task_operator/config/config.py lines=16:23

## How do I set it up and start it? {#run}

```bash title="Install, test, chat"
pip install -r requirements.txt
pytest tests/unit -q
python -m task_operator
```

The tests are free and work offline. The chat needs `ANTHROPIC_API_KEY` in a `.env` file, and each message costs money.

Inside the chat, `/help` lists the commands, `/reset` clears the conversation and `/exit` leaves.

## What happens when the model asks for a tool? {#tool-call}

@workflow id=tool-check title="From request to result"
| ask | Model asks for tool | external |
| known | Tool offered? | security |
| valid | Arguments valid? | security |
| allowed | Sandbox allows it? | security |
| run | Run the tool | backend |
| error | Error to model | backend |
| ask > known | |
| known > valid | yes |
| valid > allowed | yes |
| allowed > run | yes | emphasis |
| known > error | no |
| valid > error | no |
| allowed > error | no |

@steps id=tool-check-steps
| step-known | Tool offered? | The registry refuses a tool this task was not given. | tool-check | known |
| step-valid | Arguments valid? | Pydantic checks the arguments before the function sees them. | tool-check | valid |
| step-allowed | Sandbox allows it? | File and shell tools check every path. Other tools skip this step. | tool-check | allowed |
| step-error | Error to model | The message says what went wrong and how to recover, so the model can try again. | tool-check | error |

The checks live in the registry [](source:registry) and the sandbox [](source:sandbox).

## Which tools does the agent have? {#tools}

| Tool | What it does |
| --- | --- |
| `calculate` | Works out plain arithmetic |
| `get_weather` | Returns demo weather for a few cities |
| `count_characters` | Counts the characters in a text |
| `read_file` | Reads a text file, up to 10,000 characters |
| `list_directory` | Lists one folder, up to 200 entries |
| `count_lines` | Counts the lines in a text file |
| `shell_command` | Runs `git status`, `git log` or `git ls-files` |

Each tool is registered once in the catalog [](source:catalog). To add one, write its function with its argument and result models, then add one `register()` call.

## What can the tools not touch? {#limits}

| Request | Result |
| --- | --- |
| A path outside the allowed folders | Refused {bad:Blocked} |
| `.env`, `.env.*` or `.git` | Refused, even inside an allowed folder {bad:Blocked} |
| Another shell command, or a flag not on the list | Refused before anything runs {bad:Blocked} |
| `git diff` or `git grep` | Refused, because they print file contents {bad:Blocked} |

The shell tool starts git directly, without a shell, so pipes and `&&` do nothing. It stops after 10 seconds [](source:shell).

## Which settings can I change? {#settings}

Set these in `.env`. They are checked once at startup [](source:config).

| Setting | Meaning |
| --- | --- |
| `ANTHROPIC_API_KEY` | Your API key. Required. |
| `TASK_OPERATOR_MAX_ITERATIONS` | Most steps in one turn. Default: 10. |
| `TASK_OPERATOR_ALLOWED_DIRS` | Folders the file tools may read, separated by `;` on Windows. Default: the current folder. |

@callout level=warning title="TASK_OPERATOR_VERBOSE has no effect"
| The setting is accepted, but `react_loop` always prints its steps unless the caller passes `verbose=False` [](source:loop). |

## Where does the code live? {#layout}

| Folder in `task_operator/` | What it does |
| --- | --- |
| `cli/` | The chat in the terminal |
| `agent/` | The loop: reason, act, observe, submit |
| `brain/` | Calls to the model, and the system prompt |
| `tools/` | The tools, their registry and the sandbox |
| `contracts/` | The shape a final answer must have |
| `config/` | Settings from `.env` |

Two diagrams in this folder show more: `architecture.html` has every module and its connections, and `chat-turn.html` follows one message from question to answer.

## Where are the project files for Claude Code? {#claude-files}

| File | Purpose |
| --- | --- |
| `CLAUDE.md` | Project rules, loaded in every session |
| `plan.md` | Backlog of chapter tasks and exercises |
| `.claude/rules/` | Rules that apply only to matching files |
| `.claude/skills/` | Procedures, such as `ship-check` and `update-diagrams` |
| `.claude/agents/` | Subagents: `researcher` and `reviewer` |
| `.claude/settings.json` | Permissions, including the `.env` block |
