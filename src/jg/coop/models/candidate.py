import itertools
import json
from collections.abc import Iterable
from datetime import date, timedelta
from enum import StrEnum, auto
from operator import attrgetter
from typing import Self

from peewee import (
    BooleanField,
    CharField,
    DateField,
    ForeignKeyField,
    IntegerField,
    fn,
)
from playhouse.shortcuts import model_to_dict
from pydantic import BaseModel as PydanticBaseModel, ConfigDict
from slugify import slugify

from jg.coop.lib.discord_club import ClubChannelID
from jg.coop.lib.location import REGIONS, FuzzyLocation, Location, repr_locations
from jg.coop.lib.text import get_tag_slug, remove_emoji
from jg.coop.models.base import BaseModel, JSONField, check_enum
from jg.coop.models.club import ClubChannel, ClubMessage, ClubUser


ANYWHERE_TAG_SLUG = "kdekoliv"

FILTERS = [
    ("location", "Místo", "geo-alt"),
    ("skill", "Zaměření", "tools"),
    ("language", "Jazyky", "chat-dots"),
]


class TagType(StrEnum):
    LOCATION = auto()
    SKILL = auto()
    LANGUAGE = auto()


class CandidateStatsName(StrEnum):
    LISTED_TOTAL = "listed_total"
    LISTED_READY = "listed_ready"
    LISTED_MEMBERS = "listed_members"
    LISTED_FEMININE = "listed_feminine"
    CHECKS = "checks"


class Tag(PydanticBaseModel):
    model_config = ConfigDict(frozen=True)

    slug: str
    type: TagType

    @property
    def name(self) -> str:
        return f"#{self.slug}"


class Badge(PydanticBaseModel):
    model_config = ConfigDict(frozen=True)

    icon: str
    label: str
    help_text: str
    promo: bool = False


class CandidatesFilterTag(Tag):
    is_fixed: bool = False


class CandidatesFilter(PydanticBaseModel):
    model_config = ConfigDict(frozen=True)

    heading: str
    icon: str
    tags: list[CandidatesFilterTag]
    browse_all_text: str | None = None

    @property
    def selectable_slugs(self) -> list[str]:
        return [tag.slug for tag in self.tags if not tag.is_fixed]


class Candidate(BaseModel):
    github_username = CharField(primary_key=True)
    github_url = CharField()
    user = ForeignKeyField(ClubUser, null=True, unique=True)
    name = CharField()
    bio = CharField(null=True)
    email = CharField(null=True)
    avatar_url = CharField()
    avatar_is_default = BooleanField()
    avatar_path = CharField(null=True)
    location_raw = CharField(null=True)
    location_fuzzy = JSONField(null=True)
    linkedin_url = CharField(null=True)
    skills = JSONField(default=list)
    domains = JSONField(default=list)
    experience = JSONField(default=list)
    secondary_school = CharField(null=True)
    university = CharField(null=True)
    languages = JSONField(default=list)
    is_ready = BooleanField()
    is_member = BooleanField()
    has_feminine_name = BooleanField()
    report_url = CharField(null=True)

    @property
    def yaml_url(self) -> str:
        return f"https://github.com/juniorguru/eggtray/blob/main/profiles/{self.github_username}.yml"

    @property
    def tags(self) -> list[Tag]:
        tags = []
        for skill in self.skills:
            tags.append(Tag(slug=get_tag_slug(skill), type=TagType.SKILL))
        if not self.locations:
            tags.append(Tag(slug=ANYWHERE_TAG_SLUG, type=TagType.LOCATION))
        for location in self.locations:
            slug = get_tag_slug(location.region)
            tags.append(Tag(slug=slug, type=TagType.LOCATION))
        for lang in self.languages:
            tags.append(Tag(slug=get_tag_slug(lang), type=TagType.LANGUAGE))
        return tags

    @property
    def badges(self) -> list[Badge]:
        badges = []
        if projects_count := self.list_projects.count():
            match projects_count:
                case 1:
                    label = "1 projekt"
                case _ if projects_count in range(2, 5):
                    label = f"{projects_count} projekty"
                case _:
                    label = f"{projects_count} projektů"
            badges.append(
                Badge(
                    icon="tools",
                    label=label,
                    help_text="Počet připnutých projektů na GitHubu",
                    promo=True,
                )
            )

        university_badges = {
            "it": Badge(
                icon="mortarboard-fill",
                label="IT VŠ",
                help_text="Má vystudovanou IT VŠ",
                promo=True,
            ),
            "math": Badge(
                icon="mortarboard-fill",
                label="matematická VŠ",
                help_text="Má vystudovanou matematickou VŠ",
                promo=True,
            ),
            "electro": Badge(
                icon="mortarboard-fill",
                label="elektro VŠ",
                help_text="Má vystudovanou elektrotechnickou VŠ",
                promo=True,
            ),
        }
        if university_badge := university_badges.get(self.university):
            badges.append(university_badge)

        knows_ai = (
            ClubMessage.select()
            .where(
                ClubMessage.author_id == self.user_id,
                ClubMessage.channel_id == ClubChannelID.AI,
            )
            .count()
            > 5
        )
        if knows_ai:
            badges.append(
                Badge(
                    icon="stars",
                    label="umí používat AI",
                    help_text="Na klubovém Discordu se aktivně účastní debat o umělé inteligenci",
                )
            )

        is_organized = (
            ClubMessage.select()
            .where(
                ClubMessage.author_id == self.user_id,
                ClubMessage.parent_channel_id == ClubChannelID.WEEKLY_PLANS,
            )
            .count()
            > 10
        )
        if is_organized:
            badges.append(
                Badge(
                    icon="calendar-check",
                    label="systematický přístup",
                    help_text="Pravidelně plánuje svůj týden na klubovém Discordu",
                )
            )

        communicates_online = (
            ClubMessage.select().where(ClubMessage.author_id == self.user_id).count()
            > 50
        )
        if communicates_online:
            badges.append(
                Badge(
                    icon="chat",
                    label="dobře komunikuje na dálku",
                    help_text="Aktivně píše na klubovém Discordu",
                )
            )

        has_feedback = (
            ClubChannel.select()
            .join(ClubMessage, on=(ClubChannel.id == ClubMessage.channel_id))
            .where(
                ClubChannel.author_id == self.user_id,
                ClubMessage.parent_channel_id.in_(
                    [ClubChannelID.CV_GITHUB_LINKEDIN, ClubChannelID.CREATIONS]
                ),
            )
            .count()
        )
        if has_feedback:
            badges.append(
                Badge(
                    icon="check2-square",
                    label="nebojí se zpětné vazby",
                    help_text="Žádá o zpětnou vazbu na klubovém Discordu (projekty, CV)",
                )
            )

        has_diary = (
            ClubChannel.select()
            .join(ClubMessage, on=(ClubChannel.id == ClubMessage.channel_id))
            .where(
                ClubChannel.author_id == self.user_id,
                ClubMessage.parent_channel_id == ClubChannelID.DIARIES,
            )
            .first()
        )
        if has_diary:
            badges.append(
                Badge(
                    icon="journals",
                    label="vede si deník",
                    help_text="Vede si deník o cestě do IT na klubovém Discordu",
                )
            )

        return badges

    @property
    def projects(self) -> Iterable["CandidateProject"]:
        return self.list_projects.order_by(CandidateProject.priority)

    @property
    def locations(self) -> list[Location]:
        if self.location_fuzzy:
            location_fuzzy = FuzzyLocation(**self.location_fuzzy)
            if not location_fuzzy.is_universal and len(location_fuzzy.locations) < 3:
                return location_fuzzy.locations
        return []

    @property
    def location_text(self) -> str | None:
        return repr_locations(self.locations)

    @property
    def school_text(self) -> str:
        prefixes = {
            "it": "IT ",
            "math": "matematická ",
            "electro": "elektro ",
            "non_it": "",
        }
        schools = []
        if (
            self.secondary_school
            and (self.secondary_school != "non_it" or not self.university)
            and not (self.university == "it" and self.secondary_school != "it")
        ):
            schools.append(prefixes[self.secondary_school] + "střední")
        if self.university:
            schools.append(prefixes[self.university] + "vysoká")
        return ", ".join(schools)

    @property
    def experience_text(self) -> str:
        experience = []
        if self.list_projects.count() > 0:
            experience.append("vlastní projekty")
        for exp in self.experience:
            experience.append(
                {
                    "volunteering": "dobrovolnictví v IT",
                    "intern": "stáž v IT",
                    "trainee": "trainee v IT",
                    "employee": "práce v IT",
                }[exp]
            )
        return ", ".join(experience)

    @property
    def is_highlighted(self) -> bool:
        return self.is_ready and self.is_member

    @classmethod
    def count(cls) -> int:
        return cls.select().count()

    @classmethod
    def count_ready(cls) -> int:
        return cls.select().where(cls.is_ready == True).count()

    @classmethod
    def count_members(cls) -> int:
        return cls.select().where(cls.is_member == True).count()

    @classmethod
    def count_feminine(cls) -> int:
        return cls.select().where(cls.has_feminine_name == True).count()

    @classmethod
    def listing(cls) -> Iterable[Self]:
        return cls.select().order_by(
            cls.is_ready.desc(), cls.is_member.desc(), fn.random()
        )

    @classmethod
    def promo_listing(cls, limit: int = 4) -> Iterable[Self]:
        first_half = limit // 2
        yield from (
            cls.listing().where(cls.has_feminine_name == True).limit(first_half)
        )
        yield from (
            cls.listing()
            .where(cls.has_feminine_name == False)
            .limit(limit - first_half)
        )

    @classmethod
    def dm_reports_listing(cls) -> Iterable[Self]:
        return (
            cls.listing()
            .join(ClubUser)
            .where(
                cls.is_member == True,
                cls.is_ready == False,
                cls.report_url.is_null(False),
                ClubUser.dm_channel_id.is_null(False),
            )
        )

    @classmethod
    def region_tags(cls) -> list[Tag]:
        return [Tag(slug=ANYWHERE_TAG_SLUG, type=TagType.LOCATION)] + [
            Tag(slug=get_tag_slug(region), type=TagType.LOCATION) for region in REGIONS
        ]

    @classmethod
    def tags_by_type(cls) -> dict[str, list[Tag]]:
        tags = sorted(
            set(
                itertools.chain.from_iterable(
                    candidate.tags for candidate in cls.listing()
                )
            ),
            key=attrgetter("type", "slug"),
        )
        return {
            str(type).lower(): list(tags)
            for type, tags in itertools.groupby(tags, key=attrgetter("type"))
        }


class CandidateProject(BaseModel):
    name = CharField(unique=True)
    candidate = ForeignKeyField(Candidate, backref="list_projects")
    title = CharField(null=True)
    source_url = CharField()
    demo_url = CharField(null=True)
    description = CharField(null=True)
    priority = IntegerField()
    start_on = DateField()
    end_on = DateField()
    topics = JSONField(default=list)
    thumbnail_path = CharField(null=True)

    @property
    def slug(self) -> str:
        return slugify(self.name)

    @property
    def name_repo(self) -> str:
        return self.source_url.rstrip("/").split("/")[-1]

    @property
    def title_pretty(self) -> str:
        return remove_emoji(self.title or self.name_repo)

    @property
    def duration(self) -> timedelta:
        return self.end_on - self.start_on

    @classmethod
    def listing(cls) -> Iterable[Self]:
        return cls.select()


class CandidateStats(BaseModel):
    class Meta:
        indexes = ((("month", "name"), True),)

    month = CharField(index=True)
    name = CharField(constraints=[check_enum("name", CandidateStatsName)])
    count = IntegerField()

    @classmethod
    def deserialize(cls, line: str) -> Self | None:
        data = json.loads(line)
        return cls.add(**data)

    def serialize(self) -> str:
        data = model_to_dict(self, exclude=[self.__class__.id])
        return json.dumps(data, ensure_ascii=False) + "\n"

    @classmethod
    def add(cls, **kwargs) -> None:
        insert = cls.insert(**kwargs).on_conflict(
            action="update",
            update={cls.count: kwargs["count"]},
            conflict_target=[cls.month, cls.name],
        )
        insert.execute()

    @classmethod
    def history(cls) -> Iterable[Self]:
        return cls.select().order_by(cls.month, cls.name)

    @classmethod
    def checks_count(cls, month: date) -> int | None:
        stats = (
            cls.select(cls.count)
            .where(
                cls.month == f"{month:%Y-%m}",
                cls.name == CandidateStatsName.CHECKS,
            )
            .first()
        )
        if not stats:
            return None
        return stats.count

    @classmethod
    def listed_breakdown(cls, month: date) -> dict[CandidateStatsName, int | None]:
        breakdown = {
            name: None for name in CandidateStatsName if name.startswith("listed_")
        }
        query = cls.select().where(
            cls.month == f"{month:%Y-%m}", cls.name.startswith("listed_")
        )
        for stats in query:
            breakdown[stats.name] = stats.count
        return breakdown

    @classmethod
    def listed_breakdown_ptc(
        cls, month: date
    ) -> dict[CandidateStatsName, float | None]:
        breakdown = cls.listed_breakdown(month)
        total_count = breakdown.pop("listed_total")
        return {name: calc_ptc(count, total_count) for name, count in breakdown.items()}


def get_candidates_filters(
    tags_by_type: dict[str, list[Tag]], region_tags: list[Tag]
) -> dict[str, CandidatesFilter]:
    """
    Decides which tags to offer in each candidates filter, keyed by tag type

    Regions are always offered in full, other tags only if any candidate has them.
    """
    tags_by_type = tags_by_type | {"location": region_tags}
    return {
        type: CandidatesFilter(
            heading=heading,
            icon=icon,
            tags=[
                CandidatesFilterTag(slug=tag.slug, type=tag.type)
                for tag in tags_by_type.get(type, [])
            ],
        )
        for type, heading, icon in FILTERS
    }


def calc_ptc(count: int | None, total_count: int | None) -> float | None:
    if count is None:
        return None
    if not total_count:
        return None
    return (count * 100) / total_count
