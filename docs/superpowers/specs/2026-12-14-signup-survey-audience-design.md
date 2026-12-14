# Signup survey: who comes to the club

**Status:** implemented 2026-12-14, waiting for the first real CSV export to confirm the column name.

## Why

The JARO plan positions the club for two audiences: people learning to code to get their first IT job, and people building software with AI who want deeper understanding. By March we need to see which of them comes and which pays. Tracked in https://github.com/juniorguru/junior.guru/issues/2061 ("Signup-survey options that tell AI builders from job seekers, live before January").

## Goals

- Every new club signup answers one required question about why they come.
- The answer is stored per Memberful account, shown in the `#byznys` new member report, and can be broken down by count and total spend.

## Non-goals

- No changes to the Discord onboarding. An AI interest role was considered and dropped: everyone is interested in AI now, so it wouldn't tell anyone apart.
- No changes to the existing free-text "Jak ses dozvěděl(a) o junior.guru?" question.
- No backfill for existing members.
- Fixing the unlinked Discord account in the report is separate: https://github.com/juniorguru/junior.guru/issues/2085.

## Approaches

1. **Memberful dropdown custom field (chosen).** Memberful supports required dropdown fields, which it shows right after checkout. Each custom field is its own column in the members CSV export, which `subscriptions_csv` already downloads. The answers are fixed options, so there's nothing to guess.
2. A required pre-join question in Discord onboarding. Rejected: it misses trial members who never join Discord (Discord is a known barrier), and it's a worse fit for a "why did you sign up" question.
3. Free text in Memberful, classified by keywords like the "Odkud" answers. Rejected: a dropdown gives exact answers.

## Design

**Memberful (Honza, by hand):** a new required dropdown custom field "Co tě přivádí do klubu?", shown after checkout on the club plans. Type a non-breaking space after "v" and "s". Options and their stored values:

| Option                                                     | Value        |
| ---------------------------------------------------------- | ------------ |
| Učím se tvořit software a hledám první práci v IT          | `job_seeker` |
| Tvořím software s AI, ale chci tomu rozumět víc do hloubky | `ai_builder` |
| Software tvořím už dlouho a přicházím radit ostatním       | `mentor`     |
| Něco jiného                                                | `other`      |

**Code:**

- A new `StrEnum` for the values, next to `SubscriptionMarketingSurveyAnswer` in `src/jg/coop/models/subscription.py`.
- A pure function in `src/jg/coop/sync/subscriptions_csv/` that maps the option text to the value. Unit-tested. If it gets text it doesn't know (e.g. after an option is reworded in Memberful), it logs a warning and doesn't save a value.
- Saved per account next to the existing survey answer. A member may answer only one of the two questions, so each answer has to be optional.
- The `#byznys` report (`src/jg/coop/sync/marketing_surveys_report.py`) adds the line `**Kdo:** \`AI_BUILDER\`` under "Odkud" when there is an answer.
- Breakdown methods by count and by total spend, matching `total_breakdown_ptc` and `total_spend_breakdown_ptc`.

## Left to the builder

- The exact CSV column name. It's probably the question text, as with the existing question. Check it in a real export once the field exists.
- Whether to add a column to `SubscriptionMarketingSurvey` or create a separate model. Either is fine if the report and the breakdowns work.
- Whether the breakdown goes on `/about/club/` now or only gets queried in March.
