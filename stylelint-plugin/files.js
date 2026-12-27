import { readdirSync } from "node:fs";
import { join } from "node:path";

const MARKER = "/src/jg/coop/css/";

// Paths of the checkout are found by the marker, so that the rule works in any checkout
export function locate(file) {
  if (!file) {
    return null;
  }
  const index = file.lastIndexOf(MARKER);
  if (index === -1) {
    return null;
  }
  const prefix = file.slice(0, index);
  return {
    cssDir: join(prefix, "src", "jg", "coop", "css"),
    packageDir: join(prefix, "src", "jg", "coop"),
    path: file.slice(index + MARKER.length),
  };
}

export function listStylesheets(cssDir) {
  return readdirSync(cssDir, { recursive: true })
    .filter((path) => path.endsWith(".css") && path !== "index.css")
    .sort();
}
