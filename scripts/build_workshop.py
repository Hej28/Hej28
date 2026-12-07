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

def display_type(title,x,y,size,c='ink'):
    glyphs = title.replace('’', "'")
    if all(ch in GLYPHS for ch in glyphs.upper()):
        return pixels(glyphs,x,y,size,c)
    return label(title,x,y+size*7,size*8,c,'font-weight="650"')

def project_strip(projects,mobile):
    project=projects[0] if projects else None
    w=620 if mobile else 1120
    frame_y=44
    body=pixels('LATEST PROJECT',16,11,2.8,'gold')
    if not project:
        return w,112,body+label('No recorded projects yet.',20,88,19,'muted')
    has_art=project['art'] is not None
    text_width=532 if has_art and not mobile else w-60
    lines=wrap(project['title'],width=int(text_width/(6*3.4)),max_lines=3,placeholder='…')
    words=wrap(project['description'],width=int(text_width/(10.5 if mobile else 10)),max_lines=3,placeholder='…')
    text_height=len(lines)*35+len(words)*26+10
    frame_height=max(198,text_height+42) if has_art and not mobile else text_height+42
    if has_art and mobile: frame_height+=226
    h=frame_y+frame_height+3
    body+=rect(0,frame_y,w,frame_height,'surface')+rect(0,frame_y,w,2,'line')
    y=frame_y+(frame_height-text_height)/2 if not mobile else frame_y+20
    for title_line in lines:
        body+=display_type(title_line,23,y,3.4,'violet')
        y+=35
    for desc_line in words:
        body+=label(desc_line,24,y+16,20 if mobile else 19,'muted')
        y+=26
    if has_art:
        x,top,sw,sh=(10,h-230,w-20,218) if mobile else (w//2+8,frame_y+10,w//2-18,frame_height-20)
        body+=rect(x,top,sw,sh,'panel')+svg(400,207,project['art'](),attrs=f'x="{x}" y="{top}" width="{sw}" height="{sh}" preserveAspectRatio="xMidYMid meet"')
    return w,h,'<style>'+MOTION+'</style>'+body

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
                states=states or dict(account=data.get('account_source','published'),calendar=data.get('calendar_source','published'),
                                      projects=data.get('projects_source','published'),
                                      weekly=data.get('weekly_source','unavailable' if data['weekly_state']=='unavailable' else 'published')))

def update_readme(projects):
    readme=ROOT/'README.md'
    before,rest=readme.read_text().split('<!-- latest-project:start -->',1)
    section,tail=rest.split('<!-- latest-project:end -->',1)
    picture=re.search(r'<picture>.*?</picture>',section,re.S).group()
    title='Latest project — '+projects[0]['title'] if projects else 'No recorded projects yet'
    picture=re.sub(r' alt="[^"]*"',lambda _:f' alt="{escape(title,quote=True)}"',picture)
    if projects:
        picture=f'<a href="{escape(projects[0]["url"],quote=True)}">\n{picture}\n</a>'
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
            ('projects',project_strip(projects,mobile),'Latest project — '+projects[0]['title'] if projects else 'Latest project'),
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
                FEATURED=card,ART_TEMPLATES=templates,METRICS=html_metrics(data),
                **{key.upper():icon(key) for key in ICON})
    html=(SRC/'preview.html').read_text()
    for key,val in values.items(): html=html.replace('{{'+key+'}}',val)
    (ROOT/'index.html').write_text(html)

if __name__=='__main__':
    build()
