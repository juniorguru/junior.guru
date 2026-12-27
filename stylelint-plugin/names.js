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
