# Contributing

## Changing the spec schema
The schema lives in `references/app-spec-guide.md`. The linter reads the field names in `INPUT_KEYS`, `TOOL_KEYS`, `OUTPUT_KEYS` and `CONTROL_KEYS` in `scripts/lint_app_spec.py`. Change both in the same commit, and update the sample `scripts/examples/app-spec.sample.json` so it still validates with no FAIL.

## Adding a check
1. Add the check to the matching function in `scripts/lint_app_spec.py` (inputs, tools, outputs, trifecta). Each check prints one OK, WARN or FAIL line.
2. Put the rule in `SKILL.md` (a working rule or a numbered rule) and the meaning of any new field in `references/app-spec-guide.md`.
3. Run the sample and the bad sample. The sample must score 90 or more. The bad sample must keep its FAIL lines.

## Changing the trifecta logic
`check_trifecta()` decides the three legs. Private data is an input flag or a tool flag. Untrusted content must also reach the prompt. External communication is an external tool, an output sent outside the system, or an image channel to a host that is not internal. Update `references/trifecta-and-controls.md` when the rule changes.

## Testing
```sh
python -I scripts/lint_app_spec.py scripts/examples/app-spec.sample.json
python -I scripts/lint_app_spec.py scripts/examples/app-spec.bad.json
```

## Style
Plain words. No em or en dashes in skill text, examples or checker messages. Examples are invented and name no company or person. Defensive scope only: no working injection strings aimed at third-party services.
