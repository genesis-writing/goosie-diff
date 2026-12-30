# Third-party notices

Goosie Diff has no third-party core runtime dependencies.
The optional REST API, contract validation, and build environments
use separately installed third-party software.

These components retain their original licences. Goosie Diff's MIT
licence does not replace their licensing terms.

## Dependency inventory

| Component | Version | Declared licence | Environment |
| --- | --- | --- | --- |
| annotated-doc | 0.0.7 | MIT | API |
| annotated-types | 0.9.0 | MIT | API, contract |
| anyio | 4.17.0 | MIT | API |
| attrs | 26.1.0 | MIT | Contract |
| click | 8.5.1 | BSD-3-Clause | API |
| fastapi | 0.170.3 | MIT | API |
| h11 | 0.16.0 | MIT | API |
| idna | 3.22 | BSD-3-Clause | API |
| jsonschema | 4.26.0 | MIT | Contract |
| jsonschema-path | 0.5.0 | Apache-2.0 | Contract |
| jsonschema-specifications | 2025.9.1 | MIT | Contract |
| lazy-object-proxy | 1.13.1 | BSD-2-Clause | Contract |
| openapi-schema-validator | 0.9.0 | BSD-3-Clause | Contract |
| openapi-spec-validator | 0.9.0 | Apache-2.0 | Contract |
| opentelemetry-api | 1.46.2 | Apache-2.0 | API |
| pathable | 0.6.0 | Apache-2.0 | Contract |
| pydantic | 2.14.4 | MIT | API, contract |
| pydantic-core | 2.50.5 | MIT | API, contract |
| pydantic-settings | 2.16.4 | MIT | Contract |
| python-dotenv | 1.2.5 | BSD-3-Clause | Contract |
| PyYAML | 6.0.5 | MIT | Contract |
| referencing | 0.37.0 | MIT | Contract |
| rfc3339-validator | 0.1.4 | MIT | Contract |
| rpds-py | 2026.12.2 | MIT | Contract |
| six | 1.17.0 | MIT | Contract |
| starlette | 1.11.2 | BSD-3-Clause | API |
| typing-extensions | 4.16.0 | PSF-2.0 | API, contract |
| typing-inspection | 0.4.5 | MIT | API, contract |
| uvicorn | 0.58.0 | BSD-3-Clause | API |
| flit-core | 4.2.0 | BSD-3-Clause | Build |

Flit Core also vendors Tomli 1.2.3, distributed under the MIT licence.

## Attribution and distribution

Refer to the original licence documents included with each
third-party distribution.

OpenAPI Spec Validator also includes a NOTICE file.
Typing Extensions includes historical Python licence terms.
Python-dotenv includes attribution to upstream contributors.

Goosie Diff does not intend to redistribute third-party wheelhouses
or bundle these dependencies into its application wheel.

If third-party components are redistributed, review and preserve
the applicable original licence, copyright, and attribution notices.

## Review scope

Package-level licence metadata and included licence documents were
reviewed for the locked macOS and Linux dependency versions.

Flit Core’s original locked wheel was verified by SHA-256, and its
BSD-3-Clause licence and vendored Tomli MIT licence texts were inspected.
The wheel’s MIT licence classifier does not describe the primary Flit Core licence.

This inventory is not an exhaustive audit of embedded native
components or a substitute for upstream licence documents.
Revalidate it when dependencies or distribution practices change.
