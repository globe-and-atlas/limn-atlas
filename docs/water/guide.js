'use strict';
const $ = id => document.getElementById(id);
const scenes = window.waterScenes;
const names = {
  NDWI: ['Normalized Difference Water Index','(B03 - B08) / (B03 + B08 + 0.001)',0],
  MNDWI: ['Modified Normalized Difference Water Index','(B03 - B11) / (B03 + B11 + 0.001)',0],
  WRI: ['Water Ratio Index','(B03 + B04) / (B08 + B11)',1]
};
const gaps = {
  flood:'A flood requires evidence of change. The comparison excludes seasonal water and has no before-and-after flood labels.',
  city:'These three landscapes lack an urban test separating water from building shadows.',
  algae:'These labels identify where water occurs. Testing blooms requires observations of algae or pigments.',
  ice:'The reference records historical water occurrence. We have no date-matched ice or snow labels here.'
};
const priorities = {
  auc:['AUC','higher','Rank water above land across possible cutoffs. A score of 1 is perfect separation and 0.5 is chance.'],
  hit:['water found','higher','Count more of the mapped water at the fixed cutoffs. Check the extra false alarms in the site table.'],
  falseAlarm:['false alarms','lower','Flag less mapped land as water at the fixed cutoffs. Check how much water gets missed.']
};
const pct = x => (100*x).toFixed(3)+'%';
const num = n => n.toLocaleString('en-US');
const display = (v,p) => p==='auc' ? v.toFixed(4) : pct(v);
const rate = (s,k,p) => s.scores[k][p] / (p==='auc'?1:p==='hit'?s.water:s.land);
const mean = (k,p,set=scenes) => set.reduce((a,s)=>a+rate(s,k,p),0)/set.length;
let selected;
function inspect(k) {
  selected=k;
  for(const b of $('ranking').children) b.setAttribute('aria-pressed',b.dataset.key===k);
  const s=scenes[$('scene').value], d=s.tiles[0].split('_')[2];
  $('photo').src='water/'+s.id+'.jpg';
  $('mask').src='water/'+s.id+'-'+k+'.png';
  $('mask').alt=k+' errors in '+s.site;
  $('layer').textContent=k+' vs JRC';
  $('capture').textContent=d.slice(0,4)+'-'+d.slice(4,6)+'-'+d.slice(6)+'  ·  '+num(s.water)+' water pixels  ·  '+num(s.land)+' land pixels';
  $('inspecting').textContent='Inspecting '+k;
  $('rows').innerHTML=scenes.map((r,i)=>{
    const a=r.scores[k];
    return `<tr class="${r===s?'active':''}"><td><button data-index="${i}">${r.site}</button></td><td>${display(a.auc,'auc')}</td><td>${pct(a.hit/r.water)}</td><td>${pct(a.falseAlarm/r.land)}</td><td>${num(r.water-a.hit)}</td><td>${num(a.falseAlarm)}</td></tr>`;
  }).join('');
  const [name,expr,limit]=names[k];
  $('formula').textContent=k+' · '+name;
  $('expression').textContent=expr+' > '+limit;
  const bands=[...new Set(expr.match(/B\d+/g))];
  const test = k==='WRI' ? 'dn(B03)+dn(B04) > dn(B08)+dn(B11)' : expr+' > '+limit;
  $('script').textContent=`//VERSION=3
// Sentinel-2 L2A reflectance. 1 water, 0 other. Apply quality masks separately.
function setup() {
  return {input: [${bands.map(x=>'"'+x+'"').join(', ')}], output: {bands: 1, sampleType: "UINT8"}};
}
function evaluatePixel({${bands.join(', ')}}) {
  ${k==='WRI'?'function dn(x) { return Math.round(x * 10000); }\n  ':''}return [${test} ? 1 : 0];
}`;
  $('copy').textContent='Copy Sentinel Hub script';
}
function recommend() {
  const reason=gaps[$('goal').value];
  $('unsupported').hidden=!reason;
  $('result').hidden=!!reason;
  $('priority').disabled=$('bands').disabled=!!reason;
  if(reason){ $('unsupported').querySelector('p').textContent=reason; return; }
  const p=$('priority').value, [label,direction,note]=priorities[p];
  const limited=$('bands').value==='limited';
  const rank=set=>Object.keys(names).sort((a,b)=>(mean(b,p,set)-mean(a,p,set))*(direction==='higher'?1:-1));
  const order=rank(scenes);
  const top=limited?'NDWI':order[0];
  const stable=scenes.filter(site=>rank(scenes.filter(other=>other!==site))[0]===top).length;
  $('stability').textContent=limited?'No compatible alternative in this test.':
    top+' stays first in '+stable+' of 3 checks when we omit one site at a time.';
  $('summary').innerHTML=`<small>${limited?'Only compatible method':'First choice · 3 scenes'}</small>
    <h2>${top}</h2><h3>${names[top][0]}</h3>
    <p>${limited?'The other two methods require B11, a shortwave infrared band.':note}</p>`;
  $('ranking').innerHTML=order.map(k=>{
    const skip=limited&&k!=='NDWI';
    return `<button data-key="${k}" ${skip?'disabled':''}><strong>${k}</strong><span>${skip?'Requires B11':display(mean(k,p),p)+' '+label}</span></button>`;
  }).join('');
  const alt=order[1];
  const stats=k=>k+' finds '+(100*mean(k,'hit')).toFixed(1)+'% of mapped water and flags '+pct(mean(k,'falseAlarm'))+' of mapped land.';
  $('explain').textContent=stats(top)+(limited?'': ' '+stats(alt))+' Select a method to inspect it.';
  inspect(top);
}
scenes.forEach((s,i)=>$('scene').add(new Option(s.site,i)));
$('scene').value='1';
$('scene').onchange=()=>inspect(selected);
$('rows').onclick=e=>{
  const b=e.target.closest('button');
  if(b){ $('scene').value=b.dataset.index; inspect(selected); $('scene').focus(); }
};
$('ranking').onclick=e=>{
  const b=e.target.closest('button');
  if(b&&!b.disabled) inspect(b.dataset.key);
};
for(const id of ['priority','bands','goal']) $(id).onchange=recommend;
$('unsupported').querySelector('button').onclick=()=>{ $('goal').value='water'; recommend(); $('goal').focus(); };
$('split').oninput=()=>$('split').parentElement.style.setProperty('--cut',$('split').value+'%');
$('copy').onclick=async()=>{
  try {await navigator.clipboard.writeText($('script').textContent); $('copy').textContent='Copied ✓';}
  catch { $('script').parentElement.open=true; $('copy').textContent='Select script below'; }
};
$('csv').onclick=()=>{
  const lines=['site,tiles,index,cutoff_gt,water_pixels,land_pixels,hits,false_alarms,auc'];
  for(const s of scenes) for(const [k,a] of Object.entries(s.scores))
    lines.push([`"${s.site}"`,s.tiles.join(' '),k,names[k][2],s.water,s.land,a.hit,a.falseAlarm,a.auc].join(','));
  const a=document.createElement('a');
  a.href='data:text/csv;charset=utf-8,'+encodeURIComponent(lines.join('\n'));
  a.download='limn-water.csv'; a.click();
};
recommend();
