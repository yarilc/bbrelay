## MODIFIED Requirements

### Requirement: Harness identification
`join` SHALL identify the session's harness among the supported harnesses. It SHALL use `--harness <id>` when given, else the `AI_AGENT` variable, else the harness's own environment variables. When none applies it SHALL refuse with exit code 2 and list the supported ids: `claude-code`, `codex`, `opencode`, `pi`, `antigravity-cli`, `rovodev` and `mistral-vibe`.

#### Scenario: Identified by AI_AGENT
- **WHEN** a session with `AI_AGENT=claude-code_2-1-352_agent` runs `bbrelay join runner`
- **THEN** the registration records the harness `claude-code`

#### Scenario: Identified by the harness's own variables
- **WHEN** a session without `AI_AGENT` and with `CODEX_THREAD_ID` set runs `bbrelay join verifier`
- **THEN** the registration records the harness `codex`

#### Scenario: Identified by the Mistral Vibe session variable
- **WHEN** a session without `AI_AGENT` and with `VIBE_SESSION=1` runs `bbrelay join planner`
- **THEN** the registration records the harness `mistral-vibe`

#### Scenario: AI_AGENT before the Mistral Vibe session variable
- **WHEN** a session with `AI_AGENT=claude-code_2-1-352_agent` and `VIBE_SESSION=1`, such as a Claude Code session started from a Mistral Vibe shell, runs `bbrelay join runner`
- **THEN** the registration records the harness `claude-code`

#### Scenario: Mistral Vibe home variable alone
- **WHEN** `join` runs with `VIBE_HOME` set and without `--harness`, `AI_AGENT`, `VIBE_SESSION` or any other harness's own variables
- **THEN** it exits with code 2, lists the supported harness ids, and registers nothing

#### Scenario: Explicit harness
- **WHEN** a session with `AI_AGENT=opencode` runs `bbrelay join planner --harness pi`
- **THEN** the registration records the harness `pi`

#### Scenario: Unidentified harness
- **WHEN** `join` runs without `--harness`, without `AI_AGENT` and without any harness's own variables
- **THEN** it exits with code 2, lists the supported harness ids, and registers nothing

### Requirement: Wait instruction per harness
After a successful `join`, `assign` or `report`, the CLI SHALL print the wait instruction of the session's harness (the tool, mode and `--timeout` to run `bbrelay wait` with), falling back to `Run \`bbrelay wait ...\`.` when the stored harness id is unknown, followed by the wait exit-code summary (`3` to wait again, `0` to act).

#### Scenario: Claude Code session joins
- **WHEN** a Claude Code session joins as runner
- **THEN** the output tells it to run `bbrelay wait --timeout 3600` as a background command and to end its turn until the command exits, followed by the exit-code summary

#### Scenario: Pi session joins
- **WHEN** a Pi session joins as archiver
- **THEN** the output tells it to run `bbrelay wait --timeout 3600` in the foreground with no tool timeout, followed by the exit-code summary

#### Scenario: Codex session joins
- **WHEN** a Codex session joins as verifier
- **THEN** the output states that Codex never notifies when a background terminal exits, tells it to start `bbrelay wait --timeout 3600` immediately in the same turn and NEVER end its turn while `bbrelay wait` is still running, and tells it to start the command with `exec_command` and stay in the `write_stdin` loop with empty `chars` until `bbrelay wait` exits, all inside one code cell when its shell tools run from code cells, followed by the exit-code summary

#### Scenario: Rovo Dev session joins
- **WHEN** a Rovo Dev session joins as planner
- **THEN** the output tells it to run `bbrelay wait --timeout 260` in the foreground with the shell tool's `timeout` set to 270, followed by the exit-code summary

#### Scenario: Mistral Vibe session joins
- **WHEN** a Mistral Vibe session joins as planner
- **THEN** the output tells it to run `bbrelay wait --timeout 290` in the foreground with the bash tool's `timeout_seconds` set to 300, states that the command returns before that limit, and tells it not to run `bbrelay wait` with `tools.process.start` or any background process because Mistral Vibe does not notify it when a background process exits, followed by the exit-code summary

#### Scenario: Codex worker reports
- **WHEN** a runner registered with harness `codex` runs `bbrelay report done`
- **THEN** the output prints the full `codex` wait instruction with `--timeout 3600` and the runner's `--as` value, followed by the exit-code summary

#### Scenario: Coordinator assigns
- **WHEN** a coordinator registered with a known harness runs `bbrelay assign runner`
- **THEN** the output prints the full wait instruction of the coordinator's harness with its `--timeout` and `--as` value, followed by the exit-code summary

#### Scenario: Unknown stored harness on assign or report
- **WHEN** a session whose registration stores an unknown or missing harness id runs `bbrelay assign` or `bbrelay report`
- **THEN** the command succeeds and falls back to `Run \`bbrelay wait --timeout 3600 --as <role>:<token>\`.` followed by the exit-code summary
