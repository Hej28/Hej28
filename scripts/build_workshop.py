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

from workshop.projects import MOTION, TITLES, display_project
from workshop.project_activity import latest_projects
from workshop.calendar_game import game, window_start

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'scripts/workshop'
OUT = ROOT / 'assets/workshop'
ICON = {
    'mark':(28,28,rect(0,0,28,28,'panel')+path('M3 6h5v3h2v2h7V9h2V6h5v15h-3v3H6v-3H3z','typeAccent')+rect(7,14,3,3,'surface')+rect(18,14,3,3,'surface')+rect(12,18,3,2,'surface')),
    'folder':(26,20,path('M1 3h8l2 3h13v11H1z','cSide')+path('M1 8h24l-2 10H0z','c')+rect(3,9,17,1,'shine')),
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
    return svg(w,h,body,title,attrs=f'width="{w}" height="{h}" role="img"')

def write_art(name,w,h,body,title,theme):
    (OUT/name).write_text(themed_svg(w,h,body,title,theme))

ACCENTS=('violet','aqua','gold','mintText','pink','peach')
WEEK_GROUPS=('Languages','Editors','Activity types')

def display_type(title,x,y,size,c='ink'):
    glyphs = title.replace('’', "'")
    if all(ch in GLYPHS for ch in glyphs.upper()):
        return pixels(glyphs,x,y,size,c)
    return label(title,x,y+size*7,size*8,c,'font-weight="650"')

def project_strip(projects,mobile):
    count=len(projects)
    w,h=(420,435) if mobile else (1120,374)
    body=rect(0,0,w,39,'page')+pixels('RECENT PROJECTS',12,10,2.2 if mobile else 2.9,'gold')
    if not count:
        return w,100,body+label('No recorded projects yet.',16,75,17,'muted')
    body+=rect(0,39,w,h-39,'surface')+rect(0,39,w,2,'line')
    split=364
    if mobile:
        scene_x,scene_y,scene_w,scene_h=9,178,w-18,150
        body+=rect(9,168,w-18,1,'line')
    else:
        scene_x,scene_y,scene_w,scene_h=split+12,50,w-split-24,204
        body+=rect(split,39,1,h-39,'line')
    # A single clock inside the image advances its directory, counter and artwork together.
    # Each range has a static first frame for image viewers with reduced motion.
    rules=[MOTION]
    def phase(name,first,length):
        visible=int(first==0)
        rules.append(f'.{name}{{opacity:{visible}}}')
        if length<count:
            duration=count*4
            offset=-4*((count-first)%count)
            rules.append(f'@keyframes show-{name}{{0%{{opacity:1}}{100*length/count:.8f}%,100%{{opacity:0}}}}')
            rules.append(f'@media(prefers-reduced-motion:no-preference){{.{name}{{animation:show-{name} {duration}s steps(1,end) {offset}s infinite}}}}')
    for first in range(0,count,6):
        page_name=f'index-{first//6}'
        batch=projects[first:first+6]
        phase(page_name,first,len(batch))
        entries=''
        for slot,p in enumerate(batch):
            i=first+slot
            tone=ACCENTS[i%len(ACCENTS)]
            x,y=(7+slot%2*204,45+slot//2*40) if mobile else (9,48+slot*52)
            width,row_h=(200,37) if mobile else (split-19,46)
            frame=f'project-{i}'
            phase(frame,i,1)
            highlight=rect(x,y,width,row_h,'panel')+rect(x,y,3,row_h,tone)
            entries+=group(highlight,attrs=f'class="{frame}"')
            entries+=pixels(f'{i+1:02}',x+8,y+row_h/2-5,1.35 if mobile else 1.7,tone)
            font=1.65 if mobile else 2.25
            tx=x+(32 if mobile else 46)
            room=x+width-tx-6
            lines=wrap(p['title'],width=int(room/(6*font)))
            if len(lines)>2:
                font*=.88
                lines=wrap(p['title'],width=int(room/(6*font)),max_lines=2,placeholder='…')
            for j,words in enumerate(lines):
                top=y+row_h/2-3.5*font+(j-(len(lines)-1)/2)*(font*7+4)
                entries+=display_type(words,tx,top,font,tone)
            digits=f'{i+1:02} / {count:02}'
            slide=pixels(digits,w-12-len(digits)*6*1.7,13,1.7,'muted')
            if p['art']:
                slide+=rect(scene_x,scene_y,scene_w,scene_h,'panel')
                slide+=svg(400,207,p['art'](),attrs=f'x="{scene_x}" y="{scene_y}" width="{scene_w}" height="{scene_h}" preserveAspectRatio="xMidYMid meet"')
            ty=scene_y+scene_h+12 if p['art'] else scene_y+scene_h/2
            font=2.15 if mobile else 3
            titles=wrap(p['title'],width=int((scene_w-14)/(6*font)),max_lines=2,placeholder='…')
            for words in titles:
                slide+=display_type(words,scene_x+5,ty,font,tone)
                ty+=font*7+5
            for words in wrap(p['description'],width=48 if mobile else 72,max_lines=2,placeholder='…'):
                ty+=18 if mobile else 22
                slide+=label(words,scene_x+5,ty,14 if mobile else 18,'muted')
            body+=group(slide,attrs=f'class="{frame}" data-project="{escape(p["slug"],quote=True)}"')
        body+=group(entries,attrs=f'class="{page_name}"')
    return w,h,'<style>'+''.join(rules)+'</style>'+body

def get_cards(data):
    week=[(r['name'],r['time']) for r in data['weekly']]
    details=data.get('weekly_details',{})
    if details and (week or data['weekly_state']=='ready'):
        summary=[]
        if 'total' in details: summary.append(('Tracked time',details['total']))
        if 'project_count' in details: summary.append(('Tracked projects',str(details['project_count'])))
        week=summary+([('Languages','')]+week if week else [])
        for key,heading in [('editors','Editors'),('categories','Activity types')]:
            if details.get(key):
                week.append((heading,''))
                week.extend((r['name'],r['text']) for r in details[key])
    elif not week:
        message={'empty':'No activity this week','updating':'Updating','unavailable':'No data'}.get(data['weekly_state'],'No data')
        week=[(message,'')]
    stats=[*data['stats'],['Rank',data['rank']]]
    langs=[(r['name'],f"{r['pct']:.1f}%" if r['pct']>=.1 else '<0.1%') for r in data['languages']]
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
    cards=get_cards(data)+[('Languages & Tools',[(term,'') for term in TOOLS])]
    step=27 if mobile else 29
    heights=[max(244,78+step*max(len(rows) for _,rows in cards[i:i+2])) for i in (0,2)]
    h=sum(heights)+178
    body=rect(0,0,w,h,'page')
    for i,(name,rows) in enumerate(cards):
        tone=('aqua','violet','pink','gold')[i]
        ch=heights[i//2]
        card=rect(0,0,cw,ch-10,'surface')+rect(0,0,cw,2,tone)+pixels(name,16,18,2.3 if mobile else 2.7,tone)
        for j,(key,value) in enumerate(rows):
            y=65+j*step
            if i==0 and not value and key in WEEK_GROUPS:
                card+=pixels(key,17,y-11,1.45,'aqua')
                continue
            room=cw-58-len(str(value))*(9 if mobile else 10)
            size=min(17 if mobile else 19,room/max(1,len(str(key))*.62))
            card+=rect(17,y-9,5,5,ACCENTS[j%6])+label(key,32,y,size,ACCENTS[j%6] if i==3 else 'muted')
            card+=label(value,cw-15,y,17 if mobile else 19,'ink','text-anchor="end"')
        body+=group(card,f'translate({(i%2)*(cw+gap)} {heights[0] if i>=2 else 0})')
    y=sum(heights)
    body+=rect(0,y,w,178,'surface')+rect(0,y,w,2,'mintText')+pixels('Activity',18,y+17,2.6,'mintText')
    body+=group(graph(data,w-48,79),f'translate(24 {y+53})')+label(data['first'][5:],24,h-13,17,'muted')+label(data['last'][5:],w-24,h-13,17,'muted','text-anchor="end"')
    return w,h,body

def html_metrics(data):
    markup=''
    cards=get_cards(data)+[('Languages &amp; Tools',[(t,'') for t in TOOLS])]
    for i,(title,rows) in enumerate(cards):
        items=''.join(f'<li class="week-group">{escape(k)}</li>' if i==0 and not v and k in WEEK_GROUPS else
                      f'<li><span>{escape(k)}</span><b>{escape(str(v))}</b></li>' for k,v in rows)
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
                states=states or dict(account=data.get('account_source','published'),calendar=data.get('calendar_source','published'),
                                      projects=data.get('projects_source','published'),
                                      weekly=data.get('weekly_source','unavailable' if data['weekly_state']=='unavailable' else 'published')))

def update_readme(projects):
    readme=ROOT/'README.md'
    before,rest=readme.read_text().split('<!-- latest-project:start -->',1)
    section,tail=rest.split('<!-- latest-project:end -->',1)
    picture=re.search(r'<picture>.*?</picture>',section,re.S).group()
    title=('Recent projects by last edit — '+', '.join(p['title'] for p in projects)
           if projects else 'No recorded projects yet')
    picture=re.sub(r' alt="[^"]*"',lambda _:f' alt="{escape(title,quote=True)}"',picture)
    if projects:
        links='\n'.join(f'<li><a href="{escape(p["url"],quote=True)}">{escape(p["title"])}</a></li>' for p in projects)
        picture+=f'\n\n<details>\n<summary>Open a repository ({len(projects)})</summary>\n<ol>\n{links}\n</ol>\n</details>'
    text=before+'<!-- latest-project:start -->\n'+picture+'\n<!-- latest-project:end -->'+tail
    base=live_base()
    def image_url(match):
        attr,name=match.groups()
        if base and not name.startswith('hero'):
            return f'{attr}{base}/images/{name}"'
        version=sha256((OUT/name).read_bytes()).hexdigest()[:12]
        return f'{attr}assets/workshop/{name}?v={version}"'
    pattern=r'((?:src|srcset)=")(?:https://[^"]+/images/|assets/workshop/)((?:hero|projects|metrics|pacman)(?:-mobile)?(?:-dark)?\.svg)(?:\?v=[a-f0-9]+)?"'
    readme.write_text(re.sub(pattern,image_url,text))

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
        heroes.append(svg(*artwork,attrs='role="img" aria-label="Three gently swaying H, E and J keychains"'))
        games.append(svg(*board,attrs='role="img" aria-label="Pac-Man eats pellets on days with GitHub contributions"'))
        assets=[
            ('hero',artwork,"Hej's Workshop — HEJ / Saelin"),
            ('projects',project_strip(projects,mobile),'Recent projects by last edit'),
            ('metrics',metrics_art(data,mobile),'Weekly coding time, GitHub stats, languages, tools and activity'),
            ('pacman',board,'Pac-Man contribution calendar'),
        ]
        for name,art,title in assets:
            for mode in ('light','dark'):
                variant='-dark' if mode=='dark' else ''
                write_art(name+suffix+variant+'.svg',*art,title,mode)
    bundle=live_payload(data,catalog,games)
    (OUT/'live.json').write_text(json.dumps(bundle,ensure_ascii=False,separators=(',',':'))+'\n')
    featured=projects[0] if projects else None
    def scene_markup(art):
        return svg(400,207,art(),attrs='aria-hidden="true" preserveAspectRatio="xMidYMid meet"') if art else ''
    def project_content(title,description,art):
        scene=f'<div class="scene">{scene_markup(art)}</div>' if art else ''
        return f'<div class="caption"><h3>{escape(title)}</h3><p>{escape(description)}</p></div>'+scene
    if featured:
        content=project_content(featured['title'],featured['description'],featured['art'])
        card=f'<a class="latest-project" href="{escape(featured["url"],quote=True)}" data-slug="{escape(featured["slug"],quote=True)}" data-edited="{escape(featured["edited"],quote=True)}">{content}</a>'
    else:
        card='<p class="latest-project">No recorded projects yet.</p>'
    entries=[]
    for i,p in enumerate(projects):
        name=escape(p['url'].removeprefix('https://github.com/'),quote=True)
        edited=escape(p['edited'],quote=True)
        tone=ACCENTS[i%len(ACCENTS)]
        entries.append(f'<button type="button" class="project-entry" data-name="{name}" data-edited="{edited}" '
                       f'aria-pressed="{str(i==0).lower()}" style="--accent:var(--{tone})">'
                       f'<span>{i+1:02}</span><strong>{escape(p["title"])}</strong></button>')
    templates=''.join(f'<template data-project="{escape(slug,quote=True)}">{project_content(title,desc,art)}</template>'
                      for slug,(title,desc,art) in TITLES.items())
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
    values=dict(CSS=css,LIVE_BASE=escape(live_base()),CALENDAR_REVISION=bundle['calendarRevision'],
                LICENSE=(OUT/'type/OFL.txt').read_text(),JS=(SRC/'preview.js').read_text()+'\n'+(SRC/'live.js').read_text(),
                HERO_W=heroes[0],HERO_M=heroes[1],PAC_W=games[0],PAC_M=games[1],
                FEATURED=card,DIRECTORY=''.join(entries),POSITION=f'{1 if projects else 0:02} / {len(projects):02}',
                ART_TEMPLATES=templates,METRICS=html_metrics(data),
                **{key.upper():icon(key) for key in ICON})
    html=(SRC/'preview.html').read_text()
    for key,val in values.items(): html=html.replace('{{'+key+'}}',val)
    (ROOT/'index.html').write_text(html)

if __name__=='__main__':
    build()
