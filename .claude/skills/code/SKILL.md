---
name: code
description: Implement or modify Python, JavaScript, CSS, templates, CLI, HTTP, logging, or tests. Use for code changes that require architecture, style, testing, and verification conventions.
---

# Code in junior.guru

## Design and style

- Aim for [Clean Architecture](https://www.youtube.com/watch?v=DJtef410XaM) ([textual slides](https://rhodesmill.org/brandon/slides/2014-07-pyohio/clean-architecture/)): imperative shell wrapping functional core. See [Pure core, I/O shell](#pure-core-io-shell).
- Use Python type hints everywhere.
- Keep cyclomatic complexity low.
- Order module functions from highest-level entry points to progressively smaller helpers. Exception: functions that must exist earlier because module import uses them.
- Use `httpx2` for HTTP requests. Do not add direct use of `requests` or plain `httpx`; those remain transitive dependencies.
- Use `click` for CLI definitions.
- Modern Python and walrus operators are welcome. Follow Ruff `UP` rules.
- Keep Ruff target version compatible with `requires-python`.
- In `key=` callbacks such as `sorted()`, `max()`, and `min()`, prefer `attrgetter` or `itemgetter` over lambda when applicable.
- Do not use `if TYPE_CHECKING:` blocks. Prefer direct imports and annotations.
- Do not place imports inside functions or methods. Keep them at module level.
- When a comment at the start of a function documents the whole function, write it as a docstring, not a leading `#` comment block. Keep `#` comments for individual steps inside the function.

## CSS

CSS is plain, no preprocessor or framework. It lives in `src/jg/coop/css/`.

Stylelint checks most of the rules below, and `.stylelintrc` has the exact limits and exceptions. `uv run jg test` runs it, and so does `.githooks/pre-commit` whenever a commit stages CSS, templates, Markdown, Python, JS or the linter's setup. The hook lints all CSS as staged, image templates included, so changing only a template can fail it. Git runs the hook only if it is set up to call `.githooks/`: in a clone without other hooks, run `git config core.hooksPath .githooks`.

### Where a rule goes

Files are split into folders, which `index.css` imports in this order:

- `base/`: variables, reset, and classes shared by everything.
- Third-party styles (icons, the YouTube embed): after `base/`, so that they win over the reset, and before `components/`, so that our rules can override them with a single class.
- `components/`: reusable blocks of content, even if only one page uses them now.
- `pages/`: styles of particular pages.
- `layout/`: the frame around the content, such as navigation or footer.
- `standout.css`: comes last, as it overrides margins of components.

A class belongs to the file whose name it starts with: `.logos` and `.logos-item` to `logos.css`, `.link-card-title` to `link-cards.css` (a plural name matches the singular), and the longest name wins, so `.card-badge` isn't a class of `card.css`. The rule is `jg/class-ownership`, which skips `reset.css` and `helpers.css`:

- Every selector with classes has one of its own file.
- Outside `base/`, every selector has a class. Rules for plain elements and `:root` go to `base/`.
- Don't match the class attribute as text (`[class*="logos"]`), use a class selector. The only exceptions are the two `ul[class=""]` in `document.css`.
- In `base/` and `components/`, the element being styled (the last part of the selector) has only classes of the file. To change an element of another component, give it a class of yours as well (`class="members masthead-avatars"`), or let the other component read a custom property, as testimonials do with `--blockquote-bg`. Files in `pages/` and `layout/` may restyle classes of other files under their own class.
- A class which no file owns and isn't shared is reported in every folder, anywhere in the selector, so a variant of one component starts with its name (`brand-btn brand-btn-rss`, not `brand-btn rss`).
- Exempt are classes listed as `shared` in `.stylelintrc`. Only these belong there: states of an element, such as open or disabled, variants used by at least two components, helpers which Markdown needs, and the class of the icon font. They never stand alone.

Within a folder, files are imported alphabetically (except `variables`, `reset` and `helpers` in `base/`). If a rule needs to win over another, make it more specific, don't move the import.

### Writing rules

- Before writing a pattern again, look for a shared class in `base/` (`btn`, `card`, `card-grid`, `box`, `badge`, `container-*`, `form-*`, `nav`…). Put it in the template next to the element's own class: `class="btn btn-primary comments-button"`.
- `card`, `box` and `btn` take their colors from custom properties (`--card-bg`, `--box-bg`, `--btn-color`…). Set those in a variant rather than `background` or `border`.
- Use the variables from `base/variables.css` for colors, spacing, font sizes, radii, and z-index. Spacing means `margin`, `padding`, `gap` and their sides; the variables are `--space-*`, `--font-size-*`, `--radius-*` and `--z-index-*`. Use the variable whose value equals the one you need, and for a negative value write `calc(-1 * var(--space-md))`. Image templates need variables only for colors. Files in `components/`, `pages/` and `layout/` can't define `--space-*`, `--font-*`, `--radius-*` or `--z-index-*`, add those to `base/variables.css`. Raw values in a component's own variables (`--card-padding: 3px`) aren't checked, and they aren't a way around the scale.
- A `/* stylelint-disable-next-line value-type-custom-property-required-list -- odd value, see #2107 */` comment marks a value which is not on the scale yet. These comments are leftovers, not examples: don't write new values that way. Use a variable, or add one to the scale in the same change.
- Write colors only in `base/variables.css`, named by their use (`--color-<component>-<purpose>`), and in `components/brand-btn.css` for the colors of other brands. Everywhere else use a variable, `rgb(var(--color-white-rgb) / 20%)` for a transparent version of one, or `transparent`.
- Write flat selectors (`.card-header:first-child`, not `&:first-child`). Only media queries are nested.
- Keep selectors small: at most 3 classes, 2 combinators and specificity `0,3,0`. Drop ancestors which aren't needed, or wrap a condition in `:where()`, which adds no specificity (classes inside it still count towards the limit of 3). Check that nothing weaker starts to win.
- Style classes, not tags: no tag selectors, no `*`, and no class qualified by a tag (`a.link`). Give the element a class starting with the component's name (`.media-card-title-link`, not `.media-card-title a`), and add it everywhere which produces the component: templates, `generated_docs/`, macros, Python filters and Markdown pages. Write `<tbody>` in HTML tables if a rule needs it. A rule for a plain tag belongs in `base/reset.css`.
- Exempt from the rules about tags are `base/`, image templates, and components which style HTML generated from Markdown (see #2108), which `overrides` in `.stylelintrc` lists. Add a component there only if most of its rules style such HTML. Elsewhere, where a single rule does (`.article-lead p`, `.blockquote-footer a`, `.team-member-body > *:last-child`…), disable the rule for that line with the reason `HTML from Markdown`.
- Within a file, a less specific selector goes above a more specific one for the same element.
- Don't use `!important`, except in the helper classes in `base/helpers.css`. Where only `!important` can win, such as over an inline style set by a script, disable the rule.
- Don't write `line-height` with units or `%`, only as a number, and don't write `font-size` in `px`, `vw`, `vh` or `%`.
- Don't use the `font` shorthand, which would bypass these rules, except `font: inherit`.
- CSS can't use variables in media queries, so write breakpoints as numbers, always one of these: `@media (width >= 576px)`, `768px`, `992px`, `1200px`, `1400px`. Ranges between two of these numbers are fine too, such as `(768px <= width < 992px)`.
- Class names are also produced by macros (`class_prefix + '-image'`), Python (`template_filters.py`), JavaScript and Markdown. Check those before renaming or deleting one.
- Every class, custom property and keyframes must be used (`jg/no-unused`). It looks for names in `web`, `lib`, `js` and `image_templates`: in `class` and `style` attributes, `<script>`, Jinja tags and `{: .name }` of HTML, Jinja and Markdown (plain text and commented out markup don't count), and in strings of Python and JS. Variables and keyframes may also be used only in CSS. A class which a template, a macro or config puts together goes to `generated` in `.stylelintrc`, after checking that something really does. Before deleting a class reported as unused, `git grep` its prefix (such as `brand-btn-`), not only the whole name. The rule only finds names nobody mentions: it can't tell that a selector never matches, such as `.a .b` when `.b` is never inside `.a`, and a name mentioned in an unrelated string looks used.
- The browser targets in `esbuild.js` are the limit for CSS features. The linter approximates them: features have to be in [Baseline](https://web.dev/baseline) 2022, the dynamic viewport units (`dvh`, `svw`…), which 2022 includes, are rejected too, and so are `@layer`, `@container` and `@scope`. `user-select`, `text-size-adjust`, `backdrop-filter`, `outline` and `hyphens` are exempt.
- A `stylelint-disable` comment is the last resort. It names the rule and gives a reason after `--`.
- Declarations are in the order of `stylelint-config-recess-order`. Don't order them by hand: `uv run jg tidy --code` fixes the order, and stops with errors for what it can't fix.
- Custom properties set by JS or by a template aren't defined in CSS, so stylelint flags them. Disable the rule: `/* stylelint-disable-next-line no-unknown-custom-properties -- set by JS */` in front of the declaration, or `/* stylelint-disable no-unknown-custom-properties -- set by the template */` at the top of a file.

### Checking looks

When a CSS change isn't supposed to change looks, prove it. Build the site before and after the change, and compare the builds:

    uv run jg compare build .compare/before    # from the code before the change
    uv run jg compare build .compare/after     # from the code after it
    uv run jg compare check .compare/before .compare/after

The check must end with `0 pages differ`. By default it compares one page per distinct structure, which covers every class and tag combination and every inline style of both builds at a fraction of the cost. Representatives ignore the position of an element among its siblings, its deeper ancestors, and the length of text, so run `uv run jg compare check --all .compare/before .compare/after` before finishing, especially after changing position or descendant selectors. Use `--page REGEX` to compare only some pages. It runs at low priority with a few workers, and a page which takes longer than five minutes fails the command. Classes which JS toggles are forced on all elements, so add them to `JS_CLASSES` in `cli/compare.py` (a test requires it). It doesn't see classes which are on no page or which JS gives to elements it creates, nor image templates, so compare rules for those by reading them.

## Pure core, I/O shell

A function either computes or does I/O (database, HTTP, files, Discord, CLI output), never both.

- Put data transformation in pure functions that take plain data and return plain data (dicts, dataclasses, primitives). Cover them with unit tests.
- I/O functions only fetch data, pass it to pure functions, and save or send the results.
- Existing code doesn't always follow this. Don't copy a mixed pattern from surrounding code; split it in the code you add or change.

Example: don't write `save_referrer(member)`, which builds a row from API data and calls `.create()`. Write a pure `parse_referrer(member) -> dict | None`, test it, and have the sync loop call `Model.create(**referrer)`.

## Tests

- Develop using red-green TDD.
- Favor many fast unit tests for functional core and few integration tests for imperative shell.
- Tests must not depend on network, current time, or similar external state. Networked smoke/e2e tests must not run by default.
- For remote HTML, download representative pages as fixtures under tests and test against those fixtures. Add multiple fixtures for meaningful edge cases.
- Aim for one descriptive assertion per test function unless impractical, such as checking several small parts of one complex structure.
- For stub objects, prefer `types.SimpleNamespace` over named tuples. Exception: use a named tuple when the stub must be hashable, e.g. when collected into a set.
- Use `@pytest.mark.parametrize` when applicable. Include spaces after commas in parameter names, for example `"secondary_school, university, expected"`.

## Logging

- Set `LOG_LEVEL=debug` to show DEBUG logs. Default level is INFO; selected muted loggers default to WARNING. Configuration lives in `loggers.py`.
- Log potentially sensitive diagnostic details only at DEBUG because CI normally logs INFO.
- Never log actual secrets or other data unsafe for CI output. CI may temporarily enable DEBUG while diagnosing failures that cannot be reproduced locally.

## Verification

- Before finishing, check every function you added or changed: if it both transforms data and does I/O (`.create()`, `.save()`, HTTP calls, file writes, etc.), split it.
- After any code changes, run `uv run jg tidy --code` before finishing.
- Run `uv run jg test` only after substantial Python or JavaScript changes.
- After major CSS or JavaScript changes, consider `uv run jg web build-static` to catch asset build failures.
- After template, `context.py`, or related rendering changes, consider `uv run jg web build` to verify site generation.

## Sync safety

Never run `uv run jg sync ...` without asking user first. When authorized and necessary, use `uv run jg sync --no-deps ...` to avoid triggering full dependency pipeline.
