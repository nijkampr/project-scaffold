# Keeping cost and context under control

Claude re-reads the whole conversation on every message. On long sessions that re-reading is most of the bill, or of your limit if you are on Pro, Max or Ultra.

Back to the [README](../README.md). Next: [decisions and docs](decisions-and-docs.md).

The figure shows what is re-read and which lever of the kit acts on which part.

<p align="center">
  <img src="assets/what-claude-rereads.svg" width="940" alt="One bar shows what Claude reads again on every message: the system prompt and tool definitions, CLAUDE.md, the conversation so far with every file read and every tool result, and your new message. The conversation is by far the widest part and grows with every turn. The kit has a lever under each part. For tool definitions: tool search is on, so MCP tools load on demand. For CLAUDE.md: the template asks for under 1,500 words. For the conversation: scout and analyst read in their own context and hand back conclusions, handoff then a fresh session then pickup, and compaction at 30 percent of the window. A thin bar under it shows the cache: cheap while warm, full price after 1 hour on a subscription or 5 minutes with an API key, with the idle warning as the lever.">
</p>

## Rules of thumb

- **Keep the main session lean.** Big reading goes to a helper agent that returns a summary. See [daily use](daily-use.md).
- **Keep CLAUDE.md short.** Every word is re-read on every message, by every agent. Long reference material goes to `docs/` with a one-line pointer. The template asks for under 1,500 words.
- **One task, one session.** Unrelated task: `/clear`. Do not `/clear` in the middle of a long build, the run kit relies on summarising plus the progress log.
- **Effort is the lever.** If answers come back shallow, raise effort before you write more instructions. `/effort` sets it directly, `/model` also has an effort slider.
- **Big parallel jobs** (dozens of agents at once): ask for a cost estimate and give an explicit go before they start.

## When long sessions get summarised

Claude Code replaces the older part of a long conversation by a summary to make room (compaction). Detail is lost. The progress log keeps it.

The kit sets two variables in the [settings](reference.md#settings-line-by-line):

- `CLAUDE_CODE_AUTO_COMPACT_WINDOW=1000000`
- `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=30`

Together they mean: summarise when the conversation reaches 30% of a 1M window, about 300k tokens. **This is on purpose.** Models with a 1M window default to compacting at about 400k. The kit compacts earlier, because every message past 300k re-sends all of it, and a summary plus the progress log is cheaper than carrying the full history. If you prefer the default, remove the two lines.

**Smaller windows and helper agents.** Claude Code's documentation says the percentage applies to the main conversation and to helper agents, and to the window of the model that runs. On a model with a 200k window (Sonnet 4.6 and Opus 4.6 without extended context, or any model when `CLAUDE_CODE_DISABLE_1M_CONTEXT=1` is set) that reads as 30% of 200k, about 60k tokens, and the system prompt, tool definitions and CLAUDE.md already take part of that. We checked this once on a 200k model (Claude Code 2.1.347): `/autocompact` said the window was capped to 200k, and with the percentage at 25 the countdown to the summary fitted 25% of 200k. We did not fill a session until it was summarised. Run `/autocompact` on your model to see the window it uses. If you work mostly on those models, remove the two lines or set `CLAUDE_CODE_AUTO_COMPACT_WINDOW` yourself.

The session warning (150k to 300k tokens) tells you before this happens, though its last step sits at the same 300k as the summary, and we have not measured which comes first in a live session (see [the session warning](reference.md#session-bloat-warnsh)). The advice is to finish the current step, run `/handoff`, and run `/pickup` in a fresh session: it starts small and the progress log carries the state. Running `/compact` yourself at a natural break is the second option, and keeps you in the same session.

## Cache lifetime

The cache is the stored copy of your conversation that makes re-reading cheap. It expires after a period without messages, and how long depends on how you pay, not on a setting you happen to have:

| You pay with | Main conversation | Helper agents |
|---|---|---|
| A subscription, within plan usage | 1 hour | 5 minutes |
| An API key or a cloud provider | 5 minutes | 5 minutes |

You can change it. Set `promptCacheTtl` in `settings.json`, or the environment variable `CLAUDE_CODE_PROMPT_CACHE_TTL` to `5m` or `1h` (Claude Code v2.1.242 or later).

**Unattended runs.** The [run kit](run-kit.md#start-a-run) ships `.claude/run-settings.json` with `"promptCacheTtl": "5m"`, and you start the run with `claude --settings .claude/run-settings.json`. A five-minute cache write is billed at 1.25 times the input price, a one-hour write at twice that price. A run that often waits more than five minutes between two requests (CI, a review, a builder, your answers) writes the whole conversation again after each such wait, which can cost more than the cheaper writes saved. For that kind of run set `1h` in the file. Leaving out the flag is not enough with an API key, which has five minutes by default. The setting needs Claude Code 2.1.242 or later and covers the main conversation only. The environment variables `CLAUDE_CODE_PROMPT_CACHE_TTL` and `FORCE_PROMPT_CACHING_5M` win over the file.

**Coming back after the cache expired?** The next message pays full price for everything. If the work is not finished, finish the current step, run `/handoff`, start a fresh session and run `/pickup` there: the fresh session starts small and the progress log carries the state. If you want to stay in this session, type `/compact` first: it costs the same once, and every later message is much smaller.

The session warning shows this when you return after the cache lifetime: it reads the lifetime (5 minutes or 1 hour) from the last usage record, so it fits a subscription and an API key alike. You can pin it with `CC_IDLE_WARN_MIN`, see the [session warning](reference.md#session-bloat-warnsh).

On a subscription, a helper agent's own cache lives 5 minutes, so a helper that runs long and then pauses pays full price for its context again. This is one more reason to give helpers a self-contained task and let them finish.

## A second opinion: a fresh agent, not the advisor

Claude Code has an experimental advisor: a stronger model the session can consult (`/advisor`, or `advisorModel` in the settings). It is off unless you turn it on, and the kit leaves it off. Every consult sends the full conversation to the advisor model, every tool call and result included, and that read is never cached. Three hundred thousand tokens into a session, each consult costs three hundred thousand input tokens at the top model's price.

A fresh `expert-reviewer` gets a short brief and reads only the files it needs. You get the same stronger model on the question that matters, for a fraction of the input. So for a second opinion late in a session, ask for the agent:

> Start an expert-reviewer on the retry logic in src/payments/. Tell me the estimated cost first.

The advisor fits a short session, where the transcript is still small. The `CLAUDE.md` template tells Claude to use the agent instead. To turn it off in a running session, type `/advisor off`. To switch it off entirely, set `CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1`: `/advisor` is gone then and any `advisorModel` is ignored. The kit sets neither: it leaves `advisorModel` out.

## Seeing what you spend

The [status line](reference.md#the-status-line) shows usage in the form that fits how you pay: limits on Pro, Max and Ultra, dollars for this session on an API key. A spend limit only appears behind a [Claude apps gateway](glossary.md#claude-apps-gateway). Read exact spend with `/cost` or on your usage page. For a long run, write a budget with a cap and two thresholds in the handoff file, see [run kit](run-kit.md#budget).

Dollar amounts in the status line are estimates at list price, not your bill.
