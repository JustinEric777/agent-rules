#!/usr/bin/env node
// Static TypeScript/TSX cycle and unidirectional layer gate (zero external npm deps).
import fs from 'node:fs';
import path from 'node:path';

const LAYER_RANK = {
  types: 0,
  styles: 0,
  utils: 1,
  services: 2,
  hooks: 3,
  components: 3,
  layouts: 4,
  pages: 4,
  app: 5,
};

const EXTENSIONS = ['.ts', '.tsx', '.mts', '.cts', '.js', '.jsx', '.mjs'];

function parseArgs(argv) {
  const args = { root: '.', src: 'src' };
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === '--root' && argv[i + 1]) {
      args.root = argv[++i];
    } else if (argv[i] === '--src' && argv[i + 1]) {
      args.src = argv[++i];
    } else {
      throw new Error(`Unknown argument: ${argv[i]}`);
    }
  }
  return args;
}

function walkTs(dir, baseRoot, out) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.isSymbolicLink() || entry.name.startsWith('.') || entry.name === 'node_modules') {
      continue;
    }
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      walkTs(full, baseRoot, out);
      continue;
    }
    if (!/\.(?:tsx?|mts|cts)$/.test(entry.name)) {
      continue;
    }
    const rel = path.relative(baseRoot, full).split(path.sep).join('/');
    if (
      rel.includes('/test/') ||
      rel.includes('/__tests__/') ||
      /\.(?:test|spec)\.(?:tsx?|mts|cts)$/.test(rel)
    ) {
      continue;
    }
    out.push({ full, rel });
  }
}

function stripComments(source) {
  return source
    .replace(/\/\*[\s\S]*?\*\//g, (m) => m.replace(/[^\n]/g, ' '))
    .replace(/(^|[^:\\])\/\/.*$/gm, '$1');
}

function extractImports(source) {
  const cleaned = stripComments(source);
  const found = [];
  const staticRe =
    /(?:^|[;\n])\s*(import|export)\s+(type\s+)?(?:[\s\S]*?\s+from\s+)?['"]([^'"]+)['"]/g;
  for (const match of cleaned.matchAll(staticRe)) {
    const typeOnly = Boolean(match[2]);
    found.push({ specifier: match[3], typeOnly });
  }
  const dynamicRe = /\bimport\s*\(\s*['"]([^'"]+)['"]\s*\)/g;
  for (const match of cleaned.matchAll(dynamicRe)) {
    found.push({ specifier: match[1], typeOnly: false });
  }
  return found;
}

function resolveRelative(fromFile, specifier) {
  const base = path.resolve(path.dirname(fromFile), specifier);
  const candidates = [];
  if (/\.(?:tsx?|mts|cts|jsx?|mjs)$/.test(base)) {
    candidates.push(base);
    if (base.endsWith('.js')) {
      candidates.push(base.slice(0, -3) + '.ts', base.slice(0, -3) + '.tsx');
    }
  } else {
    for (const ext of EXTENSIONS) {
      candidates.push(base + ext);
    }
    for (const ext of EXTENSIONS) {
      candidates.push(path.join(base, 'index' + ext));
    }
  }
  for (const candidate of candidates) {
    if (fs.existsSync(candidate) && fs.statSync(candidate).isFile()) {
      return candidate;
    }
  }
  return null;
}

function layerOf(relPath, srcPrefix) {
  const trimmed = relPath.startsWith(srcPrefix + '/') ? relPath.slice(srcPrefix.length + 1) : relPath;
  const parts = trimmed.split('/');
  if (parts.length < 2) return null;
  return Object.prototype.hasOwnProperty.call(LAYER_RANK, parts[0]) ? parts[0] : null;
}

function isAllowedAppHelper(relTarget) {
  return (
    relTarget.endsWith('Context.ts') ||
    relTarget.endsWith('Context.tsx') ||
    relTarget.endsWith('/routes.ts') ||
    relTarget.endsWith('/navigation.ts')
  );
}

function main() {
  const { root, src } = parseArgs(process.argv.slice(2));
  const baseRoot = path.resolve(root);
  const srcDir = path.resolve(baseRoot, src);
  if (!fs.existsSync(srcDir) || !fs.statSync(srcDir).isDirectory()) {
    throw new Error(`Source directory not found: ${srcDir}`);
  }
  const srcPrefix = path.relative(baseRoot, srcDir).split(path.sep).join('/');
  const files = [];
  walkTs(srcDir, baseRoot, files);
  files.sort((a, b) => a.rel.localeCompare(b.rel));

  const graph = {};
  const unresolved = [];
  let edgeCount = 0;

  for (const { full, rel } of files) {
    graph[rel] = [];
    const text = fs.readFileSync(full, 'utf8');
    for (const imp of extractImports(text)) {
      if (!imp.specifier.startsWith('.') || /\.(?:css|scss|less|svg|png|jpe?g|webp|json)$/.test(imp.specifier)) {
        continue;
      }
      const targetFull = resolveRelative(full, imp.specifier);
      if (!targetFull) {
        unresolved.push(`${rel} -> ${imp.specifier}`);
        continue;
      }
      const targetRel = path.relative(baseRoot, targetFull).split(path.sep).join('/');
      graph[rel].push({ target: targetRel, typeOnly: imp.typeOnly });
      edgeCount += 1;
    }
  }

  const cycles = [];
  const state = new Map();
  function dfs(node, stack) {
    state.set(node, 1);
    for (const edge of graph[node] || []) {
      const next = edge.target;
      const st = state.get(next) || 0;
      if (st === 1) {
        const idx = stack.indexOf(next);
        cycles.push([...stack.slice(idx), next].join(' -> '));
      } else if (st === 0 && Object.prototype.hasOwnProperty.call(graph, next)) {
        dfs(next, [...stack, next]);
      }
    }
    state.set(node, 2);
  }
  for (const node of Object.keys(graph)) {
    if (!state.get(node)) dfs(node, [node]);
  }

  const violations = [];
  for (const [srcFile, edges] of Object.entries(graph)) {
    const srcLayer = layerOf(srcFile, srcPrefix);
    if (!srcLayer) continue;
    for (const edge of edges) {
      if (edge.typeOnly) continue;
      const dstLayer = layerOf(edge.target, srcPrefix);
      if (!dstLayer) continue;
      if (LAYER_RANK[srcLayer] < LAYER_RANK[dstLayer]) {
        if (dstLayer === 'app' && isAllowedAppHelper(edge.target)) {
          continue;
        }
        violations.push(`${srcFile} (${srcLayer}) -> ${edge.target} (${dstLayer})`);
      }
    }
  }

  const ok = unresolved.length === 0 && cycles.length === 0 && violations.length === 0;
  console.log(
    JSON.stringify(
      { files: files.length, edges: edgeCount, unresolved, cycles, violations, ok },
      null,
      2
    )
  );
  process.exit(ok ? 0 : 1);
}

try {
  main();
} catch (err) {
  console.error(err instanceof Error ? err.message : String(err));
  process.exit(2);
}
