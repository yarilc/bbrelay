## MODIFIED Requirements

### Requirement: End of a follow
While following, `bbrelay log` SHALL refuse with exit code 2 and one message on standard error, without a traceback, when the board is removed or replaced, or when its board description names another version or format. The message SHALL say that the board was removed or replaced, or give the board version refusal, also when the removal or replacement overlaps a scan of the board. When the reader closes its standard output, it SHALL exit with code 0 and write nothing on standard error.

#### Scenario: Board removed
- **WHEN** `.bbrelay/` is removed while `bbrelay log --follow` runs
- **THEN** the command exits with code 2 within five seconds and its standard error holds one `bbrelay:` line naming the board and saying that it was removed

#### Scenario: Board removed during a scan
- **WHEN** `.bbrelay/` is removed right after a scan of `bbrelay log --follow` has found `board.json`, before the scan has read the board
- **THEN** the command exits with code 2 and its one `bbrelay:` line says that the board was removed, not that `board.json` cannot be read

#### Scenario: Board from another version
- **WHEN** the board description is rewritten with another `cli_version` while `bbrelay log --follow` runs
- **THEN** the command exits with code 2 within five seconds with the board version refusal

#### Scenario: Reader closes the pipe
- **WHEN** the reader of `bbrelay log --follow` closes its end of the pipe and a new message is published
- **THEN** the command exits with code 0 and writes nothing on standard error
