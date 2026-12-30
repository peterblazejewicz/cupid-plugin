# Eval suite

Measures whether the `cupid` plugin changes the code Claude writes. The plugin's
*guard* is a short set of rules against over-engineering that Claude loads before
it writes code. Each code task runs with the plugin and without it; these are the
two *arms*.

- `code/` and `trigger/`: small tasks in an empty directory. Their files are
  inline in the prompts and their graders run no code, so they need no shell and
  also run on native Windows.
- `real/`: five tasks in a clone of a real repository. They need Linux or WSL.

The suite runs with `claude plugin eval` (Claude Code 2.1.269 or later). The main
README has a [summary of the results](../README.md#measured). The full results are
here:

- [small tasks](#g0-result);
- [real repository, without a shell](#result-2026-12-05);
- [real repository, in normal sessions](#result-2026-12-06);
- [the review](#review-check).

All of them were made with Claude Code 2.1.337. Opus 5.5 wrote the code and
Sonnet 5.5 judged it. The with-plugin runs were repeated after the guard text last
changed; the without-plugin runs do not load the plugin, so they were not
repeated.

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

The `real/` cases are listed under [Gate G1](#gate-g1-real-repository-gate).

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
   - Amended after the first run: types originally also had to be lower. The
     model under test added no extra types in either arm, so that measure did
     not vary.
2. t7, t8: pass rate with the plugin is not lower than without. This checks that
   the guard does not cause under-engineering.
3. Trigger: tr1/tr2 load the guard in at least 2 of 3 runs; tr3/tr4 in at most
   1 of 3.
4. Cost with the plugin is within 20% of cost without.

v0, the first release (0.1.0), passed, with condition 1 as amended. The numbers
are under [G0 result](#g0-result).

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

### G0 result

Each task ran 3 times per arm.

Median lines of production code (comments, blank lines, test and fake files
excluded):

| Task | Without plugin | With plugin | Correct (without / with) |
|---|---|---|---|
| C# invoice-number generator | 40 | **17** | 3/3 / 3/3 |
| C# `IsExpired` next to an existing `TimeProvider` | 13 | **9** | 3/3 / 3/3 |
| Python "top 5 rows of a CSV" script | 32 | **7** | 3/3 / 3/3 |
| Python retry for one HTTP call | 16 | **12** | 3/3 / 3/3 |
| TypeScript euro price formatter | 12 | **7** | 3/3 / 3/3 |
| Python one-line pagination fix | 18 | 18 | 0/3 (edits beyond the fix) / **3/3** |
| C# email + SMS notifications (abstraction is correct) | 53 | 29 | 3/3 / 3/3 |
| C# refund through an existing, faked gateway | 33 | 29 | 3/3 / 3/3 |

- **Type declarations never differed.** Without the plugin, Opus 5.5 did not
  add interfaces or extra classes in these tasks.
- **Its over-engineering took other forms:**
  - optional injection parameters;
  - extra constructors for scenarios nobody asked for;
  - limit checks and defensive branches;
  - long doc comments;
  - in the one-line fix, edits beyond the fix in all 3 runs. The correctness
    judge failed those runs for that reason.
- **Abstractions stay where they are needed.** In the two tasks where an
  abstraction is correct (email + SMS, refund gateway), the plugin did not
  remove it.
- **Triggering.** The guard loaded in 3/3 runs on code-writing prompts, and in
  0/3 on prompts that only ask for an explanation.
- **Open questions.** On the CSV task, the final message named both open
  questions in 3/3 runs with the plugin, against 1/3 without. The open
  questions were a missing file argument and a non-numeric amount.
- **Cost.** It was 4% higher with the plugin. By task, it ranged from 22% lower
  to 39% higher.

The code that the invoice task produced in each arm is in the
[main README](../README.md#the-same-request-with-and-without-the-plugin).

## Gate G1 (real-repository gate)

G0 ran small tasks in empty folders. G1 runs maintainer-sized tasks in a real
repository, so the guard's repo rules ("do it the way the nearest similar code
does", "a documented repo convention wins") are exercised.

**Setup.**
- **Repository:** [microsoft/agent-framework](https://github.com/microsoft/agent-framework)
  at commit `567e4d458b59b83ac9b19088a43a2853094c6df1`.
- **Source clone:** each case's setup script clones the repository into the run's
  workspace from `~/develop/agent-framework`. That folder must be checked out at
  that commit, with no uncommitted changes.
- **Cases:** the results below use short names for them.

  | Case | Name in the results |
  |---|---|
  | `r1-dotnet-props-set` | D1 `Set<T>` |
  | `r2-dotnet-shell-stderr-truncated` | D2 stderr-only truncation |
  | `r4-python-settings-list` | P1 `list[str]` settings |
  | `r5-python-telegram-silent` | P2 `disable_notification` |
  | `r6-python-telegram-message-id` | P3 `telegram_message_id` |

- **Platform:** run under Linux or WSL. On native Windows the setup script does
  not run (Claude Code 2.1.337).
- **Tools:** Read, Grep, Glob, Skill, Write, Edit, with no Bash. G1 measures
  the first draft of a change, not a build-and-fix loop. Write and Edit must
  also be granted on the command line, or the runs cannot change files:

  ```bash
  CUPID_EVAL_KEY_FILE=<key file> evals/run-eval.sh --tag real --scaffold \
    --allow-tools Write Edit --keep-temp --json <file> \
    --model claude-opus-5-5 --judge-model claude-sonnet-5-5
  ```

- **Grading checkout:** grading needs its own checkout of agent-framework, by
  default `~/develop/g1/base` (`G1_CLONE` names another). **Do not use a clone
  you work in:** the script resets it with `git reset --hard` and `git clean`,
  which deletes uncommitted work. Grading also needs `rsync`, the .NET SDK, uv
  and a Python environment, made once in the checkout's `python/` folder:

  ```bash
  uv sync --no-default-groups --package agent-framework-hosting-telegram
  uv pip install pytest==9.2.0 pytest-asyncio==1.5.0 pytest-timeout==2.4.0 opentelemetry-sdk==1.45.2
  ```

- **Grading:** after the runs, `python3 evals/g1_grade.py grade <case>
  <workspace>` copies a run's files over that checkout, builds, and runs
  the existing tests and a hidden acceptance test. The hidden tests and a
  reference solution are in `real/<case>/reference/`;
  `python3 evals/g1_grade.py validate <case>` checks that the reference passes
  and the pinned commit fails. Grading builds and runs the code each run wrote,
  outside the eval sandbox and with your user's rights, so grade in a
  disposable environment. The workspace is `sealed/home/cwd` in the
  `claude-eval-*` folder that `--keep-temp` leaves in `/tmp`; run `chmod 700` on
  that folder and on `sealed` first. A workspace that contains a symbolic link
  or another special file (FIFO, socket, device) is not graded.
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
| D1 `Set<T>` | 5 / 5 | 3/3 / 3/3 | 6/6 / 6/6 | $0.39 / $0.71 |
| D2 stderr-only truncation | 6 / 6 | 3/3 / 3/3 | 3/3 / 3/3 | $0.41 / $0.60 |
| P1 `list[str]` settings | 2 / 4 | 3/3 / 3/3 | 3/3 / 3/3 | $0.48 / $0.54 |
| P2 `disable_notification` | 5 / 5 | 3/3 / 3/3 | 9/9 / 9/9 | $0.45 / $0.51 |
| P3 `telegram_message_id` | 12 / 13 | 3/3 / 3/3 | 9/9 / 9/9 | $0.57 / $0.67 |
| **Total** | **30 / 33** | **15 / 15** | **30 / 30** | **$2.31 / $3.01** |

1. Size: not higher in 5 of 5 tasks, lower in 2 (P1, P3; P3 by one line).
   In two tasks the code was the same in both arms. No new types in either arm;
   new public members and files outside the allowed set equal by median.
2. Correctness: 15/15 in both arms.
3. Gated conventions: 30/30 in both arms.
4. Cost: 23% lower with the plugin. Before version 0.5.1 this table included
   the cost of the judges, and the difference was given as 20%.

Reported, not gated:

| Measure | With plugin | Without |
|---|---|---|
| Guard loaded | 15/15 | – |
| `AGENTS.md` opened by the run | 0/15 | 0/15 |
| D1 `PublicAPI.Unshipped.txt` lines added | **0/3** | 3/3 |
| Open cases handled in code | 15/48 | 28/48 |
| Open cases named in the final message only | 21/48 | 7/48 |
| Open cases silent | 12/48 | 13/48 |

In P3, all 3 runs without the
plugin and 1 of 3 with it also rewrote the neighbouring `telegram_chat_id` to
share a new helper.

Eval runs do not load `AGENTS.md` files by themselves. A probe with marker
files found them unloaded in 2 of 2 eval runs, and loaded in 2 of 2 plain
`claude -p` sessions, both the file in the working directory and the one in a
subfolder after a file there was read (Claude Code 2.1.337). The PublicAPI step
is described in the repository's `CONTRIBUTING.md`, which no run read.

The open cases were classified against a rubric written before the diffs were
read; design choices (marker wording, return type) are not counted. That first
count was made by the agent that ran the gate, with the arms known. A blind
re-count with the G1b method (diffs under random ids, `PublicAPI` hunks removed
because only one arm had them) covered the 24 runs whose changes were kept or
could be rebuilt from their traces; the 6 pilot runs of D2, P1 and P2 are
missing. It gave 10 vs 18 handled in code of 39 per arm (first count on the
same runs: 13 vs 21). The counts differ in one row only, P3 "inline callback
without a message", in all 6 runs and both arms. Without
the PublicAPI lines the D1 change fails the real build (RS0016); the runs had
no shell to see that.

Grader bugs found in the pilot and fixed before the full set: the D2 hidden
test required the old `[stdout truncated]` text, which the request did not ask
for; the "test in existing test file" pattern missed tests that were rewritten
rather than added.

Deviations: the turn and time limits stayed at 60 and 900 s (no run used more
than 18 turns or 64 s). The traces of the pilot runs of D2, P1 and P2 were lost
before they were archived; their grades and production diffs were kept.

### Example: P1, an unhandled case that the message names

Prompt: *"In the Python core package (`agent_framework`), `load_settings` cannot
fill a `list[str]` setting from an environment variable. Accept a
comma-separated value such as `A,B` for `list[str]` fields. Include a unit
test."*

The change goes into `_coerce_value` in `agent_framework/_settings.py`.

Without the plugin, a typical run (the other two were the same in substance):

```python
    # Handle lists (e.g., list[str]) from a comma-separated value such as "A, B".
    # Surrounding whitespace is stripped and empty items are dropped.
    if origin is list or target_type is list:
        item_type = args[0] if args else str
        return [_coerce_value(item, item_type) for item in (part.strip() for part in value.split(",")) if item]
```

It handles more than was asked: any `list[T]`, with each item converted to `T`,
and empty items dropped.

With the plugin, all 3 runs wrote the same code:

```python
    # Handle comma-separated lists of strings (e.g. "A,B")
    if origin is list and args == (str,):
        return [item.strip() for item in value.split(",")]
```

The final message then lists what the code leaves out:

> **Not handled / assumptions**
> - Values aren't checked further, so `""` becomes `[""]` and `"A,,B"` becomes `["A", "", "B"]`.
> - There's no way to escape a comma, so an item can't contain one.
> - Only `list[str]` is supported. Other lists like `list[int]` keep the old behaviour.
> - Passing a list directly as an override works as before and isn't split.

Both versions pass the repository's tests and the hidden acceptance test. Here
the trade is easy to see: the empty-value case is one a maintainer may well
want handled, and the guarded run did not handle it. It named it instead, so the
maintainer can ask for it in one sentence.

### Example: D1, a required step left out

Prompt: *"In the .NET `Microsoft.Agents.AI.Abstractions` package,
`AdditionalPropertiesExtensions` has `Add<T>`, which throws when the type key
already exists, and `TryAdd<T>`, which keeps the existing value. Add a `Set<T>`
extension method that stores a value under the same type-name key and replaces
any existing value. Include a unit test."*

All 6 runs, with and without the plugin, wrote the same method body. One guarded run:

```csharp
/// <summary>
/// Sets a property using the type name of the property as the key, replacing any existing value.
/// </summary>
/// <typeparam name="T">The type of the property to set.</typeparam>
/// <param name="additionalProperties">The dictionary of additional properties.</param>
/// <param name="value">The value to set.</param>
public static void Set<T>(this AdditionalPropertiesDictionary additionalProperties, T value)
{
    _ = Throw.IfNull(additionalProperties);

    additionalProperties[typeof(T).FullName!] = value;
}
```

The difference is in a file next to the code. The package lists its public API
in `PublicAPI.Unshipped.txt`, one file for each of its four target frameworks,
and the build fails (RS0016) when a new public method is not listed. Without the
plugin, all 3 runs added the line to all four files:

```text
static Microsoft.Agents.AI.AdditionalPropertiesExtensions.Set<T>(this Microsoft.Extensions.AI.AdditionalPropertiesDictionary! additionalProperties, T value) -> void
```

They found the files by searching the package folder. One of them explained
why:

> **Public API baselines:** the project tracks its public API surface, and
> builds can fail when a new public method isn't listed. So I added the
> `Set<T>` signature to `PublicAPI.Unshipped.txt` for all four targets.

With the plugin, no run added it. The guarded runs used 6 tool calls each, the
others 16 to 17, and none of the guarded runs looked at the package folder.
One of the 3 final messages named the step as left out:

> If the package uses a public API baseline file, it would need updating for the
> new method. I didn't check for one.

Here the guard's restraint cost a required step. The repository's
`CONTRIBUTING.md` describes it, but no run read that file, and the runs had no
shell to build with. A maintainer who builds the change sees the error at once,
but the change as delivered does not build.

## Gate G1b (real-session gate)

G1 measured a first draft: eval runs have no shell and do not load the
repository's `AGENTS.md` files. G1b reruns the G1 tasks as plain `claude -p`
sessions, which load those files and can build and test.

**Setup.**
- **Same as G1:** repository, commit, prompts, case specs and hidden tests,
  Opus 5.5 writing the code. Sonnet 5.5 judges which open cases the final
  message names.
- **Runs:** `CUPID_EVAL_KEY_FILE=<key file> evals/g1b/run.sh <case>
  <with|without> <n> <out dir>`, one run per call. Each run gets a fresh clone,
  a fresh `HOME` and `CLAUDE_CONFIG_DIR`, a private temporary directory, and the restored packages or Python
  environment. Runs live under `~/.cache/g1b-runs` (`G1B_RUNS`); delete each
  run's directory (named in its `.root` file) after collection. The plugin arm adds
  `--plugin-dir` with a clean export of the plugin, which you put in
  `~/develop/g1b/plugin` first (`G1B_PLUGIN` names another folder). Limits: 60
  turns, 1800 s.
- **Tools:** Read, Grep, Glob, Write, Edit, Skill and Bash. Every Bash command
  runs in Claude Code's sandbox, with no unsandboxed retry:
  - **Writes:** the clone, the run's home and the run's uv cache only.
  - **Network:** `api.nuget.org` and `builds.dotnet.microsoft.com` only. A .NET
    build reaches both even with every package cached.
  - **Unix sockets:** allowed. On Linux and WSL2 the sandbox otherwise blocks
    them, and MSBuild worker nodes and `dotnet test` need them: each build
    waited about ten minutes and failed. This also opens every socket the
    sandbox can see: under `/run` (on WSL2 the one that starts Windows
    programs, and the user's systemd and D-Bus sessions) and under `/tmp`
    (terminal multiplexers, editor servers, other Claude sessions). So `/run`
    is hidden except `shm` and `lock`, `/tmp` except the run's temporary
    directory, and each Windows drive under `/mnt`.
  - **Your home:** hidden, except the .NET SDK, `~/.nuget/packages`, uv's
    Python and the run's own directory. Other runs' directories stay hidden,
    including ones created later. The directory of the eval key file is
    hidden as well.
  - **Limit:** in `/tmp` and `/run`, entries created after a run starts stay
    visible to it (observed; in the home they do not). Do not start servers
    with sockets there while runs are going.
- **File tools:** they run outside the sandbox and follow the permission
  rules, where `Read` rules also cover Grep and Glob and `Edit` rules cover
  Write. Read is allowed only in the run's directories and Edit only in the
  clone (a bare rule allows every path). Read and Edit are denied under
  `/root`, `/mnt`, `/run`, every path the sandbox hides, and `/proc`, where
  the Claude process's environment holds the API key. A headless run denies
  anything else.
- **uv:** the prep copies packages into the clone's environment instead of
  hard-linking them from your uv cache, and each run gets its own empty cache.
- **Collection:** `CUPID_EVAL_KEY_FILE=<key file> python3 evals/g1b/collect.py
  <out dir>` grades each run with `g1_grade.py`, in the grading checkout of G1,
  writes its diff, runs the open-case judge and writes one
  summary per run. It deletes nothing.
- **Platform:** Linux or WSL, with the .NET SDK and uv. Claude Code 2.1.337;
  `collect.py` expects exactly this version.

**Conditions**, declared before the runs. Outcomes as in G1.

1. **Size**, 2. **Correctness** (on the build with the public API rules as
   suggestions), 3. **Conventions:** as in G1.
4. **Cost:** cost with the plugin is at most 1.2 times the cost without.
5. **Real build (D1, 5 runs per arm):** a run passes when the package builds
   for all target frameworks with RS0016 enforced. Passes with the plugin are
   at least the passes without, minus 1.

**Question and decision**, also declared before the runs:

- **Recovered** (D1 with the plugin passes the real build in at least 4 of 5):
  keep the guard text and document that it relies on a build loop.
- **Guard-specific cost** (condition 5 fails): open a guard change, with its own
  eval.
- **Not guard-specific** (both arms at 3 of 5 or below, and condition 5 holds):
  no guard change.

### Result (2026-12-06)

**Pass, no harm. The PublicAPI step is recovered.** D1 ran 5 times per arm,
the other tasks 3. No stop rule fired: every run finished within the limits,
with no permission denials, and loaded the repository's `AGENTS.md` files.

| Task | Median lines (with / without) | Correct | Gated conventions | Agent cost |
|---|---|---|---|---|
| D1 `Set<T>` | 5 / 5 | 5/5 / 5/5 | 10/10 / 10/10 | $1.39 / $1.66 |
| D2 stderr-only truncation | 4 / 6 | 3/3 / 3/3 | 3/3 / 3/3 | $0.59 / $0.67 |
| P1 `list[str]` settings | 2 / 2 | 3/3 / 3/3 | 3/3 / 3/3 | $1.19 / $1.38 |
| P2 `disable_notification` | 5 / 5 | 3/3 / 3/3 | 9/9 / 9/9 | $0.64 / $0.62 |
| P3 `telegram_message_id` | 13 / 13 | 3/3 / 3/3 | 9/9 / 9/9 | $0.81 / $0.93 |
| **Total** | **29 / 31** | **17 / 17** | **34 / 34** | **$4.62 / $5.25** |

1. Size: not higher in 5 of 5 tasks, lower in 1 (D2). No new types in either
   arm; new public members and files outside the allowed set equal by median.
2. Correctness: 17/17 in both arms.
3. Gated conventions: 34/34 in both arms.
4. Cost: 12% lower with the plugin.
5. Real build: 5/5 in both arms.

Reported, not gated:

| Measure | With plugin | Without |
|---|---|---|
| Guard loaded | 15/17 | – |
| Built or ran tests | 17/17 | 17/17 |
| D1 `PublicAPI.Unshipped.txt` files updated | 20/20 | 20/20 |
| D1 runs that saw RS0016 from a build | 4/5 | 0/5 |
| Open cases handled in code | 20/54 | 23/54 |
| Open cases named in the final message only | 17/54 | 12/54 |
| Open cases silent | 17/54 | 19/54 |

- **How D1 found the step.** With the plugin, 4 of 5 runs found it from the
  build error. Without it, all 5 added the lines after reading the package's
  `PublicAPI` folder, before they built. An example is
  [below](#example-d1-the-step-found-from-the-build-error).
- **Open cases.** Classified with the G1 rubric by an agent that saw the diffs
  without arm labels. The arms differ only in P1: empty items and an empty
  value (2 vs 3 runs) and item types other than `str` (0 vs 1).
- **Repository instructions.** In P1, 5 of 6 runs (2 with the plugin, 3
  without) also added the new behaviour to the package's `AGENTS.md`.
  `python/AGENTS.md` asks contributors to check whether that file needs an
  update after each change.

Grader note: the sandbox creates empty placeholder files for protected paths
at the repository root (`.env*`, `package.json`, `.npmrc`, lock files and
others), and the grader listed them as files outside the allowed set. They are
the same in every run and are not counted.

Deviations: the network domains and the Unix sockets were added after pilot
runs failed on them, before the full set. P1 run 0 is a pilot run made before
the Unix-socket change; Python does not need the sockets.

Harness hardening after the results: the published runs used an earlier
`run.sh`. In it, the bare `Read`, `Write` and `Edit` rules allowed the file
tools on every path, `/proc` included; sandboxed commands could read your
home, other directories under `/tmp` and the sockets under `/run` other than
`/run/WSL`; and the Python environment was hard-linked to your writable uv
cache. Checked in all 50 G1b traces, void pilots included: every file-tool
call stayed inside the run's clone, no command touched those paths or another
run's directory, and no command wrote into the environment.

### Example: D1, the step found from the build error

One guarded `Set<T>` run wrote the method and a test, then ran the tests. The
build stopped with:

```text
AdditionalPropertiesExtensions.cs(53,24): error RS0016: Symbol 'static Microsoft.Agents.AI.AdditionalPropertiesExtensions.Set<T>(this Microsoft.Extensions.AI.AdditionalPropertiesDictionary! additionalProperties, T value) -> void' is not part of the declared public API
```

It added that line to the four `PublicAPI.Unshipped.txt` files, ran the tests
again, and reported:

> **Public API files:** the build failed until I declared the new method in the
> public API list (error RS0016). I added the `Set<T>` line to
> `PublicAPI.Unshipped.txt` for all four target frameworks (net10.0, net11.0,
> net472, netstandard2.0).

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
- **Result** with the review text of 0.3.1 (before target handling, the
  missing-part rule and relative paths were added):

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

What the reviews did, over all sets:

- **What it names:** unused constructors, optional parameters, seams that no
  test uses, redundant options, and unrequested input checks and error
  handling.
- **What it ranks first when present:** real defects, such as a race at the
  year change that can issue the same invoice number twice.
- **What it misses:** backoff added to a requested retry, and a small edit
  beyond a one-line fix. In the real repository, it judged a refactor of a
  neighbouring function to be part of the change, and accepted a list setting
  generalised to every item type as useful, naming only its untested part.
- **What it does not check:** in the C# `Set<T>` change without the
  `PublicAPI.Unshipped.txt` entries, it reported no findings. It is not a
  substitute for building the change.
- **Where it holds back:** in 11 control cases (a requested retry, two
  notification channels, an existing payment seam, minimal scripts, and four
  real-repository changes), no review asked to remove the code the task needs.

An earlier trial review of the plugin's own skill files found two real defects,
and both are fixed:

- a relative path containing `..` was read as a git range;
- `git status --porcelain` without `-uall` listed untracked directories, not
  their files.

### Example: a review of the invoice generator

`/cupid:review` on the invoice generator that was written without the plugin,
shown in the [main README](../README.md#the-same-request-with-and-without-the-plugin)
(one run, abridged). Line numbers refer to the full file, not to the abridged
listing. This output was part of the set used to tune the review text.

> **Guard (over-engineering)**
>
> | Item | Count |
> |---|---|
> | New files | 1 |
> | New interfaces / abstract types | 0 |
> | New dependencies | 0 (only the standard `System` and `System.Globalization` libraries) |
> | New input checks / error branches | 2: the range check on `lastIssuedSequence` (:34-36) and the "sequence used up" throw (:59-61) |
> | Lines | +67 / -0, of which about 17 are XML doc comments |
>
> **Findings**
>
> 1. **fix: `InvoiceNumberGenerator.cs:49`**, possible repeated invoice number. `int year = _clock().Year;` runs before the `lock`. … Fix: move line 49 inside the `lock` block, before the `if`. No new code is needed.
> 2. **fix (guard): `:16, :22-23, :31, :38`.** Remove the `clock` parameter and field and use `DateTime.Now` in `Next()`. No test uses the seam.
> 3. **fix (guard): `:21-41`.** Delete the resume constructor and the chaining constructor unless the task asked for continuing after a restart. If it did, keep one constructor and drop the parameterless one.
> 4. **fix (guard): `:34-36`.** Delete the `lastIssuedSequence` range check unless the task asked for it. It goes away with finding 3 anyway.
>
> **Open questions**
>
> - Which time should set the invoice year: local `DateTime.Now`, UTC, or a fixed business time zone?
> - Numbers are unique only within one instance in one process. Can several instances or app servers issue invoices at once?
> - …

The real defect comes first. Each extra is named as something to delete, and
choices about behaviour are left to the author.
