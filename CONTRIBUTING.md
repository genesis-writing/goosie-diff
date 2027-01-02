# Contributing to Goosie Diff

Goosie Diff is a small, local-first utility for detecting changes between saved Model Context Protocol (MCP) tool inventories.

Contributions should preserve the utility's deterministic behaviour, minimal dependencies, privacy boundaries, and documented comparison scope.

## Development principles

- Keep the core comparison independent of network services and third-party runtime dependencies.
- Prefer straightforward implementations over unnecessary abstractions.
- Preserve deterministic comparison results.
- Treat snapshots and reports as potentially sensitive, untrusted data.
- Include automated tests for behavioural changes.
- Update affected documentation when changing a supported interface.

## Project structure

| Path | Purpose |
|---|---|
| `src/goosie_diff/` | Application source code. |
| `tests/` | Core and CLI tests. |
| `tests_api/` | HTTP integration tests. |
| `tests_contract/` | OpenAPI contract tests. |
| `examples/` | Synthetic snapshots and Inspector captures. |
| `docs/` | Developer documentation and interoperability evidence. |
| `.github/workflows/ci.yml` | Continuous integration workflow. |
| `requirements-*.lock` | Pinned build, API, and contract dependencies with artifact hashes. |
| `dependency-monitoring/` | Generated dependency-monitoring manifest and synchronization checks. |
| `pyproject.toml` | Package metadata and build configuration. |

## Application components

| Module | Responsibility |
|---|---|
| `snapshot.py` | Load and validate supported snapshots. |
| `compare.py` | Compare tool inventories and identify supported changes. |
| `report.py` | Build structured comparison reports. |
| `cli.py` | Provide the command-line interface and text output. |
| `normalize_inspector.py` | Convert supported Inspector captures into snapshots. |
| `api.py` | Expose the comparison functionality over local HTTP. |
| `api_contract.py` | Define the API's OpenAPI contract. |

The CLI and REST API share the core comparison functionality. Changes to comparison behaviour should remain consistent across both interfaces.

## Development requirements

Goosie Diff declares Python 3.12 or later as its minimum requirement. Use Bash and a Python installation with venv and pip available for the following development workflow.

The development dependency locks target the following environments:

| Environment | API lock | Contract lock |
|---|---|---|
| macOS ARM64, Python 3.13.18 | `requirements-api-local.lock` | `requirements-contract-local.lock` |
| Linux x86-64, Python 3.12.16 | `requirements-api-linux.lock` | `requirements-contract-linux.lock` |

The build dependency is pinned in `requirements-build.lock`.

Other platform and Python combinations have not been verified. The contract tests use Unix file-descriptor passing.

### Dependency monitoring

The generated file `dependency-monitoring/requirements.txt` lists exact package versions from all five hash-pinned locks for GitHub's dependency graph. It is not an installation manifest or a declaration of core runtime dependencies. GitHub may display explicitly listed build, optional API, and test dependencies as direct dependencies.

When changing any lock, regenerate the monitoring manifest and run the checks from the project directory:

```bash
python3 -I dependency-monitoring/generate.py --write
python3 -I dependency-monitoring/generate.py --check
python3 -I -m unittest discover -s dependency-monitoring -v
```

Commit the updated locks and generated manifest together. CI checks synchronization before downloading dependencies. If the lock inventory, pin format, or cross-platform versions change incompatibly, review the generator rather than bypassing the check. The hash-pinned locks remain the only installation source for these environments. Review advisory alerts and exact locked versions before changing dependencies; the generated manifest is not proof of security.

## Prepare a development environment

The following workflow builds a wheel from the current project source and installs it into separate core, API, and contract environments. It stores temporary files outside the project.

Run it from the project directory. By default, the download step accesses PyPI to retrieve pinned, hash-verified wheels. All subsequent installation and testing steps use local files.

To work entirely offline with a complete, previously downloaded wheelhouse for your platform, first set `GOOSIE_DIFF_WHEELHOUSE` to its absolute directory path. The script verifies the required artifacts against the locks during installation. The supplied wheelhouse must include the build, API, and contract dependencies. Leave this variable unset to download from PyPI.

Use the patched interpreter for your supported environment. If `python3` does not select it, export `GOOSIE_DIFF_PYTHON` with its absolute path. For example, if you use Homebrew Python on Apple silicon:

```bash
export GOOSIE_DIFF_PYTHON=/opt/homebrew/opt/python@3.13/bin/python3.13
```

Run the following block as a single command. Bash stops on the first failed command. The script checks the Python/platform combination before downloading or installing anything. It creates a fresh installer environment using the selected interpreter’s bundled pip and uses it to provision separate pip-free build and test environments.

```bash
bash <<'BASH'
set -euo pipefail

PROJECT="$PWD"
test -f "$PROJECT/pyproject.toml"
test -f "$PROJECT/src/goosie_diff/__init__.py"

PYTHON="${GOOSIE_DIFF_PYTHON:-python3}"
export PIP_CONFIG_FILE=/dev/null
unset PYTHONPATH PYTHONHOME

LOCK_PLATFORM=$("$PYTHON" -I -c '
import platform
import sys
import sysconfig

if sys.implementation.name != "cpython" or sysconfig.get_config_var("Py_GIL_DISABLED"):
    sys.exit("Use standard, non-free-threaded CPython.")

key = (platform.system(), platform.machine(), sys.version_info[:3])
supported = {
    ("Darwin", "arm64", (3, 13, 18)): "local",
    ("Linux", "x86_64", (3, 12, 16)): "linux",
}
if key not in supported:
    sys.exit("Unsupported development lock environment.")
print(supported[key])
')

WORK=$(mktemp -d)
echo "Verification workspace: $WORK"
mkdir -p "$WORK/wheelhouse" "$WORK/dist"
"$PYTHON" -m venv "$WORK/installer"
INSTALLER="$WORK/installer/bin/python"
"$INSTALLER" -I -m pip --version

# Download exact dependency wheels, or use a pre-existing wheelhouse.
WHEELHOUSE="$WORK/wheelhouse"
if [ -n "${GOOSIE_DIFF_WHEELHOUSE:-}" ]; then
  WHEELHOUSE="$GOOSIE_DIFF_WHEELHOUSE"
  test -d "$WHEELHOUSE"
else
  for LOCK in requirements-build.lock \
    "requirements-api-$LOCK_PLATFORM.lock" \
    "requirements-contract-$LOCK_PLATFORM.lock"
  do
    "$INSTALLER" -I -m pip --isolated --disable-pip-version-check \
      --no-cache-dir download \
      --index-url https://pypi.org/simple \
      --only-binary=:all: --require-hashes --no-deps \
      --dest "$WHEELHOUSE" -r "$LOCK"
  done
fi

# Build in an isolated environment.
"$PYTHON" -m venv --without-pip "$WORK/build"
"$INSTALLER" -I -m pip \
  --isolated --disable-pip-version-check --python "$WORK/build/bin/python" install \
  --no-index --find-links "$WHEELHOUSE" \
  --require-hashes --only-binary=:all: --no-deps \
  -r requirements-build.lock
"$INSTALLER" -I -m pip --isolated --disable-pip-version-check \
  --python "$WORK/build/bin/python" check

"$WORK/build/bin/python" -I -c '
import sys
from flit_core.buildapi import build_wheel
print(build_wheel(sys.argv[1]))
' "$WORK/dist"

shopt -s nullglob
WHEELS=("$WORK/dist/"*.whl)
test "${#WHEELS[@]}" -eq 1

# Provision clean test environments.
for ENVIRONMENT in core api contract
do
  "$PYTHON" -m venv --without-pip "$WORK/$ENVIRONMENT"
done

for ENVIRONMENT in core api
do
  "$INSTALLER" -I -m pip \
    --isolated --disable-pip-version-check --python "$WORK/$ENVIRONMENT/bin/python" install \
    --no-index --only-binary=:all: --no-deps "${WHEELS[0]}"
done

for ENVIRONMENT in api contract
do
  "$INSTALLER" -I -m pip \
    --isolated --disable-pip-version-check --python "$WORK/$ENVIRONMENT/bin/python" install \
    --no-index --find-links "$WHEELHOUSE" \
    --require-hashes --only-binary=:all: --no-deps \
    -r "requirements-$ENVIRONMENT-$LOCK_PLATFORM.lock"
done

for ENVIRONMENT in core api contract
do
  "$INSTALLER" -I -m pip --isolated --disable-pip-version-check \
    --python "$WORK/$ENVIRONMENT/bin/python" check
done

# Check base package metadata and installed source location.
"$WORK/core/bin/python" -I -c '
from importlib.metadata import metadata
from pathlib import Path
import sys
import goosie_diff

m = metadata("goosie-diff")
assert not m.get_all("Requires-Dist")
assert m["License-Expression"] == "MIT"
assert Path(goosie_diff.__file__).resolve().is_relative_to(
    Path(sys.prefix).resolve()
)
print("PASS: Installed core package metadata and location.")
'

echo "Installed wheel: ${WHEELS[0]}"
echo "Verification workspace: $WORK"
BASH
```

The contract environment does not require Goosie Diff itself. It uses the API environment to start the server and independently validate its HTTP contract.

The temporary workspace is retained for testing and troubleshooting. Record its path from the successful output. If the setup fails, do not proceed with a partially installed environment.

## Run the tests

Run the tests against the installed wheel rather than importing application code directly from the source directory.

From the project directory, set the following variables. Replace the example workspace path with the actual path printed by the successful setup command:

```bash
PROJECT="$PWD"
WORK="/absolute/path/to/verification-workspace"
```

Execute all three suites from outside the source tree. This block stops on the first failure.

```bash
PROJECT="$PROJECT" WORK="$WORK" bash <<'BASH'
set -euo pipefail
test -d "$PROJECT/tests"
test -x "$WORK/core/bin/python"
test -x "$WORK/api/bin/python"
test -x "$WORK/contract/bin/python"
cd "$WORK"

# Core and CLI tests
"$WORK/core/bin/python" -I -B -m unittest discover \
  -s "$PROJECT/tests" -v

# HTTP integration tests
"$WORK/api/bin/python" -I -B -m unittest discover \
  -s "$PROJECT/tests_api" -v

# OpenAPI contract tests
GOOSIE_DIFF_API_PYTHON="$WORK/api/bin/python" \
  "$WORK/contract/bin/python" -I -B -m unittest discover \
  -s "$PROJECT/tests_contract" -v
BASH
```

Core tests cover snapshot validation, comparison behaviour, report generation, CLI behaviour, and Inspector normalization. HTTP integration tests exercise valid comparisons, request validation, error handling, and supported security controls. Contract tests independently validate the served OpenAPI description and HTTP responses.

The API interpreter path must identify the environment containing Goosie Diff and its API dependencies.

### Expected results

The current development baseline contains:

| Test suite | Tests |
|---|---:|
| Core | 60 |
| HTTP integration | 30 |
| OpenAPI contract | 9 |
| Application test total | 99 |
| Dependency monitoring checks | 7 |

Test counts may change as coverage evolves. All applicable tests must pass.

The script executes in a separate Bash process, so your original terminal remains in the project directory.

## Continuous integration

The CI workflow defines a Linux verification job using Ubuntu 24.04, x86-64, and Python 3.12.16.

The workflow downloads hash-verified dependencies, builds the package, installs it into isolated environments, and runs all three test suites. Both CI and the local workflow use separate pip-free build and test environments and an installer interpreter. The local workflow creates a dedicated installer environment; CI uses the interpreter provided by its Python setup step.

The [first hosted CI run](https://github.com/genesis-writing/goosie-diff/actions/runs/52853480111) passed all 95 tests for v0.1.0. Check the CI results for the revision you are working on before preparing a contribution or release.

## Documentation changes

When changing supported behaviour, review the corresponding documentation:

- [README](README.md)
- [CLI reference](docs/cli.md)
- [Snapshots and reports](docs/snapshots-and-reports.md)
- [REST API](docs/api.md)

Verify executable examples against the installed package. Use Canadian English, sentence case headings, and exact command, property, and error identifiers.

## Test data and privacy

Use synthetic snapshots for public examples and regression tests.

Do not include credentials, private tool inventories, sensitive reports, raw historical captures, or proprietary interface metadata.

The [MCP interoperability experiment](docs/interoperability-experiment.md) documents historical verification evidence. Reproducing the offline comparison workflow does not require executing historical third-party packages.

## Licence and attribution

Contributions to the software and technical documentation must be compatible with the [MIT licence](LICENSE).

The mascot and branding are subject to the separate [brand usage policy](BRAND.md).

Review third-party licensing requirements before introducing dependencies or externally sourced content.

Disclose material AI assistance and verify generated contributions before submitting them.
