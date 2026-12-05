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
| `skills/review/SKILL.md` | `/cupid:review [path \| git-range]`. You start it, and it runs in a separate reviewer subagent. |
| `agents/reviewer.md` | The reviewer subagent. It has no edit tools, and its prompt limits Bash to `git status/diff/log/show`. |
| `evals/` | The `claude plugin eval` suite behind the numbers below. |

## Install

```text
/plugin install cupid --marketplace peterblazejewicz/cupid-plugin
```

That is one step on Claude Code 2.1.275 or later. On older versions, add the
marketplace first:

```text
/plugin marketplace add peterblazejewicz/cupid-plugin
/plugin install cupid@blazejewicz
```

To try a local checkout instead: `claude --plugin-dir /path/to/cupid-plugin`.

## Use

- **Claude loads the guard itself when it writes code.** It ends each task with
  a short report: new files, types and dependencies, then the cases it left
  unhandled and the assumptions it made. You decide whether any of those are
  needed.
- **`/cupid:review` with no argument reviews uncommitted changes.** That
  includes untracked files, and it works in a repo with no commits.
  `/cupid:review src/orders` reviews a path, and `/cupid:review main..HEAD`
  reviews a range.
- **Check that the guard is listed.** Ask "What skills are available?" to see
  `cupid:guard` with its description. With many skills installed, Claude Code
  drops the descriptions of the least-used skills first.
  The `skillListingBudgetFraction` setting raises the budget.

## Measured

The measurements were made with `claude plugin eval` and Claude Code 2.1.337,
with Opus 5.5 writing the code and Sonnet 5.5 judging correctness. Each task ran
3 times with the plugin and 3 times without it. The with-plugin runs were
repeated after the guard text last changed; the without-plugin runs do not load
the plugin, so they were not repeated. The suite and its pass conditions
(gate G0) are in [`evals/`](evals/README.md).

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
| Python one-line pagination fix | 18 | 18 | 0/3 / **3/3** |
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
- **Cost.** It was 5% lower with the plugin.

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

### Review

It was checked on without-plugin outputs from the tasks above, one review
each. Before each run, the over-engineering in each output was written down.

| Outputs | First finding names it | Any finding names it |
|---|---|---|
| 11 outputs used while the review text was written | 5 of 11 | 8 of 11 |
| 3 new CSV-script outputs, checked once at the end | 2 of 3 | 3 of 3 |

- **What it names:** unused constructors, optional parameters, seams that no
  test uses, redundant options, and unrequested input checks and error
  handling.
- **What it ranks first when present:** real defects, such as a race at the
  year change that can issue the same invoice number twice.
- **What it misses:** backoff added to a requested retry, and a small edit
  beyond a one-line fix.
- **Where it holds back:** in 7 control cases (a requested retry, two
  notification channels, an existing payment seam, minimal scripts), no review
  asked to remove the code the task needs.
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

- The tasks are small, and each starts in an empty directory.
- Each task ran only 3 times with the plugin and 3 times without, and only one
  model was tested.
- Existing code is given in the prompt, not as files, so the rules that read
  the repo ("nearest similar code", "tests already substitute") are not
  tested.
- The guard trades code volume for unhandled cases. The list of cases it did not
  handle is how that trade is made visible. Whether it is the right trade on
  real repositories is not yet measured.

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
