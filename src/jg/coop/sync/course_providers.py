import math
from collections.abc import Callable, Iterable
from datetime import date, timedelta
from functools import wraps
from pathlib import Path
from typing import Self

import httpx2
import yaml
from pydantic import Field, HttpUrl, model_validator
from tenacity import retry_if_exception_type

from jg.coop.cli.sync import main as cli
from jg.coop.lib import apify, loggers
from jg.coop.lib.images import IMAGES_DIR
from jg.coop.lib.retrying import retry
from jg.coop.lib.yaml import YAMLConfig
from jg.coop.models.base import db
from jg.coop.models.course_provider import CourseProvider


YAML_DIR_PATH = Path("src/jg/coop/data/course_providers")

LOGOS_DIR = IMAGES_DIR / "logos"

LOGO_SUFFIXES = (".svg", ".png")  # in order of preference

STRING_LENGTH_SEO_LIMIT = 150

TITLE_LENGTH_SEO_LIMIT = 60


logger = loggers.from_path(__file__)


class CourseProviderConfig(YAMLConfig):
    name: str
    url: HttpUrl
    usp_description: str | None = None
    questions: list[str] | None = None
    cz_business_id: int | None = None
    sk_business_id: int | None = None
    is_gone: bool = False
    student_pass: bool = False
    brand_color: str | None = Field(default=None, pattern=r"^#[0-9a-f]{6}$")

    @model_validator(mode="after")
    def check_student_pass_brand_color(self) -> Self:
        if self.student_pass and not self.brand_color:
            raise ValueError("brand_color is required when student_pass is true")
        return self


@cli.sync_command()
@db.connection_context()
def main():
    CourseProvider.drop_table()
    CourseProvider.create_table()

    logger.info("Fetching data about companies")
    companies = {"cz": {}, "sk": {}}
    for company in apify.fetch_data("honzajavorek/companies"):
        companies[company["country_code"]][company["business_id"]] = company

    logo_filenames = [path.name for path in LOGOS_DIR.iterdir()]

    logger.info(f"Reading {YAML_DIR_PATH}/*.yml")
    for yaml_path in YAML_DIR_PATH.glob("*.yml"):
        logger.debug(f"Reading {yaml_path.name}")
        yaml_data = yaml.safe_load(yaml_path.read_text())
        config = CourseProviderConfig(**yaml_data)
        slug = yaml_path.stem
        logo_path = find_logo_path(slug, logo_filenames)
        check_student_pass_logo(slug, config.student_pass, logo_path)

        logger.debug(f"Pairing {slug!r} with company data")
        cz_company = (
            companies["cz"].get(config.cz_business_id)
            if config.cz_business_id
            else None
        )
        logger.debug(f"Czech company: {cz_company['name'] if cz_company else None!r}")
        sk_company = (
            companies["sk"].get(config.sk_business_id)
            if config.sk_business_id
            else None
        )
        logger.debug(f"Slovak company: {sk_company['name'] if sk_company else None!r}")

        logger.debug(f"Saving course provider {config.name!r}")
        CourseProvider.create(
            slug=slug,
            logo_path=logo_path,
            edit_url=(
                "https://github.com/juniorguru/junior.guru/"
                f"blob/main/src/jg/coop/data/course_providers/{slug}.yml"
            ),
            cz_name=cz_company["name"] if cz_company else None,
            cz_legal_form=cz_company["legal_form"] if cz_company else None,
            cz_years_in_business=(
                cz_company["years_in_business"] if cz_company else None
            ),
            sk_name=sk_company["name"] if sk_company else None,
            sk_legal_form=sk_company["legal_form"] if sk_company else None,
            sk_years_in_business=(
                sk_company["years_in_business"] if sk_company else None
            ),
            page_title=compile_page_title(config.name),
            page_description=(
                compile_gone_text(config.name)
                if config.is_gone
                else compile_page_description(config.name, config.questions)
            ),
            page_lead=(
                compile_gone_text(config.name)
                if config.is_gone
                else compile_page_lead(config.name, config.questions)
            ),
            **config.model_dump(),
        )
        logger.info(f"Loaded {yaml_path.name} as {config.name!r}")

    for metric_name, days, divisor in [
        ("page_monthly_pageviews", 365, 12),
        ("page_last_month_pageviews", 30, 1),
    ]:
        logger.info(f"Fetching analytics: {metric_name}")
        for page in fetch_course_pageviews(days):
            slug = page["value"].replace("/courses/", "")
            try:
                course_provider = CourseProvider.get_by_slug(slug)
                metric_value = math.ceil(page["pageviews"] / divisor)
                setattr(course_provider, metric_name, metric_value)
                course_provider.save()
                logger.info(f"Saved {slug} metric: {metric_name}={metric_value}")
            except CourseProvider.DoesNotExist:
                logger.warning(f"Course provider {slug!r} not found in the database")


@retry(retry=retry_if_exception_type(httpx2.HTTPError))
def fetch_course_pageviews(days: int) -> list[dict]:
    # The 365-day aggregation takes ~8s to generate server-side, so the read
    # timeout must be well above httpx2's 5s default or the request times out.
    response = httpx2.get(
        "https://simpleanalytics.com/junior.guru.json",
        params={
            "version": 5,
            "fields": "pages",
            "info": "false",
            "page": "/courses/*",
            "start": str(date.today() - timedelta(days=days)),
        },
        timeout=httpx2.Timeout(30.0),
    )
    logger.debug(f"API URL: {response.url}")
    response.raise_for_status()
    return response.json()["pages"]


def find_logo_path(slug: str, logo_filenames: Iterable[str]) -> str | None:
    """Returns path to the logo relative to the images directory, if there is one"""
    logo_filenames = set(logo_filenames)
    for suffix in LOGO_SUFFIXES:
        if (filename := f"{slug}{suffix}") in logo_filenames:
            return f"logos/{filename}"
    return None


def check_student_pass_logo(
    slug: str, student_pass: bool, logo_path: str | None
) -> None:
    if student_pass and not logo_path:
        filenames = " or ".join(f"{slug}{suffix}" for suffix in LOGO_SUFFIXES)
        raise ValueError(
            f"Course provider {slug!r} has a student pass, "
            f"but there is no {filenames} in {LOGOS_DIR}"
        )


def raise_if_too_long(fn: Callable[..., str]) -> Callable[..., str]:
    @wraps(fn)
    def wrapper(*args, **kwargs) -> str:
        s = fn(*args, **kwargs)
        if len(s) > STRING_LENGTH_SEO_LIMIT:
            raise ValueError(
                f"Return value of {fn.__name__}() has {len(s)} characters, limit is {STRING_LENGTH_SEO_LIMIT}: {s!r}"
            )
        return s

    return wrapper


def compile_page_title(name: str) -> str:
    """
    People search for course reviews using the word "recenze", so the title
    should contain it. Search engines truncate long titles, hence the fallback.
    """
    for title in [f"{name}: recenze a zkušenosti absolventů", f"{name}: recenze"]:
        if len(title) <= TITLE_LENGTH_SEO_LIMIT:
            return title
    raise ValueError(
        f"Page title for {name!r} has more than {TITLE_LENGTH_SEO_LIMIT} characters"
    )


@raise_if_too_long
def compile_page_description(name: str, extra_questions: list | None = None) -> str:
    texts = [
        f"Recenze a zkušenosti absolventů {name}.",
        "Vyplatí se?",
        "Je to vhodné jako rekvalifikace?",
    ]
    if extra_questions:
        texts += extra_questions
    return " ".join(texts)


@raise_if_too_long
def compile_page_lead(name: str, extra_questions: list | None = None) -> str:
    questions = [
        f"Vyplatí se {name}?",
        "Hledáš recenze od lidí, kteří s tím mají zkušenosti?",
        "Je to vhodné jako rekvalifikace?",
    ]
    if extra_questions:
        questions += extra_questions
    return " ".join(questions)


@raise_if_too_long
def compile_gone_text(name: str) -> str:
    return f"{name} už neexistuje. V tomto katalogu je jen pro úplnost, kdyby je někdo ještě hledal."
