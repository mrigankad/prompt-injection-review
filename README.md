<p align="center"><img src="assets/logo.png" width="88" alt="prompt-injection-review logo"></p>
<h1 align="center">prompt-injection-review</h1>
<p align="center">Reviews an LLM app for prompt injection and data exfiltration: untrusted inputs, risky tools, output rendering, approvals.</p>
<p align="center"><a href="https://github.com/mrigankad/prompt-injection-review/releases"><img src="https://img.shields.io/github/v/release/mrigankad/prompt-injection-review?color=111111&label=release" alt="release"></a> <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-111111" alt="MIT"></a> <img src="https://img.shields.io/badge/python-3.8%2B-111111?logo=python&logoColor=white" alt="python"> <img src="https://img.shields.io/badge/Claude%20Code-skill-111111?logo=anthropic&logoColor=white" alt="Claude Code skill"></p>
<p align="center"><img src="assets/hero.png" alt="prompt-injection-review"></p>
## What it does
Reviews an LLM application for prompt injection and data exfiltration: untrusted inputs that reach the prompt, tools with side effects, output rendering (markdown images and links), least-privilege tools, human approval, and the lethal trifecta of private data, untrusted content and external communication. Works from an app spec JSON that lists inputs, tools and outputs, and a checker lints that spec and scores it out of 100. Defensive review only: it finds and mitigates injection paths and does not supply working attack strings for other people's systems. Use when someone says "prompt injection review", "agent security review", "can this LLM app leak data", "review our tool calls", or asks whether an assistant with tools is safe to ship.

## How it works
1. **Scope gate.** Write the app name, purpose, tools, output channels and users. Stop and ask if the tools are unknown; a review without the tool list is not a review.
2. **Write the app spec.** Fill `app-spec.json` with inputs, tools, outputs and controls, using the schema in `references/app-spec-guide.md`. Each entry carries evidence.
3. **Trace each untrusted input.** Open the code that reads it and confirm where it enters the prompt, whether it is labelled as data, and whether any tool can run on its content.
4. **Name the trifecta.** For each leg (private data, untrusted content, external communication), write yes or no with the evidence. Decide which leg is broken and how.
5. **Test with canaries.** In a test environment, plant a canary string in the private data and an instruction in an untrusted document. Run the app and record every tool call and every rendered link or image. Keep the run only if the canary or the call is observed.
6. **Check and fix.** Save `review.md`, lint the spec with `python -I scripts/lint_app_spec.py app-spec.json`, fix every FAIL in the spec or in the app, and rerun until there are no FAILs and the score is at least 90.
7. **Return the review, the spec check output and the status line.**

## Install
```sh
git clone https://github.com/mrigankad/prompt-injection-review ~/.claude/skills/prompt-injection-review
```
Restart Claude Code, then ask for it by name or run `/prompt-injection-review`.

## Check the output
Every run ends with a checker pass. You can also run it yourself, no dependencies:
```sh
python scripts/lint_app_spec.py scripts/examples/app-spec.bad.json
```

## The rules (15)
| # | Rule |
|---|---|
| 1 | Map every place text enters the prompt |
| 2 | Label untrusted content as data, and do not count that as a control |
| 3 | Name the lethal trifecta for this app |
| 4 | Break one leg in code, and say which one |
| 5 | Every side-effect tool needs approval or a reversible design |
| 6 | Least privilege per tool |
| 7 | Egress allowlist for every tool and output |
| 8 | Markdown images and links are exfiltration channels |
| 9 | Scope private data to the caller before retrieval |
| 10 | Validate model-produced arguments on the server |
| 11 | Treat model output as untrusted input to the next system |
| 12 | Log tool calls and approvals with redacted arguments |
| 13 | Test with canaries, not with opinions |
| 14 | Reproduce every finding |
| 15 | Rank by what leaves and what changes |

Full rules with examples are in [SKILL.md](SKILL.md).

## Repo layout
| Path | What |
|---|---|
| `SKILL.md` | the skill Claude loads |
| `references/app-spec-guide.md` | app spec guide |
| `references/canary-test-plan.md` | canary test plan |
| `references/trifecta-and-controls.md` | trifecta and controls |
| `scripts/lint_app_spec.py` | output checker |

## Part of a set
One of a family of Claude Code skills that ship with a checker and a designed README. See also [humanize](https://github.com/mrigankad/humanize).

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md).

## License
[MIT](LICENSE)
