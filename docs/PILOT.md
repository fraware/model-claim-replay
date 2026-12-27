# Independent replay pilot and launch plan

[Start the public replay](https://fraware.github.io/model-claim-replay/causal.html) · [Report a session](https://github.com/fraware/model-claim-replay/issues/35) · [Methods](CAUSAL.md)

## Five independent sessions

Recruit five distinct external developers or evaluation researchers. Invite two harness maintainers, two model evaluators and one developer new to evaluation. Keep roles as recruitment goals. Include failures, avoid coaching before recording the first attempt and count one session per person. Exclude maintainers, bots, repeat runs and CI. A submitted session is self-reported unless witnessed. Do not equate these sessions with independent scientific replication.

1. Start a timer before opening the public replay. Report the two models’ scores and how many answers differ.
2. Download the reference and first-model response files. Score them in the [local tool](https://fraware.github.io/model-claim-replay/local.html). Explain which denominator was used.
3. Remove one response from a copy, rescore, and describe the difference. Stop the timer. Record any barrier even if the run failed.
4. If participating in the separate installation study, follow the [existing instructions](RELEASE_ACCEPTANCE.md). Record the installation time separately. Browser success does not count as an installation.
5. Post the template below on issue 35. Do not include private prompts, credentials, data, or sensitive identifiers.

```text
Date, browser/OS and tested revision
Prior experience and any affiliation with this project
Completed or stopped at which step
Elapsed time and any assistance
Scores and disagreements observed
Effect of one missing response
First confusing step or discrepancy
One real evaluation where this would help, or why it would not
```

## Invitation draft

I’m looking for five independent developers or evaluation researchers to try a short benchmark replay. You’ll compare two archived model runs and check what happens when one response is missing. No installation, account or model key is needed for the replay. Please record failures as well as successes. Instructions and reporting template at https://github.com/fraware/model-claim-replay/blob/main/docs/PILOT.md

## Public launch sequence

Maintainer records qualified sessions, failures, time to first report and unresolved scoring discrepancies. At five sessions, review the [existing external validation criteria](RELEASE_ACCEPTANCE.md) and pause broad promotion for unresolved errors. Keep independent raw-log replications separate. No messages are scheduled.

**Announcement draft for LinkedIn or X**

Two BIG-G models each got 95/190 on BIG-bench causal judgment. They disagreed on 114 answers. One chose Yes 174 times, the other 62. We rescored archived responses from all 12 dense zero-shot runs. Explore the rows at https://fraware.github.io/model-claim-replay/causal.html

**Follow-up after 24 hours**

Share all four tied comparisons and the two conflicting prompt pairs. Explain why the 114 disagreements fall to 112 after excluding those four rows. Link the original scoring code and task history. Invite a fresh reconstruction from upstream logs.

**Review after seven days**

Compare unique repository visitors and cloners with the previous seven days. Count distinct public reproduction reports, failures, and repeat usage separately. No telemetry measures local imports. Avoid estimating conversion from page views. Publish corrections before further outreach.
