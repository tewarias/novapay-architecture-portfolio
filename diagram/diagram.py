"""NovaPay architecture, drawn as code from what was discovered in the AWS account (read only).

Run:  ~/.venvs/diagrams/bin/python diagram/diagram.py
Out:  diagram/novapay.png    (real AWS icons, `diagrams` + Graphviz)
      diagram/novapay.drawio (editable copy, draw.io AWS4 shapes)

Every box carries the read-only command that proved it exists (EVIDENCE). Red = risk, and every risk uses one of
exactly three labels: "Single point of failure", "Backups stopped", "Open to the internet".
Private values are replaced by words such as ACCOUNT-ID.
Region: us-east-1 ($AWS_DEFAULT_REGION). Re-verified 2026-12-25.
"""
import os
from xml.sax.saxutils import escape

from diagrams import Cluster, Diagram, Edge, Node
from diagrams.aws.compute import EC2, Lambda
from diagrams.aws.database import Dynamodb
from diagrams.aws.general import InternetAlt1, MobileClient
from diagrams.aws.integration import Eventbridge, EventbridgeScheduler
from diagrams.aws.management import CloudwatchAlarm, CloudwatchLogs, SystemsManagerParameterStore
from diagrams.aws.network import APIGateway, CloudFront, InternetGateway, Nacl
from diagrams.aws.storage import S3, ElasticBlockStoreEBSVolume

HERE = os.path.dirname(os.path.abspath(__file__))
RED, INK, GREY = "#d62728", "#232F3E", "#6b6b6b"
SPOF, BACKUP, OPEN = "Single point of failure", "Backups stopped", "Open to the internet"

# id: (label, diagrams class, drawio resIcon, group, risk label or None, one-sentence risk, evidence)
NODES = {
    # ---- outside AWS
    "phone": ("Customer's phone\n(/pay, /dashboard)", MobileClient, "mxgraph.aws4.mobile_client", "internet",
              None, None, "cloudformation describe-stacks novapay: Outputs AppURL, BuyACoffee"),
    "anyone": ("Anyone on the internet\n(0.0.0.0/0)", InternetAlt1, "mxgraph.aws4.internet_alt1", "internet",
               None, None, "ec2 describe-security-groups SG-ID: CidrIp 0.0.0.0/0"),
    # ---- edge
    "cf": ("CloudFront\nthe front door", CloudFront, "mxgraph.aws4.cloudfront", "edge",
           OPEN, "No WAF in front of checkout and old TLSv1 still accepted.",
           "cloudfront get-distribution DISTRIBUTION-ID: WebACLId empty, MinimumProtocolVersion TLSv1"),
    "web": ("Web pages bucket\nnovapay-web-...", S3, "mxgraph.aws4.s3", "edge", None, None,
            "cloudformation list-stack-resources novapay: WebBucket"),
    # ---- app (serverless)
    "apigw": ("HTTP API novapay-api\n/api/{proxy+}\nincl. POST /api/payouts/run", APIGateway,
              "mxgraph.aws4.api_gateway", "app",
              OPEN, "The payouts endpoint is on the public execute-api URL, guarded by one static token.",
              "apigatewayv2 get-routes API-ID; server user-data payouts.conf API_URL (value not shown)"),
    "api": ("Lambda novapay-api\npayments, refunds, payouts", Lambda, "mxgraph.aws4.lambda", "app", None, None,
            "lambda get-function-configuration novapay-api (env key names only)"),
    "bus": ("EventBridge bus novapay\n0 rules: nobody listens", Eventbridge, "mxgraph.aws4.eventbridge", "app",
            None, None, "events list-rules --event-bus-name novapay -> 0"),
    # ---- data
    "payments": ("payments table\n457 items", Dynamodb, "mxgraph.aws4.dynamodb", "data_bk",
                 BACKUP, "No point-in-time recovery and no backup: one bad delete loses every payment.",
                 "dynamodb describe-continuous-backups / list-backups novapay-payments"),
    "ledger": ("ledger table\n263 items", Dynamodb, "mxgraph.aws4.dynamodb", "data_bk",
               BACKUP, "No point-in-time recovery and no backup for the books.",
               "dynamodb describe-continuous-backups / list-backups novapay-ledger"),
    "refunds": ("refunds table", Dynamodb, "mxgraph.aws4.dynamodb", "data_bk",
                BACKUP, "No point-in-time recovery and no backup.",
                "dynamodb describe-continuous-backups / list-backups novapay-refunds"),
    "payouts": ("payouts table\n(holds the double payouts)", Dynamodb, "mxgraph.aws4.dynamodb", "data_bk",
                BACKUP, "No point-in-time recovery and no backup of what merchants were paid.",
                "dynamodb describe-continuous-backups novapay-payouts; GET /api/payouts"),
    "backups": ("Backups bucket\nnovapay-backups-...\nEMPTY", S3, "mxgraph.aws4.s3", "data_bk",
                BACKUP, "Empty: no copy of the payouts history exists outside the server.",
                "s3api list-objects-v2 novapay-backups-ACCOUNT-ID -> no objects"),
    "receipts": ("Receipts bucket\nreceipts/* public", S3, "mxgraph.aws4.s3", "data",
                 OPEN, "Bucket policy lets anyone (Principal *) read a customer's receipt by link.",
                 "s3api get-bucket-policy / get-public-access-block novapay-receipts-ACCOUNT-ID"),
    # ---- legacy, inside the VPC
    "igw": ("Internet gateway", InternetGateway, "mxgraph.aws4.internet_gateway", "vpc",
            None, None, "ec2 describe-route-tables: 0.0.0.0/0 -> igw"),
    "sg": ("novapay-legacy-sg\n22 SSH + 8081 admin\nfrom 0.0.0.0/0", Nacl, "mxgraph.aws4.network_access_control_list",
           "subnet", OPEN,
           "SSH and the old admin page (default login, plain HTTP, can change the payout bank) are open to all.",
           "ec2 describe-security-groups SG-ID; describe-subnets MapPublicIpOnLaunch=true"),
    "legacy": ("payouts server\nnovapay-payouts-legacy\nt4g.micro, us-east-1a\n"
               "on ~26 min/day\n2 crons at 18:00\ndisk 93% full", EC2, "mxgraph.aws4.ec2", "spof",
               SPOF, "One server in one AZ is the only thing that pays merchants, and it pays them twice.",
               "ec2 describe-instances I-ID; cloudtrail lookup-events Start 23:55:40 / Stop 00:21:51"),
    "vol": ("server disk\n0 snapshots, 0 AMIs\nnewest local copy\n42 days old",
            ElasticBlockStoreEBSVolume, "mxgraph.aws4.volume", "bk_vol",
            BACKUP, "No snapshot or AMI; backup.sh exits silently every night, so the newest copy is 42 days old.",
            "ec2 describe-snapshots/describe-images --owners self -> 0; ssm parameter heartbeat backup_age_days=42"),
    # ---- ops
    "sched": ("EventBridge Scheduler\nwake-legacy 17:55 CT\ntraffic-robot, status-checks", EventbridgeScheduler,
              "mxgraph.aws4.eventbridge_scheduler", "ops",
              SPOF, "One schedule starts the one server: if it fails, no merchant is paid that evening.",
              "scheduler get-schedule novapay-wake-legacy: cron(55 17 * * ? *) America/Chicago"),
    "alarms": ("CloudWatch alarms (8)\n7 notify nobody, none on the API\nidle-stop stops the server",
               CloudwatchAlarm, "mxgraph.aws4.alarm", "ops",
               SPOF, "If the server or checkout dies, no person is told.",
               "cloudwatch describe-alarms --alarm-name-prefix novapay (AlarmActions)"),
    "ssm": ("SSM parameter\n/novapay/legacy/heartbeat", SystemsManagerParameterStore,
            "mxgraph.aws4.parameter_store", "ops", None, None, "ssm get-parameter-history /novapay/legacy/heartbeat"),
    "status": ("Lambda novapay-status\n(status page)", Lambda, "mxgraph.aws4.lambda", "ops", None, None,
               "lambda list-functions; GET /api/status"),
    "logs": ("CloudWatch Logs\n/aws/lambda/novapay-*", CloudwatchLogs, "mxgraph.aws4.cloudwatch_logs", "ops",
             None, None, "logs describe-log-groups --log-group-name-prefix /aws/lambda/novapay"),
    "platform": ("Lambda novapay-platform\n(built the server;\nread only, never change)", Lambda,
                 "mxgraph.aws4.lambda", "ops", None, None, "cloudtrail lookup-events: RunInstances by novapay-platform"),
}

# (from, to, label, risk?)
EDGES = [
    ("phone", "cf", "1. HTTPS", False),
    ("cf", "web", "2. pages", False),
    ("cf", "apigw", "3. /api/*", False),
    ("apigw", "api", "4. invoke", False),
    ("api", "payments", "5. save payment", False),
    ("api", "ledger", "5. ledger entry", False),
    ("api", "refunds", "refunds", False),
    ("api", "receipts", "6. receipt", False),
    ("api", "bus", "events", False),
    ("api", "logs", "logs", False),
    ("sched", "legacy", "wake 17:55 CT", True),
    ("legacy", "apigw", "18:00 x2: POST /api/payouts/run", True),
    ("api", "payouts", "7. payout (twice)", True),
    ("legacy", "vol", "local tar.gz", False),
    ("vol", "backups", "nothing copied", True),
    ("legacy", "ssm", "heartbeat 5 min", False),
    ("alarms", "legacy", "idle 30 min: stop", False),
    ("anyone", "igw", "22, 8081", True),
    ("igw", "sg", "", True),
    ("sg", "legacy", "SSH, admin page", True),
    ("anyone", "receipts", "read any receipt", True),
    ("sched", "status", "every 5 min", False),
    ("platform", "legacy", "created", False),
]


def label_for(nid):
    label, _, _, _, risk, _, _ = NODES[nid]
    return f"{label}\n[{risk}]" if risk else label


def render_png():
    graph_attr = {"fontsize": "22", "pad": "0.5", "splines": "spline", "nodesep": "0.45", "ranksep": "1.1",
                  "labelloc": "t", "fontname": "Helvetica-Bold"}
    node_attr = {"fontsize": "12", "fontname": "Helvetica"}
    plain = {"bgcolor": "#f5f7fa", "pencolor": "#aab4c0", "fontsize": "15", "fontname": "Helvetica-Bold"}

    def red(title, bg="#fdecea", width="4"):
        return {"bgcolor": bg, "pencolor": RED, "penwidth": width, "fontcolor": RED, "fontsize": "15",
                "fontname": "Helvetica-Bold", "style": "rounded", "margin": "40"}

    made = {}

    def mk(nid):
        _, cls, _, _, risk, _, _ = NODES[nid]
        made[nid] = cls(label_for(nid), fontcolor=RED if risk else INK)

    with Diagram("NovaPay - how a payment flows, and what can break (us-east-1, verified 2026-12-25)",
                 filename=os.path.join(HERE, "novapay"), outformat="png", show=False, direction="LR",
                 graph_attr=graph_attr, node_attr=node_attr):
        with Cluster("Internet", graph_attr=plain):
            mk("phone"); mk("anyone")
        with Cluster("My AWS account - us-east-1", graph_attr={**plain, "bgcolor": "#ffffff"}):
            with Cluster("Edge", graph_attr=plain):
                mk("cf"); mk("web")
            with Cluster("App (serverless, managed by AWS across AZs)", graph_attr=plain):
                mk("apigw"); mk("api"); mk("bus")
            with Cluster("Data", graph_attr=plain):
                mk("receipts")
                with Cluster(BACKUP + ": no PITR, no backups, bucket empty", graph_attr=red(BACKUP)):
                    for n in ("payments", "ledger", "refunds", "payouts", "backups"):
                        mk(n)
            with Cluster("VPC novapay 10.42.0.0/16 - legacy, made by hand, NOT in the stack", graph_attr=plain):
                mk("igw")
                with Cluster(OPEN + ": public subnet novapay-public-a, us-east-1a, auto public IP",
                             graph_attr=red(OPEN, bg="#fff5f5", width="3")):
                    mk("sg")
                    with Cluster(SPOF, graph_attr=red(SPOF)):
                        mk("legacy")
                    with Cluster(BACKUP, graph_attr=red(BACKUP)):
                        mk("vol")
            with Cluster("Operations", graph_attr=plain):
                for n in ("sched", "alarms", "ssm", "status", "logs", "platform"):
                    mk(n)
        with Cluster("Legend", graph_attr=plain):
            Node("Red frame / red text / red arrow = risk, labelled\n"
                 "[Single point of failure]  [Backups stopped]  [Open to the internet]\n"
                 "Black = works as designed.   Numbers 1-7 = one payment's path.",
                 shape="note", style="filled", fillcolor="#fff", color=RED, fontcolor=RED, fontsize="13",
                 width="6", height="1")
        for a, b, label, risk in EDGES:
            e = Edge(label=label, color=RED if risk else "#444444", fontcolor=RED if risk else "#444444",
                     style="bold" if risk else "solid", fontsize="11")
            made[a] >> e >> made[b]
        # lay Operations and Data out as small grids instead of tall columns
        for a, b in (("platform", "alarms"), ("logs", "ssm"), ("payments", "payouts"), ("ledger", "backups")):
            made[a] >> Edge(style="invis") >> made[b]


# draw.io: hand-placed layout (x, y) per node, frames drawn behind them.
POS = {
    "phone": (40, 120), "anyone": (40, 620),
    "cf": (260, 120), "web": (260, 300),
    "apigw": (500, 120), "api": (740, 120), "bus": (740, 300),
    "receipts": (1000, 620), "payments": (1000, 120), "ledger": (1000, 260), "refunds": (1000, 400),
    "payouts": (1180, 120), "backups": (1180, 400),
    "igw": (260, 620), "sg": (480, 640), "legacy": (720, 640), "vol": (960, 860),
    "sched": (260, 1080), "alarms": (500, 1080), "ssm": (740, 1080), "status": (960, 1080),
    "logs": (1180, 1080), "platform": (40, 1080),
}
FRAMES = [  # (id, title, x, y, w, h, red?)
    ("f_aws", "My AWS account - us-east-1", 200, 40, 1160, 1220, False),
    ("f_bk", BACKUP + ": no PITR, no backups, bucket empty", 950, 70, 380, 450, True),
    ("f_vpc", "VPC novapay 10.42.0.0/16 - legacy, made by hand, NOT in the stack", 220, 560, 1120, 460, False),
    ("f_open", OPEN + ": public subnet novapay-public-a, us-east-1a, auto public IP", 420, 590, 800, 410, True),
    ("f_spof", SPOF, 640, 610, 230, 200, True),
    ("f_vol", BACKUP, 880, 830, 230, 160, True),
    ("f_ops", "Operations", 220, 1050, 1120, 190, False),
]


def render_drawio():
    cells = []
    for fid, title, x, y, w, h, is_red in FRAMES:
        c = RED if is_red else "#8899AA"
        cells.append(f'<mxCell id="{fid}" value="{escape(title)}" style="rounded=1;arcSize=3;html=1;whiteSpace=wrap;'
                     f'fillColor={"#FDECEA" if is_red else "none"};opacity={60 if is_red else 100};strokeColor={c};'
                     f'strokeWidth={4 if is_red else 1};fontColor={c};fontStyle=1;verticalAlign=top;align=left;'
                     f'spacingLeft=8;" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" '
                     f'as="geometry"/></mxCell>')
    for nid, (_, _, icon, group, risk, why, ev) in NODES.items():
        x, y = POS[nid]
        stroke = RED if risk else INK
        style = (f"sketch=0;outlineConnect=0;fontColor={stroke};strokeColor={stroke};strokeWidth={3 if risk else 1};"
                 f"fillColor={'#D62728' if risk else '#ED7100'};dashed=0;verticalLabelPosition=bottom;"
                 f"verticalAlign=top;align=center;html=1;whiteSpace=wrap;fontSize=11;"
                 f"shape=mxgraph.aws4.resourceIcon;resIcon={icon};")
        tip = f"Evidence: {ev}" + (f" | RISK [{risk}]: {why}" if risk else "")
        label = escape(label_for(nid)).replace("\n", "&#10;")
        cells.append(f'<object id="{nid}" label="{label}" tooltip="{escape(tip, {chr(34): "&quot;"})}">'
                     f'<mxCell style="{style}" vertex="1" parent="1">'
                     f'<mxGeometry x="{x}" y="{y}" width="60" height="60" as="geometry"/></mxCell></object>')
    for i, (a, b, label, risk) in enumerate(EDGES):
        color = RED if risk else "#444444"
        cells.append(f'<mxCell id="e{i}" value="{escape(label)}" style="edgeStyle=orthogonalEdgeStyle;rounded=1;'
                     f'html=1;strokeColor={color};fontColor={color};strokeWidth={3 if risk else 1};endArrow=block;'
                     f'labelBackgroundColor=#FFFFFF;" edge="1" parent="1" source="{a}" target="{b}">'
                     f'<mxGeometry relative="1" as="geometry"/></mxCell>')
    cells.append(f'<mxCell id="legend" value="Legend: red frame / red box / red arrow = risk, labelled '
                 f'[{SPOF}] [{BACKUP}] [{OPEN}]. Hover a box for its evidence command and the one-sentence risk. '
                 f'Black = works as designed. Numbers 1-7 = one payment\'s path." style="text;html=1;whiteSpace=wrap;'
                 f'fontColor={RED};align=left;fontStyle=1;" vertex="1" parent="1">'
                 f'<mxGeometry x="40" y="1290" width="1300" height="40" as="geometry"/></mxCell>')
    xml = ('<mxfile host="diagram.py"><diagram id="novapay" name="NovaPay"><mxGraphModel dx="1400" dy="900" '
           'grid="1" gridSize="10" page="1" pageWidth="1400" pageHeight="1360"><root><mxCell id="0"/>'
           '<mxCell id="1" parent="0"/>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>\n")
    with open(os.path.join(HERE, "novapay.drawio"), "w") as f:
        f.write(xml)


if __name__ == "__main__":
    render_png()
    render_drawio()
    print("wrote diagram/novapay.png and diagram/novapay.drawio")
