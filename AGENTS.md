<!-- aegis:begin id=bootstrap v=1 sha=3fde18672f45 -->
## Aegis guardrails

This repository uses [Aegis](https://github.com/nseney1/Aegis-Guardrails) rules for AI coding agents.

- Before editing files, call the `aegis_scan` MCP tool with the files you plan to change, and follow the rules it returns.
- After you verify a change (tests or checks), call `aegis_report_outcome` with the rules you used.
- No MCP tools? Run `aegis scan FILE...` in a shell instead.
- Rules live in `.aegis/rules/`. `aegis check` runs before commit and in CI.
<!-- aegis:end id=bootstrap -->
