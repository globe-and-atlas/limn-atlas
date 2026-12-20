const status = document.querySelector('#status');

function element(tag, content, className) {
  const child = document.createElement(tag);
  if (content !== undefined) child.textContent = content;
  if (className) child.className = className;
  return child;
}

const PICTURES = { same: 'Same picture', mostly: 'Mostly the same picture', different: 'Different picture' };
// The last rival is the fairest one: where there are two, the second is limited to the right surface.
const main = record => record.rivals.at(-1);

function result(row) {
  // Reference-map calls include a margin and are made before rounding.
  if (row.result) return row.result;
  return row.ours === row.rival ? 'ties' : row.ours > row.rival ? 'wins' : 'loses';
}

function evidence(record) {
  if (!record.scores) return 'Visual comparison only';
  const outcomes = record.scores.rows.map(result);
  const ours = outcomes.filter(r => r === 'wins').length;
  const rival = outcomes.filter(r => r === 'loses').length;
  const ties = outcomes.filter(r => r === 'ties').length;
  const label = record.rivals[0].label;
  if (record.scores.asphalt) return `PCADI ahead at ${ours} on mixed pavement, near chance. Asphalt inconclusive.`;
  const comparison = [
    ours ? `${record.acronym} ahead at ${ours}` : '',
    rival ? `${label} ahead at ${rival}` : '',
    ties ? `${ties} tied` : '',
  ].filter(Boolean).join(' · ');
  return record.key === 'hsai' ? `${comparison}. Later check favored low NDVI.` : comparison;
}

function panel(source, title, detail, alt) {
  const figure = element('figure');
  const image = element('img');
  Object.assign(image, { src: source, alt, width: 512, height: 512, loading: 'lazy' });
  const caption = element('figcaption');
  caption.append(element('strong', title), detail);
  figure.append(caption, image);
  return figure;
}

function row(cells, tag = 'td') {
  const line = element('tr');
  for (const [text, className] of cells) line.append(element(tag, text, className));
  return line;
}

function scoreTable(scores, label) {
  const wrap = element('div', undefined, 'table-wrap');
  const table = element('table', undefined, 'scores');
  table.append(element('caption', scores.metric === 'AUC' ? 'AUC · 0.5 is chance, 1 is perfect separation' : scores.metric));
  table.append(row([[scores.unit], ['Ours', 'number'], [label, 'number']], 'th'));
  for (const r of scores.rows) {
    const outcome = result(r);
    table.append(row([[r.place + (outcome === 'ties' ? ' · tie' : '')], [r.ours.toFixed(3), outcome === 'wins' ? 'number win' : 'number'], [r.rival.toFixed(3), outcome === 'loses' ? 'number win' : 'number']]));
  }
  wrap.append(table);
  return [wrap, element('p', scores.note, 'limit')];
}

function asphaltTable(rows) {
  const wrap = element('div', undefined, 'table-wrap');
  const table = element('table', undefined, 'scores');
  const eligible = rows.filter(r => r.ours !== null).length;
  table.append(element('caption', `Asphalt only · ${eligible} of ${rows.length} sites qualified`));
  table.append(row([['Site'], ['Asphalt pixels', 'number'], ['PCADI AUC', 'number'], ['Low brightness AUC', 'number']], 'th'));
  for (const r of rows) {
    table.append(row([[r.place], [r.targetPixels, 'number'], [r.ours?.toFixed(3) ?? '—', 'number'], [r.rival?.toFixed(3) ?? '—', 'number']]));
  }
  wrap.append(table);
  return [wrap, element('p', 'The rule required three sites with at least 500 pixels per class. Dashes mark ineligible sites. Surface tags identify material, but asphalt can be pale.', 'limit')];
}

function card(record) {
  const article = element('article', undefined, 'rival');
  article.id = record.key;
  const heading = element('header', undefined, 'card-header');
  heading.append(element('span', record.acronym, 'acronym'), element('h3', record.name));
  const panels = element('div', undefined, record.rivals.length > 1 ? 'panels four' : 'panels');
  panels.append(
    panel(record.trueColor, 'True Color', record.acquisitionTimestamp.slice(0, 10), `True Color scene for ${record.acronym}`),
    panel(record.ours, 'Ours', record.acronym, `${record.acronym} overlay`),
    ...record.rivals.map(r => panel(r.image, `Rival: ${r.label}`, `${r.matchPct <= 0 ? 'No match beyond chance' : `${r.matchPct}% match`}`, `${r.label} overlay of the same scene`)),
  );
  const details = element('div', undefined, 'details');
  details.append(element('p', `${PICTURES[main(record).verdict]} on this scene`, 'verdict'));
  if (record.note) details.append(element('p', record.note, 'note'));
  details.append(element('p', evidence(record), 'finding'));
  if (record.scores) details.append(...scoreTable(record.scores, record.rivals[0].label));
  if (record.scores?.asphalt) details.append(...asphaltTable(record.scores.asphalt));
  const formulas = element('details', undefined, 'formulas');
  const list = element('dl');
  for (const [term, text] of [['Ours', record.implementedFormula], ...record.rivals.map(r => [r.label, r.formula]), ['Scenes', record.scenes.join(', ')]]) {
    const group = element('div');
    group.append(element('dt', term), element('dd', text));
    list.append(group);
  }
  formulas.append(element('summary', 'Formulas and scene IDs'), list,
    element('p', 'For these pictures the renderer adds 0.001 to normalized-difference denominators and clips the Atlas score to [0, 1]. For rivals labeled “low”, lower values rank first.', 'limit'));
  details.append(formulas);
  article.append(heading, panels, details);
  return article;
}

try {
  const response = await fetch('./rivals.json');
  if (!response.ok) throw new Error(`Rivals HTTP ${response.status}`);
  const records = await response.json();
  const summary = document.querySelector('#summary');
  summary.append(row([['Index'], ['Picture rival'], ['Match', 'number'], ['Picture'], ['Evidence']], 'th'));
  for (const record of records) {
    const line = row([[''], [main(record).label], [`${Math.max(0, main(record).matchPct)}%`, 'number'], [PICTURES[main(record).verdict]], [evidence(record)]]);
    const link = element('a', record.acronym);
    link.href = `#${record.key}`;
    line.firstChild.append(link);
    summary.append(line);
  }
  document.querySelector('#rivals').replaceChildren(...records.map(card));
  document.querySelector('#imagery-years').textContent = [...new Set(records.map(r => r.acquisitionTimestamp.slice(0, 4)))].sort().join(', ');
  document.querySelector('#imagery-credit').hidden = false;
  status.hidden = true;
  if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
} catch (error) {
  status.textContent = 'The comparisons could not be loaded.';
  console.error(error);
}
