"""A tiny desk for Preuickbot. All coordinates use the workshop's 400 x 207 grid."""
from .art import group, line, path, pixels, rect, spark

# A four-second loop fits exactly into one project slot. Without motion, the
# completed word and the bot's approval remain visible on the sheet.
MOTION = '''
@media(prefers-reduced-motion:no-preference){
 @keyframes pb-type{0%,7%,87%,100%{transform:translateX(0)}8%,15%{transform:translateX(18px)}
  16%,23%{transform:translateX(36px)}24%,31%{transform:translateX(54px)}
  32%,39%{transform:translateX(72px)}40%,86%{transform:translateX(90px)}}
 @keyframes pb-blink{0%,47%,100%{opacity:1}48%,98%{opacity:0}}
 @keyframes pb-head{0%,41%,86%,100%{transform:translateY(0)}48%,58%{transform:translateY(-5px)}65%,73%{transform:translateY(-2px)}}
 @keyframes pb-approve{0%,45%,87%,100%{opacity:0;transform:translateY(8px)}49%,80%{opacity:1;transform:translateY(0)}}
 @keyframes pb-eyes{0%,41%,86%,100%{opacity:1}42%,85%{opacity:0}}
 @keyframes pb-grin{0%,41%,86%,100%{opacity:0}42%,85%{opacity:1}}
 @keyframes pb-feed{0%,43%,93%,100%{transform:translateY(0)}49%,85%{transform:translateY(-6px)}}
 @keyframes pb-keys{0%,7%,11%,15%,19%,23%,27%,31%,35%,39%,43%,100%{transform:translateY(0)}
  8%,16%,24%,32%,40%{transform:translateY(2px)}}
 .pb-caret{animation:pb-type 4s steps(1) infinite,pb-blink .64s steps(1) infinite}
 .pb-keys{animation:pb-keys 4s steps(1) infinite}
 .pb-page{animation:pb-feed 4s steps(3) infinite}
 .pb-head{animation:pb-head 4s steps(4) infinite}
 .pb-approval{animation:pb-approve 4s steps(4) infinite}
 .pb-looking{animation:pb-eyes 4s steps(1) infinite}
 .pb-happy{animation:pb-grin 4s steps(1) infinite}
}
.pb-looking,.pb-caret{opacity:0}
'''
for index in range(5):
    start=(index+1)*8
    MOTION+=f'''@media(prefers-reduced-motion:no-preference){{
 @keyframes pb-letter-{index}{{0%,87%,100%{{opacity:0}}{start}%,86%{{opacity:1}}}}
 .pb-letter-{index}{{animation:pb-letter-{index} 4s steps(1) infinite}}
}}'''

INK='#171e35'
TEAL='#336175'
MINT='#74d6c5'
LIT='#b9f4df'
PAPER='#fff1cd'
ROSE='#fa8797'
GOLD='#ffcb6e'


def paper():
    page=rect(127,25,126,77,INK)+rect(130,21,120,74,INK)
    page+=rect(131,26,118,68,PAPER)+rect(135,24,110,4,PAPER)
    page+=rect(131,27,4,64,'#ebc698')+rect(245,28,4,60,'#ffe1ac')
    for y in (34,46,58,70,82):
        page+=rect(137,y,3,4,'#d7af8a')
    page+=rect(147,34,63,3,'#d8b595')+rect(214,34,18,3,'#e4b892')
    page+=rect(147,41,42,2,'#d8b595')+rect(193,41,31,2,'#d8b595')
    for i,ch in enumerate('WHICH'):
        page+=group(pixels(ch,147+i*18,52,3,'#4d375c'),attrs=f'class="pb-letter-{i}"')
    page+=group(rect(147,51,3,24,'#d45165'),attrs='class="pb-caret"')
    page+=group(rect(147,78,87,3,ROSE),attrs='class="pb-happy"')
    return group(page,attrs='class="pb-page"')


def typewriter():
    # Platen, carriage return and the two ribbon spools.
    desk=rect(107,92,164,71,INK)+rect(97,95,187,9,INK)
    for x in (89,271):
        desk+=rect(x,87,15,24,INK)+rect(x+3,90,8,18,'#727799')+rect(x+4,91,6,5,'#bbb8d0')
    desk+=line('M116 95V75H88V64',INK,9)+line('M116 95V75H88V64','#9ba2c2',4)
    desk+=rect(72,60,24,10,INK)+rect(74,61,21,5,ROSE)
    desk+=paper()
    desk+=rect(106,86,163,19,INK)+rect(111,89,153,5,'#7c7799')+rect(118,91,137,3,'#bdbece')
    for x in (126,243):
        desk+=rect(x,83,9,19,INK)+rect(x+2,86,5,13,'#ece2c8')
    desk+=rect(114,101,145,6,'#ba5d79')+rect(114,99,145,3,ROSE)
    desk+=path('M177 94h7v4h7v-4h7v12h-21z',GOLD)
    desk+=path('M99 109h7v-6h46v6h71v-6h45v6h7v21h5v11h5v12h5v22h-6v5H91v-5h-7v-22h5v-12h5v-11h5z',INK)
    desk+=path('M103 111h7v-4h38v6h79v-6h38v4h6v23h5v11h5v11h5v17H88v-17h5v-11h5v-11h5z',TEAL)
    desk+=path('M104 111h6v-4h38v6h79v-6h37v5h5v18H104z',MINT)
    desk+=path('M103 113h7v-4h37v3h-33v4h-7v12h-4z',LIT)
    desk+=rect(227,108,37,3,LIT)+rect(236,116,22,5,TEAL)+rect(238,117,8,3,ROSE)
    for x in (120,125,130,135):
        desk+=rect(x,116,3,7,TEAL)
    # The cut through the P echoes the skill's black-and-white mark.
    desk+=rect(175,109,24,22,TEAL)+rect(175,107,24,22,INK)
    mark=path('M16 12H55C74 12 85 22.5 85 39C85 55.8 73 66 55 66H40V77L16 94V67L40 46H54C60 46 63 43 63 38C63 34 60 31 54 31H40L16 52Z','#fffaf0')
    desk+=group(mark,'translate(176 106) scale(.22)')
    desk+=path('M101 130h172v7h4v10h5v11h4v8H88v-8h4v-11h5v-10h4z',MINT)
    desk+=path('M112 133h151v7h4v9h5v13H102v-13h4v-9h6z',INK)
    keys=''
    for i,(x,count) in enumerate(((116,12),(122,11),(109,13))):
        for j in range(count):
            if i==2 and 3<=j<=9:
                continue
            left=x+12*j
            top=135+i*9
            key=ROSE if (i,j) in ((0,0),(1,10),(2,12)) else GOLD if (i,j)==(0,11) else '#fff0cd'
            keys+=rect(left,top+2,9,6,'#777493')+rect(left,top,9,5,key)
    keys+=rect(145,155,81,6,'#777493')+rect(145,153,81,5,'#b0a7ea')
    desk+=group(keys,attrs='class="pb-keys"')+rect(89,165,196,3,LIT)+rect(92,174,191,2,'#254459')
    return desk


def proofreader():
    # The little reader looks left while the keys move, then nods.
    base=rect(301,172,19,8,INK)+rect(331,172,19,8,INK)
    base+=rect(316,134,18,12,INK)+rect(319,138,12,5,'#8d98bb')
    base+=rect(305,141,41,34,INK)+rect(309,145,33,26,'#9084d0')+rect(309,147,29,14,'#c7b6fa')
    base+=rect(317,152,15,6,INK)+rect(320,154,5,2,MINT)
    for x in (297,343):
        base+=rect(x,149,11,17,INK)+rect(x+3,151,5,10,GOLD)
    head=rect(324,87,4,14,INK)+rect(319,80,14,12,INK)+rect(322,82,8,7,ROSE)+rect(323,82,4,3,PAPER)
    head+=rect(286,114,79,20,INK)+rect(289,117,72,13,GOLD)
    head+=path('M292 103h6v-6h54v6h6v36h-6v6h-54v-6h-6z',INK)
    head+=rect(296,105,58,32,'#978cd5')+rect(300,101,50,40,'#bfaafa')+rect(300,101,48,4,'#ede2ff')
    head+=rect(300,109,48,26,INK)+rect(304,106,40,32,INK)
    head+=rect(302,127,6,3,ROSE)+rect(336,127,6,3,ROSE)
    eyes=rect(308,115,5,10,LIT)+rect(327,115,5,10,LIT)
    head+=group(eyes,attrs='class="pb-looking"')
    grin=''
    for x in (306,326):
        grin+=path(f'M{x} 124v-6h3v-3h5v3h3v6h-4v-4h-3v4z',LIT)
    head+=group(grin,attrs='class="pb-happy"')
    head+=path('M317 127h3v2h5v-2h3v4h-3v2h-5v-2h-3z',LIT)
    bubble=path('M294 23h50v5h5v32h-5v5h-19v9h-6v-5h-5v-4h-20v-5h-5V28h5z',INK)
    bubble+=path('M296 27h46v5h3v25h-4v4h-20v6h-3v-6h-22v-4h-3V32h3z',LIT)
    bubble+=path('M304 43h6v5h5v-5h5v-5h5v-5h7v7h-5v5h-5v5h-5v5h-7v-5h-6z','#256463')
    return base+group(head,attrs='class="pb-head"')+group(bubble,attrs='class="pb-approval"')


def preuickbot_scene():
    body=rect(0,0,400,207,'panel')
    grid=''.join(f'M{x} {y}h1.6v1.6h-1.6z' for x in range(8,400,14) for y in range(9,201,14))
    body+=path(grid,'steel','opacity=".52"')
    for x,y,s,tone in [(33,80,1,'aqua'),(65,30,1.25,'gold'),(267,48,.9,'pink'),(367,73,1.1,'violet'),(103,41,.6,'pink')]:
        body+=group(spark(x,y,s,tone),attrs='class="twinkle"')
    body+=rect(17,177,361,4,'hole')+rect(31,181,329,3,'hole')+rect(80,183,219,3,'grid')
    # Books and a pencil cup on the left side of the desk.
    for x,y,w,c in [(22,166,57,'#af9be9'),(30,154,49,ROSE)]:
        body+=rect(x,y,w,13,INK)+rect(x+3,y+2,w-4,9,c)+rect(x+9,y+4,w-11,5,PAPER)
    for a,b,shade in [(35,112,GOLD),(56,99,ROSE),(77,108,MINT)]:
        body+=line(f'M56 143L{a} {b}',INK,8)+line(f'M56 143L{a} {b}',shade,4)
    body+=rect(37,127,37,10,INK)+rect(40,133,31,22,INK)+rect(44,133,23,19,'#a58edc')+rect(40,129,31,5,'#dfc7ff')
    body+=rect(47,137,5,11,'#dacefe')
    return body+typewriter()+proofreader()
