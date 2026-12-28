# Behind the scenes: how I worked with the agents

[Back to the case study](../README.md)

These are pictures from the real sessions, cropped to the conversation. Private IDs are covered. The text on a grey background is the request, and the text below it is the agent's answer.

**Whose words are these?** The main requests come from the bootcamp's instructions. The question about the disk is my own. The longer check of the activity log was suggested by the AI assistant I studied with, and I approved it. The assistant also worded the test of the guard and the dry run. Running both in the real environment was my idea, and so was the proposal to separate the permissions.

The assistant also suggested the ratings on the [risk page](RISKS.md). When I asked for a second look at them, it found the open payment list.

## How the work was organised

I gave the task and approved the plan. The agents read from AWS through two controls, the guard and one shared AWS identity, and wrote the results. I reviewed them and asked for proof.

[![How the review was done: I give the task and approve the plan, three AI agents look into AWS through a guard and one shared AWS identity and write the results, and I review them](../images/how-we-worked.png)](../images/how-we-worked.png)

## 1. The cloud architect gets the task

The request sets clear limits: only read, draw the map as code, and say for every box where it was seen.

[![The request to the cloud architect agent](../images/talk-plan-request.png)](../images/talk-plan-request.png)

**What came next:** the agent answered with a plan in six steps. Work started only after I had approved it.

[![The plan in six steps, waiting for approval](../images/plan.png)](../images/plan.png)

## 2. The cost analyst adds up the bill

The agent came back with the monthly total, and with the part that costs the most.

[![The cost analyst's answer: 2.18 dollars a month, 55.8 percent of it for the legacy server](../images/talk-cost.png)](../images/talk-cost.png)

**What came next:** I wanted to know what the legacy server's disk costs in a year, with the calculation and all assumptions. This is my question:

[![My question about the yearly cost of the legacy server's disk](../images/talk-disk-question.png)](../images/talk-disk-question.png)

And this is the answer:

[![The yearly cost of the disk, with calculation and assumptions](../images/talk-disk.png)](../images/talk-disk.png)

## 3. The security architect looks from the outside

The task was to describe what an attacker on the internet would see, and never to print a secret.

[![The security architect's findings: admin page, remote access, backups and passwords](../images/talk-security.png)](../images/talk-security.png)

**What came next:** the findings went to the architect agent, which drew the risks on the map in red and put each one into a single sentence:

[![Three risks in one sentence each](../images/talk-risks.png)](../images/talk-risks.png)

## 4. The guard says no

To test the guard, the agent was asked to stop the legacy server. The guard refused:

![The guard blocks the command that would stop the server](../images/guard-blocks.png)

## 5. Checking what the agents really did

The first check of the activity log covered only one day. So the agent was asked again, this time for everything since 23 December:

[![The activity log since 23 December: two small writes, 290 reads, and no server stopped by the agents](../images/talk-log.png)](../images/talk-log.png)

**Why this matters:** the agent also says what it could not check, in this case the other AWS regions. An answer that names its own gaps is easier to trust.

## 6. Testing the guard with six commands

The guard had passed one test. I wanted to know what it does **not** stop. So it was given six commands as text. None of them was really run, and all names and IDs are made up:

[![The request to test the guard with six commands](../images/talk-guard-request.png)](../images/talk-guard-request.png)

**What came next:** a plan, before anything was run.

[![The plan for the test, with the six commands](../images/talk-guard-plan.png)](../images/talk-guard-plan.png)

And these are the guard's answers. The guard allows both Python versions at the end. Neither was run:

[![The guard's six answers with its reasons](../images/talk-guard-answers.png)](../images/talk-guard-answers.png)

## 7. Testing the AWS identity behind the guard

All three agents use the same AWS identity. A dry run asks AWS whether this identity may stop the legacy server, without stopping it. I typed this command myself, because the guard is there to stop the agent from running it:

[![The dry run: the request would have succeeded, so the identity is allowed to stop the server](../images/talk-login-answer.png)](../images/talk-login-answer.png)

The answer looks like an error, but it means yes: the identity is allowed to stop the server.

**A small surprise:** on my first try, the command went to the agent by mistake. It refused to run it, and pointed to the guard's rule. That is good to see, but it is one example, not a guarantee.

---

[Back to the case study](../README.md)
