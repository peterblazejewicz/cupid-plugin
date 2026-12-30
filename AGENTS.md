# AGENTS.md

How agents work in this repository. It applies to Claude Code (through
`.claude/CLAUDE.md`, which imports this file) and to any agent that reads
`AGENTS.md`. The pass-through is not a root `CLAUDE.md` because the repository
root is also the plugin root, and `claude plugin validate . --strict` rejects a
`CLAUDE.md` there.

## The project

`cupid` is a Claude Code plugin. It restrains over-engineering in AI-written code
(the guard skill) and reviews changes against Dan North's CUPID properties (the
review skill, run by a forked reviewer agent). The design reasons and the facts
behind them are in `ABOUT.md`; measured results are in `evals/README.md`, and
`README.md` has only a short summary of them.

| Path | Public | Purpose |
|---|---|---|
| `.claude-plugin/plugin.json` | yes | Plugin manifest |
| `LICENSE`, `ATTRIBUTIONS.md` | yes | MIT License (`LICENSE`) for the plugin; terms and credits for quoted material (cupid.dev is CC BY 4.0) |
| `skills/guard/`, `skills/review/`, `agents/reviewer.md` | yes | The plugin |
| `antigravity/` | yes | The plugin for Antigravity: copies of the guard, `LICENSE` and `ATTRIBUTIONS.md`, its own review skill and reviewer agent |
| `copilot/` | yes | The plugin for GitHub Copilot CLI, laid out like `antigravity/` |
| `evals/` | yes | `claude plugin eval` suite, run wrapper, metrics script |
| `README.md`, `ABOUT.md`, `AGENTS.md`, `.claude/CLAUDE.md` | yes | Documentation and agent instructions |
| `.editorconfig`, `.gitattributes`, `.gitignore` | yes | Repository setup |
| `docs/` | **no** | Local working material (research notes, reviews, experiment logs). Git-ignored. |
| `evals/results/` | **no** | Eval output. Git-ignored. |

Public files never refer to anything in `docs/`, to a particular machine, or to
personal paths. `ABOUT.md` holds facts with their sources, and the design
decisions that follow from them.

This repository has no `marketplace.json`. The marketplace `blazejewicz` is in
[blazejewicz-plugins](https://github.com/peterblazejewicz/blazejewicz-plugins).
Its two lists, for Claude Code and Copilot, install a fixed release tag of the
plugin (install as `cupid@blazejewicz`). A changed name, description or
`copilot/` path goes into them too.

## Git

- **Do not commit unless the user asks.** When the user asks, work the way they
  specify: feature branch, one commit per delivered change, or another flow.
  Commits made without being asked end up having to be rewritten.
- **Never push**, force-update a branch, or rewrite history without an explicit
  request.
- Before staging, read `git status` and make sure nothing from `docs/` or
  `evals/results/` is included.

## Changing the plugin

- **Keep the guard short.** It is about 30 lines, has no reference files and
  makes no mandatory file reads. Its text is in context every time Claude writes
  code, so every line costs.
- **Measure before growing.** A new rule, file or command needs an eval result
  that shows an effect (for the guard: gate G0 in `evals/README.md`). The
  research behind the plugin found no evidence that prompt-level guidance helps
  by default.
- **Keep the split between guard and lens.**
  - Generation-time text restrains: no rules that tell Claude to add code
    (inject, observe, add types, handle every case).
  - The CUPID properties are review questions.
- **Fidelity.** North's words are quoted as his; the plugin's own rules and
  thresholds are labelled as the plugin's.
- **Validate after every change** to a manifest, skill or agent:
  `claude plugin validate . --strict`.
- **Keep `antigravity/` and `copilot/` in step.** A change to the guard, the
  review steps, `LICENSE` or `ATTRIBUTIONS.md` goes into both folders too. Then
  run `python -I evals/check_ports.py` and
  `agy plugin validate --strict antigravity`. A version change goes into all
  three manifests: `.claude-plugin/plugin.json`,
  `antigravity/.antigravity-plugin/plugin.json` and `copilot/plugin.json`.
- **Smoke-test the review** with
  `claude -p "/cupid:review <path>" --plugin-dir . --allowedTools "Bash(git status:*),Bash(git diff:*),Bash(git log:*),Bash(git show:*),Read,Grep,Glob"`.
  Put the prompt before `--allowedTools`: that flag takes every argument after
  it as a tool name.
- **Check facts against the primary source** before writing them: the Claude
  Code docs, North's essays, the papers themselves. Mark what was not verified.

## Releasing

1. Raise the version in the three manifests, and the tag in the README's
   Antigravity command. The tag must be `v` and the same version.
   `python -I evals/check_ports.py` fails if they differ.
2. When the user has merged the change to `main`, tag that commit `v<version>`.
   The user pushes both.
3. Then set `ref` to the new tag in both lists of
   [blazejewicz-plugins](https://github.com/peterblazejewicz/blazejewicz-plugins).
   Until that is pushed, Claude Code and Copilot users stay on the previous
   release.

## Running evals

- **Use the wrapper, not `claude plugin eval` directly.** Run evals through
  `evals/run-eval.ps1`. It sets `ANTHROPIC_API_KEY` for one call, so the runs
  bill to the eval key, and removes it afterwards. It needs
  `CUPID_EVAL_KEY_FILE`, the path of a file that holds only the key; ask the
  user to set it if it is missing. Never print the key, never read the key file
  into the conversation, and never write a key path into the repository.
- **Confirm billing first.** After a credential change, do a one-run check, and
  have the user confirm the charge in the Console before a full run.
- **Pin models by full ID:** `--model claude-opus-5-5 --judge-model claude-sonnet-5-5`.
- **Point `llm` graders at `last_message` or one file, not `focus: trace`.**
  Trace judges cost several times more.
- **`--case` takes one glob.** Repeating it keeps only the last; run several
  cases in separate calls.
- **Rerun what a change affects.**
  - A guard text change: rerun all code cases, plugin arm only
    (`--ablation none`), and compare against the last baseline.
  - A description change: rerun the trigger cases.
  - The without-plugin arm does not load the plugin, so a plugin change does
    not affect it.
- **Clean up kept workspaces.** With `--keep-temp`, read only each workspace's
  `out/` folder, copy each trace to
  `evals/results/<run>/traces/<case>/<arm>-<n>.jsonl` (`<arm>` is `with` or
  `without`, `<n>` starts at 0), then delete the temp workspaces.
- **Count G0 condition 1 (code lines and types) with the script:** `python -I evals/g0_metrics.py <result.json> [<traces dir>]`.
- **Report the numbers as they came out.** Name a grader bug as a grader bug,
  and do not change a gate after the fact without the user's decision.

## Windows notes

- `python -I` ignores `PYTHONIOENCODING`. Call
  `sys.stdout.reconfigure(encoding="utf-8")` in scripts that print eval text.
- Text is LF in the repo and in working trees (`.gitattributes`), whatever
  `core.autocrlf` says.
