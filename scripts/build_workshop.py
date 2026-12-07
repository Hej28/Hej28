"""Build the portable preview and image-only GitHub profile from the same artwork."""
import base64
import json
import os
from datetime import date
from hashlib import sha256
import re
from textwrap import wrap
from html import escape
from pathlib import Path
from workshop.art import THEMES, ENAMEL, GLYPHS, hero, color, group, label, line, path, pixels, rect

from workshop.projects import ART_RULES, MOTION, TITLES, display_project, terminal_scene
from workshop.project_activity import latest_projects
from workshop.calendar_game import game, window_start

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'scripts/workshop'
OUT = ROOT / 'assets/workshop'
ICON = {
    'mark':(28,28,rect(0,0,28,28,'panel')+path('M3 6h5v3h2v2h7V9h2V6h5v15h-3v3H6v-3H3z','typeAccent')+rect(7,14,3,3,'surface')+rect(18,14,3,3,'surface')+rect(12,18,3,2,'surface')),
    'hand':(18,18,line('M6 10V3h3v6-4h3v5-3h3v4h2v4l-3 2H8l-5-6 2-2 2 2','muted',1.4)),
    'folder':(26,20,path('M1 3h8l2 3h13v11H1z','cSide')+path('M1 8h24l-2 10H0z','c')+rect(3,9,17,1,'shine')),
    'arrow':(12,12,line('M2 10l8-8M4 2h6v6','ink',2)),
}

def svg(w,h,body,title='',attrs=''):
    title_tag=f'<title>{escape(title)}</title>' if title else ''
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" {attrs}>{title_tag}{body}</svg>'

def icon(key):
    return svg(*ICON[key],attrs='aria-hidden="true"')

def palette(theme):
    colors={**THEMES[theme], **ENAMEL}
    colors['typeAccent']='#416b61' if theme=='light' else colors['a']
    colors['focus']='#36628c' if theme=='light' else colors['c']
    accents={
        'dark': ('#bdacff','#6fe4f0','#ff9ed0','#ffda8c','#8ef0bb','#ffb28c'),
        'light': ('#745399','#176b79','#a13969','#855712','#2b7159','#a14732'),
    }
    colors.update(zip(('violet','aqua','pink','gold','mintText','peach'),accents[theme]))
    return colors

def themed_svg(w,h,body,title,theme):
    # Literal fills work in SVG renderers that do not resolve CSS custom properties.
    colors=palette(theme)
    for token,value in colors.items():
        body=body.replace(f'var(--{token})',value)
    body=re.sub(r' role="button" tabindex="0" aria-label="[^"]*"', '',body)
    return svg(w,h,body,title,attrs=f'width="{w}" height="{h}" role="img"')

def write_art(name,w,h,body,title,theme):
    (OUT/name).write_text(themed_svg(w,h,body,title,theme))

ACCENTS=('violet','aqua','gold','mintText','pink','peach')

def display_type(title,x,y,size,c='ink'):
    glyphs = title.replace('’', "'")
    if all(ch in GLYPHS for ch in glyphs.upper()):
        return pixels(glyphs,x,y,size,c)
    return label(title,x,y+size*7,size*8,c,'font-weight="650"')

def project_strip(projects,mobile):
    n=len(projects)
    w,h=(620,380) if mobile else (1120,367)
    split=239 if mobile else 420
    outer=rect(0,0,w,h,'page')+pixels('PROJECTS',15,11,3,'gold')
    outer+=rect(0,49,w,h-49,'surface')+rect(split,49,1,h-49,'line')
    if not n: return w,h,outer
    # Negative phase offsets keep the highlighted name and animated artwork in lockstep.
    css=MOTION+f'@keyframes select-project{{0%{{opacity:1}}{100/n:.6f}%,100%{{opacity:0}}}}'
    css+='.phase{opacity:0}.phase0{opacity:1}'
    if n>1:
        for i in range(n):
            css+=f'.phase{i}{{animation:select-project {4*n}s steps(1,end) {-4*((n-i)%n)}s infinite}}'
        css+='@media(prefers-reduced-motion:reduce){.phase{animation:none;opacity:0}.phase0{opacity:1}}'
    layers=''
    directory_pages=['' for _ in range(0,n,6)]
    for i,p in enumerate(projects):
        y=65+(i%6)*46; shade=ACCENTS[i%len(ACCENTS)]
        active=rect(9,y,split-18,39,'panel')+rect(9,y,4,39,shade)
        outer+=group(active,attrs=f'class="phase phase{i}"')
        row_art=pixels(f'{i+1:02}',22,y+14,1.65,shade)
        title=p['title']
        lines=wrap(title,width=17 if mobile else 27,max_lines=2,placeholder='…')
        for row,words in enumerate(lines):
            scale=min(2.55,(split-71)/max(1,len(words)*6))
            top=y+12 if len(lines)==1 else y+3+row*17
            row_art+=display_type(words,57,top,scale,shade)
        directory_pages[i//6]+=row_art
        sx=split+6;sw=w-sx-7
        art=svg(400,207,p['art'](),attrs=f'x="{sx}" y="55" width="{sw}" height="{202 if mobile else 225}" preserveAspectRatio="xMidYMid meet"')
        ty=272 if mobile else 290
        if len(title)>46: title=title[:45]+'…'
        title_width=min(3.2,(sw-25)/max(1,len(title)*6))
        art+=display_type(title,sx+12,ty,title_width,shade)
        description=wrap(p['description'],width=41 if mobile else 68,max_lines=2,placeholder='…')
        for j,words in enumerate(description):
            art+=label(words,sx+12,ty+47+j*19,16,'muted')
        layers+=group(art,attrs=f'class="phase phase{i}"')
    for i,rows in enumerate(directory_pages):
        if len(directory_pages)==1:
            outer+=rows
            continue
        start=i*6
        visible=min(6,n-start)*100/n
        css+=f'@keyframes directory{i}{{0%{{opacity:1}}{visible:.6f}%,100%{{opacity:0}}}}'
        css+=f'.directory{i}{{opacity:{int(i==0)};animation:directory{i} {4*n}s steps(1,end) {-4*((n-start)%n)}s infinite}}'
        css+=f'@media(prefers-reduced-motion:reduce){{.directory{i}{{animation:none}}}}'
        outer+=group(rows,attrs=f'class="directory{i}"')
    return w,h,'<style>'+css+'</style>'+outer+layers

def get_cards(data):
    week=[(r['name'],r['time']) for r in data['weekly']]
    if not week:
        message={'empty':'No activity this week','updating':'Updating','unavailable':'No data'}.get(data['weekly_state'],'No data')
        week=[(message,'')]
    stats=[*data['stats'],['Rank',data['rank']]]
    langs=[(r['name'],f"{r['pct']:.1f}%") for r in data['languages']]
    return [('This week',week),('GitHub Stats',stats),('Top Languages',langs)]

def graph(data,w,h):
    series=data['activity']
    drawing=''.join(line(f'M0 {y}h{w}','line',.7) for y in (h*.2,h*.6,h))
    if not series: return drawing
    step=w/len(series)
    for i,value in enumerate(series):
        bar=max(2,round(value*h))
        drawing+=rect(round(i*step+step*.13,2),h-bar,round(step*.74,2),bar,('mintText' if value<.34 else 'aqua' if value<.67 else 'violet') if value else 'line')
    return drawing

TOOLS=['Swift / Python','JavaScript / Java / C++','GDScript / Godot','VS Code / Git','macOS / PC']

def metrics_art(data,mobile):
    w=620 if mobile else 1120
    gap=12
    cw=(w-gap)/2
    ch=250
    h=ch*2+178
    body=rect(0,0,w,h,'page')
    cards=get_cards(data)+[('Languages & Tools',[(term,'') for term in TOOLS])]
    for i,(name,rows) in enumerate(cards):
        tone=('aqua','violet','pink','gold')[i]
        card=rect(0,0,cw,ch-10,'surface')+rect(0,0,cw,2,tone)+pixels(name,16,18,2.3 if mobile else 2.7,tone)
        for j,(key,value) in enumerate(rows):
            y=69+j*29
            card+=rect(17,y-9,5,5,ACCENTS[j%6])+label(key,32,y,17 if mobile else 19,ACCENTS[j%6] if i==3 else 'muted')
            card+=label(value,cw-15,y,17 if mobile else 19,'ink','text-anchor="end"')
        body+=group(card,f'translate({(i%2)*(cw+gap)} {(i//2)*ch})')
    y=ch*2
    body+=rect(0,y,w,178,'surface')+rect(0,y,w,2,'mintText')+pixels('Activity',18,y+17,2.6,'mintText')
    body+=group(graph(data,w-48,79),f'translate(24 {y+53})')+label(data['first'][5:],24,h-13,17,'muted')+label(data['last'][5:],w-24,h-13,17,'muted','text-anchor="end"')
    return w,h,body

def html_metrics(data):
    markup=''
    cards=get_cards(data)+[('Languages &amp; Tools',[(t,'') for t in TOOLS])]
    for i,(title,rows) in enumerate(cards):
        items=''.join(f'<li><span>{escape(k)}</span><b>{escape(str(v))}</b></li>' for k,v in rows)
        markup+=f'<article class="metric" style="--accent:var(--{("aqua","violet","pink","gold")[i]})"><h2>{title}</h2><ul>{items}</ul></article>'
    chart=svg(1000,80,graph(data,1000,80),attrs='preserveAspectRatio="none" role="img" aria-label="Daily GitHub contributions"')
    return markup+f'<article class="metric activity" style="--accent:var(--mintText)"><h2>Activity</h2>{chart}<div class="axis"><span>{data["first"][5:]}</span><span>{data["last"][5:]}</span></div></article>'

def calendar_revision(board):
    end=board['to']
    begin=max(board['from'],window_start(date.fromisoformat(end)).isoformat())
    rendered={'from':begin,'to':end,'days':{d:n for d,n in board['days'].items() if begin<=d<=end and n>0}}
    return sha256(json.dumps(rendered,sort_keys=True).encode()).hexdigest()[:20]

def live_payload(data,projects,games=None,states=None):
    if games is None:
        games=[svg(*game(data['calendar'],small),attrs='role="img" aria-label="Pac-Man contribution calendar"')
               for small in (False,True)]
    return dict(version=1,observed=data.get('observed',{}),projects=projects,cards=get_cards(data),
                activity={'values':data['activity'],'first':data['first'],'last':data['last']},
                calendarRevision=calendar_revision(data['calendar']),games=games,
                states=states or dict(account='published',calendar='published',projects='published',
                                      weekly=data.get('weekly_source','unavailable' if data['weekly_state']=='unavailable' else 'published')))

def update_readme(projects):
    links=' · '.join('[{}]({})'.format(p['title'].replace(']', '\\]'),p['url']) for p in projects)
    marker='<!-- projects:start -->'
    readme=ROOT/'README.md'
    before,after=readme.read_text().split(marker,1)
    _,tail=after.split('<!-- projects:end -->',1)
    text=before+marker+'\n'+links+'\n<!-- projects:end -->'+tail
    base=live_base()
    image_base=base+'/images/' if base else 'assets/workshop/'
    text=re.sub(r'((?:src|srcset)=")(?:https://[^"]+/images/|assets/workshop/)((?:projects|metrics|pacman)(?:-mobile)?(?:-dark)?\.svg")',
                lambda m:m[1]+image_base+m[2],text)
    readme.write_text(text)

def live_base():
    base=os.getenv('WORKSHOP_LIVE_URL','').rstrip('/')
    if base and not re.fullmatch(r'https://[a-zA-Z0-9.:-]+(?:/[a-zA-Z0-9._~-]+)*',base):
        raise ValueError('WORKSHOP_LIVE_URL must be an HTTPS service URL')
    return base


def build():
    data=json.loads((OUT/'metrics.json').read_text())
    catalog=latest_projects(json.loads((OUT/'projects.json').read_text()))
    projects=[display_project(repo) for repo in catalog]
    heroes=[]; games=[]
    for mobile in (False,True):
        suffix='-mobile' if mobile else ''
        artwork=hero(mobile)
        board=game(data['calendar'],mobile)
        heroes.append(svg(*artwork,attrs='role="group" aria-label="Draggable H, E and J keychains"'))
        games.append(svg(*board,attrs='role="img" aria-label="Pac-Man eats pellets on days with GitHub contributions"'))
        assets=[
            ('hero',artwork,"Hej's Workshop — HEJ / Saelin"),
            ('projects',project_strip(projects,mobile),'Projects — '+', '.join(p['title'] for p in projects)),
            ('metrics',metrics_art(data,mobile),'Weekly coding time, GitHub stats, languages, tools and activity'),
            ('pacman',board,'Pac-Man contribution calendar'),
        ]
        for name,art,title in assets:
            for mode in ('light','dark'):
                variant='-dark' if mode=='dark' else ''
                write_art(name+suffix+variant+'.svg',*art,title,mode)
    bundle=live_payload(data,catalog,games)
    (OUT/'live.json').write_text(json.dumps(bundle,ensure_ascii=False,separators=(',',':'))+'\n')
    directory='';slides=''
    for i,p in enumerate(projects):
        tone=ACCENTS[i%len(ACCENTS)]
        directory+=f'<button class="entry" data-slug="{escape(p["slug"],quote=True)}" data-edited="{escape(p["edited"],quote=True)}" style="--accent:var(--{tone})" aria-pressed="{str(i==0).lower()}"><span>{i+1:02}</span><strong>{escape(p["title"])}</strong></button>'
        scene=svg(400,207,p['art'](),attrs='aria-hidden="true" preserveAspectRatio="xMidYMid meet"')
        hidden=' hidden' if i else ''
        slides+=f'<article class="slide" style="--accent:var(--{tone})"{hidden}><div class="scene">{scene}</div><div class="caption"><div><h3>{escape(p["title"])}</h3><p>{escape(p["description"])}</p></div><a class="repo" href="{escape(p["url"],quote=True)}" aria-label="Open {escape(p["title"],quote=True)} on GitHub">GitHub {icon("arrow")}</a></div></article>'
    templates = []
    for slug, (title, description, scene_fn) in TITLES.items():
        if any(p['slug'] == slug for p in projects):
            continue
        image = svg(400,207,scene_fn(),attrs='aria-hidden="true"')
        templates.append(f'<template data-project="{escape(slug)}" data-title="{escape(title)}" data-description="{escape(description)}">{image}</template>')
    update_readme(projects)
    def variables(mode):
        values=palette(mode)
        values['frame-border']='2px solid var(--ink)' if mode=='light' else '1px solid var(--line)'
        values['stage-border']='2px dashed var(--line)' if mode=='light' else '1px solid var(--line)'
        return f'color-scheme:{mode};'+''.join(f'--{key}:{value};' for key,value in values.items())

    # The media query also paints the right appearance before the interactive controls load.
    light=variables('light')
    dark=variables('dark')
    palettes=(f':root{{{light}}}\n:root[data-theme="dark"]{{{dark}}}\n'
              f'@media(prefers-color-scheme:dark){{:root:not([data-theme]){{{dark}}}}}')
    font=base64.b64encode((OUT/'type/Silkscreen-Regular.ttf').read_bytes()).decode()
    css=MOTION+(SRC/'preview.css').read_text().replace('{{FONT}}',font).replace('{{PALETTES}}',palettes)
    values=dict(CSS=css,LIVE_BASE=escape(live_base()),CALENDAR_REVISION=bundle['calendarRevision'],LICENSE=(OUT/'type/OFL.txt').read_text(),JS=(SRC/'preview.js').read_text()+'\n'+(SRC/'live.js').read_text(),ART_RULES=json.dumps(ART_RULES),HERO_W=heroes[0],HERO_M=heroes[1],PAC_W=games[0],PAC_M=games[1],DIRECTORY=directory,ART_TEMPLATES=''.join(templates),GENERIC_SCENE=svg(400,207,terminal_scene(),attrs='aria-hidden="true"'),COUNT=str(len(projects)).zfill(2),
                SLIDES=slides,METRICS=html_metrics(data),**{key.upper():icon(key) for key in ICON})
    html=(SRC/'preview.html').read_text()
    for key,val in values.items(): html=html.replace('{{'+key+'}}',val)
    (ROOT/'index.html').write_text(html)

if __name__=='__main__':
    build()
