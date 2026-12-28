// Order of the groups in index.css: base first, then third-party styles,
// components, pages and layout, and standout.css last
const GROUPS = {
  base: 0,
  "bootstrap-icons": 1,
  "lite-youtube-embed": 1,
  components: 2,
  pages: 3,
  layout: 4,
};
const STANDOUT_GROUP = 5;

// Inside base/, variables and reset come first and helpers last
const BASE_PRIORITY = { variables: 0, reset: 1, helpers: 3 };
const BASE_DEFAULT_PRIORITY = 2;

function sortKey(path) {
  if (path === "standout.css") {
    return [STANDOUT_GROUP, 0, "standout"];
  }
  const name = path.replace(/\.css$/, "");
  const folder = path.split("/")[0];
  if (!(folder in GROUPS)) {
    throw new Error(`Stylesheet "${path}" is in an unknown folder`);
  }
  if (folder === "base") {
    const file = name.slice("base/".length);
    return [GROUPS.base, BASE_PRIORITY[file] ?? BASE_DEFAULT_PRIORITY, file];
  }
  return [GROUPS[folder], 0, name];
}

function compareKeys(a, b) {
  for (let i = 0; i < a.length; i++) {
    if (a[i] < b[i]) return -1;
    if (a[i] > b[i]) return 1;
  }
  return 0;
}

export function sortImports(paths) {
  return paths
    .map((path) => ({ path, key: sortKey(path) }))
    .sort((a, b) => compareKeys(a.key, b.key))
    .map(({ path }) => path);
}

export function parseImports(css) {
  const code = css.replace(/\/\*[\s\S]*?\*\//g, " ");
  return [...code.matchAll(/@import\s+["'](?:\.\/)?([^"']+)["']/g)].map(
    (match) => match[1],
  );
}

// A class belongs to the file whose name it starts with. A plural name matches
// the singular too, and the longest match wins
export function findOwner(className, paths) {
  let owner = null;
  let ownerLength = 0;
  for (const path of paths) {
    const name = getFileName(path);
    for (const prefix of [name, singularize(name)]) {
      const matches =
        className === prefix || className.startsWith(`${prefix}-`);
      // the exact name comes first, so it beats a singular of the same length
      const isBetter =
        prefix.length > ownerLength ||
        (prefix.length === ownerLength && prefix === name);
      if (matches && isBetter) {
        owner = path;
        ownerLength = prefix.length;
      }
    }
  }
  return owner;
}

export function getFileName(path) {
  return path.slice(path.lastIndexOf("/") + 1).replace(/\.css$/, "");
}

function singularize(name) {
  if (name.endsWith("ies")) {
    return `${name.slice(0, -"ies".length)}y`;
  }
  return name.replace(/s$/, "");
}

// Parts of markup which can mention a name. Plain text doesn't count, or words
// such as "note" would always look used
// A value of an attribute may contain Jinja with quotes of its own. The
// alternatives never match the same text, or an unclosed value would take forever
const JINJA = String.raw`\{%(?:(?!%\}).)*%\}|\{\{(?:(?!\}\}).)*\}\}|\{(?![%{])`;
const VALUE = `"(?:${JINJA}|[^"{])*"|'(?:${JINJA}|[^'{])*'`;
const MARKUP_PATTERNS = [
  new RegExp(String.raw`class\s*=\s*(${VALUE})`, "g"),
  new RegExp(String.raw`style\s*=\s*(${VALUE})`, "g"),
  /\{:?[^{}%\n]*\.[a-z][^{}\n]*\}/g, // {: .name }
  /\{[{%][\s\S]*?[%}]\}/g, // Jinja
  /<script[\s\S]*?<\/script>/g,
];
const STRING_PATTERNS = [/"[^"\n]*"|'[^'\n]*'|`[^`]*`/g];
const PATTERNS = {
  ".html": MARKUP_PATTERNS,
  ".jinja": MARKUP_PATTERNS,
  ".md": MARKUP_PATTERNS,
  ".py": STRING_PATTERNS,
  ".js": STRING_PATTERNS,
};
// Commented out markup doesn't use any names
const MARKUP_COMMENTS = /\{#[\s\S]*?#\}|<!--[\s\S]*?-->/g;
// Only comments on lines of their own, or strings such as URLs would get cut
const LINE_COMMENTS = { ".py": /^\s*#.*$/gm, ".js": /^\s*\/\/.*$/gm };
const NAME_PATTERN = /(--)?[A-Za-z_][\w-]*/g;

// Names which a template, a Markdown page or code may use
export function extractNames(text, extension) {
  if (!(extension in PATTERNS)) {
    throw new Error(`Unknown extension of a source: "${extension}"`);
  }
  const patterns = PATTERNS[extension];
  const comments =
    patterns === MARKUP_PATTERNS ? MARKUP_COMMENTS : LINE_COMMENTS[extension];
  const code = text.replace(comments, " ");
  const parts = patterns.flatMap((pattern) => code.match(pattern));
  return new Set(parts.flatMap((part) => part?.match(NAME_PATTERN) ?? []));
}

// Variables and keyframes which a stylesheet uses
export function extractCssNames(css) {
  const code = css.replace(/\/\*[\s\S]*?\*\//g, " ");
  const variables = [...code.matchAll(/var\(\s*(--[\w-]+)/g)].map(
    (match) => match[1],
  );
  const animations = [
    ...code.matchAll(/(?<![\w-])animation(?:-name)?\s*:([^;{}]+)/g),
  ].flatMap((match) => match[1].match(NAME_PATTERN) ?? []);
  return new Set([...variables, ...animations]);
}
