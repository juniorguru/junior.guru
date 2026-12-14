import itertools
import math
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import click
from slugify import slugify

from jg.coop.cli.sync import main as cli
from jg.coop.lib import discord_task, loggers
from jg.coop.lib.discord_club import ClubClient, parse_channel
from jg.coop.lib.memberful import (
    MemberfulAPI,
    MemberfulCSV,
    is_individual_plan,
    memberful_url,
    timestamp_to_date,
)
from jg.coop.lib.mutations import mutating_discord
from jg.coop.lib.utm_params import pick_utm_params
from jg.coop.models.base import db
from jg.coop.models.subscription import (
    SubscriptionAudience,
    SubscriptionAudienceSurvey,
    SubscriptionCampaign,
    SubscriptionCancellation,
    SubscriptionCancellationReason,
    SubscriptionInternalReferrer,
    SubscriptionMarketingSurvey,
    SubscriptionReferrer,
)


MEMBERS_GQL_PATH = Path(__file__).parent / "members.gql"

AUDIENCE_SURVEY_COLUMN = "Co tě přivádí do klubu?"

# Memberful keeps the text a member picked. If you reword an option in Memberful,
# keep the old text here too, or the earlier answers drop out of the counts.
AUDIENCE_SURVEY_OPTIONS = {
    "Učím se tvořit software a hledám první práci v IT": SubscriptionAudience.JOB_SEEKER,
    "Tvořím software s AI, ale chci tomu rozumět víc do hloubky": SubscriptionAudience.AI_BUILDER,
    "Software tvořím už dlouho a přicházím radit ostatním": SubscriptionAudience.MENTOR,
    "Něco jiného": SubscriptionAudience.OTHER,
}


logger = loggers.from_path(__file__)


Row = dict[str, str]


@cli.sync_command()
@click.option(
    "--error-channel", "error_channel_id", default="business", type=parse_channel
)
@db.connection_context()
def main(error_channel_id: int):
    logger.info("Preparing")
    memberful = MemberfulAPI()

    tables = [
        SubscriptionCampaign,
        SubscriptionReferrer,
        SubscriptionInternalReferrer,
        SubscriptionMarketingSurvey,
        SubscriptionAudienceSurvey,
        SubscriptionCancellation,
    ]
    db.drop_tables(tables)
    db.create_tables(tables)

    try:
        logger.info("Fetching all members from Memberful API")
        members = list(
            logger.progress(memberful.get_nodes(MEMBERS_GQL_PATH.read_text()))
        )
        logger.info(f"Got {len(members)} members")
        emails = {member["email"]: int(member["id"]) for member in members}
        total_spend = {
            int(member["id"]): math.ceil(member["totalSpendCents"] / 100)
            for member in members
        }

        logger.info("Saving referrers")
        for member in members:
            if referrer := parse_referrer(member):
                if "path" in referrer:
                    SubscriptionInternalReferrer.create(**referrer)
                else:
                    SubscriptionReferrer.create(**referrer)

        logger.info("Saving campaigns")
        for member in members:
            if campaign := parse_campaign(member):
                SubscriptionCampaign.create(**campaign)

        logger.info("Fetching members data from Memberful CSV")
        memberful = MemberfulCSV()
        seen_account_ids = set()
        for csv_row in memberful.download_csv(
            path="/admin/members/exports",
            form_params={
                "csv_export[filter]": "active",
                "csv_export[preset]": "all_time",
                "commit": "Export",
            },
        ):
            account_id = int(csv_row["Memberful ID"])
            if account_id in seen_account_ids:
                # This CSV sometimes contains multiple rows for the same account if the account
                # has different plans etc. We do not really care about those fields, so we treat
                # the rows as duplicates to simplify further code.
                continue
            seen_account_ids.add(account_id)

            marketing_survey_answer = (
                csv_row["Jak ses dozvěděl(a) o junior.guru?"] or None
            )
            if marketing_survey_answer:
                marketing_survey_answer_type = classify_marketing_survey_answer(
                    marketing_survey_answer
                )
                SubscriptionMarketingSurvey.create(
                    account_id=account_id,
                    account_name=csv_row["Full Name"],
                    account_email=csv_row["Email"],
                    account_total_spend=total_spend[account_id],
                    created_on=date.fromisoformat(csv_row["Created at"]),
                    discord_user_id=get_discord_user_id(csv_row),
                    value=marketing_survey_answer,
                    type=marketing_survey_answer_type,
                )

            if audience_survey_answer := get_audience_survey_answer(csv_row):
                if audience := parse_audience_survey_answer(audience_survey_answer):
                    SubscriptionAudienceSurvey.create(
                        account_id=account_id,
                        account_name=csv_row["Full Name"],
                        account_email=csv_row["Email"],
                        account_total_spend=total_spend[account_id],
                        created_on=date.fromisoformat(csv_row["Created at"]),
                        discord_user_id=get_discord_user_id(csv_row),
                        value=audience_survey_answer,
                        type=audience,
                    )
                else:
                    logger.warning(
                        f"Unknown audience survey answer: {audience_survey_answer!r}"
                    )

        logger.info("Fetching cancellations data from Memberful CSV")
        csv_rows = itertools.chain(
            memberful.download_csv(
                path="/admin/csv_exports",
                url_params={
                    "filter": "all",
                    "type": "CancellationsCsvExport",
                },
            ),
            memberful.download_csv(
                path="/admin/csv_exports",
                url_params={
                    "filter": "all",
                    "type": "CancellationsCsvExport",
                    "scope": "completed",
                },
            ),
        )
        for csv_row in csv_rows:
            logger.debug(f"Processing cancellation:\n{csv_row!r}")
            if is_redacted_row(csv_row):
                logger.warning("Skipping redacted row")
                continue
            account_email = csv_row["Email"]
            if is_club_subscription(csv_row):
                logger.debug(f"Processing {account_email}")
                account_id = emails[account_email]
                logger.debug(f"Adding {memberful_url(account_id)} ({account_email})")
                SubscriptionCancellation.add(
                    account_id=account_id,
                    account_name=csv_row["Name"],
                    account_email=account_email,
                    account_total_spend=total_spend[account_id],
                    expires_on=get_date(csv_row),
                    reason=get_reason(csv_row),
                    feedback=get_feedback(csv_row),
                )
            else:
                logger.debug(f"Skipping {account_email}, not a club subscription")
    except Exception as e:
        logger.exception("Failed to fetch data from Memberful")
        discord_task.run(report_exception, error_channel_id, e)


@db.connection_context()
async def report_exception(client: ClubClient, channel_id: int, exception: Exception):
    logger.info("Reporting error to Discord")
    channel = await client.fetch_channel(channel_id)
    with mutating_discord(channel) as proxy:
        await proxy.send(
            f"Failed to fetch CSV data from Memberful:\n```\n{exception}\n```"
        )


def parse_referrer(member: dict) -> dict | None:
    """Returns fields of SubscriptionInternalReferrer (has 'path') or SubscriptionReferrer (has 'type')"""
    if not is_active(member) or not (url := get_referrer(member)):
        return None
    referrer = {
        "account_id": int(member["id"]),
        "account_name": member["fullName"],
        "account_email": member["email"],
        "account_total_spend": math.ceil(member["totalSpendCents"] / 100),
        "created_on": get_created_on(member),
        "url": url,
    }
    referrer_type = classify_referrer(url)
    if referrer_type.startswith("/"):
        return referrer | {"path": referrer_type}
    return referrer | {"type": referrer_type}


def parse_campaign(member: dict) -> dict | None:
    """Returns fields of SubscriptionCampaign if the member signed up to the club with UTM params"""
    if not member["orders"] or not is_club_member(member):
        return None
    utm_params = pick_utm_params(member["trackingParams"] or {})
    if "utm_source" not in utm_params:
        return None
    return {
        "account_id": int(member["id"]),
        "account_total_spend": math.ceil(member["totalSpendCents"] / 100),
        "created_on": get_created_on(member),
        "utm_source": utm_params["utm_source"],
        "utm_medium": utm_params.get("utm_medium"),
        "utm_campaign": utm_params.get("utm_campaign"),
    }


def is_club_member(member: dict) -> bool:
    """Tells individual club members apart from sponsors, partners, etc."""
    return any(
        is_individual_plan(subscription["plan"])
        for subscription in member["subscriptions"]
    )


def is_active(member: dict) -> bool:
    return any(subscription["active"] for subscription in member["subscriptions"])


def get_referrer(member: dict) -> str | None:
    return (member["trackingParams"] or {}).get("referrer") or None


def get_created_on(member: dict) -> date:
    return timestamp_to_date(min(order["createdAt"] for order in member["orders"]))


def classify_referrer(url: str) -> str:
    parts = urlparse(url)
    if parts.netloc == "junior.guru":
        return parts.path.rstrip("/") or "/"
    if parts.netloc == "t.co":
        return "twitter"
    if parts.netloc == "honzajavorek.cz":
        return "honzajavorek"
    domain = parts.netloc.split(".")[-2]
    if domain in ("google", "facebook", "linkedin", "youtube"):
        return domain
    return "other"


def get_discord_user_id(row: Row) -> int | None:
    if discord_user_id := (row.get("Discord User ID") or "").strip():
        return int(discord_user_id)
    return None


def get_audience_survey_answer(row: Row) -> str | None:
    """Picks the audience survey answer, tolerating whitespace differences in the column name"""
    column = normalize_whitespace(AUDIENCE_SURVEY_COLUMN)
    for key, value in row.items():
        if normalize_whitespace(key) == column:
            return value or None
    return None


def parse_audience_survey_answer(text: str) -> SubscriptionAudience | None:
    """Maps an option of the Memberful audience dropdown to its value"""
    options = {
        normalize_whitespace(option): audience
        for option, audience in AUDIENCE_SURVEY_OPTIONS.items()
    }
    return options.get(normalize_whitespace(text))


def normalize_whitespace(text: str) -> str:
    return " ".join(text.split())


def classify_marketing_survey_answer(text: str) -> str:
    text = text.strip()
    if re.search(r"\b(yablk\w+|rob\s*web)\b", text, re.IGNORECASE):
        return "yablko"
    if re.search(
        r"\b(pod[ck][aá]st\w*|spotify|rozbité prasátko|Street ?of ?Code)\b",
        text,
        re.IGNORECASE,
    ):
        return "podcasts"
    if re.search(r"\brecenz\w+\b", text, re.IGNORECASE):
        return "courses_search"
    if re.search(r"\bpyladies\b", text, re.IGNORECASE):
        return "courses"
    if re.search(r"\bczechitas\b", text, re.IGNORECASE):
        return "courses"
    if re.search(
        r"\b(software\s+development\s+academy|sd\s*academy|sda\s+academy)\b",
        text,
        re.IGNORECASE,
    ) or re.search(r"\bSDA\b", text):
        return "courses"
    if re.search(
        r"\b(kurz\w*|akademie|enget\w*|green\s*fox\w*|it\s*network\w*|nau[čc]\s+m[ěe]\s+it|webin[áa][řr]\w*)\b",
        text,
        re.IGNORECASE,
    ):
        return "courses"
    if re.search(r"\b(youtube|yt)\b", text, re.IGNORECASE):
        return "youtube"
    if re.search(r"\b(instagram\w*|insta\w*)\b", text, re.IGNORECASE):
        return "instagram"
    if re.search(r"\bIG\b", text):
        return "instagram"
    if re.search(r"\btik\s*tok\w*\b", text, re.IGNORECASE):
        return "tiktok"
    if re.search(r"\b(facebook\w*|fb|fcb)\b", text, re.IGNORECASE):
        return "facebook"
    if re.search(r"\blinkedin\w*\b", text, re.IGNORECASE) or re.search(r"\bLI\b", text):
        return "linkedin"
    if re.search(r"\b(ai|chat\s*gpt|claude|gemini|perplexity)\b", text, re.IGNORECASE):
        return "llm"
    if re.search(r"\b(goo?gl\w*|vyhled[aá]v\w+)\b", text, re.IGNORECASE):
        return "search"
    if re.search(
        r"\b(znám(ý|á)|komunit\w+|kamar[aá]d\w*|brat\w*|koleg\w*|br[aá]ch\w*|manžel\w*|partner\w*|p[řr][íi]a?tel\w*|přátelé|pratele|zn[áa]m[ée]\w*|doporu[čc]en\w+|Skládanka|Stan\w+ Prokop\w*|Tom\w* Hrn\w*)\b",
        text,
        re.IGNORECASE,
    ):
        return "friend"
    if re.search(r"^(tip\s+)?od\s+\w{3,}", text.strip(), re.IGNORECASE):
        return "friend"
    if re.search(
        r"\b(\w*hled[aá]\w+|h[ľl]ad[aá]\w+|search|na[šs]la|na[šs]i?el)\b",
        text,
        re.IGNORECASE,
    ):
        return "search"
    if re.search(r"\binternet\w?\b", text, re.IGNORECASE):
        return "internet"
    if re.search(r"^(net\w?|web\w?|online)$", text, re.IGNORECASE):
        return "internet"
    if re.search(r"^\b\w{1,2}\s+(internet|web|net)\w*$", text, re.IGNORECASE):
        return "internet"
    return "other"


def get_reason(row: Row) -> SubscriptionCancellationReason:
    if row["Reason"]:
        return SubscriptionCancellationReason(slugify(row["Reason"], separator="_"))
    else:
        return SubscriptionCancellationReason.UNKNOWN


def get_feedback(row: Row) -> str:
    return row["Feedback"] or None


def is_club_subscription(row: Row) -> bool:
    return "členství v klubu" in row["Plan"].lower()


def get_date(row: Row) -> date:
    value = row.get("Date") or row.get("Expiration Date")
    if value == "N/A" or not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"Invalid date format: {value!r}")


def is_redacted_row(row: Row) -> bool:
    data = dict(row)
    data.pop("Plan")
    if re.search(r"^Member \d+$", data["Name"]):
        data.pop("Name")
    return set(data.values()) <= {None, "N/A", ""}
