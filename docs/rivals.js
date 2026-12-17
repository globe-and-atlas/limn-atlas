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

function tally(record) {
  const rows = record.scores.rows;
  return { rival: rows.filter(r => r.rival > r.ours).length, total: rows.length };
}

function winner(record) {
  if (!record.scores) return 'Not measured';
  const { rival, total } = tally(record);
  return rival * 2 > total ? `Rival, ${rival} of ${total}` : `Ours, ${total - rival} of ${total}`;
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
  table.append(row([[scores.unit], ['Ours', 'number'], [label, 'number']], 'th'));
  for (const r of scores.rows) {
    table.append(row([[r.place], [r.ours.toFixed(3), r.ours > r.rival ? 'number win' : 'number'], [r.rival.toFixed(3), r.rival > r.ours ? 'number win' : 'number']]));
  }
  wrap.append(table);
  return [wrap, element('p', scores.note, 'limit')];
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
  const measured = record.scores ? `${winner(record).replace(',', ' wins at')} ${record.scores.unit.toLowerCase()}s. ` : '';
  details.append(element('p', `${measured}${PICTURES[main(record).verdict]}${record.scores ? ' on this scene' : ', no winner measured'}.`, 'verdict'));
  if (record.note) details.append(element('p', record.note, 'note'));
  if (record.scores) details.append(...scoreTable(record.scores, record.rivals[0].label.replace(', low', '')));
  const formulas = element('details', undefined, 'formulas');
  const list = element('dl');
  for (const [term, text] of [['Ours', record.implementedFormula], ...record.rivals.map(r => [r.label, r.formula]), ['Scenes', record.scenes.join(', ')]]) {
    const group = element('div');
    group.append(element('dt', term), element('dd', text));
    list.append(group);
  }
  formulas.append(element('summary', 'Formulas and scene IDs'), list);
  details.append(formulas);
  article.append(heading, panels, details);
  return article;
}

try {
  const response = await fetch('./rivals.json');
  if (!response.ok) throw new Error(`Rivals HTTP ${response.status}`);
  const records = await response.json();
  const summary = document.querySelector('#summary');
  summary.append(row([['Index'], ['Rival'], ['Match', 'number'], ['Picture'], ['Measured winner']], 'th'));
  for (const record of records) {
    const line = row([[''], [main(record).label], [`${Math.max(0, main(record).matchPct)}%`, 'number'], [PICTURES[main(record).verdict]], [winner(record)]]);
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
