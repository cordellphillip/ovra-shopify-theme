#!/usr/bin/env node
/**
 * Lightweight theme linter that runs anywhere Node runs (CI included).
 * It complements, not replaces, Shopify's official `shopify theme check`.
 *
 * Checks:
 *  - Liquid block tags are balanced (if/for/case/form/paginate/... incl. {% liquid %} blocks)
 *  - Every {% schema %} is valid JSON with a name
 *  - JSON templates and section groups are valid and only use sections that exist
 *  - Block types and setting ids used in JSON templates exist in the section schema
 *  - Every {% render 'x' %} has a matching snippet
 *  - Every 'file' | asset_url and every ./import in assets/*.js exists
 *  - Every translation key used ('key' | t) exists in locales/en.default.json
 */
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';

const root = process.argv[2] ?? new URL('..', import.meta.url).pathname;
const errors = [];
const err = (file, msg) => errors.push(`${relative(root, file)}: ${msg}`);

const walk = (dir) => readdirSync(dir).flatMap((f) => {
  const p = join(dir, f);
  return statSync(p).isDirectory() ? walk(p) : [p];
});
const THEME_DIRS = ['layout', 'sections', 'snippets', 'templates', 'blocks'].map((d) => join(root, d)).filter(existsSync);
const liquidFiles = THEME_DIRS.flatMap(walk).filter((f) => f.endsWith('.liquid'));

/* ---------- Tag balance ---------- */
const PAIRS = { if: 'endif', unless: 'endunless', for: 'endfor', case: 'endcase', capture: 'endcapture', form: 'endform', paginate: 'endpaginate', tablerow: 'endtablerow', comment: 'endcomment', raw: 'endraw', schema: 'endschema', javascript: 'endjavascript', stylesheet: 'endstylesheet', style: 'endstyle' };
const CLOSERS = new Set(Object.values(PAIRS));
const OPAQUE = new Set(['comment', 'raw', 'schema', 'javascript', 'stylesheet', 'style']);

function tagsOf(src) {
  const out = [];
  const re = /\{%-?\s*([\s\S]*?)\s*-?%\}/g;
  let m;
  while ((m = re.exec(src))) {
    const body = m[1].trim();
    const name = body.split(/\s+/)[0];
    const line = src.slice(0, m.index).split('\n').length;
    if (name === 'liquid') {
      body.slice(6).split('\n').forEach((l, i) => {
        const n = l.trim().split(/\s+/)[0];
        if (n) out.push({ name: n, line: line + i });
      });
    } else {
      out.push({ name, line, end: re.lastIndex });
    }
  }
  return out;
}

for (const file of liquidFiles) {
  const src = readFileSync(file, 'utf8');
  const stack = [];
  const tags = tagsOf(src);
  for (let i = 0; i < tags.length; i++) {
    const { name, line } = tags[i];
    if (PAIRS[name]) {
      stack.push({ name, line });
      if (OPAQUE.has(name)) {
        // skip until the matching closer
        const closer = PAIRS[name];
        let j = i + 1;
        while (j < tags.length && tags[j].name !== closer) j++;
        if (j === tags.length) err(file, `{% ${name} %} on line ${line} is never closed`);
        else { stack.pop(); i = j; }
      }
    } else if (CLOSERS.has(name)) {
      const open = stack.pop();
      if (!open || PAIRS[open.name] !== name) err(file, `line ${line}: {% ${name} %} does not match ${open ? `{% ${open.name} %} from line ${open.line}` : 'any open tag'}`);
    }
  }
  for (const open of stack) err(file, `{% ${open.name} %} on line ${open.line} is never closed`);
}

/* ---------- Section schemas ---------- */
const schemas = {};
for (const file of liquidFiles.filter((f) => /(^|[\/])sections[\/]/.test(f))) {
  const src = readFileSync(file, 'utf8');
  const m = src.match(/\{%-?\s*schema\s*-?%\}([\s\S]*?)\{%-?\s*endschema\s*-?%\}/);
  const name = file.split('/').pop().replace('.liquid', '');
  // Sections rendered only through Shopify APIs (never added in the editor) need no schema
  const API_ONLY = new Set(['predictive-search']);
  if (!m) { if (!API_ONLY.has(name)) err(file, 'missing {% schema %}'); continue; }
  try {
    const schema = JSON.parse(m[1]);
    if (!schema.name) err(file, 'schema has no name');
    schemas[name] = schema;
    const ids = new Set();
    for (const s of schema.settings ?? []) {
      if (s.id && ids.has(s.id)) err(file, `duplicate setting id "${s.id}"`);
      if (s.id) ids.add(s.id);
      if (s.type === 'range' && (s.max - s.min) / s.step > 101) err(file, `range "${s.id}" has more than 101 steps`);
      if (s.type === 'range' && s.default !== undefined && (s.default < s.min || s.default > s.max)) err(file, `range "${s.id}" default out of bounds`);
    }
  } catch (e) {
    err(file, `schema is not valid JSON (${e.message})`);
  }
}

/* ---------- JSON templates + groups ---------- */
const jsonFiles = [...walk(join(root, 'templates')), ...walk(join(root, 'sections'))].filter((f) => f.endsWith('.json'));
for (const file of jsonFiles) {
  let data;
  try { data = JSON.parse(readFileSync(file, 'utf8')); } catch (e) { err(file, `invalid JSON (${e.message})`); continue; }
  for (const [key, sec] of Object.entries(data.sections ?? {})) {
    const schema = schemas[sec.type];
    if (!schema) { err(file, `section "${key}" uses unknown type "${sec.type}"`); continue; }
    const settingIds = new Set((schema.settings ?? []).map((s) => s.id));
    for (const id of Object.keys(sec.settings ?? {})) if (!settingIds.has(id)) err(file, `section "${key}" sets unknown setting "${id}"`);
    for (const [bkey, block] of Object.entries(sec.blocks ?? {})) {
      const bschema = (schema.blocks ?? []).find((b) => b.type === block.type);
      if (!bschema) { err(file, `block "${bkey}" has unknown type "${block.type}"`); continue; }
      const bids = new Set((bschema.settings ?? []).map((s) => s.id));
      for (const id of Object.keys(block.settings ?? {})) if (!bids.has(id)) err(file, `block "${bkey}" sets unknown setting "${id}"`);
    }
    for (const b of sec.block_order ?? []) if (!sec.blocks?.[b]) err(file, `block_order lists missing block "${b}"`);
  }
  for (const k of data.order ?? []) if (!data.sections?.[k]) err(file, `order lists missing section "${k}"`);
}

/* ---------- Snippets, assets, translations ---------- */
const snippetNames = new Set(readdirSync(join(root, 'snippets')).map((f) => f.replace('.liquid', '')));
const assetNames = new Set(readdirSync(join(root, 'assets')));
const locale = JSON.parse(readFileSync(join(root, 'locales/en.default.json'), 'utf8'));
const hasKey = (k) => k.split('.').reduce((o, p) => (o && typeof o === 'object' ? o[p] : undefined), locale) !== undefined;

for (const file of liquidFiles) {
  const src = readFileSync(file, 'utf8');
  for (const [, name] of src.matchAll(/\brender\s+'([\w-]+)'/g)) if (!snippetNames.has(name)) err(file, `renders missing snippet "${name}"`);
  for (const [, name] of src.matchAll(/'([\w.-]+)'\s*\|\s*asset_url/g)) if (!assetNames.has(name)) err(file, `references missing asset "${name}"`);
  for (const [, key] of src.matchAll(/'([a-z0-9_]+(?:\.[a-z0-9_]+)+)'\s*\|\s*t\b/g)) if (!hasKey(key)) err(file, `missing translation "${key}"`);
}
for (const file of walk(join(root, 'assets')).filter((f) => f.endsWith('.js'))) {
  const src = readFileSync(file, 'utf8');
  for (const [, name] of src.matchAll(/(?:from|import\()\s*'\.\/([\w.-]+)'/g)) if (!assetNames.has(name)) err(file, `imports missing asset "${name}"`);
}

/* ---------- Required files ---------- */
for (const f of ['layout/theme.liquid', 'config/settings_schema.json', 'config/settings_data.json', 'locales/en.default.json',
  'templates/index.json', 'templates/product.json', 'templates/collection.json', 'templates/cart.json', 'templates/page.json',
  'templates/404.json', 'templates/search.json', 'templates/blog.json', 'templates/article.json', 'templates/list-collections.json',
  'templates/password.json', 'templates/gift_card.liquid', 'templates/customers/login.liquid', 'templates/customers/account.liquid']) {
  if (!existsSync(join(root, f))) errors.push(`missing required file ${f}`);
}

if (errors.length) {
  console.error(`✗ ${errors.length} problem(s):\n  ` + errors.join('\n  '));
  process.exit(1);
}
console.log(`✓ Theme lint passed: ${liquidFiles.length} Liquid files, ${Object.keys(schemas).length} section schemas, ${jsonFiles.length} JSON files.`);
