# What could break at NovaPay

[Back to the case study](../README.md)

This page lists 16 risks from the review: how we know each one, what it means for the business, and how I would fix it. The first steps, in order and with prices, are on the [front page](../README.md#what-i-would-recommend-next).

NovaPay is a practice company, and none of these fixes is in place yet. Numbers are from 25 to 27 December 2026.

[![Risk matrix: three of the 16 risks have both a high likelihood and a high impact: the merchant is paid twice, the app accepts a second payout, and two ports are open to the internet](../images/risk-matrix.png)](../images/risk-matrix.png)

The three red risks come first: the duplicate payout, the app that accepts it, and the two public ports. Only a snapshot of the server's disk comes before them, so there is a way back.

**The rules behind the ratings.** They are a judgement, not an official score:

| Rating | Likelihood | Impact |
|---|---|---|
| **High** | It happens now, or anyone could do it today | Money is lost, payouts stop, or payment records are gone |
| **Medium** | One other thing has to go wrong first | Customer data leaks, or a warning comes too late |
| **Low** | Several things have to go wrong first | Little harm |

The details follow in four groups, sorted by one question: how far away is the damage?

## Happening now

| Risk | How we know | What it means | Fix |
|---|---|---|---|
| **The merchant is paid twice** | Two cron jobs on the server, both at 18:00. The payout list shows two equal payouts for each of 13 dates | $3,431.04 too much from 15 to 27 December, $263.93 a day on average | Remove one cron job |
| **The app accepts a second payout** | Both requests were accepted on every one of those dates | Any repeated request can pay a merchant again, even after the cron job is gone | Refuse a second payout for the same merchant and date |
| **Nothing watches the payout** | The alarm list covers only the server, its disk and the database | The double payout sets off no alarm, and neither would a missing one or a broken checkout | Add alarms for the payout and the app |

## One failure away

| Risk | How we know | What it means | Fix |
|---|---|---|---|
| **One server starts every payout** | There is only one server, and every payout record I reviewed names it | If it fails, no merchant gets paid that evening | Take a snapshot, then evaluate moving the job to the serverless application |
| **The server's disk is 93% full** | The server's own report, and NovaPay's status page: a log file keeps growing | When the disk is full, the payout job stops | Archive the old logs, and turn on log rotation |
| **No working backup was found** | No backup of the four tables, no snapshot of the disk, and an empty backup bucket. AWS Backup and one older bucket could not be checked. The newest copy on the server itself was 42 days old on 25 December | We could not verify that lost payment records can be restored | Turn on backups, and test a restore |
| **None of the eight alarms notifies an operator** | The alarm settings: seven do nothing, and one switches the server off | A failure can stay unnoticed until a merchant complains | Send the alarms to an operator |

## One intruder away

| Risk | How we know | What it means | Fix |
|---|---|---|---|
| **Two ports are open to the internet** | The security group rules: port 22 (SSH) and port 8081 (admin page) accept everyone | Someone who gets in could change the bank account a merchant is paid to | Close both ports |
| **The payment list is open to anyone** | Tested from outside on 27 December: the app sent the list without asking for a login | Whoever knows the app's address can read amounts, the last four card digits and the links to the receipts | Ask for a login, and let each user see only their own records |
| **Customer receipts are public** | The S3 bucket policy allows it, and a test receipt opened without a login | Whoever has a link, and the payment list hands them out, can read what a customer bought | Make them private |
| **A password and a token are stored as plain text** | They are in the server's start-up data (the values were never printed) | Anyone with basic read access to the account can see them | Rotate both, and keep them in Secrets Manager |
| **One fixed token protects the payout request** | The API Gateway settings | Whoever has the token can start a payout | Use a login that expires |
| **The server's disk is not encrypted** | The security architect agent's check of the server | A copy of the disk could expose the payout token | Encrypt it, or retire the server |
| **CloudFront has no web firewall** | The CloudFront settings, which also still allow TLS 1.0, an outdated encryption version | Weaker protection for the checkout | Add AWS WAF, and require TLS 1.2 |

## One wrong command away

| Risk | How we know | What it means | Fix |
|---|---|---|---|
| **The guard does not check Python code** | My test with six commands: the two Python versions got through | A script could change AWS without being stopped | Ask a person before a script runs |
| **The agents' AWS identity can do more than read** | My dry run: it may stop the legacy server | "Read only" is a rule here, not a limit | A read-only identity, and a second one for changes |

The requests and answers are in [Behind the scenes](BEHIND-THE-SCENES.md).

## Not proven yet

A risk list should also say what nobody has confirmed:

- **Is the admin page really running?** The server reports that it is off, but its settings say the opposite. Until someone has checked on the server itself, I treat it as open.
- **Do the books match?** One agent reported that the ledger shows fewer payouts than were really made. I have not confirmed this.
- **Is there a backup somewhere else?** The agents' identity had no access to one older S3 bucket, or to AWS Backup.
- **What may the legacy server itself do in AWS?** According to the setup template, not much: report its own condition, and be managed remotely by AWS. That limits what an intruder could do from there. I have not confirmed it in the account itself.
