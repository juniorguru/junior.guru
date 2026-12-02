import itertools
from collections.abc import Iterable
from enum import StrEnum
from itertools import groupby
from operator import attrgetter
from pathlib import Path
from typing import Self

import czech_sort
from peewee import BooleanField, CharField, IntegerField, TextField, fn

from jg.coop.lib.brand import site_url, static_url
from jg.coop.lib.images import IMAGES_DIR
from jg.coop.lib.memberful import (
    MONTHLY_PLAN_ID,
    checkout_url,
    student_pass_coupon_code,
    student_pass_utm_params,
)
from jg.coop.models.base import BaseModel
from jg.coop.models.partner import Partner
from jg.coop.models.sponsor import Sponsor
from jg.coop.models.topic import TopicMention


class CourseProviderGroup(StrEnum):
    HIGHLIGHTED = "highlighted"
    PARTNERS = "partners"
    OTHERS = "others"
    GRAVEYARD = "graveyard"


class CourseUP(BaseModel):
    id = IntegerField(primary_key=True)
    url = CharField()
    name = CharField()
    description = TextField()
    company_name = CharField()
    business_id = IntegerField(index=True)

    @classmethod
    def add(cls, **kwargs) -> None:
        cls.insert(**kwargs).on_conflict_ignore().execute()

    @classmethod
    def count(cls) -> int:
        return cls.select().count()

    @classmethod
    def course_provider_listing(cls, business_id: int) -> Iterable[Self]:
        return (
            cls.select()
            .where(cls.business_id == business_id)
            .order_by(fn.czech_sort(cls.name))
        )


class CourseProvider(BaseModel):
    name = CharField()
    slug = CharField(unique=True)
    url = CharField()
    is_gone = BooleanField(default=False)
    cz_business_id = IntegerField(null=True, index=True)
    cz_name = CharField(null=True)
    cz_legal_form = CharField(null=True)
    cz_years_in_business = IntegerField(null=True)
    sk_business_id = IntegerField(null=True, index=True)
    sk_name = CharField(null=True)
    sk_legal_form = CharField(null=True)
    sk_years_in_business = IntegerField(null=True)
    edit_url = CharField()
    page_title = CharField()
    page_description = CharField()
    page_lead = CharField()
    page_monthly_pageviews = IntegerField(null=True)
    page_last_month_pageviews = IntegerField(null=True)
    usp_description = TextField(null=True)  # unique selling proposition
    student_pass = BooleanField(default=False)

    @property
    def topic_mention(self) -> TopicMention:
        return TopicMention.get_by_id(self.slug)

    @property
    def catalogue_url(self) -> str:
        return site_url(f"courses/{self.slug}/")

    @property
    def page_url(self) -> str:
        return f"courses/{self.slug}.md"

    @property
    def logo_path(self) -> str | None:
        """Path to the logo relative to the images directory, if there is one"""
        path = Path("logos") / f"{self.slug}.svg"
        return str(path) if (IMAGES_DIR / path).exists() else None

    @property
    def student_pass_coupon(self) -> str:
        return student_pass_coupon_code(self.slug)

    @property
    def student_pass_checkout_url(self) -> str:
        return checkout_url(
            MONTHLY_PLAN_ID,
            coupon=self.student_pass_coupon,
            utm_params=student_pass_utm_params(self.slug),
        )

    @property
    def student_pass_path(self) -> str:
        return f"club/{self.slug}"

    @property
    def student_pass_page_url(self) -> str:
        return f"{self.student_pass_path}.jinja"

    @property
    def student_pass_absolute_url(self) -> str:
        return site_url(f"{self.student_pass_path}/")

    @property
    def group(self) -> CourseProviderGroup:
        if self.is_gone:
            return CourseProviderGroup.GRAVEYARD
        if org := self.organization:
            if isinstance(org, Sponsor):
                return CourseProviderGroup.HIGHLIGHTED
            if isinstance(org, Partner):
                return CourseProviderGroup.PARTNERS
        return CourseProviderGroup.OTHERS

    @property
    def list_courses_up(self) -> Iterable[CourseUP]:
        return CourseUP.course_provider_listing(self.cz_business_id)

    @property
    def organization(self) -> Sponsor | Partner | None:
        orgs = list(itertools.chain(Sponsor.listing(), Partner.listing()))
        if self.cz_business_id:
            orgs = (org for org in orgs if org.cz_business_id == self.cz_business_id)
        elif self.sk_business_id:
            orgs = (org for org in orgs if org.sk_business_id == self.sk_business_id)
        else:
            orgs = (
                org
                for org in orgs
                if (
                    org.cz_business_id is None
                    and org.sk_business_id is None
                    and org.slug == self.slug
                )
            )
        orgs = sorted(orgs, key=lambda subject: 0 if subject.slug == self.slug else 1)
        try:
            return orgs[0]
        except IndexError:
            return None

    def to_json_ld(self) -> dict:
        data = {
            "@type": "EducationalOrganization",
            "mainEntityOfPage": self.catalogue_url,
            "name": self.name,
            "url": self.url,
        }
        if org := self.organization:
            data["logo"] = static_url(org.logo_path)
        if companies := self._companies_json_ld():
            data["subOrganization"] = companies
        return data

    def _companies_json_ld(self) -> list[dict]:
        companies = [
            ("CZ", self.cz_business_id, self.cz_name),
            ("SK", self.sk_business_id, self.sk_name),
        ]
        return [
            {
                "@type": "Organization",
                "legalName": legal_name or self.name,
                "identifier": {
                    "@type": "PropertyValue",
                    "propertyID": "IČO",
                    "value": str(business_id),
                },
                "address": {"@type": "PostalAddress", "addressCountry": country},
            }
            for country, business_id, legal_name in companies
            if business_id
        ]

    @classmethod
    def listing(cls) -> Iterable[Self]:
        return cls.select().order_by(fn.czech_sort(cls.name))

    @classmethod
    def student_pass_listing(cls) -> Iterable[Self]:
        return (
            cls.select()
            .where(cls.student_pass == True, cls.is_gone == False)
            .order_by(fn.czech_sort(cls.name))
        )

    @classmethod
    def pageviews_listing(cls, metric_name: str) -> Iterable[Self]:
        metric_field = getattr(cls, metric_name)
        return (
            cls.select()
            .where(metric_field.is_null(False))
            .order_by(metric_field.desc())
        )

    @classmethod
    def topic_mentions_listing(
        cls, metric_name: str, min_value: int = 3
    ) -> Iterable[Self]:
        metric_field = getattr(TopicMention, metric_name)
        return (
            cls.select()
            .join(TopicMention, on=(cls.slug == TopicMention.name))
            .where(metric_field >= min_value)
            .order_by(metric_field.desc())
        )

    @classmethod
    def grouping(cls) -> list[tuple[CourseProviderGroup, list[Self]]]:
        groups = list(CourseProviderGroup)
        course_providers = sorted(
            cls.select(),
            key=lambda course_provider: (
                groups.index(course_provider.group),
                czech_sort.key(course_provider.name),
            ),
        )
        return [
            (group, list(items))
            for group, items in groupby(course_providers, attrgetter("group"))
        ]

    @classmethod
    def get_by_slug(cls, slug: str) -> Self:
        return cls.get(cls.slug == slug)

    def __str__(self) -> str:
        return self.name
