import csv
import json
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import ics

from jg.coop.lib.brand import CONTACT_EMAIL
from jg.coop.models.base import db
from jg.coop.models.course_provider import CourseProvider
from jg.coop.models.event import Event
from jg.coop.models.job import ListedJob
from jg.coop.models.podcast import PodcastEpisode
from jg.coop.models.role import InterestRole
from jg.coop.web.podcast_feed import build_podcast_feed


@db.connection_context()
def build_course_providers_api(api_dir, config):
    course_providers = [
        {
            "cz_business_id": (
                str(cp.cz_business_id).zfill(8) if cp.cz_business_id else None
            ),
            "sk_business_id": (
                str(cp.sk_business_id).zfill(8) if cp.sk_business_id else None
            ),
        }
        for cp in CourseProvider.listing()
    ]
    api_file = api_dir / "course-providers.json"
    with api_file.open("w", encoding="utf-8") as f:
        json.dump(course_providers, f, ensure_ascii=False, indent=2)


@db.connection_context()
def build_interests_api(api_dir, config) -> None:
    interests = [
        {"thread_id": thread_id, "role_id": role.club_id}
        for role in InterestRole.listing()
        for thread_id in role.threads_ids
    ]
    api_file = api_dir / "interests.json"
    with api_file.open("w", encoding="utf-8") as f:
        json.dump(interests, f, ensure_ascii=False, indent=2)


@db.connection_context()
def build_events_ics(api_dir, config):
    calendar = ics.Calendar(
        events=[
            ics.Event(
                summary=event.title,
                begin=naive_utc_to_prg(event.start_at),
                end=naive_utc_to_prg(event.end_at),
                description=event.url,
                organizer=ics.Organizer(
                    common_name="junior.guru klub", email=CONTACT_EMAIL
                ),
                location=event.club_event_url,
            )
            for event in Event.api_listing()
        ]
    )
    api_file = api_dir / "events.ics"
    with api_file.open("w", encoding="utf-8") as f:
        f.writelines(calendar)


@db.connection_context()
def build_events_honza_ics(api_dir, config):
    events = []
    for event in Event.api_listing():
        start_at = naive_utc_to_prg(event.start_at)
        ics_event_promo_day = ics.Event(
            summary="(Honza by měl promovat klubovou akci)",
            begin=start_at - timedelta(days=7),
            description=event.url,
        )
        ics_event_promo_day.make_all_day()
        events.append(ics_event_promo_day)
        ics_event_day = ics.Event(
            summary="Akce v klubu",
            begin=start_at,
            description=event.url,
        )
        ics_event_day.make_all_day()
        events.append(ics_event_day)
        events.append(
            ics.Event(
                summary=event.get_full_title(),
                begin=start_at - timedelta(minutes=30),
                duration=timedelta(hours=3),
                description=event.url,
            )
        )
    calendar = ics.Calendar(events=events)
    api_file = api_dir / "events-honza.ics"
    with api_file.open("w", encoding="utf-8") as f:
        f.writelines(calendar)


@db.connection_context()
def build_czechitas_csv(api_dir, config):
    rows = [job.to_czechitas_api() for job in ListedJob.api_listing()]
    api_file = api_dir / "jobs.csv"
    if rows:
        with api_file.open("w", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)


@db.connection_context()
def build_podcast_xml(api_dir, config):
    xml = build_podcast_feed(
        list(PodcastEpisode.api_listing()),
        copyright_year=PodcastEpisode.copyright_year(),
        built_at=datetime.now(UTC),
    )
    (api_dir / "podcast.xml").write_bytes(xml)


def naive_utc_to_prg(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC).astimezone(ZoneInfo("Europe/Prague"))
