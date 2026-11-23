// Rebuilds every /css/tw-<key>.css from the pages that link it.
// Run after adding or changing Tailwind classes in any page:  cd _build && npm install && npm run build
const fs = require("fs");
const path = require("path");
const { execFileSync } = require("child_process");

const SITE = path.resolve(__dirname, "..");
const SKIP = new Set([".git", ".claude", ".github", "_build", "node_modules"]);

function htmlFiles(dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (SKIP.has(e.name)) continue;
    const p = path.join(dir, e.name);
    if (e.isDirectory()) htmlFiles(p, out);
    else if (e.name.endsWith(".html")) out.push(p);
  }
  return out;
}

const groups = {};
for (const f of htmlFiles(SITE)) {
  const m = fs.readFileSync(f, "utf8").match(/href="\/css\/(tw-[a-z0-9]+)\.css"/);
  if (m) (groups[m[1]] = groups[m[1]] || []).push(f);
}

const cli = path.join(__dirname, "node_modules", "tailwindcss", "lib", "cli.js");
for (const [key, pages] of Object.entries(groups)) {
  const theme = path.join(__dirname, "themes", key + ".js");
  if (!fs.existsSync(theme)) { console.error("Missing theme for " + key); process.exit(1); }
  const cfg = path.join(__dirname, ".tmp-" + key + ".config.js");
  const content = pages.concat([path.join(SITE, "js", "main.js")]).map(p => p.split(path.sep).join("/"));
  fs.writeFileSync(cfg, "const c = Object.assign({}, require(" + JSON.stringify(theme.split(path.sep).join("/")) + "));\n" +
    "c.content = " + JSON.stringify(content) + ";\nmodule.exports = c;\n");
  execFileSync(process.execPath, [cli, "-c", cfg, "-i", path.join(__dirname, "input.css"),
    "-o", path.join(SITE, "css", key + ".css"), "--minify"], { stdio: ["ignore", "ignore", "inherit"] });
  fs.unlinkSync(cfg);
  console.log("built css/" + key + ".css from " + pages.length + " page(s)");
}
