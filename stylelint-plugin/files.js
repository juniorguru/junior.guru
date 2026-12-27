import { globSync, readdirSync, readFileSync } from "node:fs";
import { extname, join } from "node:path";

import { extractCssNames, extractNames } from "./names.js";

const PACKAGE_MARKER = "/src/jg/coop/";
const CSS_MARKER = `${PACKAGE_MARKER}css/`;

const SOURCES =
  "{web,lib,sync,models,cli,js,image_templates}/**/*.{html,jinja,md,py,js}";
const STYLESHEETS = ["css/**/*.css", "image_templates/*.css"];
const NAMES_TTL_MS = 5000;

const namesCache = new Map();

// Paths of the checkout are found by the marker, so that the rule works in any checkout
export function locate(file) {
  const index = file?.lastIndexOf(CSS_MARKER) ?? -1;
  if (index === -1) {
    return null;
  }
  return {
    cssDir: file.slice(0, index + CSS_MARKER.length - 1),
    path: file.slice(index + CSS_MARKER.length),
  };
}

export function listStylesheets(cssDir) {
  return readdirSync(cssDir, { recursive: true })
    .filter((path) => path.endsWith(".css") && path !== "index.css")
    .sort();
}

// Like locate(), but for any file of the package, image templates included
export function locatePackage(file) {
  const index = file?.lastIndexOf(PACKAGE_MARKER) ?? -1;
  return index === -1 ? null : file.slice(0, index + PACKAGE_MARKER.length - 1);
}

// Names used anywhere in the package. Cached only shortly: one run lints all files,
// but an editor keeps the process running
export function readNames(packageDir) {
  const cached = namesCache.get(packageDir);
  if (cached && Date.now() - cached.time < NAMES_TTL_MS) {
    return cached.names;
  }
  const names = {
    source: collectNames(packageDir, SOURCES, (text, path) =>
      extractNames(text, extname(path)),
    ),
    css: collectNames(packageDir, STYLESHEETS, extractCssNames),
  };
  namesCache.set(packageDir, { time: Date.now(), names });
  return names;
}

function collectNames(packageDir, patterns, extract) {
  const names = new Set();
  for (const path of globSync(patterns, { cwd: packageDir })) {
    const text = readFileSync(join(packageDir, path), "utf8");
    for (const name of extract(text, path)) {
      names.add(name);
    }
  }
  return names;
}
