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

With the plugin, Claude wrote less code in most of the small tasks. In a real
repository the effect was small: the code was never longer, and mostly the same
length.

| Tasks | Code with the plugin | Correct without | Correct with | Cost with the plugin |
|---|---|---|---|---|
| 8 small tasks in an empty directory | shorter in 7 (by 4 to 25 lines), the same in 1 | 21 of 24 runs | 24 of 24 | 4% higher |
| 5 tasks in a real repository, without a shell | shorter in 2 (by 1 and 2 lines), the same in 3 | 15 of 15 | 15 of 15, but see the first limit below | 23% lower |
| The same 5 tasks in normal sessions, with a shell | shorter in 1 (by 2 lines), the same in 4 | 17 of 17 | 17 of 17 | 12% lower |

Code length is the median number of production code lines. The 3 small-task runs
that failed without the plugin edited more than the one-line fix they were asked
for. The real repository is
[microsoft/agent-framework](https://github.com/microsoft/agent-framework), in C#
and Python. Opus 5.5 wrote the code, in Claude Code 2.1.337.

The results per task, more examples and the way to run the tests are in
[`evals/`](evals/README.md).

### The same request, with and without the plugin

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

### Limits

- **The guard can skip a step that only the build checks.** One C# task needed the
  new method added to a list that the repository's build checks. Without a shell,
  all 3 runs with the plugin left that out, so the change did not build; all 3
  runs without the plugin did it. The 15 of 15 in the table was counted with that
  check off. With a shell, every run did the step. Let Claude build and test the
  change, or do it yourself.
- **The guard handles fewer cases in code.** In the real repository, without a
  shell, it handled 10 of 39 cases that the requests left open, against 18 without
  the plugin. In normal sessions it was 20 of 54 against 23. The final message
  names many of the others, not all. Whether that is the right trade depends on
  the project.
- **Claude does not always load the guard.** With the plugin installed, it did
  so in 15 of 17 normal sessions.
- **The review misses things.** In 3 changes from the real repository, it named
  the over-engineering in one, only partly in the second, and not in the third.
  It also reported nothing on the C# change that does not build. In 11 control
  cases it never asked to remove code the task needs. These checks used version
  0.3.1 of the review and were not repeated since.
- **The review cannot see your request.** It sees only the code and the git
  history, so it words some findings as "delete unless the task asked for it".
  When you review a git range, it reads the commit messages as the task.
- **The tests are small.** They cover small changes, one real repository and one
  model, with 3 runs per task with the plugin and 3 without (5 each for one task).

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
