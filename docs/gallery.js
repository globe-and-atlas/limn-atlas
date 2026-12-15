const gallery = document.querySelector('#gallery');
const status = document.querySelector('#gallery-status');

function element(tag, content, className) {
  const child = document.createElement(tag);
  if (content !== undefined) child.textContent = content;
  if (className) child.className = className;
  return child;
}

function figure(label, source, acronym) {
  const panel = element('figure');
  const image = element('img');
  image.src = source;
  image.alt = `${label} image for ${acronym}`;
  image.width = 512;
  image.height = 512;
  panel.append(element('figcaption', label), image);
  return panel;
}

const EVIDENCE_LEVELS = {
  'cross-site': 'Cross-site tested',
  demonstrated: 'Demonstrated',
  experimental: 'Experimental',
};

function card(record) {
  const section = element('article', undefined, 'card');
  const heading = element('header', undefined, 'card-header');
  heading.append(element('span', record.acronym, 'acronym'), element('h3', record.name));
  if (record.evidenceLevel) {
    heading.append(element('span', EVIDENCE_LEVELS[record.evidenceLevel], `evidence evidence-${record.evidenceLevel}`));
  }
  const comparison = element('div', undefined, 'comparison');
  comparison.append(
    figure('Index overlay', record.images.overlay, record.acronym),
    figure('True Color', record.images.trueColor, record.acronym),
  );
  const details = element('div', undefined, 'details');
  const metadata = element('dl');
  const acquisition = element('time', record.acquisitionTimestamp);
  acquisition.dateTime = record.acquisitionTimestamp;
  const fields = [
    record.retainedFormula
      ? ['Retained formula (not live)', record.retainedFormula]
      : ['Implemented formula', record.implementedFormula],
    ...(record.frameLabel ? [['Frame', record.frameLabel]] : []),
    ['Acquired (UTC)', acquisition],
    record.sceneIds
      ? ['Scene IDs (adjacent tiles, one pass)', record.sceneIds.join(', ')]
      : ['Scene ID', record.sceneId],
    ['Tile cloud cover', `${record.cloudCover}%`],
  ];
  for (const [label, value] of fields) {
    const row = element('div');
    const data = element('dd');
    data.append(value);
    row.append(element('dt', label), data);
    metadata.append(row);
  }
  details.append(metadata);
  if (record.evidenceNote) details.append(element('p', record.evidenceNote, 'finding'));
  details.append(element('p', record.inferenceLimit, 'limit'));
  section.append(heading, comparison, details);
  return section;
}

try {
  const response = await fetch(gallery.dataset.manifest || './gallery.json');
  if (!response.ok) throw new Error(`Gallery HTTP ${response.status}`);
  const records = await response.json();
  const featured = records.filter(record => record.images);
  const unfeatured = document.querySelector('#unfeatured-count');
  if (unfeatured) {
    const liveCount = Number(document.querySelector('[data-live-records]').dataset.liveRecords);
    const outside = liveCount - featured.length;
    unfeatured.textContent = outside === 1
      ? '1 live index is outside this gallery.'
      : `${outside} live indices are outside this gallery.`;
  }
  gallery.replaceChildren(...featured.map(card));
  if (featured.length) {
    const years = new Set(featured.map(record => record.acquisitionTimestamp.slice(0, 4)));
    document.querySelector('#imagery-years').textContent = [...years].sort().join(', ');
    document.querySelector('#imagery-credit').hidden = false;
  }
  status.hidden = featured.length > 0;
  if (!status.hidden) status.textContent = 'No image pairs are available.';
} catch (error) {
  status.textContent = 'The gallery could not be loaded.';
  console.error(error);
}
