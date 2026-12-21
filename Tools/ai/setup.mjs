// Installs the AI tools of this project on this computer (Windows or Linux). Safe to run again.   node Tools/ai/setup.mjs
// What each tool is and how to start it: docs/AI_TOOLS.md
import { spawnSync } from 'node:child_process';
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url)), project = join(here, '..', '..'), vendor = join(here, 'vendor');
const failed = [];

function run(cmd, args, cwd = project) {
  // npm, claude and similar are .cmd files on Windows and need a shell there; no argument here contains a space or comes from outside.
  return spawnSync(cmd, args, { cwd, stdio: 'inherit', shell: process.platform === 'win32' }).status === 0;
}
const has = cmd => spawnSync(cmd, ['--version'], { stdio: 'ignore', shell: process.platform === 'win32' }).status === 0;
function step(name, needs, work) {
  console.log(`\n== ${name}`);
  const missing = needs.filter(n => !has(n));
  if (missing.length) { console.log(`Skipped, not found: ${missing.join(', ')}`); failed.push(`${name} (install ${missing.join(', ')})`); }
  else if (!work()) failed.push(name);
}
// Fetches exactly the reviewed commit, so an upstream change never arrives by itself.
function fetchRepo(name, url, sha) {
  const dir = join(vendor, name);
  if (!existsSync(join(dir, '.git'))) { mkdirSync(dir, { recursive: true }); if (!run('git', ['init', '-q'], dir)) return false; }
  return run('git', ['fetch', '-q', '--depth', '1', url, sha], dir) && run('git', ['checkout', '-q', '-f', sha], dir);
}

step('Playwright and Playwright MCP', ['npm'], () =>
  run('npm', ['ci'], here) &&
  run('npx', ['playwright', 'install', 'chromium'], here) &&
  run('node', ['node_modules/@playwright/mcp/cli.js', 'install-browser', 'chromium'], here));

step('Claude Code plugins (Epic, unreal-harness, Blender)', ['claude'], () =>
  [['anthropics/claude-plugins-official', 'unreal-engine-skills-for-claude-code@claude-plugins-official'],
   ['oliver-io/unreal-harness', 'unreal-skills@unreal-harness'],
   ['ahujasid/mcp-for-blender', 'mcp-for-blender@mcp-for-blender']]
    .map(([market, plugin]) => {
      run('claude', ['plugin', 'marketplace', 'add', market]);
      return run('claude', ['plugin', 'install', plugin, '--scope', 'project']);
    }).every(Boolean));

step('unreal-harness server', ['git', 'bun'], () =>
  fetchRepo('unreal-harness', 'https://github.com/oliver-io/unreal-harness', '09a6bba1dd8a7ef629b5a1a1b9ca4a4eea4bf25a') &&
  run('bun', ['install', '--frozen-lockfile'], join(vendor, 'unreal-harness')));

// This repository has no licence, so its files are fetched here and never committed to ours.
step('ue-mcp-playground skills and toolset', ['git'], () => {
  if (!fetchRepo('ue-mcp-playground', 'https://github.com/rioX432/ue-mcp-playground', 'eda2840aa80db0d969f2101551dec67a0aff4046')) return false;
  const src = join(vendor, 'ue-mcp-playground');
  for (const skill of ['dev', 'dev-all', 'decompose']) {
    const out = join(project, '.claude', 'skills', skill);
    mkdirSync(out, { recursive: true });
    const text = readFileSync(join(src, '.claude', 'skills', skill, 'SKILL.md'), 'utf8')
      .replaceAll('.claude/rules/', 'Tools/ai/vendor/ue-mcp-playground/.claude/rules/')
      .replaceAll('docs/experiments/00-bootstrap.md', 'Tools/ai/vendor/ue-mcp-playground/docs/experiments/00-bootstrap.md')
      .replaceAll('scripts/', 'Tools/ai/vendor/ue-mcp-playground/scripts/')
      .replaceAll('Mac/Build.sh', 'Build.bat').replaceAll(' Mac Development', ' Win64 Development')
      .replaceAll('MCPPlayground', 'Wildworks');
    writeFileSync(join(out, 'SKILL.md'), text);
  }
  const plugin = join(project, 'Plugins', 'PlaygroundToolset');
  rmSync(plugin, { recursive: true, force: true });
  cpSync(join(src, 'Plugins', 'PlaygroundToolset'), plugin, { recursive: true });
  return true;
});

step('Blender addon', ['uvx'], () => run('uvx', ['mcp-for-blender@2.7.0', 'install-addon']));

console.log(failed.length ? `\nNot finished:\n  - ${failed.join('\n  - ')}` : '\nEverything is installed. Restart Claude Code in the project folder.');
process.exit(failed.length ? 1 : 0);
