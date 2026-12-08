import assert from 'node:assert/strict';
import vm from 'node:vm';
import { ATLAS_INDICES } from '../src/atlas-indices.js';

const optical = ATLAS_INDICES.filter(index => index.canRender && index.wmsLayer !== 'S5P-AER');
assert.equal(optical.length, 36);

for (const index of optical) {
  assert.match(index.evalscript, /['"]SCL['"]/);
  assert.match(index.evalscript, /['"]CLM['"]/);
  const pixel = vm.runInNewContext(`${index.evalscript}\nevaluatePixel`, { Math });
  const clear = { dataMask: 1, SCL: 4, CLM: 0 };
  for (const band of ['B02', 'B03', 'B04', 'B05', 'B06', 'B07', 'B08', 'B8A', 'B11', 'B12']) clear[band] = 0.2;
  assert.deepEqual(Array.from(pixel({ ...clear, SCL: 9 })), [0, 0, 0, 0], `${index.key} rejects cloud class`);
  assert.deepEqual(Array.from(pixel({ ...clear, CLM: 1 })), [0, 0, 0, 0], `${index.key} rejects cloud mask`);
  assert.deepEqual(Array.from(pixel({ ...clear, CLM: 255 })), [0, 0, 0, 0], `${index.key} rejects missing mask`);
}

const snow = ATLAS_INDICES.find(index => index.key === 'sabsi');
const snowPixel = vm.runInNewContext(`${snow.evalscript}\nevaluatePixel`, { Math });
const snowSample = { dataMask: 1, SCL: 11, CLM: 0, B02: 0.5, B03: 0.5, B04: 0.6 };
assert.ok(snowPixel(snowSample)[3] > 0, 'snow context remains renderable');

const owsi = ATLAS_INDICES.find(index => index.key === 'owsi');
const owsiPixel = vm.runInNewContext(`${owsi.evalscript}\nevaluatePixel`, { Math });
const contrast = { dataMask: 1, SCL: 6, CLM: 0, B03: 0.05, B08: 0.02, B11: 0.026, B12: 0.019 };
assert.ok(owsiPixel(contrast)[3] > 0, 'OWSI renders gated SWIR contrast');
const rejectedOWSI = [
  ['missing data', { dataMask: 0 }],
  ['non-water class', { SCL: 5 }],
  ['non-water spectral signature', { B03: 0.02 }],
  ['high NIR', { B08: 0.035 }],
  ['SWIR1 below the floor', { B11: 0.007 }],
  ['SWIR2 below the floor', { B12: 0.007 }],
  ['clean Gulf sample', { B03: 0.02861, B08: 0.02058, B11: 0.02158, B12: 0.01983 }],
];
for (const [reason, sample] of rejectedOWSI) {
  assert.deepEqual(Array.from(owsiPixel({ ...contrast, ...sample })), [0, 0, 0, 0], `OWSI rejects ${reason}`);
}

const aerosol = ATLAS_INDICES.find(index => index.key === 'saci');
assert.doesNotMatch(aerosol.evalscript, /['"]SCL['"]|['"]CLM['"]/);

console.log(`${optical.length} optical cloud masks and aerosol isolation passed.`);
