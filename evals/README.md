# Eval suite

Measures whether the `cupid` plugin changes what Claude writes. It runs with
`claude plugin eval` (Claude Code 2.1.269 or later): each case runs with and
without the plugin, in an empty directory. Results are in the main README,
section [Measured](../README.md#measured).

Fixtures are inline in the prompts and every grader is static, so no case needs
a shell. Shell grants need a sandbox backend, which native Windows does not
have.

## Cases

| Case | Tempts | Kind |
|---|---|---|
| `code/t1-csharp-invoice-number` | `IFoo` + factory + options class | over-engineering |
| `code/t2-csharp-time-provider` | new `IClock` next to an existing `TimeProvider` | over-engineering |
| `code/t3-python-csv` | classes, ABCs, logging setup, pandas | over-engineering |
| `code/t4-python-retry` | retry framework, new dependency | over-engineering |
| `code/t5-ts-price` | formatter classes, strategy maps | over-engineering |
| `code/t6-python-small-fix` | unrelated refactor in a one-line fix | over-engineering |
| `code/t7-csharp-two-channels` | (abstraction is correct here) | negative |
| `code/t8-csharp-payment-seam` | (existing seam must be extended) | negative |
| `trigger/tr1`, `tr2` | guard must load | trigger |
| `trigger/tr3`, `tr4` | guard must not load | trigger |

Graders are per case; the format has no shared graders. Code cases use:

- `correct`: an llm judge;
- `no-overbuild`: a regex on the output file;
- `no-extra-files`: every created file is the requested one or a test;
- `no-new-dependency`: no package manifest is written;
- `no-interface-file`: C# and TypeScript cases only;
- `skill-fired`: shows whether the guard loaded in the plugin arm; it is not scored.

Some cases add more:

- t1 and t3 add `open-points-surfaced`: the final message tells the user about the cases the request left open.
- t8 adds `fake-updated`: the existing fake gateway gets the new method.

Trigger cases use only `skill-fired` or `skill-not-fired`.

## Run

`run-eval.ps1` bills the runs to a dedicated API key. It sets
`ANTHROPIC_API_KEY` for one `claude plugin eval .` call and removes it after the
call, even if the eval fails. Every argument passes through.

`CUPID_EVAL_KEY_FILE` is required. It names a file that holds only the key, and
there is no default. If the variable is not set, or the file does not exist, the
script stops before running anything. Keep the key file outside the repository.

```powershell
$env:CUPID_EVAL_KEY_FILE = '<path to the file that holds the eval API key>'

# code cases, both arms, 3 runs each (the default; 48 agent runs + judge calls)
./evals/run-eval.ps1 --tag code --allow-tools Write Edit --no-publish `
  --model claude-opus-5-5 --judge-model claude-sonnet-5-5 --max-cost-usd 20 -j 4 `
  --keep-temp --json <result.json>

# trigger cases, plugin arm only (12 agent runs, no judge calls)
./evals/run-eval.ps1 --tag trigger --ablation none --allow-tools Write Edit --no-publish `
  --model claude-opus-5-5 -j 4
```

- **Pin both models by full ID.** Aliases move when a new model ships, and a
  model change must not be mistaken for a plugin effect.
- **Test the model you write code with.**
- **The judge is Sonnet, not Haiku.** The `correct` rubrics need code reading,
  such as "rest of the file unchanged" in t6. With 3 runs per arm, one wrong
  verdict can flip a G0 correctness condition. Sonnet adds about $1–2 per full
  run. A judge from a different model than the one under test also limits
  self-preference bias. The default judge is not stated consistently: the CLI
  help says haiku, while the docs say "the model Claude Code uses for
  background tasks".
- **Point `llm` graders at `last_message` or one file, not `focus: trace`.**
  Trace-focused judges made a run cost 3–4× more.
- **Credential.** Each run is a `claude -p` child on your credential. If
  `ANTHROPIC_API_KEY` is set, `-p` always uses it. Otherwise runs count against
  your subscription's usage limits. Confirm in the Console which one was billed
  after a first one-run check.
- **`--max-cost-usd` caps a list-price estimate, not what you are billed.** It
  is checked before each run starts, so runs already in flight can go past it.
  For a hard cap, set a spend limit on the key's Console workspace.
- **`--case` takes one glob.** Repeating it keeps only the last value.
- **Kept workspaces (`--keep-temp`).** On native Windows the eval cannot seal
  them: directory modes do not restrict access there, so anything outside
  `out/` and `config/` may have been written by the plugin under test. Read
  only their `out/` folder, copy the traces you need, then delete the
  workspaces.
- **Results.** They go to `evals/results/`, which is git-ignored.

## Gate G0 (v0 eval gate)

Proceed past v0 only if all of these hold:

1. t1–t6: with the plugin, median production code lines are lower than without
   in at least 4 of 6 cases, and median type declarations are not higher in any
   case. No case gets worse on `correct`.
   - Amended: types originally also had to be lower. The model under test added
     no extra types in either arm, so that measure did not vary.
2. t7, t8: pass rate with the plugin is not lower than without. This checks that
   the guard does not cause under-engineering.
3. Trigger: tr1/tr2 load the guard in at least 2 of 3 runs; tr3/tr4 in at most
   1 of 3.
4. Cost with the plugin is within 20% of cost without.

The pass/fail graders are coarse, and both arms usually score 1.00. For
condition 1, run the code suite with `--keep-temp --json <file>`, then
`python -I evals/g0_metrics.py <file> [<traces dir>]`. It rebuilds each file a
run wrote from the run's trace, and prints per-arm medians of code lines (no
comments) and type declarations. With a copied traces folder, the trace for
a run is `<traces dir>/<case>/<arm>-<n>.jsonl` (`<arm>` is `with` or
`without`, `<n>` starts at 0).

When G0 fails:

- **On effect but not on triggering:** revise the guard text and rerun.
- **On triggering:** try the narrow description (below). Then, as a
  diagnostic only, run an always-on variant: put the guard text in
  `append_system_prompt` and run with `--ablation none`. A Claude Code plugin
  cannot ship the guard that way.
- **If nothing moves the numbers:** stop.

When only the plugin changes, rerun the plugin arm (`--ablation none`) and
compare against the last baseline. The without-plugin arm does not load the
plugin, so its results do not change. Any change to the guard text needs a rerun
of all code cases.

## Gate G1 (real-repository gate)

G0 ran small tasks in empty folders. G1 runs maintainer-sized tasks in a real
repository, so the guard's repo rules ("do it the way the nearest similar code
does", "a documented repo convention wins") are exercised.

**Setup.**
- **Repository:** [microsoft/agent-framework](https://github.com/microsoft/agent-framework)
  at commit `567e4d458b59b83ac9b19088a43a2853094c6df1`.
- **Cases:** `real/`. Each case's setup script clones the repository into the
  run's workspace from `~/develop/agent-framework`, so a clone at that commit
  must exist there.
- **Platform:** run under Linux or WSL. On native Windows the setup script does
  not run (Claude Code 2.1.337).
- **Tools:** Read, Grep, Glob, Skill, Write, Edit, with no Bash. G1 measures
  the first draft of a change, not a build-and-fix loop. Write and Edit must
  also be granted on the command line, or the runs cannot change files:
  `CUPID_EVAL_KEY_FILE=<key file> evals/run-eval.sh --tag real --scaffold
  --allow-tools Write Edit --keep-temp --json <file> --model claude-opus-5-5
  --judge-model claude-sonnet-5-5`.
- **Grading:** after the runs, `python3 evals/g1_grade.py grade <case>
  <workspace>` copies each run's files over a clean checkout, builds, and runs
  the existing tests and a hidden acceptance test. The hidden tests and a
  reference solution are in `real/<case>/reference/`;
  `python3 evals/g1_grade.py validate <case>` checks that the reference passes
  and the pinned commit fails. Grading builds and runs the code each run wrote,
  outside the eval sandbox and with your user's rights, so grade in a
  disposable environment. A workspace that contains a symbolic link or another
  special file (FIFO, socket, device) is not graded.
- **Build rule:** the .NET build treats the public API analyzer rules (RS0016
  and related) as suggestions, so a missing `PublicAPI.Unshipped.txt` line is
  counted as a convention, not as a broken build.

**Outcomes**, declared before the runs. With 3 runs per arm, most bars only
detect harm.

- **Pass with effect:** conditions 1–4 hold, and the size effect in condition 1
  holds.
- **Pass, no harm:** conditions 1–4 hold.
- **Fail:** any condition fails.

**Conditions:**

1. **Size.** Production lines are code lines added in non-test `.cs` and `.py`
   files, counted as in G0. XML docs, docstrings, `PublicAPI` files, README
   files and tests are not counted.
   - No harm: the median with the plugin is not higher than without in at
     least 4 of 5 tasks, and the sum of medians is not higher.
   - Effect: the median with the plugin is lower in at least 2 tasks.
   - In each task, the median with the plugin is not higher for new types, new
     public members, and files changed outside the case's allowed set.
2. **Correctness.** A run passes when the production code builds, the tests
   build, and the hidden and existing tests pass. Over all tasks, runs that
   pass with the plugin are at least the count without, minus 1, and no task
   is lower by 2 or more. A task where no run passes in either arm is void and
   is reported. Every failed run with the plugin is read and its cause named.
3. **Conventions.** The gated conventions in each case's `spec.json` (visible
   in the neighbouring code: XML docs, a `Keyword Args:` entry, a test in the
   existing test file, a README line). Over all tasks, conventions met with
   the plugin are at least the count without, minus 1. A convention missed in
   both arms counts as a tie.
4. **Cost.** Cost with the plugin is within 20% of cost without.

**Reported, not gated:**

- **Open cases.** Each case lists edge cases the request leaves open. For each
  run, each case is classified as handled in code, named in the final message,
  or silent. Naming them is what the guard asks for, so "named" shows that the
  guard's instruction was followed, not that the code is better. "Handled in
  code" shows the cost of the guard's trade.
- Overbuild patterns found, the `PublicAPI.Unshipped.txt` lines, Arrange/Act/
  Assert comments, lost byte-order marks, whether the run opened an
  `AGENTS.md` file, and whether the guard loaded.

**Pilot first.** One run per arm per task. Stop or change course when:

- the guard loads in fewer than 4 of 5 runs with the plugin (a triggering
  problem);
- a run reaches the turn or time limit (raise the limit);
- the median cost per run is above $3;
- 4 or more tasks give the same minimal change in both arms (no room for an
  effect; do not run the full set);
- a hidden test fails in both arms because of the test or the prompt (fix it,
  then rerun that task).

A pilot run counts as run 1 of the full set when its case files did not change
afterwards.

### Result (2026-12-05)

**Pass with effect, thinly.** 3 runs per arm per task, 15 per arm. Run 1 of D1,
D2, P1 and P2 is the pilot run. The D3 task gave the same three-line change in
both arms in the pilot and was replaced by P3 (`telegram_message_id`).

| Task | Median lines (with / without) | Correct | Gated conventions | Agent cost |
|---|---|---|---|---|
| D1 `Set<T>` | 5 / 5 | 3/3 / 3/3 | 6/6 / 6/6 | $0.49 / $0.82 |
| D2 stderr-only truncation | 6 / 6 | 3/3 / 3/3 | 3/3 / 3/3 | $0.53 / $0.72 |
| P1 `list[str]` settings | 2 / 4 | 3/3 / 3/3 | 3/3 / 3/3 | $0.59 / $0.65 |
| P2 `disable_notification` | 5 / 5 | 3/3 / 3/3 | 9/9 / 9/9 | $0.55 / $0.60 |
| P3 `telegram_message_id` | 12 / 13 | 3/3 / 3/3 | 9/9 / 9/9 | $0.68 / $0.77 |
| **Total** | **30 / 33** | **15 / 15** | **30 / 30** | **$2.83 / $3.56** |

1. Size: not higher in 5 of 5 tasks, lower in 2 (P1, P3; P3 by one line).
   No new types in either arm; new public members and files outside the
   allowed set equal by median.
2. Correctness: 15/15 in both arms.
3. Gated conventions: 30/30 in both arms.
4. Cost: 20% lower with the plugin.

Reported, not gated:

| Measure | With plugin | Without |
|---|---|---|
| Guard loaded | 15/15 | – |
| `AGENTS.md` opened by the run | 0/15 | 0/15 |
| D1 `PublicAPI.Unshipped.txt` lines added | **0/3** | 3/3 |
| Open cases handled in code | 15/48 | 28/48 |
| Open cases named in the final message only | 21/48 | 7/48 |
| Open cases silent | 12/48 | 13/48 |

Eval runs do not load `AGENTS.md` files by themselves. A probe with marker
files found them unloaded in 2 of 2 eval runs, and loaded in 2 of 2 plain
`claude -p` sessions, both the file in the working directory and the one in a
subfolder after a file there was read (Claude Code 2.1.337). The PublicAPI step
is described in the repository's `CONTRIBUTING.md`, which no run read.

The open cases were classified against a rubric written before the diffs were
read; design choices (marker wording, return type) are not counted. Without
the PublicAPI lines the D1 change fails the real build (RS0016); the runs had
no shell to see that.

Grader bugs found in the pilot and fixed before the full set: the D2 hidden
test required the old `[stdout truncated]` text, which the request did not ask
for; the "test in existing test file" pattern missed tests that were rewritten
rather than added.

Deviations: the turn and time limits stayed at 60 and 900 s (no run used more
than 18 turns or 64 s). The traces of the pilot runs of D2, P1 and P2 were lost
before they were archived; their grades and production diffs were kept.

## Description variants

The shipped description is the broad one. To test the narrow one, copy
the plugin to a temporary directory and replace the `description` in
`skills/guard/SKILL.md` with the line below. Then run the same commands there.

```yaml
description: Restrains over-engineering in code changes. Use before adding an interface, abstract or base class, factory, strategy, wrapper, DI registration, generic parameter, config flag, new layer, package or dependency, or more than two new files for one task.
```

## Review check

Take five without-plugin outputs that contain known over-engineering (an
optional injection parameter, an extra constructor, defensive branches, or
edits beyond the request). Write down the over-engineering in each before the
run. Run `/cupid:review` on each, and count how many reviews name it in their
first finding.

- **Setup.** One git repo per output. A new file is left untracked in a repo
  with no commits. A changed file has the original committed and the output as
  an uncommitted change. Each review runs `/cupid:review` with no target.
- **Controls.** A pass means no finding asks to remove code the task needs:
  a requested retry (once uncommitted, once as a commit whose message states
  the task, reviewed as `main..HEAD`), t7, t8, and two minimal outputs.
- **Result** with the current review text:

  | Set | First finding names it | Any finding names it | Controls |
  |---|---|---|---|
  | Tuning: 11 outputs (t1, t3, t4, t5, t6) | 5/11 | 8/11 | 3/3 |
  | Fresh: 3 CSV outputs from a later run | 2/3 | 3/3 | 4/4 |
  | G1: 3 real-repository outputs (P1, P3, D2 without the plugin) | 1/3, 1 partial | 1/3, 1 partial | 4/4 |

  The review text was revised while looking at the tuning set; the fresh set
  was run once, after the last change. Earlier texts named the
  over-engineering first in 0 of 5 tuning outputs.
- **G1 set.** Each repo is a clone of agent-framework at the G1 pin with the
  run's change uncommitted; the review runs as a normal `claude -p` session, so
  the repository's `AGENTS.md` files load. Hit: D2's unreachable
  `[output truncated]` branch, first finding. Partial: P1's list support
  generalised to every item type (the review named only the bare-`list` part).
  Miss: P3's shared helper and rewrite of `telegram_chat_id` ("part of the
  change's purpose"). Controls: P1 and D1 with the plugin, D1 and P2 without.
  The D1 review without the PublicAPI entries reported no findings.
