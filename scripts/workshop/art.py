"""Pixel artwork shared by the profile images and the standalone page."""
from html import escape
from math import atan2, cos, degrees, sin, tau

THEMES = {
    "dark": {
        "page":"#0c0f1b", "surface":"#151a2b", "plate":"#1e243b", "panel":"#242840",
        "wall":"#30354c", "grid":"#414860", "hole":"#202538", "line":"#46516e",
        "ink":"#f1efff", "muted":"#b5bfd5", "edge":"#151927", "metal":"#bdc4cf",
        "shine":"#f2edff", "steel":"#6c7793", "a":"#bb9aff", "aSide":"#8161b4",
        "b":"#76e7e9", "bSide":"#3d969c", "c":"#ff96c7", "cSide":"#b76291",
        "plaque":"#d5ece7", "plaqueInk":"#223c3e", "plaqueViolet":"#58486d",
        "plaqueTeal":"#205f5b", "plaqueGold":"#735028", "plaqueRule":"#96b5b1"},
    "light": {
        "page":"#f2ede1", "surface":"#fff8e7", "plate":"#eee5ce", "panel":"#dedbc2",
        "wall":"#c9ccb3", "grid":"#bfc5ac", "hole":"#a0a78e", "line":"#a7aa93",
        "ink":"#263e42", "muted":"#51645d", "edge":"#38494b", "metal":"#a3af9d",
        "shine":"#fff6ce", "steel":"#738783", "a":"#84c0ab", "aSide":"#508f83",
        "b":"#f39670", "bSide":"#bc6c51", "c":"#93b6e0", "cSide":"#6088ae",
        "plaque":"#fcf4df", "plaqueInk":"#302d3b", "plaqueViolet":"#684684",
        "plaqueTeal":"#22686a", "plaqueGold":"#785019", "plaqueRule":"#bfb39b"}
}

# Five columns per glyph keep names crisp at every scale, including SVG image embeds.
GLYPHS = {
 'A':'0e,11,11,1f,11,11,11','B':'1e,11,11,1e,11,11,1e','C':'0f,10,10,10,10,10,0f',
 'D':'1e,11,11,11,11,11,1e','E':'1f,10,10,1e,10,10,1f','F':'1f,10,10,1e,10,10,10',
 'G':'0f,10,10,13,11,11,0f','H':'11,11,11,1f,11,11,11','I':'1f,04,04,04,04,04,1f',
 'J':'07,02,02,02,12,12,0c','K':'11,12,14,18,14,12,11','L':'10,10,10,10,10,10,1f',
 'M':'11,1b,15,15,11,11,11','N':'11,19,19,15,13,13,11','O':'0e,11,11,11,11,11,0e',
 'P':'1e,11,11,1e,10,10,10','Q':'0e,11,11,11,15,12,0d','R':'1e,11,11,1e,14,12,11',
 'S':'0f,10,10,0e,01,01,1e','T':'1f,04,04,04,04,04,04','U':'11,11,11,11,11,11,0e',
 'V':'11,11,11,11,11,0a,04','W':'11,11,11,15,15,1b,11','X':'11,11,0a,04,0a,11,11',
 'Y':'11,11,0a,04,04,04,04','Z':'1f,01,02,04,08,10,1f',"‘":'04,08,00,00,00,00,00',
 "'":'06,04,08,00,00,00,00','0':'0e,11,13,15,19,11,0e','1':'04,0c,04,04,04,04,0e',
 '2':'0e,11,01,02,04,08,1f','3':'1e,01,01,0e,01,01,1e','4':'02,06,0a,12,1f,02,02',
 '5':'1f,10,10,1e,01,01,1e','6':'0e,10,10,1e,11,11,0e','7':'1f,01,02,04,08,08,08',
 '8':'0e,11,11,0e,11,11,0e','9':'0e,11,11,0f,01,01,0e','/':'01,01,02,04,08,10,10',
 '-':'00,00,00,1f,00,00,00','+':'00,04,04,1f,04,04,00','.':'00,00,00,00,00,06,06',
 '&':'0c,12,14,08,15,12,0d',' ':'00,00,00,00,00,00,00'
}

def color(name):
    return name if name.startswith(('#','url(', 'none')) else f'var(--{name})'

def rect(x,y,w,h,c,extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color(c)}" {extra}/>'

def path(d,c,extra=''):
    return f'<path d="{d}" fill="{color(c)}" {extra}/>'

def line(d,c,width=1):
    return path(d,'none',f'stroke="{color(c)}" stroke-width="{width}" stroke-linejoin="miter"')

def group(parts, transform='', attrs=''):
    return f'<g transform="{transform}" {attrs}>{parts}</g>'

def pixels(s,x,y,scale,ink='ink'):
    drawing=[]
    for i,ch in enumerate(s.upper()):
        rows=GLYPHS[ch].split(',')
        for j,raw in enumerate(rows):
            bits=f'{int(raw,16):05b}'
            for k in range(5):
                if bits[k]=='1' and (k==0 or bits[k-1]=='0'):
                    length=len(bits[k:].split('0')[0])
                    drawing.append(f'M{i*6+k} {j}h{length}v1h-{length}z')
    return group(path(''.join(drawing),ink),f'translate({x} {y}) scale({scale})')

def label(s,x,y,size=17,c='ink',attrs=''):
    return f'<text x="{x}" y="{y}" fill="{color(c)}" font-family="system-ui, -apple-system, sans-serif" font-size="{size}" {attrs}>{escape(str(s))}</text>'

def screw(x,y,size=1):
    art=path('M2 0h8v2h2v8h-2v2H2v-2H0V2h2z','edge')
    art+=path('M2 1h7v2h2v5H9v2H3V8H1V3h1z','steel')+rect(3,1,6,2,'metal')
    art+=path('M3 7h2V5h2V3h2v2H7v2H5v2H3z','edge')
    return group(art,f'translate({x} {y}) scale({size})')

def spark(x,y,s=1,c='shine'):
    return group(path('M4 0h2v3h1v1h3v2H7v1H6v3H4V7H3V6H0V4h3V3h1z',c),f'translate({x} {y}) scale({s})')

# The polygon supplies both the painted outline and the uniform enamel mass.
CHARMS = {
    'H': ([(-48,0),(-20,0),(-20,35),(14,35),(14,0),(42,0),(42,98),(14,98),(14,65),(-20,65),(-20,98),(-48,98)], 'M-43 29V5h17 M19 24V5h17 M-16 40H8', -34),
    'E': ([(-42,0),(37,0),(37,25),(-9,25),(-9,37),(27,37),(27,59),(-9,59),(-9,73),(39,73),(39,98),(-42,98)], 'M-37 23V5h67 M-4 42h25 M-4 78h37', -26),
    'J': ([(-26,0),(43,0),(43,73),(37,73),(37,85),(28,85),(28,94),(15,94),(15,99),(-23,99),(-23,94),(-35,94),(-35,86),(-44,86),(-44,60),(-18,60),(-18,71),(-11,71),(-11,75),(4,75),(4,71),(11,71),(11,25),(-26,25)], 'M-21 17V5h58 M-39 77V65h16 M17 61V31', 27)
}

def centroid(vertices):
    area2 = mx = my = 0
    for (x,y),(nx,ny) in zip(vertices,vertices[1:] + vertices[:1]):
        cross=x*ny-nx*y
        area2+=cross
        mx+=(x+nx)*cross
        my+=(y+ny)*cross
    return mx/(3*area2),my/(3*area2)

def keychain_motion():
    # Small-angle pendulums, with a slow variation in amplitude and independent phases.
    rules=[]
    for letter,amplitude,period,cycles,phase in (
        ('H',6.0,2.65,4,.45),('E',7.4,2.36,5,2.1),('J',5.6,2.86,4,4.2)
    ):
        name='wall-swing-'+letter
        steps=cycles*16
        frames=[]
        for i in range(steps+1):
            t=i/steps
            angle=amplitude*(.72+.28*cos(tau*t))*sin(tau*cycles*t+phase)
            frames.append(f'{100*t:.3f}%{{transform:rotate({angle:.3f}deg)}}')
        rules.append('@keyframes '+name+'{'+''.join(frames)+'}')
        rules.append(f'.{name}{{transform-origin:0 0;animation:{name} {period*cycles:.2f}s linear infinite}}')
    rules.append('@media(prefers-reduced-motion:reduce){.wall-swing{animation:none}}')
    return '<style>'+''.join(rules)+'</style>'

def charm(letter,x,y,tone):
    vertices,glint,eye=CHARMS[letter]
    shape='M'+'L'.join(f'{vx} {vy}' for vx,vy in vertices)+'z'
    cx,cy=centroid(vertices)
    tilt=round(degrees(atan2(cx-eye,cy-11)),4)
    # A two-tone split ring, two alternating chain links, and a riveted eyelet.
    ring='M-10 1h20v4h5v6h3v14h-3v5h-5v4h-20v-4h-5v-5h-3V11h3V5h5z'
    metal_ring=line(ring,'edge',7)+line(ring,'steel',4)+line('M-15 19v-8h3V6h5V3H7','shine',3)
    chain=line('M-2 29h5v14h-5z','edge',7)+line('M-2 29h5v14h-5z','metal',3)
    chain+=line('M-4 42h10v10H-4z','edge',6)+line('M-4 42h10v10H-4z','shine',3)
    face=group(path(shape,'edge',f'stroke="{color("edge")}" stroke-width="12"'), 'translate(5 8)')
    face+=group(path(shape,tone+'Side',f'stroke="{color("edge")}" stroke-width="6"'),'translate(3 5)')
    face+=path(shape,tone,f'stroke="{color("edge")}" stroke-width="4"')+line(glint,'shine',3)
    face+=rect(eye-4,7,9,9,'edge')+rect(eye-2,8,5,4,'metal')
    if letter=='H': face+=spark(17,68,.95,'aSide')+rect(-39,82,9,3,'aSide')
    if letter=='E': face+=spark(-34,68,.85,'bSide')+rect(21,87,8,3,'bSide')
    if letter=='J': face+=spark(22,43,.85,'cSide')+rect(-12,86,10,3,'cSide')
    face=group(face,f'translate({-eye} -11)')
    pendant=group(face,f'rotate({tilt})',f'class="pendant" data-tilt="{tilt}"')
    item=metal_ring+chain+line('M0 49v9','shine',3)+group(pendant,'translate(0 58)')+rect(-2,54,4,5,'shine')
    return group(group(item,attrs=f'class="wall-swing wall-swing-{letter}"'),f'translate({x} {y})',
                 f'class="charm" data-letter="{letter}"')

def hook(x,y):
    return group(path('M-10 -6h17v5h5v8H6v5H-5V8h-5z','hole')+rect(-7,-7,13,6,'steel')+
                 rect(-6,-7,11,2,'shine')+rect(-4,-3,7,12,'metal')+rect(-3,6,7,3,'shine'),f'translate({x} {y})')

def spanner(x,y,r=16,scale=1):
    sh='M-10 -29v11l7 8h8l7-8v-11l8 8v17l-5 8-7 5v50l-4 6h-8l-5-6V9l-6-4-6-9v-17z'
    art=path(sh,'steel',f'stroke="{color("edge")}" stroke-width="3"')+line('M-12 -10l5 8H6l5-6 M-5 12v41','metal',3)+rect(-3,54,5,6,'edge')
    return group(art,f'translate({x} {y}) rotate({r}) scale({scale})')

def driver(x,y,r=-8,scale=1):
    art=path('M-3 0h7v38h4v7h4v32H8v5H-6v-5h-4V45h4v-7h3z','edge')
    art+=rect(-2,1,5,38,'metal')+rect(-2,2,2,30,'shine')+rect(-6,42,14,5,'steel')
    art+=path('M-5 48H7v3h2v22H6v5h-9v-4h-4V52h2z','bSide')+rect(-4,50,4,22,'b')+rect(3,51,2,19,'b')
    return group(art,f'translate({x} {y}) rotate({r}) scale({scale})')

def grille(x,y,count):
    return ''.join(rect(x+i*9,y,4,10,'hole')+rect(x+i*9,y+10,4,1,'steel') for i in range(count))

def language_badge(language,x,y,scale):
    frame='M3 0h20v2h3v21h-2v3H3v-2H0V3h3z'
    pin=group(path(frame,'hole'),'translate(1 2)')+path(frame,'edge')
    pin+=path('M3 2h20v2h1v17h-2v2H4v-2H2V4h1z','#334653')+rect(4,2,15,1,'#90a1a7')
    if language=='Python':
        snake='M7 1h6v1h2v5h-1v2H8v1H6v5H4v-1H2v-1H1V7h1V5h1V4h7V3H6V2h1z'
        mark=path(snake,'#72b9e6')+rect(8,2,1.5,1.5,'#253544')
        mark+=group(path(snake,'#ffda71')+rect(8,2,1.5,1.5,'#554936'),'translate(20 20) rotate(180)')
        pin+=group(mark,'translate(3 3)')
    else:
        pin+=path('M13 2h2v2h-1v2h-3v2h1v2h-2V9H9V6h2V5h2z','#f58b67')
        pin+=path('M17 5h2v2h-2v1h-2v2h-2V8h1V7h2V6h1z','#ffb380')
        pin+=path('M5 11h13v1h3v1h1v3h-2v1h-3v2H9v-1H7v-2H6v-3H5z','#8fcbe4')
        pin+=rect(8,12,8,2,'#334653')+rect(18,13,2,2,'#334653')
        pin+=path('M4 19h3v1h11v-1h3v2h-3v1H7v-1H4z','#c4e4f0')
    return group('<title>'+language+'</title>'+pin,f'translate({x} {y}) scale({scale})',attrs='class="tool-badge"')

def pliers():
    jaws=path('M7 0h6v7l9 9 9-9V0h6v10L26 25H18L7 10z','edge')
    jaws+=path('M10 3h2v6l9 10-3 2-8-11z','metal')+path('M34 3h1v7l-8 12-3-3 10-10z','steel')
    handles=path('M17 21h7v9L13 57v8H6v-9l11-29zM24 21h4v6l11 30v8h-8v-7L21 30v-7z','edge')
    handles+=path('M15 36h6l-10 23v3H8v-5zM25 36h5l7 22v4h-4v-5z','#d98468')
    return jaws+handles+rect(18,20,10,9,'steel')+rect(20,22,5,4,'shine')

def hex_keys():
    keys=''
    for i,height in enumerate((40,33,26)):
        x=i*12
        outline=f'M{x} 0h6v{height-6}h11v6H{x}z'
        keys+=path(outline,'edge')+rect(x+1,2,3,height-4,'metal')+rect(x+3,height-5,12,3,'steel')
    return keys+rect(0,10,32,7,'hole')+rect(1,11,30,3,'aSide')

def socket_rail():
    rack=rect(0,25,79,8,'edge')+rect(2,26,75,4,'steel')
    for x,y,width in ((5,10,16),(29,6,18),(55,1,20)):
        rack+=rect(x,y,width,26-y,'edge')+rect(x+2,y+2,width-4,23-y,'metal')
        rack+=rect(x+3,y+3,width-6,5,'steel')+rect(x+5,y+4,width-10,3,'hole')
        rack+=rect(x+3,y+10,3,13-y//2,'shine')
    return rack

# Both appearances use the same cream enamel pegboard.
ENAMEL = {
    'boardLeft':'#eee2c5', 'boardMid':'#e4d5b4', 'boardRight':'#d6c7a6',
    'pegHighlight':'#f9efd6', 'pegInside':'#95866c', 'pegLip':'#756957',
}

BIO_ROWS = (
    '低脂國奻 ｜ 痛苦大學生 ｜ 高齡人士',
    '詭異行蹤 ｜ 學術失敗者 ｜ 落魄開發者',
    '經濟困難 ｜ 失敗研發者',
    '搵工中承接各類軟件外包',
)

def nameplate(x,y,w,h,mobile):
    panel=rect(4,5,w,h,'hole')+rect(0,0,w,h,'edge')+rect(3,3,w-6,h-6,'plaque')+rect(3,3,w-6,2,'steel')
    for sx in (8,w-18):
        for sy in (8,h-18): panel+=screw(sx,sy,.75)
    left=28
    title_size=5.25 if mobile else 4.8
    title_y=32 if mobile else 46
    panel+=pixels("HEJ'S",left,title_y,title_size,'plaqueViolet')
    panel+=pixels('WORKSHOP',left+6*6*title_size,title_y,title_size,'plaqueInk')
    sub_y=91 if mobile else 111
    panel+=pixels('HEJ / SAELIN',left,sub_y,2.15,'plaqueTeal')+grille(w-85,sub_y+2,5)
    panel+=rect(left,sub_y+39,w-2*left,2,'plaqueRule')
    first,spacing=(176,44) if mobile else (205,50)
    for i,words in enumerate(BIO_ROWS):
        ink=('plaqueInk','plaqueTeal','plaqueViolet','plaqueGold')[i]
        panel+=label(words,left,first+i*spacing,24,ink,'lang="zh-Hant" xml:lang="zh-Hant"')
    return group(panel,f'translate({x} {y})',attrs='class="bio-plaque"')

def hero(mobile=False):
    w,h=(564,734) if mobile else (1120,504)
    uid='m' if mobile else 'w'
    gradient=f'<linearGradient id="wall-ink-{uid}"><stop stop-color="{color("boardLeft")}"/><stop offset=".48" stop-color="{color("boardMid")}"/><stop offset="1" stop-color="{color("boardRight")}"/></linearGradient>'
    holes=rect(2,3,5,5,'pegHighlight')+rect(2,2,5,4,'pegInside')+rect(2,2,4,1,'pegLip')
    def pattern(name,width,height,body):
        return f'<pattern id="{name}-{uid}" width="{width}" height="{height}" patternUnits="userSpaceOnUse">{body}</pattern>'
    board=keychain_motion()+'<defs>'+gradient+pattern('holes',22,22,holes)+'</defs>'
    board+=rect(0,0,w,h,'edge')+rect(3,3,w-6,h-6,'steel')+rect(6,6,w-12,h-14,'panel')
    board+=rect(11,11,w-22,h-35,f'url(#wall-ink-{uid})')
    board+=rect(11,11,w-22,h-35,f'url(#holes-{uid})')
    board+=rect(11,11,w-22,4,'hole')+rect(11,15,4,h-42,'hole')
    # Shallow ledge plus ruler ticks, like the folded lower lip of a real tool wall.
    board+=rect(6,h-25,w-12,3,'metal')+rect(6,h-22,w-12,10,'steel')+rect(6,h-12,w-12,6,'panel')
    for i in range(13,w-12,8):
        board+=rect(i,h-21,1,6 if (i-13)%40==0 else 3,'hole')
    if mobile:
        board+=nameplate(26,27,512,354,True)
        railx,raily,railw=67,440,431
        anchors=[(117,'a'),(297,'b'),(462,'c')]
        charm_scale=1.09
        board+=language_badge('Python',56,389,1.52)+language_badge('Java',111,389,1.52)
        board+=group(hex_keys(),'translate(262 390) scale(.89)')+group(socket_rail(),'translate(383 397) scale(.92)')
        board+=group(pliers(),'translate(232 692) rotate(-77) scale(.78)')
        board+=spanner(67,674,-78,.72)+driver(491,678,77,.68)
    else:
        board+=nameplate(28,32,456,412,False)
        railx,raily,railw=533,108,532
        anchors=[(607,'a'),(812,'b'),(1002,'c')]
        charm_scale=1.22
        board+=language_badge('Python',537,37,2)+language_badge('Java',610,37,2)
        board+=group(hex_keys(),'translate(770 37) scale(1.13)')+group(socket_rail(),'translate(930 50) scale(1.17)')
        board+=group(pliers(),'translate(723 369) rotate(-16) scale(1.16)')
        board+=spanner(878,411,-76,1.05)+driver(1052,406,75,.93)
        board+=grille(578,405,7)
    board+=rect(railx+3,raily+5,railw,17,'hole')+rect(railx,raily,railw,16,'edge')+rect(railx+2,raily+2,railw-4,10,'steel')
    board+=rect(railx+3,raily+2,railw-6,2,'metal')+rect(railx+4,raily+8,railw-8,3,'panel')
    board+=screw(railx+6,raily+3,.65)+screw(railx+railw-15,raily+3,.65)
    for name,(x,tone) in zip('HEJ',anchors):
        board+=rect(x-20,raily+3,40,3,tone)
        board+=group(charm(name,0,0,tone)+hook(0,0),f'translate({x} {raily+16}) scale({charm_scale})')
    for x in (13,w-25):
        for y in (14,h-46):
            board+=screw(x,y,.85)
    return w,h,board

def sprite(rows,palette,x,y,size=1):
    paths={k:[] for k in palette}
    for j,row in enumerate(rows.split()):
        for i,k in enumerate(row):
            if k in paths: paths[k].append(f'M{i} {j}h1v1h-1z')
    return group(''.join(path(''.join(ds),palette[k]) for k,ds in paths.items()),f'translate({x} {y}) scale({size})')

CAT="""
....XX.........XX.........
...XooX.......XooX........
...XopXX.....XXpoX........
...XoppXXXXXXXppoX........
...XoooooToToooooX........
..XooooooToTooooooX.......
..XooCCoooooooCCooX.......
.XXooXXLoooooLXXooXX......
.XoooXXLooToooXXoooX......
..XoCoooXvvvXoooCoX.......
...XXooooXvXooooXX........
....XXooCCCCCoXX....XX....
.....XooCCCCCooX...XooX...
....XoooCCCCCoooX..XooX...
....XTooCCCCCooTX..XoTX...
....XToooCCCoooTX.XooTX...
....XoooooooooooXXooTX....
.....XooXXoooXXooooTX.....
....XCCCXXCCCXXoooXX......
....XXXXXXXXXXXXXX........
"""
def cat(x,y,s):
    return sprite(CAT,{'X':'#443b39','o':'#df9868','T':'#ae704f','C':'#ffe0ab','p':'#e6a499','L':'#fff6d8','v':'#be685e'},x,y,s)

def disk(x,y,s):
    art=path('M0 0h29l4 4v30H0z','edge')+rect(2,2,28,29,'bSide')+rect(6,2,18,12,'metal')+rect(16,3,5,8,'edge')
    art+=rect(6,18,20,12,'shine')+rect(9,21,12,2,'steel')+rect(9,25,9,1,'steel')
    return group(art,f'translate({x} {y}) scale({s})')

def pet_scene():
    # A desktop with a miniature CRT and a tabby walking out across its keyboard.
    parts=rect(0,0,400,207,'panel')
    for yy in range(8,199,12):
        for xx in range(8,395,12): parts+=rect(xx,yy,1.4,1.4,'steel')
    parts+=path('M29 174h346v5H29z','hole')+rect(50,179,304,3,'hole')
    monitor=path('M4 0h147v4h5v102h-4v6H4v-4H0V5h4z','edge')
    monitor+=rect(4,3,147,104,'metal')+rect(8,5,136,4,'shine')+rect(8,9,4,89,'shine')+rect(146,10,5,95,'steel')
    monitor+=rect(16,14,124,75,'steel')+rect(19,16,118,68,'edge')
    monitor+=rect(23,20,110,60,'aSide')+rect(23,20,110,24,'a')+rect(100,25,13,13,'c')
    monitor+=path('M23 67h12v-6h9v-7h8v-6h8v-8h9v7h6v5h8v6h9v5h8v-4h10v-5h9v-6h7v5h7v27H23z','steel')
    monitor+=path('M23 71h19v-5h14v3h11v5h23v-4h13v-7h15v-4h15v21H23z','panel')
    monitor+=rect(19,92,24,3,'steel')+rect(110,95,16,4,'edge')+rect(132,94,4,4,'a')
    monitor+=rect(51,112,56,10,'steel')+rect(40,122,78,5,'edge')
    parts+=group(monitor,'translate(89 30)')
    keyboard=path('M6 0h140l10 15v5H0v-7z','edge')+path('M8 2h136l6 11H4z','metal')
    for row in range(2):
        for col in range(14): keyboard+=rect(12+col*9-row*2,4+row*4,6,2,'steel')
    parts+=group(keyboard,'translate(82 154)')+disk(46,133,.9)
    parts+=group(cat(217,88,4),attrs='class="pet-hop"')
    parts+=path('M316 66v26l7-6 6 11 6-4-7-10 10-2z','shine',f'stroke="{color("edge")}" stroke-width="2"')
    parts+=spark(58,58,.9,'c')+spark(285,45,.8,'a')+spark(330,120,.7,'c')
    return parts

def campus_scene():
    parts=rect(0,0,400,207,'panel')
    for i in range(0,401,16): parts+=rect(i,0,1,207,'wall')
    for j in range(0,207,16): parts+=rect(0,j,400,1,'wall')
    parts+=path('M36 151h19v-9h19v-8h26v-15h29v8h32v12h35v-11h23v-13h32v9h29v10h42v12h22v8h20v13H36z','aSide')
    parts+=rect(33,167,331,5,'edge')+rect(50,173,293,3,'steel')
    # A campus library with pediment, clock tower, windows, flag, and navigational signpost.
    parts+=path('M82 109l80-43 81 43v8H82z','edge')+path('M93 106l69-34 66 34z','b')+rect(88,109,150,8,'bSide')
    parts+=rect(99,117,128,44,'metal')+rect(107,122,112,33,'edge')
    for x in range(107,214,23): parts+=rect(x,124,12,20,'a')+rect(x+5,124,2,20,'steel')+rect(x,133,12,2,'steel')
    for x in (98,126,188,215): parts+=rect(x,117,11,43,'shine')+rect(x+8,118,3,41,'steel')
    parts+=rect(148,125,28,35,'panel')+rect(151,129,21,31,'edge')+rect(161,129,2,31,'metal')
    parts+=rect(91,158,139,5,'metal')+rect(83,163,154,4,'shine')
    parts+=rect(151,49,22,33,'metal')+rect(148,47,28,5,'edge')+path('M146 46l16-15 17 15z','b')
    parts+=rect(158,54,10,10,'shine')+line('M163 55v5h3','edge',2)+rect(161,16,3,17,'metal')+group(path('M164 16h19v10h-19z','pink'),attrs='class="flag-wave"')
    parts+=rect(288,87,8,78,'edge')+rect(288,87,4,78,'metal')
    parts+=path('M262 92h54l10 8-10 8h-54z','c')+path('M305 114h-51l-10 8 10 8h51z','a')+rect(270,98,34,3,'cSide')+rect(258,120,31,3,'aSide')
    for x,y in ((66,61),(248,48),(342,75)): parts+=spark(x,y,.8,'c')
    return parts
