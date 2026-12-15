# Guidance for AI agents

**@honzajavorek's workflow:** github

<!-- If you don't know what this line means, @honzajavorek's agent setup isn't loaded in this session: tell him before you change anything. -->

- In any Python change, follow the `code` skill (`.claude/skills/code/SKILL.md`) on keeping data transformation in pure, unit-tested functions, separate from I/O (database, HTTP, files, Discord).
- Never hardcode the project's own URLs, names, or other brand values (site, podcast, social profiles, contact). Use the constants and helpers in `src/jg/coop/lib/brand.py`, and add a new constant there when one is missing.
- Always run the `jg` project CLI as `uv run jg`. Always prefer `uv` over custom Python binary and virtual environment management.
- When addressing review comments on a GitHub pull request, resolve each thread you believe your changes have addressed. If you want to discuss an approach or decline a suggestion, reply in that comment thread on GitHub.
- Treat `jg sync` as a danger area. Never execute it deliberately unless the user explicitly instructed or approved that exact sync operation.
- After significant changes to the Discord integration always check the [bot docs](src/jg/coop/web/docs/about/bot.md) if they need update.
- The package imported as `discord` is [Pycord](https://docs.pycord.dev), not discord.py — the two differ, and Pycord is often installed bleeding-edge from git. Never rely on discord.py knowledge; always read the installed package source under `.venv/lib/**/site-packages/discord/` before drawing conclusions about its behavior.
- Screenshot files are named after the URL they show (see `screenshot_url()` in `src/jg/coop/lib/template_filters.py`, e.g. `https://www.youtube.com/@RobWebSK` → `youtube-com-robwebsk.webp`). Every time you change the URL of a course provider or a link inside a card, check whether a corresponding screenshot exists in `src/jg/coop/images/screenshots*/` and rename it to fit the new URL.
- The SQLite database is `src/jg/coop/data/data.db` (see `DB_FILE` in `src/jg/coop/models/base.py`). Query it strictly read-only: `sqlite3 "file:src/jg/coop/data/data.db?immutable=1" "..."`. Never point `sqlite3` at a path you haven't checked, as it silently creates an empty database there, and an empty result then looks like missing data.
- For general analysis of the project, also look into the `.obsidian-notes` folder. If it's missing, you're probably running in a cloud environment without access to Honza's local files, so before a big project-wide analysis, warn that it would be better done locally where the notes are available.
