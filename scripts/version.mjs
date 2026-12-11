#!/usr/bin/env node
/**
 * Versionare SemVer derivată din commit-uri (Conventional Commits).
 *
 * Reguli:
 *   - commit cu "!" după tip sau "BREAKING CHANGE" în body  -> major
 *   - commit cu "feat:"                                      -> minor
 *   - commit cu "fix:"                                       -> patch
 *
 * Utilizare:
 *   node scripts/version.mjs          # afișează versiunea curentă (din ultimul tag)
 *   node scripts/version.mjs --bump   # calculează versiunea următoare din commit-uri și creează tag-ul
 */
import { execSync } from "node:child_process";
import { writeFileSync } from "node:fs";

const run = (cmd) => execSync(cmd, { encoding: "utf8" }).trim();

function lastTag() {
  try {
    return run("git describe --tags --abbrev=0 --match 'v[0-9]*' 2>/dev/null").trim();
  } catch {
    return null;
  }
}

function commitsSince(tag) {
  const range = tag ? `${tag}..HEAD` : "HEAD";
  try {
    return run(`git log ${range} --pretty=format:%s%n%b--- 2>/dev/null`).split("---").filter((s) => s.trim());
  } catch {
    return [];
  }
}

function parseVersion(tag) {
  const m = tag && tag.match(/^v?(\d+)\.(\d+)\.(\d+)$/);
  return m ? { major: +m[1], minor: +m[2], patch: +m[3] } : { major: 0, minor: 0, patch: 0 };
}

function bumpType(commits) {
  let type = null;
  for (const c of commits) {
    const firstLine = c.split("\n")[0];
    if (/^[a-z]+(\([^)]*\))?!:/.test(firstLine) || /BREAKING CHANGE/.test(c)) {
      return "major";
    }
    if (/^feat(\([^)]*\))?:/.test(firstLine)) type = "minor";
    else if (/^fix(\([^)]*\))?:/.test(firstLine) && type !== "minor") type = "patch";
  }
  return type;
}

const tag = lastTag();
const current = parseVersion(tag);
const commits = commitsSince(tag);
const type = bumpType(commits);

let next = { ...current };
if (type === "major") next = { major: current.major + 1, minor: 0, patch: 0 };
else if (type === "minor") next = { major: current.major, minor: current.minor + 1, patch: 0 };
else if (type === "patch") next = { major: current.major, minor: current.minor, patch: current.patch + 1 };

const nextTag = `v${next.major}.${next.minor}.${next.patch}`;

if (process.argv.includes("--bump")) {
  if (!type) {
    console.log("Niciun commit tip feat/fix/BREAKING de la ultimul tag; nu se face bump.");
    process.exit(0);
  }
  writeFileSync("VERSION", `${next.major}.${next.minor}.${next.patch}\n`);
  run(`git add VERSION`);
  run(`git commit -m "chore: release ${nextTag}"`);
  run(`git tag ${nextTag}`);
  console.log(`Tag creat: ${nextTag}`);
} else {
  console.log(tag ? `${tag} (următoarea: ${nextTag})` : `0.0.0 (următoarea: ${nextTag})`);
}
