---
name: mama-pipeline-ops
description: Operate Jure's mama video pipeline on the video server: answer "where is mom's video", check queue and job status, retry or resend jobs, switch shadow and auto mode, and diagnose common failures. Use when Jure asks about mom's videos, the pipeline, a held or failed job, or the upload app.
---

# Mama pipeline operations

The pipeline turns mom's Pocket 3 recordings into finished videos, brings them back into her program and mails them. You operate it only through `mamactl`, on the server or over `ssh video-server "mamactl ..."`. Rules for the machine you are on: `AGENTS.md`, section 1 and 2. Every symptom and its fix: `KAD_ZAPNE.md`. How it is built: `docs/ARCHITECTURE.md`.

Reply to Jure in Croatian, short, in everyday words, no dashes, no filler.

## Look (run without asking)
```
mamactl check                  # uses every part once: model, Hermes, mail, graphics, services. Mails Jure a test line
mamactl jobs --last 20         # one line a video, in his words; --json for the states as below
mamactl show <job>             # why it stopped
mamactl devices                # her laptop: last report, what waits there, free disk
mamactl health                 # the weekly report, now
mamactl maintenance            # what the night would delete; deletes nothing
mamactl correction list        # what Jure and mom corrected, and what came of it
```

`[!!]` in `mamactl check` names its own fix. What is missing on the server itself is repaired by one line, as often as one likes: `bash ~/mama-video-pipeline/server/deploy/setup.sh`. Jure types it in his own terminal, because it asks for his password; you read `~/mama-setup.log`.

## Change (say what will happen, wait for his yes)
```
mamactl retry <job> [--from <stage>]
mamactl resend <job> --to jure|mom
mamactl release <job>          # mom sees this finished video in her program
mamactl approve <job>          # a held video goes to MOM
mamactl delete <job> --da      # one video for good
mamactl mode shadow|auto
```
Nothing goes to mom without Jure's explicit yes in this conversation.

## "Where is mom's video?"
1. `mamactl jobs --last 5`: the newest job.
2. No new job: the clips have not arrived. `mamactl devices` says when her laptop last reported and what waits there. The clips are safe on her laptop and go by themselves when both machines are on.
3. Being made: say which step and that a video usually takes 40 to 90 minutes, one after the other.
4. `held` (zadržan) or `failed` (nije uspio): `mamactl show <job>`, explain the reason in one sentence, propose one fix from `KAD_ZAPNE.md`. A held video he can watch and decide on himself: the link is in the mail he got, or `mamactl review-link`.
5. `done`, but she does not see it: mode is `shadow` and Jure has not released it.

## The notebook of corrections: how the videos get better
Every correction Jure or mom pins to a second is saved by itself. One he says in chat you add with `mamactl correction add "<his words>"`.

Once a week, when Jure asks or the weekly report shows open corrections:
1. Read the open ones. Look for the same remark in two or more videos. One remark about one video is already fixed in that video and is not a rule: `mamactl correction drop <id> "<why>"`.
2. Pick at most ONE. Write it as one short rule in `skills/mama-video-auto/SKILL.md`, next to the rule it changes. Change an old sentence rather than adding a new one.
3. This happens on a computer where the code may change (AGENTS.md, section 4), never on the server: run `python tools/profile.py --no-install`, the tests, and `plan` on three approved videos. Compare the cuts and the length with the approved ones.
4. Branch, pull request, and tell Jure in two sentences what she or he said and what changes. He merges, never you.
5. After the merge: `mamactl correction rule <id> "<the rule>"`. The nightly update brings it to the server.

## Do not
- Read or change `/etc/mama-pipeline/.env`, touch `/data` by hand, or run the editor on a live job.
- Change anything in the repository folder on the server: the nightly update would refuse to install.
- Switch to `auto` without Jure.
