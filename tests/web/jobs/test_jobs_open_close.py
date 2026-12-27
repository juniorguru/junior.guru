import re

from playwright.sync_api import Page, expect
from web.helpers import create_job, hide_subscribe_box


def test_jobs_are_closed_initially(page: Page, jobs_page):
    create_job(title="Python Developer")
    jobs_page()
    page.goto("/jobs/")

    job = page.locator(".catalog-item.tagged")
    expect(job).not_to_have_class(re.compile(r"\bopen\b"))
    expect(job.locator(".catalog-title-link")).to_be_visible()
    expect(job.locator(".catalog-open")).to_be_visible()
    expect(job.locator(".catalog-close")).to_be_hidden()
    expect(job.locator(".catalog-actions")).to_be_hidden()
    expect(job.locator(".catalog-details")).to_be_hidden()


def test_clicking_title_opens_job(page: Page, jobs_page):
    create_job(title="Python Developer")
    jobs_page()
    page.goto("/jobs/")

    job = page.locator(".catalog-item.tagged")
    job.locator(".catalog-title-link").click()

    expect(page).to_have_url(re.compile(r"/jobs/$"))
    assert len(page.context.pages) == 1
    expect(job).to_have_class(re.compile(r"\bopen\b"))
    expect(job.locator(".catalog-title-link")).to_be_hidden()
    expect(job.locator(".catalog-open")).to_be_hidden()
    expect(job.locator(".catalog-title-text")).to_be_visible()
    expect(job.locator(".catalog-title-text")).to_have_text("Python Developer")
    expect(job.locator(".catalog-close")).to_be_visible()
    expect(job.locator(".catalog-actions")).to_be_visible()
    expect(job.locator(".catalog-details")).to_be_visible()


def test_clicking_close_closes_job(page: Page, jobs_page):
    create_job(title="Python Developer")
    jobs_page()
    page.goto("/jobs/")

    job = page.locator(".catalog-item.tagged")
    job.locator(".catalog-title-link").click()
    job.locator(".catalog-close").click()

    expect(job).not_to_have_class(re.compile(r"\bopen\b"))
    expect(job.locator(".catalog-title-link")).to_be_visible()
    expect(job.locator(".catalog-open")).to_be_visible()
    expect(job.locator(".catalog-title-text")).to_be_hidden()
    expect(job.locator(".catalog-close")).to_be_hidden()
    expect(job.locator(".catalog-actions")).to_be_hidden()
    expect(job.locator(".catalog-details")).to_be_hidden()


def test_opening_one_job_leaves_others_closed(page: Page, jobs_page):
    create_job(title="Python Developer")
    create_job(title="Java Developer")
    jobs_page()
    page.goto("/jobs/")

    jobs = page.locator(".catalog-item.tagged")
    jobs.nth(0).locator(".catalog-title-link").click()

    expect(jobs.nth(0)).to_have_class(re.compile(r"\bopen\b"))
    expect(jobs.nth(1)).not_to_have_class(re.compile(r"\bopen\b"))
    expect(jobs.nth(1).locator(".catalog-actions")).to_be_hidden()


def test_subscribe_box_hides_after_click(page: Page, jobs_page):
    create_job(title="Python Developer")
    jobs_page()
    page.goto("/jobs/")

    subscribe = page.locator(".jobs-subscribe")
    expect(subscribe).to_be_visible()
    subscribe.click()

    expect(subscribe).to_be_hidden()


def test_clicking_anywhere_on_job_opens_it(page: Page, jobs_page):
    create_job(title="Python Developer", company_name="Kuře Žluté, s.r.o.")
    jobs_page()
    page.goto("/jobs/")

    job = page.locator(".catalog-item.tagged")
    company = job.locator(".catalog-info").get_by_text("Kuře Žluté, s.r.o.")
    box = company.bounding_box()
    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)

    expect(job).to_have_class(re.compile(r"\bopen\b"))
    expect(page).to_have_url(re.compile(r"/jobs/$"))


def test_open_job_links_are_clickable(page: Page, jobs_page):
    create_job(title="Python Developer")
    jobs_page()
    page.goto("/jobs/")

    hide_subscribe_box(page)
    job = page.locator(".catalog-item.tagged")
    job.locator(".catalog-title-link").click()
    requested_urls = []
    page.context.on("request", lambda request: requested_urls.append(request.url))
    with page.context.expect_page() as new_page_info:
        job.locator(".catalog-action-button.continue").click()

    assert new_page_info.value.opener() == page
    assert "https://example.com/jobs/1" in requested_urls
    expect(job).to_have_class(re.compile(r"\bopen\b"))


def test_modifier_click_on_title_opens_job(page: Page, jobs_page):
    create_job(title="Python Developer")
    jobs_page()
    page.goto("/jobs/")

    job = page.locator(".catalog-item.tagged")
    new_pages = []
    page.context.on("page", lambda new_page: new_pages.append(new_page))
    job.locator(".catalog-title-link").click(modifiers=["ControlOrMeta"])

    expect(job).to_have_class(re.compile(r"\bopen\b"))
    expect(job.locator(".catalog-actions")).to_be_visible()
    expect(page).to_have_url(re.compile(r"/jobs/$"))
    assert new_pages == []
