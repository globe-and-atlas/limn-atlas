"""Tabulate the paired field AUCs, including unavailable sites."""
from wheat_score import outcome
from two_date import SINGLES


def render(fields, table, summary):
    lookup = {r['site']:r for r in table}
    h = 252 + len(fields)*43 + 118
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title desc" width="1330" height="{h}" viewBox="0 0 1330 {h}" fill="#173248" font-family="Arial,sans-serif" font-size="16">',
           '<title id="title">Two dates for ranking winter versus spring wheat in Québec</title>',
           '<desc id="desc">Scores for single-date NDVI, simplified CCTTI, SAVI and MSAVI2, then two-date mean NDVI and late NDVI multiplied by the early soil factor. Gaps subtract the best single-date score or the mean NDVI score from the proposed method.</desc>',
           '<rect width="100%" height="100%" fill="#fff"/>']

    def label(x,y,value,style='',anchor='middle'):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" {style}>{value}</text>')

    bold = 'font-weight="bold"'
    label(25,42,'Does the first image improve the second?',bold+' font-size="29"','start')
    label(25,74,'Winter versus spring wheat   /   Field-level AUC   /   Higher scores rank more winter fields above spring fields.','font-size="18"','start')
    label(25,104,'CCTTI uses the simplified formula. Blend applies the early soil multiplier to later NDVI. Mean averages NDVI across dates.','fill="#3a596d"','start')
    for x,txt in [(401,'Early image'),(719,'Later image'),(967,'Two dates'),(1178,'Blend minus')]:
        label(x,149,txt,bold+' font-size="18"')
    for start,end in [(250,553),(568,871),(886,1048),(1063,1297)]:
        svg.append(f'<path d="M{start} 160 H{end}" stroke="#829eac"/>')
    for x,txt in [(44,'Site'),(114,'Year'),(191,'W / S'),(927,'Mean'),(1007,'Blend'),(1126,'Best single'),(1237,'Mean')]:
        label(x,185,txt,bold+' font-size="15"')
    centers = [x+i*76 for x in (287,605) for i in range(4)]
    for x,k in zip(centers,('NDVI','CCTTI','SAVI','MSAVI2')*2,strict=True):
        label(x,185,k,'font-size="14" '+bold)
    svg.append('<rect x="16" y="199" width="1298" height="42" rx="4" fill="#173248"/>')
    white = 'font-weight="bold" fill="#fff"'
    label(26,226,f'Mean of {summary["n"]} sites',white,'start')
    if summary['n']:
        for x,k in zip(centers+[927,1007],(*SINGLES,'mean_ndvi','candidate'),strict=True):
            label(x,226,f'{summary["auc"][k]:.3f}',white)
        for x,k in [(1126,'best_single'),(1237,'mean_ndvi')]:
            label(x,226,f'{summary["comparisons"][k]["gain"]:+.4f}',white)

    colors = {'win':('#cfede2','#055844'),'tie':('#e7eef4','#354f66'),'loss':('#fae0ce','#833a1e')}
    for i,f in enumerate(fields):
        site = f['site']
        y = 252 + 43*i
        if i%2 == 0:
            svg.append(f'<rect x="16" y="{y}" width="1298" height="42" fill="#f5f8fa"/>')
        label(44,y+27,site,bold)
        label(114,y+27,f['year'])
        label(191,y+27,f'{f["winter"]} / {f["spring"]}' if f['early'] and f['late'] else '–')
        if site not in lookup:
            msg = {'missing early':'No qualifying early image','missing late':'No qualifying later image',
                   'missing early late':'No qualifying image in either window','too few fields':'Fewer than ten fields in one group'}
            label(254,y+27,msg[f['status']],'class="missing" fill="#546f83"','start')
            continue
        r = lookup[site]
        for x,k in zip(centers+[927,1007],(*SINGLES,'mean_ndvi','candidate'),strict=True):
            style = 'class="auc"'
            if k in SINGLES and r[k]==r['best_single']:
                style += ' font-weight="bold" text-decoration="underline"'
            if k=='candidate':
                style += ' font-weight="bold" fill="#174c82"'
            label(x,y+27,f'{r[k]:.3f}',style)
        for x,k in [(1126,'vs_best_single'),(1237,'vs_mean_ndvi')]:
            v = r[k]
            bg,fg = colors[outcome(v)]
            svg.append(f'<rect x="{x-51}" y="{y+2}" width="102" height="38" rx="3" fill="{bg}"/>')
            label(x,y+27,f'{v:+.4f}',f'class="gap" fill="{fg}" '+bold)
    y = h-118
    label(25,y+26,'W / S counts winter and spring fields. Underlines mark the best single-date result at each site. Gaps use unrounded scores.','','start')
    for x,k,t in [(25,'win','Gain above 0.01'),(255,'tie','Within ±0.01'),(462,'loss','Loss beyond 0.01')]:
        bg,fg = colors[k]
        svg.append(f'<rect x="{x}" y="{y+46}" width="20" height="16" fill="{bg}"/>')
        label(x+28,y+60,t,f'fill="{fg}"','start')
    label(25,y+94,'La Financière agricole du Québec, BDPPAD   ·   Contains modified Copernicus Sentinel data (2023–2026)   ·   Limn Atlas','font-size="15" fill="#476478"','start')
    svg.append('</svg>')
    return '\n'.join(svg)+'\n'
