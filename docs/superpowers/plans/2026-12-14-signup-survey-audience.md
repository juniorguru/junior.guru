# Signup Survey Audience Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Store each new member's answer to the Memberful dropdown "Co tě přivádí do klubu?", show it in the `#byznys` new member report, and count trials and payers per answer.

**Architecture:** A new model `SubscriptionAudienceSurvey` is filled by the existing `subscriptions-csv` sync from a new column in the Memberful members CSV export. A pure function maps the option text to a `SubscriptionAudience` value. A pure function counts trials and payers per value, following `count_by_source()`. The report gets a pure function that builds the embed text.

**Tech Stack:** Python, peewee, pytest, Pycord (`discord`).

**Spec:** `docs/superpowers/specs/2026-12-14-signup-survey-audience-design.md`

## Global Constraints

- Keep data transformation in pure, unit-tested functions, separate from I/O (`.claude/skills/code/SKILL.md`).
- Don't commit. Leave all changes uncommitted for Honza to review (AGENTS.md).
- Never run `uv run jg sync`.
- Option texts and values, verbatim:
  - `Učím se tvořit software a hledám první práci v IT` → `job_seeker`
  - `Tvořím software s AI, ale chci tomu rozumět víc do hloubky` → `ai_builder`
  - `Software tvořím už dlouho a přicházím radit ostatním` → `mentor`
  - `Něco jiného` → `other`
- CSV column name: `Co tě přivádí do klubu?` (to be confirmed in a real export, so keep it in one constant).
- Finish with `uv run jg tidy --code` and `uv run jg test`.

## Review Focus

- The column doesn't exist in the CSV yet (the field isn't created in Memberful, or the export leaves it out): the sync must not crash. → Task 1 reads it with `csv_row.get(...)`.
- Memberful text has non-breaking spaces ("v IT", "s AI") while the code constant has regular ones, or the other way round: it must still match. → Task 1 test with U+00A0 in the input.
- Leading or trailing whitespace in the answer: it must still match. → Task 1 test.
- An option reworded in Memberful: no crash, a warning, nothing saved. → Task 1 test returns `None` for unknown text, and the sync loop logs a warning.
- A member who answered "Odkud" but not the new question (everyone who signed up before the field existed): the report looks as it does today. → Task 2 test.

---

### Task 1: Store and count the audience answer

**Files:**

- Modify: `src/jg/coop/models/subscription.py` (new enum next to `SubscriptionMarketingSurveyAnswer`, new model after `SubscriptionMarketingSurvey`, new pure function after `count_by_month_and_source`)
- Modify: `src/jg/coop/sync/subscriptions_csv/__init__.py` (add the model to `tables`, read the column in the CSV loop, new pure function next to `classify_marketing_survey_answer`)
- Test: `tests/test_sync_subscriptions_csv.py`, `tests/test_models_subscription.py`

**Interfaces:**

- Produces:
  - `class SubscriptionAudience(StrEnum)` with `JOB_SEEKER = "job_seeker"`, `AI_BUILDER = "ai_builder"`, `MENTOR = "mentor"`, `OTHER = "other"`, decorated `@unique`
  - `class SubscriptionAudienceSurvey(BaseModel)`: fields `account_id` (unique int), `account_name`, `account_email`, `account_total_spend` (int), `created_on` (date), `value` (char, the raw answer), `type` (char, indexed, `check_enum("type", SubscriptionAudience)`); property `user -> ClubUser | None` (same as on `SubscriptionMarketingSurvey`); property `is_payer -> bool` (`account_total_spend > 0`); classmethod `breakdown() -> dict[str, dict[str, int]]` returning `count_by_audience(cls.select())`
  - `count_by_audience(answers: Iterable[SubscriptionAudienceSurvey]) -> dict[str, dict[str, int]]` in `models/subscription.py`
  - `AUDIENCE_SURVEY_COLUMN = "Co tě přivádí do klubu?"` and `parse_audience_survey_answer(text: str) -> SubscriptionAudience | None` in `sync/subscriptions_csv/__init__.py`

- [ ] **Step 1: Write failing tests for `parse_audience_survey_answer`**

In `tests/test_sync_subscriptions_csv.py`, `test_parse_audience_survey_answer` parametrized with `"text, expected"`:

- each of the four option texts verbatim → its `SubscriptionAudience` member
- `"Učím se tvořit software a hledám první práci v IT"` → `SubscriptionAudience.JOB_SEEKER`
- `"Tvořím software s AI, ale chci tomu rozumět víc do hloubky"` → `SubscriptionAudience.AI_BUILDER`
- `"  Něco jiného \n"` → `SubscriptionAudience.OTHER`
- `"Hledám práci"` → `None`
- `""` → `None`

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/test_sync_subscriptions_csv.py -k audience -v`
Expected: FAIL with an ImportError for `parse_audience_survey_answer`.

- [ ] **Step 3: Implement the enum and `parse_audience_survey_answer`**

Keep a module-level dict from option text to `SubscriptionAudience`. Normalize both sides the same way before comparing: replace every whitespace run (including U+00A0) with one regular space and strip.

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/test_sync_subscriptions_csv.py -k audience -v`
Expected: PASS

- [ ] **Step 5: Write failing tests for `count_by_audience`**

In `tests/test_models_subscription.py`, using `SimpleNamespace(type=..., is_payer=...)` stubs like the existing `campaign()` helper:

- `test_count_by_audience`: `[ai_builder unpaid, job_seeker paid, ai_builder paid, ai_builder unpaid]` → `{"ai_builder": {"trials": 3, "payers": 1}, "job_seeker": {"trials": 1, "payers": 1}}`
- `test_count_by_audience_sorts_by_trials`: `list(...)` of `[a, b, b]` → `["b", "a"]`
- `test_count_by_audience_empty`: `[]` → `{}`

- [ ] **Step 6: Run them and see them fail**

Run: `uv run pytest tests/test_models_subscription.py -k audience -v`
Expected: FAIL with an ImportError for `count_by_audience`.

- [ ] **Step 7: Implement `count_by_audience` and the model**

`count_by_audience` does what `count_by_source` does, keyed by `answer.type`. Docstring: `Counts signups (trials) and members who paid anything, per audience`. Then add `SubscriptionAudienceSurvey` as described under Interfaces.

- [ ] **Step 8: Run the tests and see them pass**

Run: `uv run pytest tests/test_models_subscription.py -k audience -v`
Expected: PASS

- [ ] **Step 9: Wire it into the sync**

In `main()` of `sync/subscriptions_csv/__init__.py`, add `SubscriptionAudienceSurvey` to `tables`. In the members CSV loop, next to the marketing survey block, read `csv_row.get(AUDIENCE_SURVEY_COLUMN)`. If it has text, call `parse_audience_survey_answer`. On `None`, log `logger.warning(f"Unknown audience survey answer: {text!r}")` and skip. Otherwise create a `SubscriptionAudienceSurvey` row with the same account fields the marketing survey row uses, `value=text` and `type=<result>`.

- [ ] **Step 10: Run the whole test files**

Run: `uv run pytest tests/test_sync_subscriptions_csv.py tests/test_models_subscription.py -v`
Expected: PASS

### Task 2: Show the audience in the `#byznys` report

**Files:**

- Modify: `src/jg/coop/sync/marketing_surveys_report.py`
- Create: `tests/test_sync_marketing_surveys_report.py`

**Interfaces:**

- Consumes: `SubscriptionAudienceSurvey` from Task 1 (look it up with `SubscriptionAudienceSurvey.get_or_none(SubscriptionAudienceSurvey.account_id == answer.account_id)`)
- Produces: `format_embed_description(marketing_type: str, marketing_value: str, audience_type: str | None) -> str`

- [ ] **Step 1: Write failing tests**

- `test_format_embed_description_without_audience`: `("courses", "cez engeto", None)` → ``"**Odkud:** `COURSES`\n> cez engeto\n"`` (exactly today's output)
- `test_format_embed_description_with_audience`: `("courses", "cez engeto", "ai_builder")` → ``"**Odkud:** `COURSES`\n> cez engeto\n**Kdo:** `AI_BUILDER`\n"``

- [ ] **Step 2: Run them and see them fail**

Run: `uv run pytest tests/test_sync_marketing_surveys_report.py -v`
Expected: FAIL with an ImportError.

- [ ] **Step 3: Implement `format_embed_description` and use it in `report()`**

Replace the inline `embed_description` f-string in `report()` with a call that passes the looked-up audience type, or `None`.

- [ ] **Step 4: Run the tests and see them pass**

Run: `uv run pytest tests/test_sync_marketing_surveys_report.py -v`
Expected: PASS

- [ ] **Step 5: Final checks**

Run: `uv run jg tidy --code`, then `uv run jg test`
Expected: tidy leaves no errors, all tests pass. Leave everything uncommitted.
