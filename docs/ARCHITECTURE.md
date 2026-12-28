# How NovaPay works

[Back to the case study](../README.md)

> **About this page:** The architect agent wrote this on 25 December 2026, and I reviewed it. NovaPay is a practice company, and private details are replaced. Later findings are on the [front page](../README.md) and the [risk page](RISKS.md).

For Dana Brooks, CTO. Written 2026-12-25 from the AWS account itself (account `<account-id>`, region `us-east-1`),
read only: nothing was changed. Each number has its source in [brackets].

[![NovaPay architecture](../images/novapay-map.png)](../images/novapay-map.png)

Built by [diagram.py](../diagram/diagram.py). Red = risk.

## How a payment happens

1. The customer opens the NovaPay page on their phone. It goes to **CloudFront**, the front door
   [cloudfront get-distribution `<distribution-id>`].
2. CloudFront serves the pages from the **web bucket** and sends every `/api/*` call to the **HTTP API**
   [cloudformation list-stack-resources novapay; apigatewayv2 get-routes `<api-id>`].
3. The API runs one function, **`novapay-api`**, which handles payments, refunds and payouts
   [lambda get-function-configuration novapay-api].
4. The function saves the payment (457 so far) and writes a ledger entry (263 so far) in DynamoDB
   [dynamodb, diagram.py evidence].
5. It puts a receipt in the **receipts bucket** and announces an event on the `novapay` bus, where 0 rules listen,
   so nobody acts on it [events list-rules --event-bus-name novapay].
6. Every evening at 17:55 Austin time a schedule wakes an **old server** that is not part of the stack: it was made
   by hand [scheduler get-schedule novapay-wake-legacy].
7. At 18:00 **two** cron jobs on that server each call `POST /api/payouts/run`, so merchants get paid **twice**
   [server user-data payouts.conf; GET /api/payouts].
8. After about 30 idle minutes an alarm switches the server off again. It runs about 26 minutes a day
   [cloudtrail lookup-events Start/Stop; cloudwatch describe-alarms].

## What it costs

About **$2.18 a month** at list price, or about $1.24 after AWS's free tier [PRICES.md]. The **old server group**
(server, disk, address, 4 alarms) is **$1.22 = 55.8%** of the total, even though it runs only 13 hours a month: its
disk is paid for all month [PRICES.md, "Groups"]. The whole **serverless app** (site, API, database) is about
**$0.04** [PRICES.md, "Groups"]. At 10 times today's traffic the month goes to about $2.64 [PRICES.md, "What changes
at 10x traffic"]. Full table: [PRICES.md](PRICES.md).

## What worries us

- 🔴 **[Single point of failure]** One server in one zone (`us-east-1a`) is the only
  thing that pays merchants, and it pays them twice. One schedule starts it, and 7 of 8 alarms tell nobody, so if
  it dies no merchant is paid and no person is told [ec2 describe-instances; cloudwatch describe-alarms].
- 🔴 **[Backups stopped]** The 4 tables (payments, ledger, refunds, payouts) have no
  point-in-time recovery and no backup; the server disk has 0 snapshots; the backups bucket is empty; the newest copy
  is 42 days old and its disk is 93% full [dynamodb describe-continuous-backups; ec2 describe-snapshots; s3api
  list-objects-v2; heartbeat /novapay/legacy/heartbeat].
- 🔴 **[Open to the internet]** SSH (22) and the old admin page (8081, default login,
  can change the payout bank) are open to everyone; receipts can be read by anyone with the link; the payouts endpoint
  is public behind one static token; CloudFront has no firewall (WAF) and still accepts old TLSv1
  [ec2 describe-security-groups; s3api get-bucket-policy; apigatewayv2 get-routes; cloudfront get-distribution].

## What to look at first

1. **Stop the double payouts.** Remove one of the two 18:00 crons and check what was overpaid. Approves:
   **Mei Chen** (touches money), with Priya Raman for the server.
2. **Close what is open.** SSH and 8081 limited or closed, receipts private, a WAF and TLS 1.2 on CloudFront, a
   stronger guard on the payouts endpoint. Approves: **Sam Okafor**.
3. **Turn backups back on.** Point-in-time recovery on the 4 tables, disk snapshots, fix `backup.sh` so it fails
   loudly and copies to the bucket. Approves: **Priya Raman** (Rachel Kim for the added monthly cost).
4. **Make alarms reach a person** and add one on the API. Approves: **Priya Raman**.
5. **Plan to retire the server** (move payouts into the serverless app). Decision: **Dana Brooks**.

## What we do not know yet

- **The heartbeat may be lying.** It reports `admin_page: 0` and `root_login: 0`, but the firewall opens 8081 and
  SSH to the world and the setup script starts the admin page [heartbeat /novapay/legacy/heartbeat; ec2
  describe-security-groups]. Someone must check on the server itself.
- **`novapay-backups-old`** answers 403 Forbidden: we cannot tell whether it holds old backups, or whose it is
  [s3api head-bucket].
- **AWS Backup and DLM** (automatic snapshots) are access denied to us, so we cannot prove no backup plan exists
  elsewhere [backup list-backup-vaults; dlm get-lifecycle-policies].
- **What the server's role is allowed to do** was not checked; if it is broad, an open SSH port is worse.
- **The launch artifacts bucket** (`tcb-launch-artifacts-...`) cannot be listed, so its contents and cost are unknown
  (cents at most) [PRICES.md, row 22].
