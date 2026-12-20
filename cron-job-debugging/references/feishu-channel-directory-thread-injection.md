# Case Z — Case Y's fix was defeated by a SECOND injection path: `channel_directory.json` (2026-12-20, failure #118)

**The 2026-10-24 fix (Case Y) did not hold.** It changed `deliver` from `origin` to an
explicit `feishu:oc_<chat_id>` (no thread id) — and the job's `origin.thread_id` was
nulled. That removed the thread id from **one** of the two places that could inject it.
The **second** place kept injecting it, and the cron report channel has been failing
**every single night since 2026-05-27** (307 logged occurrences, 152 for job
`406529dd5f2e` + 155 for `2409bfc322fb`).

The user's content still arrived (it rides the *attachment* path, which never had a
thread id). But the **report body** — the text explaining what happened — never
arrived. Both channels looked green or "already handled" in `jobs.json`.

## 🔴 The generalized lesson

> **A fix applied to ONE source of a value is not a fix.** Before declaring a
> stale-identifier bug closed, enumerate **every** path that can write that value
> into the delivery target, and neutralize all of them — or fix the *producer*
> of the bad value rather than each *consumer*.

The chain that defeated Case Y:

```
Feishu inbound message with a root_id
  → gateway/platforms/feishu.py:3040
      thread_id = message.thread_id or message.root_id or None   # ← root_id is a MESSAGE id
  → SessionSource.thread_id
  → ~/.hermes/sessions/sessions.json   origin.thread_id = "om_x100b60e..."   ← SOURCE A
  → gateway/channel_directory.py::_build_from_sessions()
      entry id = f"{chat_id}:{thread_id}"                          ← composite id
  → ~/.hermes/channel_directory.json                            ← SOURCE B (the one that won)
  → cron/scheduler.py::_resolve_single_delivery_target()
      resolve_channel_name("feishu", "oc_39c71...")                ← prefix-matches the composite
      → re-parses to chat_id + thread_id                          ← RE-INJECTS the bad id
  → adapter._send_raw_message()  receive_id_type="thread_id"
  → Feishu API → 99992402 field validation failed
```

Case Y nulled **Source A** (`origin.thread_id` in `jobs.json`). **Source B** — the
channel directory — is rebuilt **every 5 minutes** by the gateway ticker
(`CHANNEL_DIR_EVERY = 5` in `gateway/run.py:18294`) from `sessions.json`, so even
nulling Source A in `jobs.json` alone would be undone on the next rebuild.

## 🔴 Why the diagnostic was hard (and the exact technique that cracked it)

`99992402 field validation failed` says nothing about *which* field. The naive
move is to blame the payload. **The payload was innocent.** A controlled probe
matrix — same chat_id, same code path, one variable changed at a time — is what
isolated it:

| probe | result |
|---|---|
| `text` / plain ASCII | `success=True code=0` |
| `text` / CJK | `success=True code=0` |
| `post` + `{"tag":"md"}` | `success=True code=0` |
| `post` + `{"tag":"text"}` | `success=True code=0` |
| `post` + inline backtick / fenced code / markdown table / heading+bold | all `success=True code=0` |
| **real report content** (1753 chars, the exact `last_error` string) via `adapter.send()` | `success=True code=0` |
| same content **with `metadata={"thread_id": "om_x100b60e..."}`** | **`success=False code=99992402`** |
| same content **with `metadata={"thread_id": "omt_19988e..."}`** (a REAL topic id) | **`success=False code=99992402`** |
| same content **with `metadata=None`** | **`success=True code=0`** |

⇒ **The only variable that mattered was `metadata["thread_id"]` being present at all.**
Note the second row: even a *legitimate-looking* `omt_` topic id fails with the same
code, because `receive_id_type=thread_id` wants a **message** id, and the DM's topic
id isn't a routable receive target for this endpoint. **Do not assume an `omt_` id is
valid just because it looks thread-shaped** — Case Y's reference doc implied `omt_`
was the wrong *shape*; the deeper truth is that *any* thread id is wrong for a
`receive_id_type=thread_id` create against this chat.

## The fix (both sources, plus the producer)

1. `~/.hermes/sessions/sessions.json` → null the bogus `origin.thread_id`.
2. `~/.hermes/channel_directory.json` → replace the composite `oc_...:om_...` entry
   with a bare `{"id": "oc_<chat_id>", "name": ..., "type": "dm", "thread_id": null}`.
3. **Producer (upstream, not yet applied):** `gateway/platforms/feishu.py:3040`
   should not treat `root_id` as a thread id. Until that is changed, a user message
   with a root_id re-seeds the bad value and the directory rebuilds it back in.

Back up all three files before editing (`channel_directory.json` and `sessions.json`
are rewritten wholesale).

### Verify — read back the RESOLUTION, not just the file

The decisive assertion is what the scheduler *resolves*, because that is what the
adapter will use:

```python
import json, sys
sys.path.insert(0, "/home/ubuntu/.hermes/hermes-agent")
from cron.scheduler import _resolve_delivery_targets
jobs = json.load(open("/home/ubuntu/.hermes/cron/jobs.json"))
jobs = jobs if isinstance(jobs, list) else jobs.get("jobs", [])
for job in jobs:
    if job.get("id") in ("406529dd5f2e", "2409bfc322fb"):
        for t in _resolve_delivery_targets(job):
            print(job["id"], t["chat_id"], repr(t["thread_id"]))
            # EXPECT: chat_id=oc_...  thread_id=None   ← both jobs
```

Then send through the **real** scheduler path (`cron.scheduler._deliver_result(job, text)`),
not a hand-rolled `_send_to_platform` call — that is the only thing that proves the
scheduler routes correctly.

## 🔴 The generalizable diagnostic recipe

When a delivery error names a field but not the offending value:

1. **Build a one-variable-at-a-time probe matrix** against the real API using the
   real adapter. Change exactly one input per probe.
2. **Suspect the routing metadata before the payload.** `chat_id` / `thread_id` /
   `reply_to` are far more likely than the body text.
3. **Read the resolution function, not the config.** `jobs.json` is the *input* to
   delivery resolution, not its output. Print `_resolve_delivery_targets(job)` and
   compare with what the job file says — they can differ, because resolution consults
   `channel_directory.json`, which the job file never mentions.
4. **Count the failure window.** `grep -c 'delivery error' ~/.hermes/logs/errors.log`
   per job id gives the true outage duration. Here it was **307 occurrences over
   ~7 months** — nothing in the job status fields hinted at that.
5. **A "green" attachment path does not imply a green text path.** The content file
   attachment used `msg_type=file` with no thread id → always worked. The report body
   used `msg_type=post` with a thread id → always failed. Same chat, same job, same
   night, two opposite outcomes.

## Pitfalls

- **Do not stop at the first fix that "works".** Case Y's fix was verified (the job
  delivered once on 12-15) and still the underlying channel kept failing — because
  the *job config* was fixed but the *directory* was not.
- **`jobs.json` `origin.thread_id` is not the only `origin.thread_id`.**
  `sessions.json` holds the same value per session, and the directory is derived
  from it. Fixing the job file leaves the source intact.
- **The channel directory is a derived cache with a 5-minute TTL** — any manual edit
  to it can be overwritten. Always fix the producer (`sessions.json` / the adapter)
  too, or the manual edit is a no-op that looks like a fix for 5 minutes.
- **`resolve_channel_name()` does prefix matching**, so an explicit `oc_...` target
  can resolve to a *composite* `oc_...:thread` directory entry. That means an
  explicitly-threadless target can silently acquire a thread id downstream of the
  point where you set it. **Always assert the resolved `thread_id is None`.**
- **`99992402` is a surface error.** The underlying cause (`99992354 invalid
  open_message_id`) only appears if you query the id directly. Don't chase the
  surface code; chase what the adapter actually put in the request.
