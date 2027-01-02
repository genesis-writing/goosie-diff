# Security policy

## Supported versions

Security maintenance focuses on the latest published release of Goosie Diff. Older releases are not actively maintained. Fixes on the `main` branch may not yet be available in a published release.

## Report a vulnerability

[Report suspected security vulnerabilities privately through GitHub](https://github.com/genesis-writing/goosie-diff/security/advisories/new).

To help reproduce and assess the issue, include the following where possible:

- The affected Goosie Diff version and component.
- Your operating system and Python version.
- Steps to reproduce the issue using synthetic data.
- The potential security impact.

Do not include credentials, personal information, confidential tool inventories, or other sensitive data. Do not share vulnerability details in public issues or pull requests.

## Security boundaries

Goosie Diff is a local-first utility. The optional REST API is intended for loopback access only. Do not expose it to a network.

Goosie Diff does not connect to MCP servers or execute MCP tools. Treat snapshot contents as untrusted data and review reports for sensitive information before sharing them.

## Response and disclosure

Reports are reviewed on a best-effort basis. Please allow the maintainer a reasonable opportunity to investigate before sharing vulnerability details publicly.
