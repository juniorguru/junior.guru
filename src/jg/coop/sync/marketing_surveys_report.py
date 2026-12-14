import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from operator import attrgetter

import click
from discord import Embed, ui

from jg.coop.cli.sync import main as cli
from jg.coop.lib import discord_task, loggers
from jg.coop.lib.discord_club import ClubClient, parse_channel
from jg.coop.lib.memberful import memberful_url
from jg.coop.lib.mutations import mutating_discord
from jg.coop.models.base import db
from jg.coop.models.club import ClubMessage
from jg.coop.models.subscription import (
    SubscriptionAudienceSurvey,
    SubscriptionMarketingSurvey,
    find_club_user,
)


logger = loggers.from_path(__file__)


REPORT_EMOJI = "👋"

ID_RE = re.compile(r"`#(\d+)`")


@cli.sync_command(dependencies=["club-content", "subscriptions-csv"])
@click.option("--channel", "channel_id", default="business", type=parse_channel)
def main(channel_id):
    discord_task.run(report, channel_id)


@db.connection_context()
async def report(client: ClubClient, channel_id: int):
    account_ids = [
        int(ID_RE.search(message.content).group(1))
        for message in ClubMessage.channel_listing(
            channel_id, starting_emoji=REPORT_EMOJI, by_bot=True
        )
    ]
    logger.debug(f"Found {len(account_ids)} reported survey answers")

    reports = merge_survey_answers(
        SubscriptionMarketingSurvey.report_listing(exclude_account_ids=account_ids),
        SubscriptionAudienceSurvey.report_listing(exclude_account_ids=account_ids),
    )
    logger.debug(f"About to report {len(reports)} survey answers")

    for survey_report in reports:
        logger.debug(f"Reporting survey answers: {survey_report.account_name}")
        # initial data
        message_content = f"{REPORT_EMOJI} "
        embed_description = format_embed_description(
            survey_report.marketing_type,
            survey_report.marketing_value,
            survey_report.audience_type,
        )
        buttons = [
            ui.Button(
                emoji="💳",
                label="Memberful",
                url=memberful_url(survey_report.account_id),
            )
        ]

        # data depending on whether the user is on Discord
        user = find_club_user(survey_report.discord_user_id, survey_report.account_id)
        message_content += format_member(
            user.mention if user else None,
            survey_report.discord_user_id,
            survey_report.account_name,
        )
        if user and (intro_message := user.intro):
            buttons.append(ui.Button(emoji="👋", label="#ahoj", url=intro_message.url))

        # id
        message_content += f" je v klubu! `#{survey_report.account_id}`"

        # send it!
        channel = await client.fetch_channel(channel_id)
        with mutating_discord(channel) as proxy:
            embed = Embed(description=embed_description)
            await proxy.send(
                content=message_content, embed=embed, view=ui.View(*buttons)
            )


@dataclass(frozen=True)
class SurveyReport:
    account_id: int
    account_name: str
    created_on: date
    discord_user_id: int | None
    marketing_type: str | None
    marketing_value: str | None
    audience_type: str | None


def merge_survey_answers(
    marketing_answers: Iterable[SubscriptionMarketingSurvey],
    audience_answers: Iterable[SubscriptionAudienceSurvey],
) -> list[SurveyReport]:
    """Merges answers to both signup survey questions into one report per account"""
    marketing_by_account = {answer.account_id: answer for answer in marketing_answers}
    audience_by_account = {answer.account_id: answer for answer in audience_answers}
    reports = []
    for account_id in marketing_by_account.keys() | audience_by_account.keys():
        marketing = marketing_by_account.get(account_id)
        audience = audience_by_account.get(account_id)
        any_answer = marketing or audience
        reports.append(
            SurveyReport(
                account_id=account_id,
                account_name=any_answer.account_name,
                created_on=any_answer.created_on,
                discord_user_id=(
                    (marketing and marketing.discord_user_id)
                    or (audience and audience.discord_user_id)
                    or None
                ),
                marketing_type=marketing.type if marketing else None,
                marketing_value=marketing.value if marketing else None,
                audience_type=audience.type if audience else None,
            )
        )
    return sorted(reports, key=attrgetter("created_on", "account_id"))


def format_member(
    user_mention: str | None, discord_user_id: int | None, account_name: str
) -> str:
    """Mentions the member on Discord if possible, even before the bot knows them"""
    if user_mention:
        return user_mention
    if discord_user_id:
        return f"<@{discord_user_id}>"
    return f"**{account_name}**"


def format_embed_description(
    marketing_type: str | None, marketing_value: str | None, audience_type: str | None
) -> str:
    description = ""
    if marketing_type:
        description += f"**Odkud:** `{marketing_type.upper()}`\n> {marketing_value}\n"
    if audience_type:
        description += f"**Kdo:** `{audience_type.upper()}`\n"
    return description
