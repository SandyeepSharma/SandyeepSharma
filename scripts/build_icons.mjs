// Generates themed logo tiles for the tech-stack section of the README.
// Logos: Simple Icons (CC0) and Devicon (MIT). Tools with no available logo get a monogram tile.
// Usage: npm i --no-save simple-icons devicon && node scripts/build_icons.mjs
import * as si from 'simple-icons';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const OUT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..', 'assets', 'icons');
fs.mkdirSync(OUT, { recursive: true });
const bySlug = Object.fromEntries(Object.values(si).filter(i => i && i.slug).map(i => [i.slug, i]));
const deviconDir = path.join(path.dirname(require.resolve('devicon/package.json')), 'icons');

export const TOOLS = [
  // id,           source                       label              colour override
  ['python',       'si:python',                 'Python'],
  ['java',         'si:openjdk',                'Java',            '#f89820'],
  ['r',            'si:r',                      'R'],
  ['postgresql',   'si:postgresql',             'PostgreSQL',      '#7aa7f0'],
  ['mysql',        'si:mysql',                  'MySQL',           '#5fb2e6'],
  ['mongodb',      'si:mongodb',                'MongoDB'],
  ['redis',        'si:redis',                  'Redis'],
  ['pandas',       'si:pandas',                 'pandas',          '#e70488'],
  ['numpy',        'si:numpy',                  'NumPy',           '#4dabcf'],
  ['spark',        'si:apachespark',            'Apache Spark'],
  ['jupyter',      'si:jupyter',                'Jupyter'],
  ['pytorch',      'si:pytorch',                'PyTorch'],
  ['tensorflow',   'si:tensorflow',             'TensorFlow'],
  ['keras',        'si:keras',                  'Keras'],
  ['sklearn',      'si:scikitlearn',            'scikit-learn'],
  ['xgboost',      'mono:XG',                   'XGBoost'],
  ['openai',       'mono:OAI',                  'OpenAI'],
  ['anthropic',    'si:anthropic',              'Anthropic',       '#e8ecf5'],
  ['claude',       'si:claude',                 'Claude'],
  ['gemini',       'si:googlegemini',           'Google Gemini'],
  ['mistral',      'si:mistralai',              'Mistral AI'],
  ['huggingface',  'si:huggingface',            'Hugging Face'],
  ['langchain',    'si:langchain',              'LangChain'],
  ['langgraph',    'si:langgraph',              'LangGraph'],
  ['mcp',          'si:modelcontextprotocol',   'Model Context Protocol', '#e8ecf5'],
  ['aws',          'dev:amazonwebservices/amazonwebservices-plain.svg', 'AWS', '#ff9900'],
  ['azure',        'dev:azure/azure-plain.svg', 'Azure',           '#0089d6'],
  ['gcp',          'si:googlecloud',            'Google Cloud'],
  ['docker',       'si:docker',                 'Docker',          '#2496ed'],
  ['kubernetes',   'si:kubernetes',             'Kubernetes'],
  ['terraform',    'si:terraform',              'Terraform'],
  ['githubactions','si:githubactions',          'GitHub Actions'],
  ['jenkins',      'si:jenkins',                'Jenkins'],
  ['mlflow',       'si:mlflow',                 'MLflow'],
  ['fastapi',      'si:fastapi',                'FastAPI'],
  ['flask',        'si:flask',                  'Flask'],
  ['git',          'si:git',                    'Git'],
  ['grafana',      'si:grafana',                'Grafana'],
  ['powerbi',      'mono:BI',                   'Power BI'],
  ['tableau',      'mono:TB',                   'Tableau'],
  ['plotly',       'si:plotly',                 'Plotly'],
];

function lum(hex) {
  const n = parseInt(hex.replace('#', ''), 16);
  const [r, g, b] = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(v => v / 255);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function tile(inner, accent, label) {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="120" height="120" viewBox="0 0 120 120" role="img" aria-label="${label}">
<title>${label}</title>
<defs>
  <linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1fe0a0" stop-opacity=".55"/><stop offset=".55" stop-color="#1fe0a0" stop-opacity=".1"/><stop offset="1" stop-color="#ffffff" stop-opacity=".06"/></linearGradient>
  <radialGradient id="g" cx=".2" cy=".1" r=".9"><stop offset="0" stop-color="${accent}" stop-opacity=".28"/><stop offset=".7" stop-color="${accent}" stop-opacity="0"/></radialGradient>
</defs>
<rect x="1" y="1" width="118" height="118" rx="28" fill="url(#b)"/>
<rect x="2.5" y="2.5" width="115" height="115" rx="26.5" fill="#0a0f12"/>
<rect x="2.5" y="2.5" width="115" height="115" rx="26.5" fill="url(#g)"/>
${inner}
</svg>`;
}

let n = 0;
for (const [id, src, label, override] of TOOLS) {
  const [kind, ref] = src.split(':');
  let svg;
  if (kind === 'si') {
    const icon = bySlug[ref];
    if (!icon) throw new Error('missing simple-icon ' + ref);
    let col = override || '#' + icon.hex;
    if (lum(col) < 0.18) col = '#e8ecf5';
    svg = tile(`<g transform="translate(32 32) scale(2.333)"><path d="${icon.path}" fill="${col}"/></g>`, col, label);
  } else if (kind === 'dev') {
    const raw = fs.readFileSync(path.join(deviconDir, ref), 'utf8');
    const vb = (raw.match(/viewBox="([^"]+)"/) || [, '0 0 128 128'])[1].split(/\s+/).map(Number);
    const body = raw.replace(/^[\s\S]*?<svg[^>]*>/, '').replace(/<\/svg>\s*$/, '')
      .replace(/fill="[^"]*"/g, '').replace(/<path /g, `<path fill="${override}" `);
    const s = 56 / Math.max(vb[2], vb[3]);
    svg = tile(`<g transform="translate(${60 - vb[2] * s / 2} ${60 - vb[3] * s / 2}) scale(${s})" fill="${override}">${body}</g>`, override, label);
  } else {
    const fs_ = ref.length > 2 ? 30 : 36;
    svg = tile(`<text x="60" y="${60 + fs_ * 0.36}" text-anchor="middle" font-family="'Segoe UI', Helvetica, Arial, sans-serif" font-size="${fs_}" font-weight="700" fill="#1fe0a0" letter-spacing="1">${ref}</text>`, '#1fe0a0', label);
  }
  fs.writeFileSync(path.join(OUT, id + '.svg'), svg);
  n++;
}
console.log('wrote', n, 'tiles to', OUT);
