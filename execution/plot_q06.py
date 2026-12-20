"""Spring timeline for matched Q06 field observations, before rounding."""
from wheat_score import outcome


def render(fields, scores):
    source = {(s['year'],s['stage']):s for s in scores}
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 835" width="1160" height="835" role="img" aria-labelledby="title desc" font-family="Arial, sans-serif" fill="#162f42" font-size="16">',
             '<title id="title">Q06 wheat fields over eight springs</title>',
             '<desc id="desc">Each date shows the change in ranking AUC over NDVI, with the fraction of spring field centers classified as vegetation. The 2021 discovery year is highlighted. Missing frames have no scores.</desc>',
             '<rect width="100%" height="100%" fill="#ffffff"/>',
             '<text x="28" y="46" font-size="27" font-weight="bold">Q06   /   Does the adjustment help as wheat fields green up?</text>',
             '<text x="28" y="79" font-size="17">Signed values show simplified CCTTI minus NDVI in AUC. Green bars show vegetation cover indicated by Sentinel-2.</text>',
             '<text x="28" y="114" fill="#116659">Gain above +0.01</text>',
             '<text x="205" y="114" fill="#8e3c22">Loss below −0.01</text>',
             '<text x="385" y="114" fill="#4d6376">Within ±0.01</text>',
             '<text x="567" y="114" fill="#526e60">Vegetation   ·   Mean share of spring wheat centers in SCL 4</text>']
    for x,t in [(28,'Season'),(154,'Fields'),(260,'10–30 April'),(557,'1–25 May'),(854,'26 May–19 June')]:
        parts.append(f'<text x="{x}" y="160" font-size="18" font-weight="bold">{t}</text>')
    colors = {'win':'#116659','loss':'#8e3c22','tie':'#4d6376'}
    roles = {'control':'Discovery','sparse':'Small sample','complete':'Three dates','partial':'Partial'}
    for i,r in enumerate(fields):
        y = 176 + 69*i
        year = r['year']
        bg = '#fff4d6' if r['status']=='control' else '#f2f6f8' if i%2==0 else 'white'
        parts.append(f'<rect x="16" y="{y}" width="1128" height="67" rx="5" fill="{bg}"/>')
        parts.append(f'<text x="28" y="{y+26}" font-size="18" font-weight="bold">{year}</text>')
        parts.append(f'<text x="28" y="{y+49}" font-size="14" fill="#52697b">{roles[r["status"]]}</text>')
        parts.append(f'<text x="154" y="{y+35}">{r["winter"]} / {r["spring"]}</text>')
        for j,s in enumerate(('early','middle','late')):
            x = 260+j*297
            z = source[year,s]
            if z['simple'] is None:
                label = 'No qualifying image' if not z['date'] else 'Missing crop group'
                parts.append(f'<text class="gap" x="{x}" y="{y+36}" fill="#617686" font-size="15">{label}</text>')
                continue
            gain,green,date = z['vs_ndvi'],z['spring_veg'],z['date']
            month = {'04':'Apr','05':'May','06':'Jun'}[date[4:6]]
            parts.append(f'<text class="gain" x="{x}" y="{y+28}" fill="{colors[outcome(gain)]}" font-size="18" font-weight="bold">{gain:+.5f}</text>')
            parts.append(f'<text x="{x}" y="{y+50}" fill="#546977" font-size="14">{int(date[6:])} {month}</text>')
            parts.append(f'<rect x="{x+107}" y="{y+29}" width="104" height="9" rx="2" fill="#dce5e5"/>')
            parts.append(f'<rect x="{x+107}" y="{y+29}" width="{104*green:.3f}" height="9" rx="2" fill="#558461"/>')
            parts.append(f'<text x="{x+262}" y="{y+39}" text-anchor="end" font-size="15">{green:.0%}</text>')
    parts.extend(['<path d="M17 170H1143M17 733H1143" stroke="#b2c3cf"/>',
                  '<text x="28" y="762" font-size="15">Fields show winter / spring counts. Small samples have fewer than 10 fields of one type. Each year uses the same centers across dates.</text>',
                  '<text x="28" y="786" font-size="15">The vegetation measure is a satellite classification. It does not give a field’s emergence date. Supplementary April images are excluded.</text>',
                  '<text x="28" y="812" font-size="14" fill="#486073">La Financière agricole du Québec, BDPPAD   ·   Contains modified Copernicus Sentinel data (2019–2026)   ·   Limn Atlas</text></svg>'])
    return '\n'.join(parts)+'\n'
