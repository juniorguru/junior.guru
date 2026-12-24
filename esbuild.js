import * as esbuild from "esbuild";

const outdir = process.argv[2];
if (!outdir) {
  console.error("Missing output directory argument");
  process.exit(1);
}

await esbuild.build({
  entryPoints: ["src/jg/coop/js/index.js", "src/jg/coop/css/index.css"],
  bundle: true,
  minify: true,
  sourcemap: true,
  target: ["es2020", "chrome89", "firefox115", "safari15"],
  loader: {
    ".svg": "copy",
    ".jpg": "copy",
    ".png": "copy",
    ".webp": "copy",
    ".woff": "copy",
    ".woff2": "copy",
  },
  assetNames: "assets/[name]",
  outdir,
});
