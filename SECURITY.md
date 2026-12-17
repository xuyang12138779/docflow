# Security Policy

## Supported versions

| Version | Supported |
| :--- | :--- |
| 0.1.x | yes |

## Reporting a vulnerability

Please report security issues privately through GitHub's
[private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability)
on this repository, or by opening a confidential issue. Please do not open a public issue for an
unfixed vulnerability.

Include the affected version, a short description, and a reproduction if you have one. You can
expect an acknowledgement within a few days.

## Handling of credentials

- API keys are read from the environment only (`DOCFLOW_API_KEY`).
- Keys are sent exclusively in the `Authorization` header.
- Keys are never written to disk, printed to stdout, or stored in the trace log.
- Please rotate any key that has been pasted into a public issue or chat.

## Trust model

DocFlow executes only the tools registered in its registry, and the planner can request a tool
call but never reach the filesystem directly. Run it against untrusted documents with the
default, sandboxed tool set.
