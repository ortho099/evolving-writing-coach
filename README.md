# Evolving Writing Coach

[繁體中文](README.zh-Hant.md) · [Download ZIP](https://github.com/ortho099/evolving-writing-coach/archive/refs/heads/main.zip) · [MIT](LICENSE)

**Can a reader understand what you meant without hearing your explanation first?**

![Four pictures, left to right. 1. A writer tells a robot the key point, a gold star. The robot gets it, but the star is missing from the page. 2. The writer is gone. A different robot sees only the page and is lost. 3. The writer adds the star to the page. 4. A third robot reads the page alone and gets it.](docs/flow.svg)

This Claude Code and Codex skill asks questions, spots up to three places where a reader might get lost, and checks the same points after you revise. You write every sentence.

## A two-minute experiment

Try this fictional passage with a fresh reader.

> I moved the desk out after ten years. Later, I brought it back. That settled the argument.

A Claude reader understood both moves. It couldn't tell who disagreed or what they were arguing about. A second call tested that concern. The desk was a plausible clue, but the reader would have to guess. We kept one question for the next draft. **Can a stranger name the disagreement?**

> I moved the desk out after ten years. My brother and I had argued about whether a piano would fit. I measured the empty wall. We were six inches short, so I brought the desk back.

In two trials, fresh Claude readers could now name the disagreement. One wondered who had backed which side. Another wondered what “after ten years” referred to. The original problem was resolved. The writer decides whether either new question matters.

This is one worked example with the same model. It illustrates how to test a revision, without promising that every reader will agree.

## What changes over time?

- **Within a draft** the coach keeps the original questions in view. Each revision gets a short check of what was resolved, what remains and what is unclear. Stop after two rounds or sooner.
- **Across pieces** optional local memory can adapt how you get feedback. For example, choose one question at a time on three distinct pieces. Only after you approve does that choice become an active preference for sessions where you load the profile. Dispute or revoke it to clear the votes. No automatic changes to the skill or model.
- **When you want another view** ask for a fresh read or a challenge to the coach's diagnosis. These are optional, separate Claude Code calls. The fresh reader gets the approved excerpt without your prior discussion. The challenger also gets one concern to test. Review and approve each transmission, including each revision.

## Install

Unpack the download. In the full repository, use [skills/supplement](skills/supplement/). In the standalone download, use the extracted `supplement` folder. Copy the folder with its contents to the destination below. Keep any existing installation until you have compared the files.

| App | Personal installation | Invoke |
| --- | --- | --- |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/supplement/` | `/supplement` |
| [Codex](https://developers.openai.com/codex/skills/) | `~/.agents/skills/supplement/` | `$supplement` |

Keep `SKILL.md`, `workflow.md` and the entire `scripts/` directory together. Start a new session. The command keeps its original name, `supplement`, from its origins in college application coaching.

Basic coaching works with the host model alone. The optional tools use Python 3.9+ and the standard library. Local preferences require macOS or Linux. Both hosts need a separate authenticated first-party Claude Code CLI for fresh reads. Each call may incur charges or consume quota. Without it, the coach labels its own review. See [optional workflows](skills/supplement/workflow.md) for prerequisites, consent and commands.

## Try it

Choose one prompt. In Codex, replace `/supplement` with `$supplement`. If you invoke the skill without context, it will ask what you're working on.

> /supplement Read my draft. What could a reader misunderstand? When I revise, check those exact points again. Ask before using a fresh Claude reader.

- **Applicant** · `/supplement Can I reuse my earlier essay? Ask me about what is missing before I cut it.`
- **Parent** · `/supplement How can I ask about a memory without telling my child what it ought to mean?`
- **Teacher or counselor** · `/supplement Give me two neutral interview questions for a student who is stuck. Keep this general.`
- **Personal writer** · `/supplement I am writing a blog post. Which claims in my draft go beyond what I actually observed?`

Personal writing requires explicit invocation. Give only the context your piece needs. Specify your language, preferred style and length if relevant. No school details are needed for a personal essay outside admissions.

For an actual application, provide the school, cycle, exact prompt, limit with units and applicable AI rules. Start a separate private chat for each writer. Helpers should obtain permission before sharing a writer's work. A helper's interpretation stays separate from what the writer remembers.

- **Starting from scratch?** Compare a previous essay first, then explore a few options with one drawback each. Say you're in a rush for a short yes/no interview.
- **Already writing?** Ask “check my version” for up to three observations. The writer makes every edit. Share selected answers for the same school to check repetition.
- **Need a demonstration?** If permitted, ask for a technique illustrated in another genre on an unrelated topic. You won't get a model answer to your prompt.
- **Stopping midway?** Request a private checkpoint. Approve the text, short handoff and destination. Verify both files before compacting.

The [instructions](skills/supplement/SKILL.md) adapt to the current rules and available evidence. A four- or five-message exchange is a pacing goal for a short answer.

## Admissions rules and privacy

Rules vary by application and year. [Caltech](https://www.admissions.caltech.edu/apply/first-year-applicants/supplemental-application-essays/ethical-use-of-ai-guidelines-for-fall-applicants) distinguishes brainstorming questions from AI-generated outlines and drafts. [Yale](https://admissions.yale.edu/ai-policy) addresses permissible advice and proofreading. Check the current portal and [Common App fraud policy](https://www.commonapp.org/fraud-policy/) where applicable. For applications, the skill pauses content work if the applicable rules are unclear.

The local preference file stores random IDs, fixed option names and activation state under `~/.writing-coach/`. It holds no draft text. Loaded preferences become part of your AI session. Use a separate OS account for each writer or leave memory off.

The chat runs through your configured AI provider. Review its privacy settings before pasting anything. Redact identifiers and third-party details. Store personal materials outside this repository. The skill asks before using another reader and before writing files. These are model instructions. Use host permissions to enforce access controls. Never put real essays, transcripts or application screenshots in issues or pull requests.

## Local checks

You can run the [checker](skills/supplement/scripts/check.py) without opening a chat. It reads UTF-8 plain text, writes JSON to standard output and makes no network requests. From the repository root, use private files outside the checkout.

```sh
python3 skills/supplement/scripts/check.py --limit 150 < ../draft.txt
python3 skills/supplement/scripts/check.py --unit characters --limit 750 \
  --sample ../example.txt --prior ../earlier.txt < ../draft.txt
```

- Negative `remaining` means over the limit. A successful exit means the check ran. The application portal has the final count.
- English word estimates keep internal apostrophes and hyphens together. Character counts include spaces and line endings, measured in Unicode code points after removing a leading UTF-8 BOM. Punctuation positions start at 1. For Chinese, use `--unit characters` without examples or prior texts. When the checker detects Han characters or kana it suppresses word estimates and rejects word-based matching. Colons and semicolons are informational flags. Check spelling separately.
- Repeat `--sample` for multiple examples. Use `--prior` only for verified student writing that predates **all** examples. Each match reports inclusive draft word positions and the first matching sample position. Matching ignores case and most punctuation. Consecutive aligned five-word matches are grouped by whether each window occurs in earlier writing. Groups can overlap. Review names, quotations and shared prompt language manually.
- Empty `overlap` means no sample was checked. An empty `runs` list means no five-word match in that sample. Neither result establishes originality, factual accuracy or compliance.

## Test

Run `python3 -B -m unittest discover -s tests -v` from the repository root. For model behavior, use the [fictional scenarios](tests/scenarios.md) in separate sessions. No admissions office endorses this project.
