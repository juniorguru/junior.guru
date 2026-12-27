# CSS and class names

CSS is plain, no preprocessor or framework. It lives in `src/jg/coop/css/`.

Stylelint enforces the limits, and says what's wrong. `.stylelintrc` has the exact values and exceptions. `uv run jg test` runs it, and so does `.githooks/pre-commit` whenever a commit stages CSS, templates, Markdown, Python, JS or the linter's setup. The hook lints all CSS as staged, so changing only a template can fail it. Git runs the hook only if it is set up to call `.githooks/`: in a clone without other hooks, run `git config core.hooksPath .githooks`. `uv run jg tidy --code` orders declarations, don't order them by hand.

## Where a rule goes

`index.css` imports the folders in this order:

- `base/`: variables, reset, and classes shared by everything.
- Third-party styles (icons, the YouTube embed).
- `components/`: reusable blocks of content, even if only one page uses them now.
- `pages/`: styles of particular pages.
- `layout/`: the frame around the content, such as navigation or footer.
- `standout.css`: comes last, as it overrides margins of components.

Within a folder files are imported alphabetically. If a rule needs to win over another, make it more specific, don't move the import.

A class belongs to the file whose name it starts with (`.link-card-title` to `link-cards.css`, the longest name wins). So a variant of a component starts with its name: `brand-btn brand-btn-rss`, not `brand-btn rss`. To change an element of another component, give it a class of yours as well (`class="members masthead-avatars"`), or let the other component read a custom property, as testimonials do with `--blockquote-bg`. Only files in `pages/` and `layout/` may restyle classes of other files.

The `shared` list in `.stylelintrc` is only for states of an element (open, disabled…), variants used by at least two components, helpers which Markdown needs, and the class of the icon font. They never stand alone.

## Writing rules

- Before writing a pattern again, look for a shared class in `base/` (`btn`, `card`, `box`, `badge`, `container-*`, `form-*`…) and put it next to the element's own class: `class="btn btn-primary comments-button"`.
- `card`, `box` and `btn` take their colors from custom properties (`--card-bg`, `--box-bg`, `--btn-color`…). Set those in a variant rather than `background` or `border`.
- Use the variable from `base/variables.css` whose value equals the one you need, `calc(-1 * var(--space-md))` for a negative one. If none does, add one to the scale. Don't go around it through a component's own variables (`--card-padding: 3px`), which aren't checked.
- `value-type-custom-property-required-list -- odd value, see #2107` comments are leftovers, not examples.
- Name new colors by their use (`--color-<component>-<purpose>`).
- To lower specificity, drop ancestors which aren't needed, or wrap a condition in `:where()`. Check that nothing weaker starts to win.
- When styling an element by a new class instead of its tag, add the class everywhere which produces the component: templates, `generated_docs/`, macros, Python filters and Markdown pages. Write `<tbody>` in HTML tables if a rule needs it. A rule for a plain tag belongs in `base/reset.css`.
- Rules about tags don't apply to components which style HTML generated from Markdown (see #2108), listed in `overrides`. Add a component there only if most of its rules style such HTML. Where a single rule does (`.article-lead p`), disable it for that line with the reason `HTML from Markdown`.
- A `stylelint-disable` comment is the last resort. It names the rule and gives a reason after `--`.
- Custom properties set by JS or by a template aren't defined in CSS, so disable `no-unknown-custom-properties` with the reason `set by JS` or `set by the template`.

## Class names

- Class names are also produced by macros (`class_prefix + '-image'`), Python (`template_filters.py`), JavaScript and Markdown. Check those before renaming or deleting one.
- A class which a template, a macro or config puts together goes to `generated` in `.stylelintrc`, after checking that something really does. Before deleting a class reported as unused, `git grep` its prefix (such as `brand-btn-`), not only the whole name.
- `jg/no-unused` only finds names nobody mentions: it can't tell that a selector never matches, and a name mentioned in an unrelated string looks used.

## Checking looks

When a change isn't supposed to change looks, prove it. Build the site before and after, and compare the builds:

    uv run jg compare build .compare/before    # from the code before the change
    uv run jg compare build .compare/after     # from the code after it
    uv run jg compare check .compare/before .compare/after

The check must end with `0 pages differ`. By default it compares one page per distinct structure, which covers every class and tag combination, every inline style and every value of `type` and `role` of both builds. Values of other attributes are ignored, so add an attribute to `STYLED_ATTRIBUTES` in `cli/compare.py` when a selector matches its value. Representatives ignore the position of an element among its siblings, its deeper ancestors, and the length of text, so run `check --all` before finishing, especially after changing position or descendant selectors. `--page REGEX` compares only some pages.

Classes which JS toggles are forced on all elements, so add them to `JS_CLASSES` in `cli/compare.py` (a test requires it). The check doesn't see classes which are on no page or which JS gives to elements it creates, nor image templates, so compare rules for those by reading them.
