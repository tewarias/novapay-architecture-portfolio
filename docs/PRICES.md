# What NovaPay costs today

[Back to the case study](../README.md)

> **About this page:** The cost analyst agent wrote this on 25 December 2026, and I reviewed it. NovaPay is a practice company, and private details are replaced. Later findings are on the [front page](../README.md) and the [risk page](RISKS.md).

For Rachel Kim (CFO) and Dana Brooks (CTO). Prepared 2026-12-25 by the cost analyst. Read only: nothing in AWS was changed.

- **Region:** `us-east-1` (US East, N. Virginia). Source: `$AWS_DEFAULT_REGION`, `novapay status` ("region us-east-1"),
  and the server's zone `us-east-1a`. Account `<account-id>`.
- **Prices:** AWS Price List API, on-demand list prices, fetched on 2026-12-25 with
  `aws pricing get-products --region us-east-1 --service-code <code> --filters Type=TERM_MATCH,Field=regionCode,Value=us-east-1 Type=TERM_MATCH,Field=usagetype,Value=<usagetype>`
  (CloudFront is global and has no `regionCode`: filtered on `usagetype` only, US edge prices). The SKU in each row is
  the Price List product SKU.
- **Usage:** measured in the account over 11 full days (2026-12-14 00:00 to 2026-12-25 00:00 UTC), then scaled to one
  month of 730 hours (x 2.765). Every number below is an **estimate** at today's traffic.
- **List price, before the free tier.** This table is the honest price of what runs. AWS's always-free allowances
  (10 alarms, 10 custom metrics, 1M Lambda requests and 400,000 GB-seconds, CloudFront 1 TB / 10M requests, 5 GB of
  logs) would cover about $0.94 of it today; see "Check against real spend".
- **Money rule:** each row is worked out with exact decimals from the price text (never floats), shown to 4 decimals
  and in whole cents; the total is the exact sum rounded once to cents.

## Price per piece (most to least expensive)

| # | Piece | Unit price | How much we consume (per month) | Total per month (USD) | Source of the price |
|---|---|---|---|---|---|
| 1 | **Old server's disk** (EBS gp3 `<volume-id>`, 8 GB, 3,000 IOPS / 125 MB/s) | $0.08 per GB-month | 8 GB x 1 month (billed all month, even while the server is stopped). 3,000 IOPS and 125 MB/s are the gp3 baseline, no extra charge | 8 x 0.08 = **$0.6400** (64 cents) | AmazonEC2, SKU `JG3KUJMBRGHV3N8G`, usagetype `EBS:VolumeUsage.gp3` |
| 2 | **Old server's 4 alarms** (`novapay-legacy-cpu-high`, `-disk-high`, `-idle-stop`, `-status-check`; standard resolution, 300 s) | $0.10 per alarm-month | 4 alarms x 1 month | 4 x 0.10 = **$0.4000** (40 cents) | AmazonCloudWatch, SKU `EVETVUGEN3MUTMXM`, usagetype `CW:AlarmMonitorUsage` |
| 3 | Table alarms (4 x `novapay-*-throttles` on DynamoDB) | $0.10 per alarm-month | 4 alarms x 1 month | 4 x 0.10 = **$0.4000** (40 cents) | AmazonCloudWatch, SKU `EVETVUGEN3MUTMXM`, usagetype `CW:AlarmMonitorUsage` |
| 4 | Secret `novapay-agent-key` (Secrets Manager, platform; name only) | $0.40 per secret-month; $0.05 per 10,000 API calls | 1 secret; API calls about 0 | 1 x 0.40 = **$0.4000** (40 cents) | AWSSecretsManager, SKU `BJ3PQ9BYGU6P632F` (`USE1-AWSSecretsManager-Secrets`), API SKU `4MDZ5VNEJPMUTG9B` |
| 5 | **Old server** `novapay-payouts-legacy` (EC2 t4g.micro, Linux, on-demand) | $0.0084 per hour | 13.35 hours (26.3 min every evening x 30.42 days) | 13.35 x 0.0084 = **$0.1121** (11 cents) | AmazonEC2, SKU `6U8TKDT6A9WNJNP5`, usagetype `BoxUsage:t4g.micro` |
| 6 | Status-check function `novapay-status` (Lambda, arm64, 256 MB) | $0.0000133334 per GB-second; $0.20 per 1M requests | 8,743 runs (every 5 min); 6,293 GB-seconds (avg 2.9 s x 0.25 GB) | 6,293 x 0.0000133334 + 8,743 x 0.0000002 = **$0.0857** (9 cents) | AWSLambda, SKU `72SBSFWPMDTH8S3J` (`Lambda-GB-Second-ARM`, tier 1), SKU `K7BX6567RJ67A2KE` (`Request-ARM`) |
| 7 | **Old server's public address** (auto-assigned public IPv4; no Elastic IP exists) | $0.005 per hour in use | 13.35 hours (only while the server runs; released when it stops) | 13.35 x 0.005 = **$0.0667** (7 cents) | AmazonVPC, SKU `4GQUNXTFWVSGPUZK`, usagetype `USE1-PublicIPv4:InUseAddress` |
| 8 | **API function** `novapay-api` (Lambda, arm64, 256 MB) | $0.0000133334 per GB-second; $0.20 per 1M requests | 2,757 runs (2,190 from the traffic robot + about 470 through the API + a few others); 2,143 GB-seconds (avg 3.1 s x 0.25 GB) | 2,143 x 0.0000133334 + 2,757 x 0.0000002 = **$0.0291** (3 cents) | AWSLambda, SKU `72SBSFWPMDTH8S3J`, SKU `K7BX6567RJ67A2KE` |
| 9 | Old server's disk metric `NovaPay/Legacy DiskUsedPercent` (custom metric behind the disk alarm) | $0.30 per metric-month (prorated by the hour) | about 2 metric-hours a day (the 26-minute run crosses midnight UTC) = 61 of 730 hours | 61/730 x 0.30 = **$0.0250** (3 cents) | AmazonCloudWatch, SKU `KG586CTNGQ4VRZKZ`, usagetype `CW:MetricMonitorUsage` (first 10,000 tier) |
| 10 | Receipts bucket `novapay-receipts-...` (S3 Standard) | PUT $0.005 per 1,000; storage $0.023 per GB-month | 2,190 new receipts (72 a day, measured from object dates); 0.0005 GB stored | 2,190 x 0.000005 + 0.0005 x 0.023 = **$0.0110** (1 cent) | AmazonS3, SKU `E9YHNFENF4XQBZR6` (`Requests-Tier1`), SKU `WP9ANXZGBYYSGJEA` (`TimedStorage-ByteHrs`) |
| 11 | **Database**: 4 DynamoDB tables (payments, refunds, payouts, ledger), on-demand, 1 index each | Write $0.625 per 1M units; read $0.125 per 1M units; storage $0 for first 25 GB, then $0.25 per GB-month | 10,220 write units (5,110 on tables + 5,110 on their indexes); 72 read units; 0.0002 GB stored | 10,220 x 0.000000625 + 72 x 0.000000125 + $0 = **$0.0064** (1 cent) | AmazonDynamoDB, SKU `FGXVD96DKJMUASY3` (`WriteRequestUnits`), `4W4ZMC46EHE8XTTZ` (`ReadRequestUnits`), `F3E2EDSYC6ZNW7XP` (`TimedStorage-ByteHrs`) |
| 12 | Logs (CloudWatch Logs, `/aws/lambda/novapay-*`) | Ingest $0.50 per GB; storage $0.03 per GB-month | 0.0061 GB ingested; 0.0005 GB stored | 0.0061 x 0.50 + 0.0005 x 0.03 = **$0.0031** (0 cents) | AmazonCloudWatch, SKU `S8QGXX5R2BKKMDSJ` (`USE1-DataProcessing-Bytes`), `6K9ADYQAHV5KX9KZ` (`USE1-TimedStorage-ByteHrs`) |
| 13 | Event bus `novapay` (EventBridge custom events; 0 rules listen) | $1.00 per 1M events | 2,254 events | 2,254 x 0.000001 = **$0.0023** (0 cents) | AWSEvents, SKU `ZA92ERYNKX457AJD` (`USE1-Event-64K-Chunks`, custom events) |
| 14 | **Site**: CloudFront `<distribution-id>` (PriceClass_100) | $0.0100 per 10,000 HTTPS requests; $0.085 per GB out (US, first 10 TB) | 736 requests; 0.0041 GB out | 736 x 0.000001 + 0.0041 x 0.085 = **$0.0011** (0 cents) | AmazonCloudFront, SKU `NPFD6SEH9MXS8M4J` (`US-Requests-Tier2-HTTPS`), `GV2WFGX37Q9PDSHF` (`US-DataTransfer-Out-Bytes`) |
| 15 | Platform functions (`novapay-platform`, `NovaPayStack-artifacts`, `NovaPayStack-budget`; Lambda arm64) | $0.0000133334 per GB-second; $0.20 per 1M requests | about 28 runs; 54 GB-seconds | **$0.0007** (0 cents) | AWSLambda, SKU `72SBSFWPMDTH8S3J`, `K7BX6567RJ67A2KE` |
| 16 | **API**: HTTP API `novapay-api` (API Gateway `<api-id>`) | $1.00 per 1M requests (first 300M) | 470 requests | 470 x 0.000001 = **$0.0005** (0 cents) | AmazonApiGateway, SKU `FC2TWT2UEPTBKVBX` (`USE1-ApiGatewayHttpRequest`) |
| 17 | **Site**: web pages bucket `novapay-web-...` (S3 Standard) | storage $0.023 per GB-month; GET $0.004 per 10,000 | 0.0001 GB (14 files, 109 KB); 265 GETs at most (CloudFront misses) | 0.0001 x 0.023 + 265 x 0.0000004 = **$0.0001** (0 cents) | AmazonS3, SKU `WP9ANXZGBYYSGJEA`, `ZWQ6Q48CRJXX4FXE` (`Requests-Tier2`) |
| 18 | **Site**: CloudFront Function `novapay-rewrite` (viewer request) | $0 for the first 2M runs, then $0.10 per 1M | up to 736 runs | **$0.0000** | AmazonCloudFront, SKU `QAZUUEJG8GARJCET` (`Executions-CloudFrontFunctions`) |
| 19 | EventBridge Scheduler (3 schedules: wake-legacy daily 17:55 CT, traffic robot every 20 min, status checks every 5 min) | $0 for the first 14M runs, then $1.00 per 1M | 10,980 runs (30 + 2,190 + 8,760) | **$0.0000** | AWSEvents, SKU `UYXR5PNB8BYSVPGV` (`USE1-ScheduledInvocation`) |
| 20 | Backups bucket `novapay-backups-...` (S3) | $0.023 per GB-month | 0 objects, 0 GB (it is empty: that is a risk, not a saving) | **$0.0000** | AmazonS3, SKU `WP9ANXZGBYYSGJEA` |
| 21 | Network (VPC, 2 subnets, internet gateway, route table), IAM, CloudFormation stack, $50 budget | no hourly charge | n/a | **$0.0000** | No Price List charge for these; Cost Explorer shows $0 for CloudFormation and Budgets |
| 22 | Launch artifacts bucket `tcb-launch-artifacts-...` (platform) | $0.023 per GB-month | **not measured**: `s3:ListBucket` is denied to `novapay-agent` | **not priced** (Cost Explorer puts all S3 at $0.03 for December, so it is cents at most) | AmazonS3, SKU `WP9ANXZGBYYSGJEA` |

## Groups

| Group | Pieces (row #) | Per month | Share of total |
|---|---|---|---|
| **Old server group** | server (5), disk (1), address (7), its 4 alarms (2) | 0.1121 + 0.6400 + 0.0667 + 0.4000 = **$1.2188** (122 cents) | **55.8 %** |
| Old server group, including its disk metric (9) | as above + 0.0250 | $1.2438 (124 cents) | 57.0 % |
| **Serverless group** | site (14, 17, 18), API (16, 8), database (11) | 0.0011 + 0.0001 + 0 + 0.0005 + 0.0291 + 0.0064 = **$0.0372** (4 cents) | 1.7 % |
| Serverless group, including receipts (10) | as above + 0.0110 | $0.0482 (5 cents) | 2.2 % |
| Monitoring and ops | table alarms (3), status checks (6), logs (12), scheduler (19) | $0.4888 | 22.4 % |
| Platform | secret (4), platform functions (15), event bus (13), backups (20), network (21) | $0.4030 | 18.5 % |

## Assumptions

| # | Assumption | Value used | Where it comes from | How sure |
|---|---|---|---|---|
| A1 | Region | `us-east-1` | `$AWS_DEFAULT_REGION`; `novapay status`; instance zone `us-east-1a`; `diagram/diagram.py` | Certain |
| A2 | **Hours the old server runs per month** | **13.35 hours** (26.3 minutes a day x 30.42 days) | CloudTrail `lookup-events`: `StartInstances` every day at 23:55 UTC (schedule `novapay-wake-legacy`, `cron(55 17 * * ? *)` America/Chicago, every day of the week) and `StopInstances` about 26 minutes later (alarm `novapay-legacy-idle-stop`: CPU under 8 % for 6 x 5 min, action `ec2:stop`). The 11 runs from 14 to 24 December lasted 26:03 to 26:32 min, average 1,579.5 s | Good. Not counted: the one-off rebuild by the platform on 22 Dec (an extra 34 min). If someone wakes the server by hand, or the payouts job keeps it busy, it runs longer: each extra hour costs $0.0134 (server + address) |
| A3 | **Calls the app gets per month** | **About 2,760 calls to the API function**: 470 through API Gateway (customers, the old server's 18:00 payouts calls, pages) + 2,190 from the traffic robot (invokes the function directly, every 20 minutes) + a few others. Plus 8,743 status checks (a separate function) and 736 CloudFront requests | CloudWatch metrics, 11 days, x 2.765: API Gateway `Count` = 170; Lambda `Invocations` novapay-api = 997, novapay-status = 3,162; CloudFront `Requests` = 266; schedules `rate(20 minutes)` and `rate(5 minutes)` | Good for today. The account is 12 days old, so this is mostly the robot, not real merchants |
| A4 | Average run time of the functions | API 3.1 s, status 2.9 s, both 256 MB arm64 | Lambda `Duration` Sum / `Invocations`, same 11 days | Good. Unusually slow for small functions; if it drops, Lambda cost drops with it |
| A5 | Database writes | 2 write units per item written (table + its `by_merchant` index) | DynamoDB `ConsumedWriteCapacityUnits`: tables 1,848 and indexes 1,848 in 11 days | Good |
| A6 | Receipts written | 72 a day | Object dates in the receipts bucket: 73, 72 and 41 (half day) on 23-25 Dec; 265 on 22 Dec is the one-off rebuild | Good |
| A7 | A month | 730 hours = 30.42 days | AWS's own billing month | Convention |
| A8 | List price, no free tier, no Savings Plans or reserved prices | On-demand only | Price List `OnDemand` terms | By choice; see "Check against real spend" |
| A9 | Public address only while running | 13.35 h | `describe-instances`: no public IP while stopped; `describe-addresses`: no Elastic IP; subnet assigns a public IPv4 at start | Good |
| A10 | Data out of AWS other than through CloudFront | about 0 | The API answers through CloudFront; the old server sends little | Uncertain but tiny: 100 GB/month free to the internet anyway |

## What changes at 10x traffic

The traffic-driven pieces (site, API, function, database, receipts, event bus: rows 8, 10, 11, 13, 14, 16, 17) cost
$0.0504 today. Serverless means pay per use, so at 10x they cost about **$0.50**, and the month goes from **$2.18 to
about $2.64**. The old server, its disk, its alarms, the secret and the status checks do not change with traffic;
they cost the same whether nobody pays or everybody does. The disk (row 1) stays the largest line even at 10x.

## Check against real spend

One Cost Explorer call (1 cent), 1 to 25 December 2026 (NovaPay has existed since 13 December): about **$0.49** in
total. Biggest lines: EC2-Other (the disk) $0.23, Secrets Manager $0.14, EC2 compute $0.05, VPC (public address)
$0.03, S3 $0.03, DynamoDB $0.01; Lambda and CloudWatch $0.00 because the free tier covers them. Scaled to a month that
is about $1.24, which matches this table minus the always-free allowances ($2.18 - $0.94 = about $1.24). Cost Explorer
also shows $0.0012 for "AWS Payment Cryptography": no NovaPay piece uses it, so it is left out (not ours to judge).

## What drives the cost

The old payouts server is the cost driver: it runs only 13 hours a month, but its disk is paid for all 730 hours and it
needs 4 alarms, so it is more than half of NovaPay's bill, while the whole serverless app (site, API, database)
costs about 4 cents.

**Total per month (list price, today's traffic): $2.18 (218 cents)**. About $1.24 after AWS's always-free tier.
Launch artifacts bucket not included (not measurable with our read-only access; cents at most).
