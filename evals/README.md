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

  The review text was revised while looking at the tuning set; the fresh set
  was run once, after the last change. Earlier texts named the
  over-engineering first in 0 of 5 tuning outputs.
