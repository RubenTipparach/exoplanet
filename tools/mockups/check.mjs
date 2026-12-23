// The mockup list check. docs/mockups/lib/review.js is the one list: this writes mockup-work.md and docs/artifacts/README.md
// from it (--write), and otherwise fails if either is stale, a page or picture is missing, or a page does not link the tracker.
import fs from 'node:fs';
import vm from 'node:vm';
const D = 'docs/mockups/', w = {}; vm.runInNewContext(fs.readFileSync(D + 'lib/review.js', 'utf8'), { window: w });
const R = w.REVIEW, ui = fs.readFileSync(D + 'lib/ui.js', 'utf8'), tracker = ui.match(/TRACKER = '([^']*)'/)[1], bad = [];
const link = (u) => (/^https:/.test(u) ? `[open](${u})` : ''), drawn = R.mockups.filter((m) => m.page);
const work = `# Mockups

Written by \`node tools/mockups/check.mjs --write\` from \`docs/mockups/lib/review.js\`. Edit that file, not this one.
Approvals are in the [tracker](${tracker}) and copied to \`docs/design/approvals.md\`. Questions are in the [survey](${R.survey}).

| | Mockup | What it shows | Page | Plan | Link |
|---|---|---|---|---|---|
${R.mockups.map((m) => `| ${m.id} | ${m.title} | ${m.line} | ${m.page ? '`' + m.page + '`' : 'Not drawn'} | ${m.change ? `\`openspec/changes/${m.change}\`` : 'Not written'} | ${link(m.url)} |`).join('\n')}
`;
const arts = `# Published pages

Every page is published from \`docs/mockups/\`, with the \`lib/\`, \`ui/\`, \`people/\` and \`shots/\` files it uses, and is private to
the owner until they share it. Written by \`node tools/mockups/check.mjs --write\`.

| Page | File | Link |
|---|---|---|
| Tracker | \`tracker.html\` | ${tracker} |
| Survey | \`survey.html\` | ${R.survey} |
${drawn.map((m) => `| ${m.title} | \`${m.page}\` | ${m.url} |`).join('\n')}
`;
for (const [f, s] of [['mockup-work.md', work], ['docs/artifacts/README.md', arts]]) { if (process.argv.includes('--write')) fs.writeFileSync(f, s); else if (!fs.existsSync(f) || fs.readFileSync(f, 'utf8') !== s) bad.push(`${f} is stale: run with --write`); }
for (const x of [...R.mockups, ...R.assets]) if (x.img && !fs.existsSync(D + x.img)) bad.push(`${x.id}: ${x.img} is missing`);
for (const m of drawn) { if (!fs.existsSync(D + m.page)) bad.push(`${m.id}: ${m.page} is missing`); else if (![D + m.page, `${D}lib/${m.page.replace('.html', '.js')}`].some((f) => fs.existsSync(f) && fs.readFileSync(f, 'utf8').includes('UI.top('))) bad.push(`${m.page} has no title plate, so no link to the tracker`); if (!/^https:/.test(m.url)) bad.push(`${m.id} has no published link`); }
for (const m of R.mockups) if (m.change && !fs.existsSync(`openspec/changes/${m.change}/proposal.md`)) bad.push(`${m.id}: no change ${m.change}`);
for (const u of [tracker, R.survey]) if (!/^https:/.test(u)) bad.push('the tracker or the survey has no published link');
console.log(bad.length ? bad.join('\n') : `lists: ok, ${drawn.length} mockups drawn, ${R.assets.length} asset families`); process.exit(bad.length ? 1 : 0);
