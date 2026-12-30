# About cupid

`cupid` is a Claude Code plugin with two parts:

- **A short over-engineering guard.** It is active while Claude writes code.
- **A review command.** It reads a finished change through Dan North's CUPID properties.

This document records the facts the design rests on: what CUPID is, what is known about over-engineering in AI-written code, the design decisions and their reasons, and the platform behaviour the plugin relies on. Measured results are in [`evals/README.md`](evals/README.md), with a [summary in the README](README.md#measured).

## 1. Approach

Use CUPID as a **review lens**. Add a short, checkable **guard**, the only text active while code is written. Do not paste a five-letter acronym into the context and hope. Treat every addition to the plugin as a hypothesis until the eval shows an effect.

## 2. CUPID

Dan North defined CUPID in "CUPID: for joyful coding" (10 Feb 2022). He restated the five properties as his definition of "good code" in "Best Simple System for Now" (3 Feb 2025). [cupid.dev](https://cupid.dev/) carries the essay text under CC BY 4.0; its Resources page is still a placeholder. As of December 2026, we found none of the per-property follow-up articles that the 2022 essay announced, and nothing by North about CUPID and AI.

| Property | 2022 tagline | 2022 sub-characteristics | 2025 restatement |
|---|---|---|---|
| Composable | "plays well with others" | small surface area; intention-revealing; minimal dependencies | "plays nice with other code; has minimal dependencies" |
| Unix philosophy | "does one thing well" | a simple, consistent model; single purpose (outside-in) vs. single responsibility (inside-out) | "does one and only one thing; obviously and comprehensively" |
| Predictable | "does what you expect" | behaves as expected; deterministic; observable | "in its behaviour, observability, runtime characteristics, failure modes; also in what happens when you change it" |
| Idiomatic | "feels natural" | language idioms; local idioms | "uses patterns and idioms familiar to a developer experienced in this technology" |
| Domain-based | "the solution domain models the problem domain in language and structure" | domain-based language, structure, boundaries | "intention-revealing in naming, behaviour, and code structure" |

North chose **properties over principles**. With principles "you are either compliant or you are not". Properties give "a clear direction of travel", towards "a goal or centre to move towards". He calls the properties "mutually reinforcing", and says "everything is a trade-off". He also says "predictability is a generalization of testability", and adds that where tests are missing, "it should be easy to write some".

The link to over-engineering is in "CUPID: the back story" (16 Mar 2021), North's critique of SOLID:

- "The real principle here is *option* inversion."
- "mostly all you ever need is a `main` method"
- He warns of codebases where "each class is backed by exactly one interface".
- "All code is cost."
- On the Interface Segregation Principle, a pattern "is a strategy that works in a given context".

## 3. Evidence on AI-written code

- **Zhu, Tsantalis, Rigby, "AI-Generated Smells" (arXiv 2605.02741, May 2026).**
  - Agents produce more Long Method smells: Qwen-Coder-480B produced 11 against a human baseline's 1.
  - Total lines of code was the strongest predictor of architectural smells (ρ = 0.94).
  - "As models become more capable, they generate increasingly bloated and coupled code."
  - "Neither functional correctness nor detailed prompting mitigates this decay." That prompting meant detailed requirements and few-shot examples, not design guidance.
  - No Claude model was studied.
- **Gloaguen et al. (arXiv 2602.11988, v3).**
  - Context files "do not generally improve task success rates" and raise inference cost "by over 20% on average". This holds for developer-written files too.
  - They help with "specifying non-standard coding practices".
  - Changes "should be rigorously evaluated before deployment".
- **Mao et al. (arXiv 2603.27130, v3).** In real repositories, differences between AI-written and human-written code "are rather small", and human code has more duplication.

**Consequence.** We found no published study that tests whether design guidance in a prompt reduces AI code bloat. The closest one found that detailed requirements and few-shot examples did not. So the plugin is small, and it is measured before it grows.

## 4. Design

### 4.1 Guard: generation time

`skills/guard/SKILL.md` holds five rules. They are the plugin's own operationalisation, not North's text.

1. **Option inversion.** No interface, abstract type or injection seam unless (a) two implementations exist now, or (b) it wraps something external or non-deterministic (clock, randomness, network, file system, another service) that the repo's tests already substitute.
   - "For testability" alone is not a reason.
   - Where a seam is justified, prefer a function parameter or the platform's own type, such as .NET `TimeProvider`.
2. **No speculative generality.** No factory, strategy, builder, wrapper, plugin point, config option, generic parameter or optional argument for a need nobody stated. No handling for cases that cannot occur.
3. **Local idiom first.** Do it the way the nearest similar code does it. Never add a second way to do something the repo already does. Add a new dependency only when the standard library and the existing dependencies cannot do the job, and say why.
4. **Smallest sufficient diff.** Mention other improvements; do not make them.
5. **Consolidate.** Before finishing:
   - delete unused code;
   - inline single-use wrappers that only forward a call or rename something;
   - remove files the change does not need.

The guard ends with a short report: new files, types and dependencies, with a reason for each new abstraction. It also lists the cases left unhandled and the assumptions made where the request was open.

This splits decisions in two:

- **Structural choices are the guard's to make.** An unrequested optional clock parameter, for example, is simply not written.
- **Behavioural choices stay with the user.** Whether a sequence should reset each year, for example: the guard names the choice it made and what it left out, so the user can change it in one sentence.

**Precedence.** An explicit user request or a documented repo convention beats any guard rule; the guard follows it. The review reports such a conflict; it does not recommend overriding the convention.

### 4.2 Review: the lens

`/cupid:review [path | git-range]` runs `skills/review/SKILL.md` in a forked subagent, `cupid:reviewer`. The subagent has no edit tools. Its prompt limits Bash to git read commands; that limit is an instruction, not an enforced permission.

The report has three parts:

1. **The guard as counted facts.** New files, new interfaces and abstract types, new dependencies, new input checks and error-handling branches, and lines added and removed, for production code. Tests are listed separately and are never a finding. The reviewer cannot see the request, so each input-handling item is worded "delete unless the task asked for it"; for a git range, the commit messages count as the task.
2. **The lens.** A direction (better / same / worse) with `file:line` evidence, only for the properties the change touches.
3. **At most 5 findings,** each `fix` (a defect or a guard item) or `consider` (lens). A part that the commit message or a task it names says is done, but that the change does not contain, counts as a defect.

There is no MUST/SHOULD and no "blocker", in line with North's "direction of travel".

### 4.3 What the plugin deliberately does not do

| Not included | Reason |
|---|---|
| CUPID property rules at generation time ("inject non-determinism", "add observability", "add domain types", "handle every edge case", "tests are mandatory") | Each is an instruction to add code, and it contradicts the guard. They survive as review questions. |
| Compliance levels (MUST/SHOULD, "blocker") | They contradict North's properties-over-principles framing. |
| Per-property reference files, numbered rule catalogues, per-stack files | Speculative before any measurement. A stack file comes back when real reviews show a stack-specific miss. |
| Formatter hook | Plugin hooks fire in every repo where the plugin is enabled. Formatting belongs to each repo's own tools. |
| Shell injection (`` !`cmd` ``) in the review skill | A failing command aborts the whole skill, and `git diff HEAD` fails in a repo with no commits. The reviewer runs git itself. |
| An always-on instruction file | A plugin cannot ship one, because a plugin's `CLAUDE.md` is not loaded. Always-on text is also the costliest form of guidance. |
| A refactor command | Deferred until review findings show which refactors people accept. |

### 4.4 .NET notes, checked against primary sources

- **.NET.** `TimeProvider` is the platform abstraction for time (.NET 8+, with a package for older targets). Injecting it is the idiomatic seam. A new `IClock` is not.
- **.NET.** The Framework Design Guidelines say "DO NOT seal classes without having a good reason to do so". "Sealed by default" is not a .NET idiom; follow the repo's own practice.

## 5. Platform facts the plugin relies on

### Claude Code

- **Skill listing budget.** Skill descriptions share a budget of 1% of the context window. Claude Code drops the descriptions of the least-invoked skills first, and a combined `description` and `when_to_use` is cut at 1,536 characters. The guard's description is about use ("whenever writing or changing code"), so it should be invoked often and keep its place; this was not measured.
- **Who can start the review.** Until 0.5.1 the review skill set `disable-model-invocation: true`, so only the user could start it. A workflow hook that required the review failed: "Skill cupid:review cannot be used with Skill tool due to disable-model-invocation". A project could not change that, because the `skillOverrides` setting does not affect plugins installed from a marketplace ([docs](https://code.claude.com/docs/en/skills)). Since 0.6.0 the key is gone, and the skill's description limits the review to requests that name it. That limit is an instruction, not an enforced permission, and the description now takes room in the skill listing.
  - **Checked with Claude Code 2.1.358 and Opus 5.6**, in `claude -p` sessions on a toy repository with other review skills installed. A mandatory Spec Kit `after_implement` hook started the review in 3 of 3 runs, with the range `main...HEAD`; the same hook was blocked with 0.5.1 (1 run). A line in `CLAUDE.md` started it in 2 of 2, and a request by name in 1 of 1. It started for 0 of 6 review-like requests that did not name it, and after 0 of 2 coding tasks without such a step. The guard's trigger cases still pass, 12 of 12 (Opus 5.5).
  - **Background.** In an interactive session a forked skill runs in the background and its report arrives when it is done; with `-p` Claude waits for it. The checks cover `-p` only.
- **`context: fork` with `agent:`.** The skill body becomes the prompt of a subagent that does not see the conversation, so the review skill must stand alone.
- **Plugin agent names.** A plugin agent is registered as `<plugin>:<agent>`. `agent: cupid:reviewer` in a plugin skill resolves to it.
- **Plugin subagents ignore some fields:** `permissionMode`, `hooks`, `mcpServers` and `initialPrompt`.
- **A plugin cannot ship always-on instructions.** A `CLAUDE.md` at the plugin root is not loaded.
- **`AGENTS.md`.** Claude Code 2.1.277+ reads `AGENTS.md` directly only when there is no `CLAUDE.md`, `.claude/CLAUDE.md` or `CLAUDE.local.md` in the working directory or any directory above it. A `CLAUDE.md` that imports `AGENTS.md` works in every case. This repository uses `.claude/CLAUDE.md` with `@../AGENTS.md`, because `claude plugin validate . --strict` rejects a `CLAUDE.md` at a plugin root.
- **Plugin hooks** fire in every session where the plugin is enabled.
- **`claude plugin validate . --strict`** checks manifests, skills and agents. It does not follow symlinks.
- **`claude plugin eval`:**
  - **Arms.** It runs each case with the plugin and again without it.
  - **Runs are child processes.** Each run is a `claude -p` child in an empty directory. A child uses `ANTHROPIC_API_KEY` whenever it is set; otherwise the run counts against the subscription.
  - **Cost reporting.** The reported cost is a list-price estimate, and `--max-cost-usd` caps that estimate, not billing.
  - **Judges.** `llm` judges vote three times. A judge that reads the whole trace (`focus: trace`) costs several times more than one that reads the final message or one file.
  - **Filters.** `--case` takes a single glob.
  - **Shell tools.** Granting shell tools needs a sandbox backend. Native Windows has none, so the code and trigger cases need no shell. The real-repository cases need Linux or WSL.
  - **Scaffold scripts.** Observed with Claude Code 2.1.337, not documented: on native Windows a case's `scaffold_script` failed because its path reached bash without backslashes. Under WSL it worked. The scaffold runs with `HOME` set to the run's own home. Write and Edit must also be granted on the command line (`--allow-tools Write Edit`), not only in the prompt's `allowed_tools`.
  - **Instruction files.** Observed with Claude Code 2.1.337: eval runs do not load `AGENTS.md` files from the workspace, at the root or in a subfolder, while a plain `claude -p` session loads both. The docs say eval runs load no project `CLAUDE.md`, "even one a `scaffold_script` wrote".
- **Sandbox on Linux and WSL2:**
  - **Unix sockets.** The docs: the sandbox's seccomp filter "blocks `socket(AF_UNIX, ...)` calls", and `sandbox.network.allowAllUnixSockets` "is the only way to permit Unix sockets there". With it, sandboxed commands "can also connect to VM sockets".
  - **.NET builds.** Observed with Claude Code 2.1.337 and the .NET 11 SDK under WSL2: with Unix sockets blocked, MSBuild worker nodes fail to open their pipe ("Permission denied"). Each `dotnet build` then waited about ten minutes and failed, and `dotnet test` waited about five; the same build outside the sandbox took 4 s. A `Directory.Build.rsp` with `-m:1` does not help, because the `dotnet` command passes `-maxcpucount` itself. The open feature request [claude-code#44180](https://github.com/anthropics/claude-code/issues/44180) lists MSBuild worker nodes among the tools the block breaks.
  - **WSL2 interop.** The docs: WSL starts a Windows program (`cmd.exe`, anything under `/mnt/c/`) over a Unix socket, so `allowAllUnixSockets` also allows sandboxed commands to start Windows programs. Observed: a `filesystem.denyRead` on `/run/WSL` and on each mount under `/mnt` hides the socket and the Windows drives; a `denyRead` on `/mnt` itself left the drives visible.

### Antigravity

- **Rules.** `.agents/rules/*.md` need `trigger: always_on | model_decision | glob | manual`. An invalid trigger is silently discarded. Only immediate children of `rules/` are scanned. `@[label](path)` inlines a file.
- **Skills.** Skills use the same `SKILL.md` format, at `.agents/skills/<name>/`. The documented frontmatter is `name` and `description`.
- **Agents.** Custom agents (`.agents/agents/<name>.md`) use Antigravity tool names and model values (`inherit`, `flash`, `pro`), so a Claude agent file cannot be reused.
- **Plugins.** A Claude-format plugin needs its own `.antigravity-plugin/plugin.json`. Install it by copy, not through a symlink or directory junction. An Antigravity plugin can carry `rules/AGENTS.md`, which gives it an always-on slot.
- **Checked with `agy` 1.5.25** (its built-in docs and `agy plugin validate`):
  - An agent's `tools` must be a YAML list; the validator skips an agent with a comma-separated string. The tools are `read_file` (which covers Claude's Read, Grep and Glob) and `run_command` (Bash).
  - `context: fork`, `agent` and `disable-model-invocation` are Claude Code keys, and Antigravity does not substitute `$ARGUMENTS`.
  - Antigravity reads `skills/` and `agents/` from the plugin root, as Claude Code does, so one folder cannot hold a different review skill for each.
  - With the plugin installed from GitHub (0.3.1, default model Gemini 4 Neon): Antigravity read the guard before the first edit in 6 of 6 runs of small coding tasks, without any line in `AGENTS.md`. It started the cupid review for 0 of 6 review-like requests that did not ask for one; in all 6 it used another installed plugin's review skill instead. `/cupid:review` started `cupid-reviewer` in 2 of 2 runs, and the reviewer ran only `git status`, `git diff`, `git log` and `read_file`. The subagent's own tool calls are in its transcript, not in the main session's output.
  - `agy plugin install` takes a GitHub URL, including a subfolder (`/tree/<branch>/<path>`). Its marketplaces are Google's two catalogs only, with no command or setting to add another, so a repository cannot act as a marketplace for it ([docs](https://antigravity.google/docs/marketplace/)).
- **Design decision.** The Antigravity plugin is a separate folder, `antigravity/`. The guard skill is a copy. The review skill starts the subagent `cupid-reviewer`, whose prompt holds the same review steps. `evals/check_ports.py` fails when the copies drift. The guard stays a skill, as in Claude Code: in a check run with the default Gemini model, Antigravity read it before its first edit, and `/cupid:review` ran in the subagent.

### GitHub Copilot CLI

- **Marketplace.** Copilot reads `marketplace.json`, `.plugin/marketplace.json`, `.github/plugin/marketplace.json` and `.claude-plugin/marketplace.json`, in that order ([plugin reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference)). Claude Code reads only `.claude-plugin/`. `copilot plugin marketplace add` takes `owner/repo` or `owner/repo#ref`.
- **The marketplace has its own repository.** Until 0.4.0 this repository was also the marketplace `blazejewicz`. A user can register only one marketplace per name ([docs](https://code.claude.com/docs/en/plugins/marketplace-reference)), so a second plugin could not bring its own. Since 0.5.0 the lists for Claude Code and Copilot are in [blazejewicz-plugins](https://github.com/peterblazejewicz/blazejewicz-plugins), and each release is listed there by its tag, so users never get unreleased work from `main`. Anyone who added the marketplace from this repository has to remove it before adding the new one, which also uninstalls cupid: Claude Code (2.1.358) and Copilot (1.0.129) both refuse a second GitHub source under the same name ([steps for switching](https://github.com/peterblazejewicz/blazejewicz-plugins#if-you-added-the-marketplace-from-cupids-repository)).
- **Skills.** "Copilot will decide when to use your skills based on your prompt and the skill's description." The docs recommend custom instructions, such as `AGENTS.md`, "for simple instructions relevant to almost every task" ([skills](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills)).
- **Agents.** An agent's `tools` take Copilot's aliases: `read`, `search`, `execute` ([custom agents](https://docs.github.com/en/copilot/reference/custom-agents-configuration)). A subagent gets the repository's `AGENTS.md` only with `include-custom-instructions: true` ([command reference](https://docs.github.com/en/copilot/reference/cli-command-reference)).
- **Checked with Copilot CLI 1.0.121 on Windows:**
  - Installing a plugin by `owner/repo`, URL or local path is deprecated; `plugin@marketplace` is the supported form.
  - A plugin agent is named `<plugin>:<file name>`, so `agents/reviewer.md` loads as `cupid:reviewer`.
  - The docs list `Bash` as an alias of `execute`, but an agent with Claude's `Read, Grep, Glob, Bash` got no shell tool. With `execute` it got `powershell`.
  - `copilot -p` does not expand slash commands. The model reads `/cupid:review <target>` as a request and starts the skill itself. An interactive session expands the command and substitutes `$ARGUMENTS`.
  - Copilot has a built-in `/review`, a different command from `/cupid:review`.
  - **Guard loading.** With the plugin installed from the marketplace, Copilot loaded the guard before the first edit in 0 of 8 runs of small coding tasks. With one line in the repository's `AGENTS.md` that tells it to use the guard, it loaded it in 6 of 6. A session-only `--plugin-dir` copy loaded it in 3 of 3 without the line.
  - **Unasked reviews.** With the description "Use only when the user asks for a cupid review", Copilot started the cupid review for 3 of 6 review-like requests that did not ask for it. With "Use only when the user types /cupid:review or asks for a cupid review by name, not for other review requests" it started it for 0 of 6, and still for 3 of 3 that asked.
  - **The main model can reshape the review.** In 1 of 3 unasked starts it added its own instructions to the reviewer's prompt, and in 1 of 3 asked-for reviews it cut the report down to the findings.
  - **Instruction files.** With `include-custom-instructions: true`, the reviewer followed a rule that only the repository's `AGENTS.md` stated, in 2 of 2 runs where reading that file was denied.
- **Design decision.** The Copilot plugin is a separate folder, `copilot/`, which only Copilot's list in the marketplace repository points to, so Claude Code never sees it. The guard skill is a copy. The review skill starts the agent `cupid:reviewer`, whose prompt holds the same review steps, and returns its report unchanged. That skill leaves out `disable-model-invocation`, because in `-p` the model has to start it. `evals/check_ports.py` checks the copies in both folders. The guard stays a skill, and the README asks Copilot users to add one `AGENTS.md` line that tells Copilot to use it, because Copilot does not load it on its own. With Copilot's default model, `/cupid:review` with no target and `-p "/cupid:review HEAD~1..HEAD"` both ran in `cupid:reviewer`, which used only `git` commands and returned a report in the plugin's format.

## 6. Evaluation

- **Suite.** The `evals/` suite has four kinds of case:
  - 6 code tasks that tempt over-engineering (C#, Python, TypeScript);
  - 2 negative tasks, where an abstraction or an existing seam is correct;
  - 4 trigger tasks, which check that the guard loads when code is written and not otherwise;
  - 5 small tasks in a real repository, for gates G1 and G1b below.
- **Graders.** An llm judge checks correctness; regex and tool-count graders check structure. Code lines and type declarations are counted from each run's trace.
- **Gate G0 (v0 eval gate).** v0, the first release (plugin version 0.1.0), must meet four conditions:
  - lower median code lines in at least 4 of 6 tasks, types not higher, and no loss of correctness;
  - no loss on the negative tasks;
  - reliable triggering;
  - cost within 20%.
- **Result.** v0 passes G0 as amended: after the first run, the type condition changed from "lower" to "not higher". The numbers are in [`evals/README.md`](evals/README.md#g0-result).
- **Gate G1 (real-repository gate).** Five small maintainer tasks in microsoft/agent-framework (C# and Python) at a fixed commit, without a shell. Each change is built and tested afterwards with the repository's tests and a hidden acceptance test. The gate has three outcomes: pass with effect, pass with no harm, fail.
- **G1 result.** Pass with effect, thinly: code not larger in any task and smaller in two, correctness and conventions equal, cost 23% lower. Two costs of the guard showed up: fewer open cases handled in code (15 vs 28 of 48 with the arms known; 10 vs 18 of 39 in a blind re-count of the 24 runs whose changes were kept; about as many left unnamed), and a required step skipped in every guarded run of one C# task (the `PublicAPI.Unshipped.txt` entries, which the build checks and `CONTRIBUTING.md` describes). Eval runs do not load the repository's `AGENTS.md` files, which a normal session does, so both arms worked without the repository's written conventions. The numbers are in [`evals/README.md`](evals/README.md#result-2026-12-05).
- **Gate G1b (real-session gate).** The G1 tasks as plain `claude -p` sessions, which load the repository's `AGENTS.md` files and have a sandboxed shell for build and test. Conditions as in G1, plus a real build of the C# `Set<T>` task with the public API check on. Declared before the runs: if the guarded runs pass that build in at least 4 of 5, the guard text stays and the docs say it relies on a build loop.
- **G1b result.** Pass, no harm: code not larger in any task and smaller in one, correctness and conventions equal, cost 12% lower. The real build passed 5 of 5 in both arms; with the plugin, 4 of 5 runs found the `PublicAPI.Unshipped.txt` step from the build error. Open cases handled in code: 20 vs 23 of 54. So the guard text is unchanged, and the guard relies on a build loop for steps that only the build checks.

## 7. Roadmap

| Item | Comes back when |
|---|---|
| An Antigravity eval | The guard's effect there is not measured; its loading is (6 of 6 runs). If loading degrades, move the guard to the plugin's always-on `rules/AGENTS.md`. |
| A Copilot eval | The guard's effect there is not measured. The loading and triggering checks are small: 3 tasks and 3 prompts on one toy repository. |
| An always-on guard for Copilot | Copilot loads an installed plugin's guard only when `AGENTS.md` asks for it. Check whether a plugin hook can supply the guard text, so the extra line is not needed. |
| A broader review check | The [review check](evals/README.md#review-check) used 11 outputs for tuning, 3 fresh ones and 3 from one real repository (1 hit, 1 partial, 1 miss), plus 11 control cases, all from one model. Rerun on more real changes and other models. |
| More real-repository tasks and models | G1 and G1b have 5 small tasks, one repository and one model, and the size effect is thin. The under-handling trade (fewer cases handled in code: 10 vs 18 of 39 without a shell, 20 vs 23 of 54 with one, both classified without arm labels) needs a larger sample to judge. |
| One stack file | Reviews on real code show a stack-specific miss. |
| Narrow guard description; always-on diagnostic run | Triggering degrades. |

## Sources

- Dan North, [CUPID: for joyful coding](https://dannorth.net/blog/cupid-for-joyful-coding/) (2022); [CUPID: the back story](https://dannorth.net/blog/cupid-the-back-story/) (2021); [Best Simple System for Now](https://dannorth.net/blog/best-simple-system-for-now/) (2025); [cupid.dev](https://cupid.dev/) (CC BY 4.0).
- [arXiv 2605.02741](https://arxiv.org/abs/2605.02741), [arXiv 2602.11988](https://arxiv.org/abs/2602.11988), [arXiv 2603.27130](https://arxiv.org/abs/2603.27130).
- Claude Code docs: [skills](https://code.claude.com/docs/en/skills), [subagents](https://code.claude.com/docs/en/sub-agents), [memory](https://code.claude.com/docs/en/memory), [authentication](https://code.claude.com/docs/en/authentication), [costs](https://code.claude.com/docs/en/costs), [plugin evals](https://code.claude.com/docs/en/plugin-evals), [sandboxing](https://code.claude.com/docs/en/sandboxing), [settings](https://code.claude.com/docs/en/settings-reference).
- Antigravity docs: [rules](https://antigravity.google/docs/rules), [skills](https://antigravity.google/docs/skills), [subagents](https://antigravity.google/docs/subagents).
- GitHub Copilot CLI docs: [skills](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills), [plugin reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference), [custom agents](https://docs.github.com/en/copilot/reference/custom-agents-configuration), [command reference](https://docs.github.com/en/copilot/reference/cli-command-reference).
- .NET: [TimeProvider](https://learn.microsoft.com/dotnet/standard/datetime/timeprovider-overview), [sealing guidelines](https://learn.microsoft.com/dotnet/standard/design-guidelines/sealing).
