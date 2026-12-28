import { mkdtemp, mkdir, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

import stylelint from "stylelint";

const PLUGIN = fileURLToPath(
  new URL("../../../stylelint-plugin/index.js", import.meta.url),
);

// Strips the rule name which stylelint appends to every message, e.g. " (jg/index-imports)"
const stripRuleName = (text) => text.replace(/ \([^()]+\)$/, "");

export async function lintProject(files, linted, rules) {
  const root = await mkdtemp(join(tmpdir(), "jg-stylelint-"));
  const coop = join(root, "src", "jg", "coop");
  try {
    for (const [path, text] of Object.entries(files)) {
      await mkdir(dirname(join(coop, path)), { recursive: true });
      await writeFile(join(coop, path), text);
    }
    const result = await stylelint.lint({
      files: join(coop, linted),
      config: { plugins: [PLUGIN], rules },
    });
    return result.results.flatMap((file) =>
      file.warnings.map((warning) => stripRuleName(warning.text)),
    );
  } finally {
    await rm(root, { recursive: true, force: true });
  }
}
