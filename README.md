# NovaPay AWS architecture review: why one merchant was paid twice

**Role:** Cloud architect (bootcamp case study) | **Environment:** my own AWS account | **Tools:** AWS, Claude Code, Python, GitHub

NovaPay is a fictional payments company that runs on real AWS infrastructure with simulated transactions. In the scenario, the original engineers have left, and the new CTO asks three questions: how does the system work, what does it cost, and what could fail? I led the review, with three AI agents doing the research.

Every evening at 18:00, two scheduled jobs on one undocumented EC2 instance requested the same payout, and the application accepted both. Over 13 days, this added up to **$3,431.04 in duplicate payouts** to one merchant.

## Key findings

- **Architecture:** every payout depends on a single legacy EC2 instance that is missing from the CloudFormation stack.
- **Cost:** about $2.18 a month at list price. The legacy instance, with its disk, address and alarms, accounts for 56% of that, although it runs only 26 minutes a day.
- **Risk:** administrative ports are publicly accessible, none of the eight alarms notifies an operator, and I found no working backup.
- **AI agent permissions:** the agents were told to work read-only, but AWS did not enforce it. Their AWS identity was allowed to stop the server that starts the payouts.
- **Recommendation:** contain the immediate risks first, for roughly $1.20 a month, then evaluate moving the payout job to the serverless application.

[![NovaPay on AWS: how a payment flows, and the four places where it can break](images/architecture.png)](images/architecture.png)

*Simplified from the architect agent's map. The numbers show how the money flows. The red letters mark the risks.*

**The details:** [Architecture brief](docs/ARCHITECTURE.md) | [Cost model](docs/PRICES.md) | [16 risks with evidence](docs/RISKS.md) | [Agent sessions](docs/BEHIND-THE-SCENES.md)

## 1. Tracing the duplicate payouts

The architect agent made two inventories: everything in the CloudFormation stack, and everything tagged for NovaPay. Comparing them revealed an EC2 instance outside the stack.

The customer-facing application is serverless: CloudFront, API Gateway, Lambda and DynamoDB. Payouts take a different path. At 17:55 Central Time, EventBridge Scheduler starts the EC2 instance. Five minutes later, two cron jobs on it call the same payout endpoint.

I asked for proof from two independent sources, and they agree:

- **The server configuration** has two cron jobs for the same payout, both at 18:00.
- **The payout records** show two equal payouts every evening from 15 to 27 December, to the same merchant.

One payout of each pair is a duplicate. Over these 13 evenings, that adds up to **$3,431.04**, or $263.93 a day on average.

[![NovaPay's payouts page: on 26 and 27 December the merchant received two equal payouts each evening, started by two different cron files on the same server](images/paid-twice.png)](images/paid-twice.png)

*Two of the 13 evenings, on NovaPay's own payouts page. The yellow marks show that the two payouts of each evening came from two different cron files.*

**The second cron job is only half of the cause.** Removing it stops today's problem, but any repeated request could still pay a merchant twice. The application itself should be **idempotent**: however often the same payout is requested, it is paid once.

**More detail:** [Architecture brief for the CTO](docs/ARCHITECTURE.md) | [Full architecture map](images/novapay-map.png) | [The map as Python code](diagram/diagram.py)

## 2. What it costs

The cost analyst agent measured 11 full days of usage, scaled it to a month, and applied the AWS list prices to every component it could measure:

| Component | Per month | Share |
|---|---:|---:|
| Legacy EC2 instance, disk, public address and four alarms | $1.22 | 56% |
| Other alarms, status checks, secret storage and small items | $0.93 | 42% |
| Serverless website, API and database | $0.04 | 2% |
| **Total at list price** | **$2.18** | **100%** |

*Amounts are rounded, so the lines add up to one cent more.*

The compute time costs only $0.11 a month. The disk costs $0.64, because it is billed even while the instance is off.

As a check, the agent compared this with the real charges. NovaPay had been running for 12 days, and Cost Explorer showed about $0.49. For a full month, that is about **$1.24**, which matches the cost model after AWS's free allowances.

At this scale, cost is not the reason to retire the instance. The risk is.

**More detail:** [Cost model, with the source of every price](docs/PRICES.md)

## 3. What could fail

| Finding | Evidence, and what is not certain |
|---|---|
| **All payouts depend on one server** | Every payout record I reviewed names it. Its disk is 93% full. |
| **A failed payout could go unnoticed** | Seven of the eight alarms have no action, and the eighth only stops the idle server. None checks the payout itself. |
| **Recovery is not assured** | I found no working backup of the four payment tables or the server. The newest local copy was 42 days old in the scenario. AWS Backup and one older storage bucket could not be checked. |
| **Payment data is public** | On 27 December, a test from outside returned the payment list without a login. A test receipt opened too. |
| **Administrative ports are public** | The network rules allow SSH (22) and the admin page (8081) from the whole internet. Whether the admin page is running could not be confirmed. |
| **Credentials are stored in plain text** | The server's start-up data contains an admin password and the payout token. |

**More detail:** [All 16 risks, rated by likelihood and impact, with evidence and fixes](docs/RISKS.md)

## 4. Could the AI agents change AWS?

All three agents shared one AWS identity and were told to only read. I wanted to know what would stop them if one of them tried to change something.

**Control 1, the guard, has a gap.** The guard is a small program that checks each command before it runs. When Claude Code was asked to stop the server, the guard blocked the command. I then had the guard judge six commands as text, without running any of them. It allowed both Python examples, because it does not inspect Python code:

[![Two joined parts of one session: the request to test the guard with six commands, and the results, where three are blocked and the two Python versions are allowed](images/talk-guard-summary.png)](images/talk-guard-summary.png)

**Control 2, the AWS identity, allows too much.** I ran an EC2 dry run, which checks a permission without doing anything. I expected a refusal. The red message looks like an error, but it means yes: the identity was allowed to stop the server.

[![The dry run command and the answer from AWS: the request would have succeeded, so the identity is allowed to stop the server](images/talk-login-answer.png)](images/talk-login-answer.png)

**CloudTrail, the activity log of AWS, recorded two writes and no instance stops by the agents' AWS identity.** The log covered 23 to 25 December, in the one region that could be checked, and also showed 290 reads. Both writes came from the practice environment's own status command.

So "read-only" was an instruction, not a control. I would fix it in this order:

1. **Separate the permissions.** The agents get a read-only role. Changes need a second, short-lived role and a person's approval.
2. **Improve the guard.** It asks a person before any script runs.
3. **Repeat the dry run.** AWS should then refuse it.

**More detail, with pictures from the sessions:** [Testing the guard](docs/BEHIND-THE-SCENES.md#7-testing-the-guard-with-six-commands) | [The dry run](docs/BEHIND-THE-SCENES.md#8-testing-the-aws-identity-behind-the-guard) | [The activity log](docs/BEHIND-THE-SCENES.md#6-checking-what-the-agents-really-did)

## What I would recommend next

These are proposals. None of them has been implemented yet.

| Priority | Action | How I calculated it | Added AWS cost per month |
|---|---|---|---:|
| 1 | Take a snapshot of the server's disk, so there is a way back, then archive the old logs and turn on log rotation | 8 GB × $0.05 | up to $0.40 |
| 2 | Remove the second cron job, and make the application refuse a second payout for the same merchant and date | Only code and settings change | $0.00 |
| 3 | Close the two public ports, make the receipts private, require a login for payment data, and let each user see only their own records | Code and settings, and Amazon Cognito for the login (Lite or Essentials tier, free for up to 10,000 monthly active users) | $0.00 |
| 4 | Rotate the exposed password and token, and move them to Secrets Manager | One secret for both × $0.40 | $0.40 |
| 5 | Turn on backups for the payment tables, and test a restore | 0.0002 GB × $0.20 | under $0.01 |
| 6 | Send alarms to an operator, and add one for missing or duplicate payouts | One alarm $0.10 + one metric $0.30 | up to $0.40 |
| | **Together** | | **roughly $1.20** |

*My estimate from AWS list prices, without engineering time. The snapshot price assumes a full 8 GB, and AWS bills only the data stored in it. The alarm may cost less, because AWS includes some free alarms and metrics.*

After that, I would evaluate replacing the EC2-based cron jobs with EventBridge Scheduler and Lambda, with application-level idempotency, failure monitoring and a tested rollback plan. Before any switch, I would test two payout requests at the same time and a retry after a timeout, and check that the payout records and the ledger agree. My next piece of work is to compare this design with the alternatives, and their costs.

## What I learned

- **Ask for proof, not only for answers.** AI agents work fast and sound sure, even when they have checked only part of the question. For example, the first check of the activity log covered only one day. The second one covered three.
- **An instruction is not a control.** The guard passed its first test. Only further tests showed the gap in it, and the open permission behind it.
- **The undocumented part can matter most.** One small server carried the biggest risk and the biggest share of the cost.

## My contribution and the agents' work

The Cloud Bootcamp provided the practice environment, the three agents and the main task prompts. I directed the review, approved the plans, questioned the answers, decided to test the controls in the real environment, and proposed separating the permissions. [Behind the scenes](docs/BEHIND-THE-SCENES.md) shows the sessions, and which ideas came from an AI assistant.

The [architecture brief](docs/ARCHITECTURE.md), the [cost model](docs/PRICES.md) and the full map are the agents' work from 25 December 2026, in their own wording. They say that nothing was changed in AWS. The activity log later qualified that, with the two small writes described above. This page, the risk page and "Behind the scenes" are my own report, and include what I found out afterwards.

Because this page describes weak spots, I left out everything that leads to the real system: addresses, the account number, resource IDs, passwords and tokens.

---

**Ashutosh Tewari** | [LinkedIn](https://www.linkedin.com/in/ashutosh-tewari) | [Read the story on Medium](https://medium.com/@ashutosh.tewari/do-not-lose-this-box-the-undocumented-server-that-paid-a-merchant-twice-ff06956c0c6b)

**AWS services in this review:** CloudFormation, CloudFront, S3, API Gateway, Lambda, DynamoDB, EventBridge, EC2, IAM, CloudWatch, CloudTrail, Price List, Cost Explorer

Built hands-on during the AI Agents Bootcamp (The Cloud Bootcamp).
