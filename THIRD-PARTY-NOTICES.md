# Third-Party Notices

The Wilma backend depends on third-party components. This file lists those
components and their licenses. The licenses below apply to the third-party
components only, not to Wilma itself (see LICENSE).

Each dependency ships its own license file, retrieved during installation; those
files contain the authoritative copyright notices.

## Specific notices

**psycopg2** — Licensed under LGPL-3.0-or-later. Used unmodified as a standard
Python package. Source: https://github.com/psycopg/psycopg2

**Pandoc** — Not included in this repository. Pandoc is an external system
requirement, invoked as a separate program, licensed under GPL-2.0-or-later.
Source: https://github.com/jgm/pandoc. Anyone redistributing a container image
with Pandoc installed must comply with the GPL for that component. The
`pypandoc` package itself is MIT-licensed and contains no Pandoc code.

**Kaleido** — MIT-licensed; bundles a headless Chromium build under BSD-3-Clause
and other permissive licenses. See the license files inside the installed
package.

**Transitive dependencies** — beyond the direct dependencies listed below, the
dependency tree includes one component under MPL-2.0 and one under
LGPL-3.0-or-later (psycopg2). Both are used unmodified. All remaining components
are under permissive licenses (MIT, BSD, ISC, Apache-2.0, PSF, Zlib, 0BSD,
Unlicense).

## Dependencies

| Package | License |
| --- | --- |
| `alembic` | MIT |
| `docker` | Apache-2.0 |
| `fastapi` | MIT |
| `kaleido` | MIT |
| `openpyxl` | MIT |
| `pandas` | BSD-3-Clause |
| `plotly` | MIT |
| `psycopg2-binary` | LGPL-3.0-or-later |
| `pydantic` | MIT |
| `pyjwt` | MIT |
| `pypandoc` | MIT |
| `python-docx` | MIT |
| `python-dotenv` | BSD-3-Clause |
| `python-jose` | MIT |
| `requests` | Apache-2.0 |
| `sqlalchemy` | MIT |
| `sqlmodel` | MIT |
| `starlette` | BSD-3-Clause |
| `uvicorn` | BSD-3-Clause |

## External services and tools

Not bundled; provided by the operator at runtime.

| Service | License |
| --- | --- |
| PostgreSQL | PostgreSQL License |
| RabbitMQ | MPL-2.0 |
| Keycloak | Apache-2.0 |
| Pandoc | GPL-2.0-or-later — install separately |

## Corrections

If a component is listed incorrectly or is missing, please open an issue.
