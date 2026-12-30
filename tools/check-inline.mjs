import { readFileSync, writeFileSync, unlinkSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const scripts = [...html.matchAll(/<script\\b([^>]*)>([\\s\\S]*?)<\\/script>/gi)];
let checked = 0;
for (const [, attrs, body] of scripts) {
  if (/\\bsrc\\s*=/.test(attrs) || /type\\s*=\\s*["']importmap["']/.test(attrs) ||
      /type\\s*=\\s*["']application\\/(?:json|ld\\+json)["']/.test(attrs) || !body.trim()) continue;
  const isModule = /type\\s*=\\s*["']module["']/.test(attrs);
  const file = join(tmpdir(), 'studio-inline-check-' + checked + (isModule ? '.mjs' : '.js'));
  writeFileSync(file, body);
  const result = spawnSync(process.execPath, ['--check', file], { encoding: 'utf8' });
  unlinkSync(file);
  if (result.status !== 0) {
    process.stderr.write(result.stderr || result.stdout);
    process.exit(result.status || 1);
  }
  checked++;
}
if (!checked) throw new Error('No inline JavaScript blocks found to check.');
console.log('INLINE JAVASCRIPT SYNTAX OK: ' + checked + ' script block(s).');
