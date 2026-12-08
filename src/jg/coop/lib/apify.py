import os
from datetime import timedelta
from functools import lru_cache

from apify_client import ApifyClient

from jg.coop.lib import loggers
from jg.coop.lib.cache import cache
from jg.coop.lib.mutations import mutates


APIFY_API_KEY = os.getenv("APIFY_API_KEY")


logger = loggers.from_path(__file__)


@lru_cache
def create_client(token: str | None = None) -> ApifyClient:
    return ApifyClient(token=token or APIFY_API_KEY)


@mutates("apify", raises=True)
def run(
    actor_name: str, run_input: dict | None = None, token: str | None = None
) -> list[dict]:
    client = create_client(token=token)
    actor = client.actor(actor_name)

    logger.debug(f"Starting {actor_name}")
    run_info = actor.start(run_input=run_input)
    run = client.run(run_info.id)

    logger.debug(f"Waiting for {actor_name}")
    run_info = run.wait_for_finish()
    if run_info is None:
        raise RuntimeError(f"Run of {actor_name} did not finish in time")

    logger.debug(f"Finished! {run_info!r}")
    if run_info.status != "SUCCEEDED":
        raise RuntimeError(f"Run of {actor_name} failed: {run_info!r}")

    return list(run.dataset().iterate_items())


def fetch_data(
    actor_name: str,
    token: str | None = None,
    raise_if_missing: bool = True,
) -> list[dict]:
    """Returns items of the last successful run of given actor

    The lookup of the last run is never cached, so that a new run is always
    picked up. Items are cached by dataset ID, because a dataset of a finished
    run doesn't change.
    """
    client = create_client(token=token)

    logger.debug(f"Getting last successful run of {actor_name}")
    run_info = client.actor(actor_name).last_run(status="SUCCEEDED").get()
    if run_info is None:
        if raise_if_missing:
            raise RuntimeError(f"No successful runs of {actor_name!r} found")
        logger.error(f"No successful runs of {actor_name!r} found")
        return []

    run_url = f"https://console.apify.com/actors/{run_info.act_id}/runs/{run_info.id}"
    duration_s = (run_info.finished_at - run_info.started_at).total_seconds()
    logger.debug(
        f"Last successful run of {actor_name}: {run_url}, "
        f"finished {run_info.finished_at}, "
        f"took {duration_s}s"
    )
    return fetch_dataset_items(run_info.default_dataset_id, token=token)


@cache(expire=timedelta(days=7), tag="apify")
def fetch_dataset_items(dataset_id: str, token: str | None = None) -> list[dict]:
    client = create_client(token=token)
    logger.debug(f"Getting items of dataset {dataset_id}")
    return list(client.dataset(dataset_id).iterate_items())


@cache(expire=timedelta(seconds=10 * 60), tag="apify")
def fetch_scheduled_actors(token: str | None = None) -> list[str]:
    client = create_client(token=token)
    schedules = [
        schedule for schedule in client.schedules().list().items if schedule.is_enabled
    ]
    actor_ids = set()
    for schedule in schedules:
        schedule_actor_ids = [
            action.actor_id for action in schedule.actions if action.type == "RUN_ACTOR"
        ]
        actor_ids.update(schedule_actor_ids)
    actor_names = []
    for actor_id in actor_ids:
        if actor_info := client.actor(actor_id).get():
            actor_names.append(f"{actor_info.username}/{actor_info.name}")
        else:
            raise RuntimeError(f"Unable to load actor details for {actor_id}")
    return actor_names
