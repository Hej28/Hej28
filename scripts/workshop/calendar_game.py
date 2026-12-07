"""An image-only Pac-Man that follows the occupied dates of the public contribution calendar."""
from collections import Counter, deque
from calendar import monthrange
from datetime import date, timedelta
from math import ceil, log1p
from .art import color, group, label, path, pixels, rect

TONES=('violet','pink','gold','aqua','mintText','peach')

MONTHS=('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec')

def quantity(count, noun):
    return f'{count} {noun}' if count==1 else f'{count} {noun}s'


def window_start(end):
    """Six calendar months ending on the given date, including the entire last day."""
    stop=end+timedelta(days=1)
    year,month0=divmod(stop.year*12+stop.month-1-6,12)
    return date(year,month0+1,min(stop.day,monthrange(year,month0+1)[1]))


def game(calendar,mobile=False):
    end=date.fromisoformat(calendar['to'])
    begin=max(date.fromisoformat(calendar['from']),window_start(end))
    active={date.fromisoformat(day):n for day,n in calendar['days'].items() if n>0 and begin<=date.fromisoformat(day)<=end}
    first=begin-timedelta(days=(begin.weekday()+1)%7)
    weeks=(end-first).days//7+1
    w=400 if mobile else 852
    summary_x=20
    divider_x=184
    y0=84 if mobile else 32
    # The weekday gutter belongs to the grid. Leave room for a full weekday on its left.
    left=43 if mobile else divider_x+62
    step=min(23 if mobile else 23.5, (w-left-14)/weeks)
    # Each week occupies one column, with Sunday on the top row.
    x0=left+(w-left-14-weeks*step)/2
    tile=round(step-3,2)
    month_y=y0+6*step+tile/2+18
    h=ceil(month_y+40) if mobile else 238
    def cell(day):
        delta=(day-first).days
        return delta//7,delta%7
    def position(cell_xy):
        x,y=cell_xy
        return x0+(x+.5)*step,y0+y*step
    target={cell(day): (day,num) for day,num in active.items()}
    body=rect(0,0,w,h,'surface')+rect(0,0,w,2,'violet')
    body+=group(pixels('PAC-MAN',summary_x,15 if mobile else 24,2.4 if mobile else 2.8,'gold'),attrs='class="pm-title"')
    total=sum(active.values())
    if mobile:
        body+=label(f'{quantity(total,"contribution")} · {quantity(len(active),"active day")}',summary_x,55,14,'muted','class="pm-summary"')
    else:
        size=min(5.8,(divider_x-summary_x-20)/(6*len(str(total))))
        stats=group(pixels(str(total),summary_x,73,size,'ink'),attrs='class="pm-total"')
        stats+=label('contribution' if total==1 else 'contributions',summary_x,142,16,'muted','class="pm-unit"')
        stats+=label(quantity(len(active),'active day'),summary_x,180,16,'muted','class="pm-active"')
        body+=group(stats,attrs='class="pm-summary"')+rect(divider_x,24,1,h-48,'line','class="pm-divider"')
    valid=set()
    squares=[]
    label_first_month=monthrange(begin.year,begin.month)[1]-begin.day>=11
    for offset in range((end-begin).days+1):
        day=begin+timedelta(days=offset)
        coord=cell(day)
        valid.add(coord)
        x,y=position(coord)
        left_edge=round(x-tile/2,2)
        squares.append(rect(left_edge,round(y-tile/2,2),tile,tile,'none',f'rx="2" data-day="{day}"'))
        if day.day==1 or (day==begin and label_first_month):
            body+=label(MONTHS[day.month-1],left_edge,round(month_y,2),13,'muted')
    body+=group(''.join(squares),attrs=f'class="calendar-grid" stroke="{color("grid")}" aria-hidden="true"')
    for row,word in ((1,'Mon'),(3,'Wed'),(5,'Fri')):
        body+=label(word,x0-10,position((0,row))[1]+4,12,'muted','text-anchor="end" class="pm-weekday"')
    stamp=f'{begin:%Y.%m.%d} — {end:%Y.%m.%d}'
    body+=label(stamp,w/2 if mobile else x0+weeks*step/2,h-14,14,'ink','text-anchor="middle"')
    if not target: return w,h,body
    routes=plan_routes(valid,set(target))
    artwork=animate_game(routes,target,position,tile,mobile)
    return w,h,body+artwork


def plan_routes(valid, pellets):
    """Balance active days across separate, contiguous ranges of week columns."""
    runners=min(4,(len(pellets)+7)//8)
    weights=Counter(x for x,_ in pellets)
    columns=sorted(weights)
    routes=[]
    for slots in range(runners,0,-1):
        # Reserve at least one occupied column for each remaining runner.
        ideal=sum(weights[c] for c in columns)/slots
        weight=0
        candidates=[]
        for i,c in enumerate(columns[:len(columns)-slots+1]):
            weight+=weights[c]
            candidates.append((abs(weight-ideal),i+1))
        split=min(candidates)[1]
        first,last=columns[0],columns[split-1]
        region={p for p in valid if first<=p[0]<=last}
        food=pellets & region
        routes.append(visit_dots(region,food))
        columns=columns[split:]
    return routes


def visit_dots(valid,pellets):
    # Visit the nearest remaining dot via adjacent calendar cells. Record dots reached in transit, too.
    def neighbors(c):
        x,y=c
        return [(nx,ny) for nx,ny in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)) if (nx,ny) in valid]
    first_dot=min(pellets)
    start=next((c for c in neighbors(first_dot) if c not in pellets),first_dot)
    route=[start]
    arrivals={start:0} if start in pellets else {}
    remaining=pellets-arrivals.keys()
    while remaining:
        queue=deque([route[-1]])
        parent={route[-1]:None}
        while queue:
            found=queue.popleft()
            if found in remaining: break
            for nxt in neighbors(found):
                if nxt not in parent:
                    queue.append(nxt)
                    parent[nxt]=found
        steps=[]
        cursor=found
        while parent[cursor] is not None:
            steps.append(cursor)
            cursor=parent[cursor]
        route.extend(reversed(steps))
        arrivals[found]=len(route)-1
        remaining.remove(found)
    return route,arrivals


def animate_game(routes,target,position,tile,mobile):
    prefix='pm-small-' if mobile else 'pm-wide-'
    beats=max(len(route) for route,_ in routes)+4
    duration=max(5,beats*.34)
    def pct(t):
        return f'{100*t/beats:.4f}%'
    peak=max(n for _,n in target.values())
    css=[]; dots=[]; players=[]
    player_colors=('#ffd361','#ffa568','#ffe692','#ffbd63')
    jaw=prefix+'jaw'
    css.append(f'@keyframes {jaw}{{0%,100%{{opacity:0}}50%{{opacity:1}}}}.{jaw}{{animation:{jaw} .26s steps(1,end) infinite}}')
    for runner,(route,arrivals) in enumerate(routes):
        ns=f'{prefix}{runner}-'
        for cell,step in sorted(arrivals.items()):
            day,count=target[cell]
            x,y=position(cell)
            r=(tile*.34)*(.44+.56*log1p(count)/log1p(peak))
            tone=TONES[(day.toordinal()+cell[0])%len(TONES)]
            dot=prefix+'dot-'+day.isoformat()
            css.append(f'@keyframes {dot}{{0%{{visibility:visible}}{pct(step)},100%{{visibility:hidden}}}}.{dot}{{animation:{dot} {duration:.2f}s steps(1,end) infinite}}')
            dots.append(f'<g class="{prefix}pellet {dot}" data-date="{day}" data-count="{count}" data-owner="{runner}"><title>{day} · {quantity(count,"contribution")}</title><circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" stroke="#202435" stroke-width=".8" fill="{color(tone)}"/>'+rect(round(x-r*.47,2),round(y-r*.55,2),min(2,r*.6),min(2,r*.6),'shine')+'</g>')
        translations=[]; turns=[]
        for step,cell in enumerate(route):
            x,y=position(cell)
            translations.append(f'{pct(step)}{{transform:translate({x:.2f}px,{y:.2f}px)}}')
            if step+1<len(route):
                nx,ny=route[step+1]
                rotation=0 if nx>cell[0] else 180 if nx<cell[0] else 90 if ny>cell[1] else -90
                turns.append(f'{pct(step)}{{transform:rotate({rotation}deg)}}')
        lastx,lasty=position(route[-1])
        translations.append(f'100%{{transform:translate({lastx:.2f}px,{lasty:.2f}px)}}')
        chase=ns+'chase'; turn=ns+'turn'
        css.extend([f'@keyframes {chase}{{'+''.join(translations)+'}', f'@keyframes {turn}{{'+''.join(turns)+'}',
                    f'.{ns}runner{{animation:{chase} {duration:.2f}s linear infinite}}',
                    f'.{ns}direction{{animation:{turn} {duration:.2f}s steps(1,end) infinite}}'])
        sx,sy=position(route[0])
        ink=player_colors[runner]
        face=path('M0 0l8-6a10 10 0 1 0 0 12z',ink)+f'<circle class="{jaw}" r="9.6" fill="{ink}" opacity="0"/>'+rect(-1,-6,2.8,2.8,'#382f43')
        figure=group(group(face,f'scale({tile*.045:.3f})'),attrs=f'class="{ns}direction"')
        players.append(group(figure,f'translate({sx:.2f} {sy:.2f})',f'class="{ns}runner" data-runner="{runner}"'))
    css.append(f'@media(prefers-reduced-motion:reduce){{[data-runner],[data-runner] g,.{jaw},.{prefix}pellet{{animation:none}}}}')
    return '<style>'+''.join(css)+'</style>'+''.join(dots)+''.join(players)
