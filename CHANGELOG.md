# Changelog

What changed for a user of the package, per version. Versions are the git tags `v<version>`. While the version starts
with 0, a minor version can break code; such changes are listed first.

## 0.2.0 (not released yet)

No computed number changed: valid calls inside the checked ranges give the same values as 0.1.0.

### Can break code written for 0.1.0

- The `shortcut_column` tool result always has a new key `warnings`, a list of texts that is empty when there is
  nothing to warn about. Code that compares the whole result or rejects unknown keys must accept it.
- A solved flowsheet has the new optional key `warnings` on a `shortcut_column` unit outside the checked range of the
  stage correlation. `RESULT_SCHEMA` and `check_result` of 0.1.0 reject such a result as an unknown field; validate it
  with the schema of 0.2.0. Results without a warning keep the 0.1.0 form.
- `run_tool` returns a `model_error` when a result holds an infinity or a NaN. In 0.1.0 it returned `"ok": true` with
  that value, which is not valid JSON.
- `run_tool` returns `invalid_input` with the path of the field for an integer too large for a float. In 0.1.0 it
  raised `OverflowError`.
- The `source` text of each `ANTOINE` record is longer: it names the NIST table URL and the access date. The constants
  are the same.

### Added

- `ShortcutColumnResult.warnings` and `UnitResult.warnings`, tuples of texts, empty by default. The column warns when
  the Gilliland X is outside 0.01 to 0.9; close to minimum reflux its stage count is far too high.
- The constants `STANDARD_ATMOSPHERE` in `process_sim_lab.streams`, and `GILLILAND_X_CHECKED_MIN` and
  `GILLILAND_X_CHECKED_MAX` in `process_sim_lab.units.shortcut_column`.
- A source and an access date for every physical constant.

### Changed

- Without its optional extra, the MCP server and the demo now name the install command for the packaged library too.
- Package metadata: the licence as an SPDX expression, project links, keywords and classifiers. Building from source
  needs setuptools 77 or later.

## 0.1.0 (2026-11-25)

First release, on GitHub only ([release notes](https://github.com/nghiep-pham-ecosys/process-sim-lab/releases/tag/v0.1.0)).

- Units: isothermal CSTR and PFR, mixer, splitter, isothermal flash with drum sizing, counter-current heat exchanger,
  shortcut distillation column. Antoine vapour pressure with NIST constants.
- Flowsheets from a JSON file, with one recycle loop solved by direct substitution or Wegstein, and a result JSON with
  equipment sizes and its own schema.
- Agent layer: 10 tools with JSON schemas, a runner with structured errors, 25 evaluation cases and an MCP server.
- A local web demo and the docs site.
