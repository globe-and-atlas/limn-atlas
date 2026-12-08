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
  panel.append(element('figcaption', label));
  if (source) {
    const image = element('img');
    image.src = source;
    image.alt = `${label} image for ${acronym}`;
    image.width = 512;
    image.height = 512;
    panel.append(image);
  } else {
    panel.append(element('div', 'Awaiting render', 'pending-image'));
  }
  return panel;
}

function card(record) {
  const section = element('article', undefined, 'card');
  const heading = element('header', undefined, 'card-header');
  heading.append(element('span', record.acronym, 'acronym'), element('h3', record.name));
  const comparison = element('div', undefined, 'comparison');
  comparison.append(
    figure('Index overlay', record.images?.overlay, record.acronym),
    figure('True Color', record.images?.trueColor, record.acronym),
  );
  const details = element('div', undefined, 'details');
  const metadata = element('dl');
  const fields = [['Implemented formula', record.implementedFormula]];
  if (record.sceneId) {
    const acquisition = element('time', record.acquisitionTimestamp);
    acquisition.dateTime = record.acquisitionTimestamp;
    fields.push(['Acquired (UTC)', acquisition], ['Scene ID', record.sceneId], ['Tile cloud cover', `${record.cloudCover}%`]);
  }
  for (const [label, value] of fields) {
    const row = element('div');
    const data = element('dd');
    data.append(value);
    row.append(element('dt', label), data);
    metadata.append(row);
  }
  details.append(metadata, element('p', record.inferenceLimit, 'limit'));
  section.append(heading, comparison, details);
  return section;
}

try {
  const response = await fetch('./gallery.json');
  if (!response.ok) throw new Error(`Gallery HTTP ${response.status}`);
  const records = await response.json();
  gallery.replaceChildren(...records.map(card));
  const available = records.filter(record => record.images).length;
  status.hidden = available === records.length;
  if (!status.hidden) status.textContent = `${available} of ${records.length} image pairs available.`;
} catch (error) {
  status.textContent = 'The gallery could not be loaded.';
  console.error(error);
}
