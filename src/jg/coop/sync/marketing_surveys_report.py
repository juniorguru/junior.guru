import re

import click
from discord import Embed, ui

from jg.coop.cli.sync import main as cli
from jg.coop.lib import discord_task, loggers
from jg.coop.lib.discord_club import ClubClient, parse_channel
from jg.coop.lib.memberful import memberful_url
from jg.coop.lib.mutations import mutating_discord
from jg.coop.models.base import db
from jg.coop.models.club import ClubMessage
from jg.coop.models.subscription import SubscriptionSignupSurvey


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

    surveys = SubscriptionSignupSurvey.report_listing(exclude_account_ids=account_ids)
    logger.debug(f"About to report {len(surveys)} survey answers")

    for survey in surveys:
        logger.debug(f"Reporting survey answers: {survey.account_name}")
        # initial data
        message_content = f"{REPORT_EMOJI} "
        embed_description = format_embed_description(
            survey.marketing_type, survey.marketing_value, survey.audience_type
        )
        buttons = [
            ui.Button(
                emoji="💳",
                label="Memberful",
                url=memberful_url(survey.account_id),
            )
        ]

        # data depending on whether the user is on Discord
        user = survey.user
        message_content += format_member(
            user.mention if user else None,
            survey.discord_user_id,
            survey.account_name,
        )
        if user and (intro_message := user.intro):
            buttons.append(ui.Button(emoji="👋", label="#ahoj", url=intro_message.url))

        # id
        message_content += f" je v klubu! `#{survey.account_id}`"

        # send it!
        channel = await client.fetch_channel(channel_id)
        with mutating_discord(channel) as proxy:
            embed = Embed(description=embed_description) if embed_description else None
            await proxy.send(
                content=message_content, embed=embed, view=ui.View(*buttons)
            )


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
    """Describes the survey answers, leaving out the questions the member didn't answer"""
    description = ""
    if marketing_type:
        description += f"**Odkud:** `{marketing_type.upper()}`\n> {marketing_value}\n"
    if audience_type:
        description += f"**Kdo:** `{audience_type.upper()}`\n"
    return description
