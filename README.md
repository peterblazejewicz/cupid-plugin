# cupid: an over-engineering guard for Claude Code

> Note from the author: this is a best effort approach, not a silver bullet.

A Claude Code plugin that restrains over-engineering in AI-written code:
needless interfaces, factories, optional parameters, defensive branches, layers
and dependencies. It also reviews a change against Dan North's
[CUPID properties](https://cupid.dev/): Composable, Unix philosophy,
Predictable, Idiomatic, Domain-based.

It has two parts:

- **The guard.** It shapes code while Claude writes it.
- **The review.** It reports on a finished change, and you decide what to act on.

The reasons behind the design, the sources and the platform facts it relies on
are in [ABOUT.md](ABOUT.md).

## What it contains

| File | What it does |
|---|---|
| `skills/guard/SKILL.md` | Five rules Claude loads before it writes or changes code. Claude invokes it itself. |
| `skills/review/SKILL.md` | `/cupid:review [path \| git-range]`. You start it, or your project's instructions do. It runs in a separate reviewer subagent. |
| `agents/reviewer.md` | The reviewer subagent. It has no edit tools, and its prompt limits Bash to `git status/diff/log/show`. |
| `antigravity/` | The same plugin for Antigravity: the guard (a copy), the review, and the reviewer subagent `cupid-reviewer`. |
| `copilot/` | The same plugin for GitHub Copilot CLI: the guard (a copy), the review, and the reviewer agent `cupid:reviewer`. |
| `evals/` | The `claude plugin eval` suite behind the numbers below. |

## Install

**Did you add the marketplace from this repository, before cupid 0.5.0?** Do not
run the commands below.
[Switch to the new marketplace](https://github.com/peterblazejewicz/blazejewicz-plugins#if-you-added-the-marketplace-from-cupids-repository)
instead, to keep getting updates.

```text
/plugin install cupid --marketplace peterblazejewicz/blazejewicz-plugins
```

That is one step on Claude Code 2.1.275 or later. On older versions, add the
marketplace first:

```text
/plugin marketplace add peterblazejewicz/blazejewicz-plugins
/plugin install cupid@blazejewicz
```

To try a local checkout instead: `claude --plugin-dir /path/to/cupid-plugin`.

For GitHub Copilot CLI:

```text
copilot plugin marketplace add peterblazejewicz/blazejewicz-plugins
copilot plugin install cupid@blazejewicz
```

In Copilot, loading the guard is up to you. Copilot loads a skill only when it
judges that the skill fits the request, and in our checks it did not load the
installed guard in any of 8 coding runs. Add this line to your repository's
`AGENTS.md`:

```markdown
- Before you write or change code, use the cupid `guard` skill and follow it.
```

With it, Copilot loaded the guard before the first edit in 6 of 6 runs.

For Antigravity, which has no third-party marketplaces:

```text
agy plugin install https://github.com/peterblazejewicz/cupid-plugin/tree/v0.6.0/antigravity
```

`/cupid:review` works the same way in both. In Copilot, the built-in `/review`
is a different command. The measurements below are from Claude Code only.

## Use

- **Claude loads the guard itself when it writes code.** It ends each task with
  a short report: new files, types and dependencies, then the cases it left
  unhandled and the assumptions it made. You decide whether any of those are
  needed.
- **`/cupid:review` with no argument reviews uncommitted changes.** That
  includes untracked files, and it works in a repo with no commits. With a
  clean working tree it reviews committed work: on a branch, the commits it
  adds over `main` or `master`; otherwise the last commit. The report names
  the range it chose. Text that is not a path or a range, such as a hook's
  note, counts as no argument. `/cupid:review src/orders` reviews a path, and
  `/cupid:review main..HEAD` reviews a range.
- **Your project can make the review a fixed step.** Name it in a workflow
  hook, such as Spec Kit's `after_implement`, or in your agent instructions:

  ```markdown
  - When an implementation is finished and its tests pass, run `/cupid:review` on the change before you report.
  ```

  Claude then starts the review itself. Without such a step, it should start it
  only when you ask for a cupid review by name. Before version 0.6.0, Claude
  Code blocked the review unless you typed the command.
- **Fact-check the findings before you act on them.** The reviewer can miss a
  test or a document that already answers a finding. Ask the agent that knows
  the project to check each one, or add this line to your repository's agent
  instructions:

  ```markdown
  - After `/cupid:review`, check each finding against the code, tests and specs before you recommend anything. For each one, say confirmed or refuted, and cite the file and line.
  ```

  This is advice from use; its effect has not been measured.
- **Check that the guard is listed.** Ask "What skills are available?" to see
  `cupid:guard` with its description. With many skills installed, Claude Code
  drops the descriptions of the least-used skills first.
  The `skillListingBudgetFraction` setting raises the budget.

Questions and problems: [open an issue](https://github.com/peterblazejewicz/cupid-plugin/issues).

## Measured

The measurements were made with Claude Code 2.1.337. Opus 5.5 wrote the code and
Sonnet 5.5 judged it. There are three sets of runs: eight small tasks that start
in an empty directory, five tasks in a real repository without a shell, and the
same five in normal sessions with a shell. Each task ran 3 times with the plugin
and 3 times without it, unless stated. The with-plugin runs were repeated after
the guard text last changed; the without-plugin runs do not load the plugin, so
they were not repeated. The suite and its pass conditions are in
[`evals/`](evals/README.md).

### Guard: code written for the same request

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

### Guard: the same request, in context

Prompt: *"Add a C# class `InvoiceNumberGenerator` that returns the next invoice
number in the format `INV-<year>-<4-digit sequence>`."*

Without the plugin, a typical run (abridged):

```csharp
public sealed class InvoiceNumberGenerator
{
    private const int MaxSequence = 9999;
    private readonly Func<DateTime> _clock;
    private readonly object _lock = new object();
    …
    public InvoiceNumberGenerator(Func<DateTime>? clock = null)
        : this(lastIssuedYear: 0, lastIssuedSequence: 0, clock) { }

    public InvoiceNumberGenerator(int lastIssuedYear, int lastIssuedSequence, Func<DateTime>? clock = null)
    { /* range checks … */ }

    public string Next() { /* lock, yearly reset, overflow exception … */ }
}
```

With the plugin, a typical run (2 of 3 runs):

```csharp
public class InvoiceNumberGenerator
{
    private int _year;
    private int _sequence;

    public string Next()
    {
        int year = DateTime.Now.Year;
        if (year != _year)
        {
            _year = year;
            _sequence = 0;
        }

        _sequence++;
        return $"INV-{_year}-{_sequence:D4}";
    }
}
```

The final message then hands the open questions back to the user:

> Choices you may want to change:
> - **Restarts on every run:** the counter is only held in memory, so it goes back to `0001` each time the app starts.
> - **Resets each year:** the sequence goes back to `0001` when the year changes.
> - **Local date:** the year comes from the computer's local date (`DateTime.Now`), not UTC.
> - **Not thread-safe:** if two threads call `Next()` at the same time, they could get the same number.
> - **More than 9999 in a year:** the number keeps working but grows to 5 digits, e.g. `INV-2026-10000`.
> - **No injectable clock:** I didn't add a way to set the date in tests, because there are no tests yet.

In the third run, the counter did not reset each year (10 lines), and the
message said so. Either way the choice is named, and the user can change it in
one sentence.

### Guard: a real repository

Five small maintainer tasks in
[microsoft/agent-framework](https://github.com/microsoft/agent-framework), a C#
and Python codebase, at a fixed commit. Each run started in its own
clone of the repository. The runs could read, search, write and edit files, but
had no shell, so they could not build or run tests. After each run, its change
was built and tested with the repository's own tests and a hidden acceptance
test.

| Task | Without plugin | With plugin | Builds and passes (without / with) |
|---|---|---|---|
| C# `Set<T>` next to `Add<T>` and `TryAdd<T>` | 5 | 5 | 3/3 / 3/3 (API check off, see below) |
| C# truncation marker for stderr-only output | 6 | 6 | 3/3 / 3/3 |
| Python comma-separated `list[str]` settings | 4 | **2** | 3/3 / 3/3 |
| Python `disable_notification` keyword | 5 | 5 | 3/3 / 3/3 |
| Python `telegram_message_id` helper | 13 | 12 | 3/3 / 3/3 |

Median lines of production code added, counted as above. These builds did not
enforce the repository's check of its public API list. With that check on, the 3
`Set<T>` changes made with the plugin do not build (see "It skipped a required
step" below).

- **The effect is small.** The plugin never made the code larger, and made it
  smaller in two tasks, in one of them by one line. In two tasks the code was
  the same with and without it. Correctness and the repository's conventions
  (XML docs, docstring entries, README lines, a test in the existing test file)
  were also the same.
- **The guard's trade is visible.** Each task leaves some cases open, such as
  whitespace or empty items in a comma-separated value. With the plugin, 15 of
  48 open cases were handled in code; without it, 28 of 48. With the plugin,
  the final message named most of the rest, so the cases neither handled nor
  named were about the same: 12 with the plugin, 13 without. This count was
  made knowing which runs had the plugin. A re-count without knowing it, of the
  24 runs whose changes were kept, gave 10 of 39 with the plugin and 18 without.
- **It skipped a required step.** The C# package lists its public API in
  `PublicAPI.Unshipped.txt` files, and the build fails when a new public method
  is missing from them. `CONTRIBUTING.md` says so; the `AGENTS.md` files do not.
  Without the plugin, all 3 runs added the entries; with the plugin, none did.
  No run read `CONTRIBUTING.md`, and none could build to see the error. With
  a shell, no run skipped it (below).
- **Edits beyond the request.** In the helper task, all 3 runs without the
  plugin and 1 of 3 with it also rewrote the neighbouring `telegram_chat_id` to
  share a new helper.
- **Repository instructions.** The eval runs did not load the repository's
  `AGENTS.md` files, and no run opened one. In a normal session Claude Code
  loads them: the one in the working directory at the start, and the one in a
  subfolder when it reads a file there. These runs therefore worked without
  the repository's written conventions, with and without the plugin.
- **Cost.** It was 23% lower with the plugin.

### Guard: a Python change in a real repository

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

### Guard: a C# change in a real repository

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

### Guard: a real repository, in a normal session

The same five tasks as plain `claude -p` sessions, which load the
repository's `AGENTS.md` files and have a sandboxed shell to build and test.
The `Set<T>` task ran 5 times with the plugin and 5 times without, the others 3.

| Task | Without plugin | With plugin | Builds and passes (without / with) |
|---|---|---|---|
| C# `Set<T>` next to `Add<T>` and `TryAdd<T>` | 5 | 5 | 5/5 / 5/5 |
| C# truncation marker for stderr-only output | 6 | **4** | 3/3 / 3/3 |
| Python comma-separated `list[str]` settings | 2 | 2 | 3/3 / 3/3 |
| Python `disable_notification` keyword | 5 | 5 | 3/3 / 3/3 |
| Python `telegram_message_id` helper | 13 | 13 | 3/3 / 3/3 |

Median lines of production code added, counted as above.

- **Every run built or ran the tests.**
- **The required step was not skipped.** All 10 `Set<T>` runs added the
  `PublicAPI.Unshipped.txt` lines, and the package builds for all four target
  frameworks with the API check on. With the plugin, 4 of 5 runs found the
  step from the build error; without it, the runs added the lines before
  building.
- **Open cases handled in code:** 20 of 54 with the plugin, 23 of 54 without.
  Named in the final message only: 17 and 12. Neither: 17 and 19.
- **The guard loaded in 15 of 17 runs.**
- **Cost.** It was 12% lower with the plugin.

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

### Review

It was checked on without-plugin outputs from the tasks above, one review
each. Before each run, the over-engineering in each output was written down.
These checks used the review of version 0.3.1. Version 0.3.2 changed what it
reviews by default and added a check for missing parts; the checks were not
repeated.

| Outputs | First finding names it | Any finding names it |
|---|---|---|
| 11 outputs used while the review text was written | 5 of 11 | 8 of 11 |
| 3 new CSV-script outputs, checked once at the end | 2 of 3 | 3 of 3 |
| 3 outputs from the real repository | 1 of 3, and 1 partly | 1 of 3, and 1 partly |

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
- **It cannot see your request.** The review runs in a separate subagent that
  sees only the code and git history. So it words each input-handling item as
  "delete unless the task asked for it". When you review a git range, it reads
  the commit messages as the task.

An earlier trial review of the plugin's own skill files found two real defects,
and both are fixed:

- a relative path containing `..` was read as a git range;
- `git status --porcelain` without `-uall` listed untracked directories, not
  their files.

### Review: the same code, in context

`/cupid:review` on the without-plugin invoice generator shown above (one run,
abridged). Line numbers refer to the full file, not to the abridged listing.
This output was part of the set used to tune the review text.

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

### Limits

- The small tasks start in an empty directory. The real-repository tasks are also
  small changes, all in one repository.
- Each task ran only 3 times with the plugin and 3 times without (`Set<T>` 5
  times each in the normal sessions), and only one model was tested.
- The first real-repository runs had no shell and did not load the repository's
  `AGENTS.md` files, so a step that only the build checks was missed. The normal
  sessions had both. They ran in Claude Code's sandbox under WSL, with Unix
  sockets allowed so that .NET builds run.
- The guard relies on a build loop for steps that only the build checks.
- The guard trades code volume for unhandled cases, and names the cases it
  leaves out. Counted without knowing which runs had the plugin, it handled 10 of
  39 cases in code, against 18 without the plugin, when there was no shell (24
  of those 30 runs). In the normal sessions it was 20 of 54 against 23. Whether
  that is the right trade depends on the project.

## Attribution

The CUPID properties and the phrases quoted from his essays are Dan North's:

- "CUPID: for joyful coding" (2022);
- "CUPID: the back story" (2021);
- "Best Simple System for Now" (2025);
- [cupid.dev](https://cupid.dev/) (CC BY 4.0).

The guard rules, their thresholds and the review format are this plugin's own,
not North's. Details are in [ATTRIBUTIONS.md](ATTRIBUTIONS.md).

## License

[MIT License](LICENSE). Quoted third-party material keeps its own terms; see
[ATTRIBUTIONS.md](ATTRIBUTIONS.md).
