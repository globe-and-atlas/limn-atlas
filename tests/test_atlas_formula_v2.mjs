import assert from 'node:assert/strict';

import { ATLAS_INDICES, EVIDENCE_LEVELS } from '../src/atlas-indices.js';

assert.equal(ATLAS_INDICES.length, 91, 'Atlas retains exactly 91 proposed specifications');
assert.equal(new Set(ATLAS_INDICES.map(index => index.key)).size, 91, 'Atlas keys remain unique');

const requiredFields = [
  'formula',
  'proposedFormula',
  'formulaStatus',
  'capability',
  'methodRole',
  'contribution',
  'contributionStatus',
  'maturity',
  'requiredInputs',
  'temporalOperator',
  'spatialOperator',
  'units',
  'calibrationStatus',
  'validationStatus',
  'eventEvidenceStatus',
  'articleSuitability',
  'articleAngle',
  'bookmarkDateRole',
  'articleQcStatus',
  'formulaVersion',
];

for (const index of ATLAS_INDICES) {
  for (const field of requiredFields) {
    assert.ok(index[field], `${index.acronym} has ${field}`);
  }
  assert.match(index.contribution, /^C[123]$/, `${index.acronym} uses a neutral contribution code`);
  assert.match(index.maturity, /^M[123]$/, `${index.acronym} uses an implementation maturity code`);
  assert.equal(index.formulaVersion, '2.0', `${index.acronym} uses formula schema v2`);
  assert.match(index.validationStatus, /below V1/, `${index.acronym} does not imply independent validation`);
  assert.doesNotMatch(index.platform, /proof target/i, `${index.acronym} does not expose a bookmark as proof`);
  if (index.canRender) {
    assert.equal(index.maturity, 'M3', `${index.acronym} live proxy is M3`);
    assert.ok(index.implementedFormula, `${index.acronym} live proxy exposes its implemented formula`);
  }
}

const evidenceCounts = { 'cross-site': 0, demonstrated: 0, experimental: 0 };
for (const index of ATLAS_INDICES) {
  if (!index.canRender) {
    assert.equal(index.evidenceLevel, null, `${index.acronym} is not live and has no evidence level`);
    continue;
  }
  assert.ok(EVIDENCE_LEVELS[index.evidenceLevel], `${index.acronym} has an evidence level`);
  assert.ok(index.evidenceNote, `${index.acronym} states its evidence`);
  evidenceCounts[index.evidenceLevel]++;
}
assert.deepEqual(evidenceCounts, { 'cross-site': 2, demonstrated: 7, experimental: 8 });

assert.equal(ATLAS_INDICES.filter(index => index.canRender).length, 17, 'Only source-reviewed live candidates are enabled');
assert.equal(ATLAS_INDICES.filter(index => index.maturity === 'M3').length, 17, 'M3 count matches live proxies');
assert.equal(ATLAS_INDICES.filter(index => index.maturity === 'M2').length, 36, 'M2 count matches executable non-live formulas');
assert.equal(ATLAS_INDICES.filter(index => index.maturity === 'M1').length, 38, 'M1 count includes concepts and two retired formulas');

const byKey = key => {
  const index = ATLAS_INDICES.find(candidate => candidate.key === key);
  assert.ok(index, `${key} exists`);
  return index;
};

const nonLiveReference = byKey('swri');
for (const key of [
  'owsi', 'mppdi', 'pdcsi', 'wvtdi',
  'tdrasi', 'cbsdi', 'fcli', 'ipvsi', 'wdptzi', 'epdi',
  'tperi', 'smpdi', 'sabsi', 'lisi', 'dlpehi',
  'mhssp', 'lrdvsi', 'lfgvi', 'rrfi',
  'mepsi',
]) {
  const index = byKey(key);
  for (const field of ['canRender', 'platform', 'platformShort', 'maturity', 'formulaStatus', 'implementedFormula']) {
    assert.equal(index[field], nonLiveReference[field], `${key} shares SWRI's ${field}`);
  }
  assert.match(index.justification, /^Context target only\./);
  assert.match(index.evalscript, /function evaluatePixel/);
}

const lfmpi = byKey('lfmpi');
assert.equal(lfmpi.formula, 'FuelGate × WaterReject × (1 − NDMI) / 2');
assert.doesNotMatch(lfmpi.evalscript, /let denom=|sample\.B12/, 'LFMPI removes the pseudo-LFMC expression');
assert.match(lfmpi.evalscript, /\(1-ndmi\)\*0\.5/, 'LFMPI implements normalized NDMI deficit');
assert.match(lfmpi.evalscript, /\[1,226,102,90\]/, 'LFMPI high deficit renders red rather than green');

assert.equal(byKey('sfeii').canRender, false, 'SF-EII is retired from live rendering pending calibration');
assert.match(byKey('sfeii').formulaStatus, /Rebuild required/);
assert.equal(byKey('amdphi').canRender, false, 'AMDPHI is retired from live rendering pending field calibration');
assert.match(byKey('amdphi').implementedFormula, /retired from live display/);

assert.doesNotMatch(byKey('saci').formula, /AOD_550/, 'SACI public formula matches the actual UVAI input');
assert.match(byKey('rdoci').formula, /aCDOM/, 'RDOCI uses absorption for spectral slope');
assert.doesNotMatch(byKey('pwtdi').formula, /NDWI_1020|B09 proxy/, 'PWTDI removes unsupported Sentinel-2 970/1020 nm retrieval');
assert.match(byKey('reenbi').formula, /R803 \/ Rc803/, 'REENBI uses conventional continuum removal');
assert.doesNotMatch(byKey('tseai').formula, /\/ Σ/, 'TSEAI removes the dimensionally incompatible ratio');
assert.match(byKey('nfcai').physics, /launched in 2025/, 'NFCAI has the correct NISAR launch year');
assert.doesNotMatch(byKey('puenpi').formula, /− NPP_PACE/, 'PUENPI no longer subtracts aquatic production as a loss term');

assert.equal(byKey('tfidi').bookmark.date, '2021-09-08', 'TFIDI uses the cloud-free tidal-zone date from the 2026-12-14 review');
assert.equal(byKey('ipvsi').bookmark.date, '2021-09-01', 'IPVSI uses the stronger tested invasion-context date');
assert.match(byKey('bhdfsi').articleSuitability, /Recommended/, 'BH-DFSI is an article lead');
assert.match(byKey('lfmpi').articleSuitability, /Hold/, 'Experimental records are not article leads');
assert.ok(byKey('lfmpi').acquisitionTimestamp, 'Recommended article leads expose a representative acquisition timestamp');
assert.doesNotMatch(byKey('sfeii').articleSuitability, /Recommended/, 'Retired SF-EII is not an article lead');

const reconciledLiveKeys = [
  'bhdfsi', 'saci', 'peti', 'csrc',
  'cduai', 'pdsdi', 'wdacsi', 'hsai',
  'pcadi', 'ttapi', 'tfidi',
];

for (const key of reconciledLiveKeys) {
  const index = byKey(key);
  assert.ok(index.implementedFormula, `${index.acronym} has an explicit implemented formula`);
  assert.notEqual(index.formula, index.legacyFormula, `${index.acronym} public formula was reconciled from its legacy claim`);
}

console.log('Atlas v2 formula schema, retirement, and live-formula reconciliation checks passed.');
