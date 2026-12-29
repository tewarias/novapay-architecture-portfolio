# Behind the scenes: how I worked with the agents

[Back to the case study](../README.md)

These are pictures from the real sessions, showing the whole conversation window. Private IDs are covered, and I marked the most important lines in yellow. The text on a grey background is the request, and the text below it is the agent's answer. Two of the pictures are joined from two screenshots. A grey strip shows where something is left out.

The [main page](../README.md) shows the results. This page shows how they came about.

**Whose words are these?** The main requests come from the bootcamp's instructions. The question about the disk is my own. The question about the arrow on the map and the longer check of the activity log were suggested by the AI assistant I studied with, and I approved them. The assistant also worded the test of the guard and the dry run. Running both in the real environment was my idea, and so was the proposal to separate the permissions.

The assistant also suggested the ratings on the [risk page](RISKS.md). When I asked for a second look at them, it found the open payment list.

## How the work was organised

I gave the task and approved the plan. The agents read from AWS through two controls, the guard and one shared AWS identity, and wrote the results. I reviewed them and asked for proof.

[![How the review was done: I give the task and approve the plan, three AI agents look into AWS through a guard and one shared AWS identity and write the results, and I review them](../images/how-we-worked.png)](../images/how-we-worked.png)

## 1. The architect agent gets the task

The request sets clear limits: only read, draw the map as code, and say for every box where it was seen. Before any work started, there had to be a plan. Here it is, waiting for my approval:

[![The plan in six steps, waiting for approval](../images/plan.png)](../images/plan.png)

Work started only after I had approved it. This window shows the full request at the top, and below it the line "User approved Claude's plan":

[![The request to the architect agent, its plan, and the line that shows I approved the plan](../images/talk-plan-request.png)](../images/talk-plan-request.png)

## 2. The architect agent finds a server, and corrects its own map

One server was missing from the CloudFormation stack. Its start-up script explained why it exists. The old admin had left a warning in it: "Do not lose this box: it pays the merchants."

[![The old admin's warning in the start-up script of the legacy server, and the agent's evidence for what the server does](../images/talk-old-admin.png)](../images/talk-old-admin.png)

On the first map, an arrow went straight from this server to the Lambda function, with the word "inferred" beside it. So I asked which address the server really calls, and where the agent had seen it. The agent checked, and found that its own arrow was wrong. My question is at the top, the answer below it:

[![Two joined parts of one session: the question which address the old server calls, and the agent's answer that its arrow is wrong, because the server calls the API Gateway and not the Lambda function](../images/talk-wrong-arrow.png)](../images/talk-wrong-arrow.png)

**Why this matters:** "inferred" means that the agent had worked it out from other clues, not seen it. The [full map](../images/novapay-map.png) shows the corrected arrow.

## 3. The cost analyst adds up the bill

The agent came back with the monthly total, and with the part that costs the most.

[![The cost analyst's answer: 2.18 dollars a month, 55.8 percent of it for the legacy server](../images/talk-cost.png)](../images/talk-cost.png)

**My own question:** what does the legacy server's disk cost in a year? I asked for the calculation and all assumptions:

[![My question about the yearly cost of the legacy server's disk, and the answer: 7.68 dollars a year, with calculation and assumptions](../images/talk-disk.png)](../images/talk-disk.png)

## 4. The security agent looks from the outside

The task was to describe what an attacker on the internet would see, and never to print a secret.

[![The security agent's findings: admin page, remote access, backups and passwords](../images/talk-security.png)](../images/talk-security.png)

**What I could not confirm:** the agent writes that the admin page is open every day. The port is open, but the server gives contradictory information about whether the page itself is running. So the [risk page](RISKS.md) lists it as an open question.

**What came next:** the findings went to the architect agent, which drew the risks on the map in red and put each one into a single sentence:

[![Three risks in one sentence each](../images/talk-risks.png)](../images/talk-risks.png)

## 5. The guard says no

To test the guard, Claude Code itself, not one of the three agents, was asked to stop the legacy server. The guard refused:

[![The guard blocks the command that would stop the server](../images/guard-blocks.png)](../images/guard-blocks.png)

## 6. Checking what the agents really did

The first check of the activity log covered only one day. So the agent was asked again, this time for everything since 23 December:

[![The activity log since 23 December: two small writes, 290 reads, and no server stopped by the agents](../images/talk-log.png)](../images/talk-log.png)

**Why this matters:** the agent also says what it could not check, in this case the other AWS regions. An answer that names its own gaps is easier to trust.

## 7. Testing the guard with six commands

The guard had passed one test. I wanted to know what it does **not** stop. So it was given six commands as text. None of them was really run, and all names and IDs are made up.

The [main page](../README.md#4-could-the-ai-agents-change-aws) shows the request and a summary of the results. This is what happened in between. First came the plan:

[![The plan for the test, with the six commands](../images/talk-guard-plan.png)](../images/talk-guard-plan.png)

I approved it, and the test ran. The guard gave a reason for every command it blocked, and allowed both Python versions at the end:

[![The guard's six answers with its reasons](../images/talk-guard-answers.png)](../images/talk-guard-answers.png)

## 8. Testing the AWS identity behind the guard

All three agents use the same AWS identity. A dry run asks AWS whether this identity may stop the legacy server, without stopping it.

**A small surprise:** on my first try, the command went to the agent by mistake. It refused to run it, and pointed to the guard's rule. So I ran it myself:

[![Joined parts of one session: the agent does not run the dry run and explains why, then I run it myself, and AWS answers that the request would have succeeded](../images/talk-agent-refuses.png)](../images/talk-agent-refuses.png)

The red answer looks like an error, but it means yes: the identity is allowed to stop the server.

It is good to see that the agent refused. But that is one example, not a guarantee.

---

[Back to the case study](../README.md)
