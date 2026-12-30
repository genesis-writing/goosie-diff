# CLI reference

Use the Goosie Diff command-line interface (CLI) to compare saved Model Context Protocol (MCP) tool snapshots and generate text or JSON reports.

Before using the CLI, [install Goosie Diff](../README.md#installation) and activate its Python virtual environment. Run the examples from the project directory.

## Compare snapshots

### Syntax

```text
goosie-diff [-h] [--format {text,json}] previous current
```

### Arguments

| Argument | Required | Description |
|---|---|---|
| `previous` | Yes | Path to the previous JSON snapshot. |
| `current` | Yes | Path to the current JSON snapshot. |

Both files must contain complete tool inventories in the [supported snapshot format](snapshots-and-reports.md#snapshot-format).

The order of the snapshots determines the direction of the comparison. Reversing the arguments reverses which inventory is considered previous and which is considered current.

### Options

| Option | Description | Default |
|---|---|---|
| `--format {text,json}` | Output format for the comparison report. | `text` |
| `-h`, `--help` | Display command usage and exit. | — |

## Output formats

### Text

Use the default text format to review comparison findings in the terminal:

```bash
goosie-diff examples/previous.json examples/modified.json
```

The report includes summary counts, individual findings, and retained tool names.

Description and input schema changes include their previous and current values.

### JSON

Use JSON output to consume comparison reports programmatically:

```bash
goosie-diff examples/previous.json \
  examples/modified.json --format json
```

To save the report to a file:

```bash
goosie-diff examples/previous.json \
  examples/modified.json --format json > report.json
```

Shell redirection creates the output file or overwrites an existing file with the same name, even if the comparison fails. Check the exit code before consuming the saved report. Choose an appropriate output location, particularly when working with sensitive tool metadata.

For the report structure and finding types, see [Report format](snapshots-and-reports.md#report-format).

## Normalize MCP Inspector captures

The normalization helper converts supported saved MCP Inspector tool inventories into the snapshot format accepted by Goosie Diff.

It does not connect to MCP servers, collect additional pages, or invoke tools.

Run the helper as a Python module using the environment where Goosie Diff is installed.

### Syntax

```text
python -m goosie_diff.normalize_inspector [-h] --confirm-complete input output
```

### Arguments

| Argument | Required | Description |
|---|---|---|
| `input` | Yes | Path to the saved Inspector JSON capture. |
| `output` | Yes | Path to the normalized JSON snapshot. Its parent directory must exist, and the file must not already exist. |

### Options

| Option | Required | Description |
|---|---|---|
| `--confirm-complete` | Yes | Confirm that inventory collection completed successfully without missing pages. |
| `-h`, `--help` | No | Display command usage and exit. |

Specify `--confirm-complete` only when you have established that the original collection is complete. The helper cannot independently verify completeness.

### Supported capture format

The helper accepts a JSON object containing exactly one top-level property, `result`, which contains exactly one property, `tools`.

For example:

```json
{
  "result": {
    "tools": [
      {
        "name": "search_docs",
        "description": "Search documentation.",
        "inputSchema": {
          "type": "object"
        }
      }
    ]
  }
}
```

Captures containing error responses, pagination cursors at the envelope or result level, additional envelope or result properties, or invalid tool definitions are rejected.

### Normalize and compare captures

From the project directory:

1. Create a temporary directory for the normalized snapshots:

   ```bash
   WORK=$(mktemp -d)
   ```

2. Normalize the previous capture:

   ```bash
   python -m goosie_diff.normalize_inspector \
     examples/inspector-previous.json \
     "$WORK/previous.json" \
     --confirm-complete
   ```

3. Normalize the current capture:

   ```bash
   python -m goosie_diff.normalize_inspector \
     examples/inspector-current.json \
     "$WORK/current.json" \
     --confirm-complete
   ```

4. Compare the normalized snapshots:

   ```bash
   goosie-diff "$WORK/previous.json" "$WORK/current.json"
   ```

The supplied synthetic captures produce four findings: one added tool, one removed tool, one description change, and one input schema change.

The normalized snapshots remain in the temporary directory. The helper preserves tool metadata and does not overwrite existing output files.

## Exit codes

The comparison command and normalization helper use the following exit codes for normal operation:

| Code | Meaning |
|---|---|
| `0` | Operation completed successfully, or help was displayed. |
| `1` | Input, validation, or file processing error. |
| `2` | Invalid command-line arguments. |

A comparison containing changes still returns exit code `0`.

To detect interface changes in an automated workflow, inspect the JSON report's `findings` array after a successful exit rather than relying on the exit code alone.

Processing errors are written to standard error (`stderr`). Successful comparison reports are written to standard output (`stdout`). The normalizer writes a snapshot to the specified file and prints a confirmation to standard output.

## Troubleshooting

| Issue | Resolution |
|---|---|
| Command not found | Confirm that Goosie Diff is installed and its Python virtual environment is active. |
| Snapshot file not found | Verify the file path and your current working directory. |
| Invalid snapshot | Review the [snapshot requirements](snapshots-and-reports.md#snapshot-format). |
| Normalization requires confirmation | Verify collection completeness before specifying `--confirm-complete`. |
| Unsupported Inspector envelope | Check that the capture uses the supported `result.tools` structure without additional envelope or result properties. |
| Normalization output already exists | Specify a new output path. The helper does not overwrite existing files. |
| Invalid output format | Specify `text` or `json` for `--format`. |

Use `goosie-diff --help` or `python -m goosie_diff.normalize_inspector --help` to display the installed commands' supported arguments.
