# Validation record — 2026-12-04

Revision: bounded integers and text/report control characters.

16 Python tests passed, including the 10 original tests and 6 new regression tests. Before the source fix, the six new tests reproduced failures including OverflowError; that diagnostic log stays internal. Only P06-01 was revalidated.

Fresh standalone copy; Python 3.12.10. No additional dependencies, API keys, network requests, original private repository or hardware were required.

## `python lablog.py validate examples/synthetic-log.json`

Exit code: 0

```text
VALID: 1 records
```

## `python lablog.py report examples/synthetic-log.json`

Exit code: 0

```text
# Experiment log

Data kind: synthetic

## Synthetic measurement example

Date: 2026-01-01
Status: completed
Recorded value: 0 demo\-unit
Notes: Synthetic input for software demonstration\.
Skip reason:
```

## `python -m unittest discover -s tests -v`

Exit code: 0

```text
test_calendar_date (test_lablog.LogTests.test_calendar_date) ... ok
test_duplicate_ids_and_unknown_fields (test_lablog.LogTests.test_duplicate_ids_and_unknown_fields) ... ok
test_duplicate_keys_and_large_input (test_lablog.LogTests.test_duplicate_keys_and_large_input) ... ok
test_incomplete_cannot_be_completed (test_lablog.LogTests.test_incomplete_cannot_be_completed) ... ok
test_invalid_numeric_values (test_lablog.LogTests.test_invalid_numeric_values) ... ok
test_real_cli_contract_and_read_only_input (test_lablog.LogTests.test_real_cli_contract_and_read_only_input) ... ok
test_regression_cli_rejects_huge_integers_and_escape (test_lablog.LogTests.test_regression_cli_rejects_huge_integers_and_escape) ... ok
test_regression_cli_report_flattens_safe_whitespace (test_lablog.LogTests.test_regression_cli_report_flattens_safe_whitespace) ... ok
test_regression_control_characters_in_text_fields (test_lablog.LogTests.test_regression_control_characters_in_text_fields) ... ok
test_regression_huge_integers_and_numeric_boundaries (test_lablog.LogTests.test_regression_huge_integers_and_numeric_boundaries) ... ok
test_regression_normal_unicode_and_whitespace (test_lablog.LogTests.test_regression_normal_unicode_and_whitespace) ... ok
test_regression_report_helper_rejects_terminal_controls (test_lablog.LogTests.test_regression_report_helper_rejects_terminal_controls) ... ok
test_report_escapes_markup (test_lablog.LogTests.test_report_escapes_markup) ... ok
test_skip_requires_reason (test_lablog.LogTests.test_skip_requires_reason) ... ok
test_synthetic_roundtrip (test_lablog.LogTests.test_synthetic_roundtrip) ... ok
test_zero_is_valid (test_lablog.LogTests.test_zero_is_valid) ... ok

----------------------------------------------------------------------
Ran 16 tests in 0.909s

OK
```

## Tested input SHA-256

Hashes cover the actual CRLF input files; generated validation documents are excluded to avoid self-reference.

| File | SHA-256 |
| --- | --- |
| `.gitignore` | `23f7bbc6ad34b21773a971d77f43a48e638cf88c8e6323342080359c659d628e` |
| `README.md` | `2d9a4beffa1bc4fc7b484a5e901974827301fd946239d97f53dd81281a2e60d6` |
| `SOURCES.md` | `25bd09d82c8fdb45041d86a4a4cf952134d1e642fdf635a55d993729b4542f2c` |
| `examples/synthetic-log.json` | `a0236756566644c277972bd7ed069104c603b56049cfc6aa20bcfc7df4601be0` |
| `lablog.py` | `4903889bc70bc49485215aa2fbf2c817b5a9c8abddae5fb5b9f4cc9785a6dd1c` |
| `tests/test_lablog.py` | `382db1734c7f016d714bbb2a4287941e7290b8b796fec596d713617d8f36a86a` |

[Machine-readable record](validation.json)
