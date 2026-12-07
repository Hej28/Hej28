"""Illustrations keyed by the canonical GitHub repository name."""
from functools import partial
import re
from .art import campus_scene, group, label, line, path, pet_scene, pixels, rect, spark, sprite

MOTION = '''
@keyframes pet-hop{0%,65%,100%{transform:translate(0,0)}76%{transform:translate(-5px,-9px)}87%{transform:translate(-2px,-3px)}}
@keyframes flag-wave{0%,100%{transform:scaleX(1) skewY(0)}50%{transform:scaleX(.72) skewY(-9deg)}}
@keyframes coin-spin{0%,100%{transform:scaleX(1)}50%{transform:scaleX(.14)}}
@keyframes page-turn{0%,14%,100%{transform:scaleX(1)}68%{transform:scaleX(-.94)}83%{transform:scaleX(-.94)}}
@keyframes writing{0%,100%{transform:translate(0,0)}45%{transform:translate(25px,0)}49%{transform:translate(25px,-3px)}59%{transform:translate(0,10px)}80%{transform:translate(18px,10px)}}
@keyframes charm-sway{0%,100%{transform:rotate(-6deg)}50%{transform:rotate(6deg)}}
@keyframes blink{0%,45%,100%{opacity:1}55%,80%{opacity:.15}}
.pet-hop{animation:pet-hop 2.1s infinite}.flag-wave{transform-origin:163px 18px;animation:flag-wave 1.6s ease-in-out infinite}
.coin-spin{transform-origin:200px 95px;animation:coin-spin 2.3s ease-in-out infinite}
.page-turn{transform-origin:200px 90px;animation:page-turn 2.8s ease-in-out infinite}
.pen-write{animation:writing 2.4s ease-in-out infinite}
.sway{animation:charm-sway 2.1s ease-in-out infinite}.sway.alt{animation-delay:-.7s}
.twinkle{animation:blink 2.8s steps(1) infinite}
@keyframes knight-move{0%,14%,92%,100%{transform:translate(0,0)}32%{transform:translate(30px,-35px)}44%,60%{transform:translate(60px,-15px)}77%{transform:translate(30px,-35px)}}
@keyframes radar{0%,100%{transform:scale(.65);opacity:.8}80%{transform:scale(1.15);opacity:0}}
@keyframes paper-feed{0%,95%,100%{transform:translateY(0)}40%,67%{transform:translateY(16px)}}
@keyframes sensor-scan{0%,100%{transform:translateX(0)}54%,65%{transform:translateX(76px)}}
.knight-move{animation:knight-move 3.4s ease-in-out infinite}.radar{transform-origin:200px 100px;animation:radar 2.6s ease-out infinite}
.paper-feed{animation:paper-feed 2.8s steps(8) infinite}.sensor-scan{animation:sensor-scan 3.3s ease-in-out infinite}
@keyframes mirror-beam{0%,22%,90%,100%{stroke-dashoffset:156;opacity:.2}55%,78%{stroke-dashoffset:0;opacity:1}}
@keyframes light-gate{0%,42%,95%,100%{transform:translateY(0)}62%,80%{transform:translateY(-19px)}}
.mirror-beam{stroke-dasharray:156;animation:mirror-beam 3.6s ease-in-out infinite}.light-gate{animation:light-gate 3.6s steps(7) infinite}
@media(prefers-reduced-motion:reduce){.mirror-beam,.light-gate,.knight-move,.radar,.paper-feed,.sensor-scan,.pet-hop,.flag-wave,.coin-spin,.page-turn,.pen-write,.sway,.twinkle{animation:none}}
'''

def backdrop(mood):
    # Inks are local to each illustration, like six different game cartridges.
    sky,grid,orbit,horizon={
        'library':('#25203c','#4b3c62','#59466e','#332943'),
        'notes':('#192f3e','#315266','#446479','#274654'),
        'coin':('#35283c','#5b4056','#80556a','#473146'),
        'workshop':('#202c40','#35465b','#4c5c72','#29394d'),
        'terminal':('#1d3040','#355465','#47617a','#263e4f')
    }[mood]
    body=rect(0,0,400,207,sky)
    body+=path('M0 170h24v-5h34v-6h29v4h30v4h33v-6h30v4h67v-6h28v-6h22v-6h30v5h24v6h26v7h23v42H0z',horizon)
    body+=line('M58 118l49-35 55-26 55-13 51-1 47 9 18 13',orbit,1)
    body+=line('M82 139l52-35 57-24 62-11 52 2 28 7',orbit,1)
    for x in range(10,400,20):
        for y in range(10,207,20):
            body+=rect(x,y,1.7,1.7,grid)
    for x,y,s,c in [(57,53,.65,'violet'),(321,67,1,'aqua'),(89,145,.8,'pink'),(286,155,.65,'gold')]:
        body+=group(spark(x,y,s,c),attrs='class="twinkle"')
    return body+rect(76,177,248,3,'hole')+rect(100,181,198,2,'grid')

def book_scene():
    body=backdrop('library')
    left='M106 56l12-8h44l24 5 14 9v99l-13-9-24-5h-50l-7 4z'
    right='M200 62l14-9 24-5h44l12 8v95l-7-4h-50l-24 5-13 9z'
    body+=path('M96 58h70l34 9 35-9h68v101l-10 5h-58l-27 8h-16l-27-8h-61l-8-5z','violet')
    body+=path(left,'#c5c2dc')+path(right,'#f5e8d8')
    for y in (72,84,96,119,131):
        body+=line(f'M121 {y}h40l23 5','steel',3)+line(f'M217 {y+5}l20-5h39','steel',3)
    page=path(right,'#fff1de')+path('M207 66l28-10h49v9h-48l-29 10z','pink')
    for y in (88,102,116,134): page+=line(f'M217 {y+5}l19-5h36','steel',3)
    body+=group(page,attrs='class="page-turn"')+path('M149 49h11v35l-5-5-6 5z','#79e0eb')+rect(149,56,11,5,'#f4a9c8')+rect(149,61,11,5,'#fff0e4')+rect(149,66,11,5,'#f4a9c8')
    return body

def rx_scene():
    body=backdrop('notes')+rect(137,27,115,146,'edge')+rect(133,23,115,146,'violet')+rect(139,32,103,130,'#eee8de')
    body+=rect(165,18,51,14,'steel')+rect(175,15,32,7,'metal')+pixels('RX',152,47,2.6,'#45537c')
    for y in (78,92,116,130,144): body+=rect(150,y,68 if y%4 else 55,3,'#a2b3b5')
    pen=path('M198 108l36-53 9 6-36 53-12 7z','gold')+path('M234 55l6-8 10 7-7 7z','pink')+path('M198 108l9 6-12 7z','ink')+path('M197 116l3 2-5 3z','edge')
    return body+group(pen,attrs='class="pen-write"')

def coin_scene():
    body=backdrop('coin')
    rim='M175 37h50v6h13v8h10v12h7v54h-7v12h-10v9h-13v7h-50v-7h-13v-9h-10v-12h-7V63h7V51h10v-8h13z'
    coin=group(path(rim,'#8f5771'),'translate(5 6)')+path(rim,'#ffcf70')+line('M156 101V68h7V56h14v-8h42','#fff0aa',5)+line('M242 81v32h-7v12h-14v7h-30','#c98654',5)+pixels('H',178,67,8,'#995464')
    return body+rect(143,158,117,6,'hole')+group(coin,attrs='class="coin-spin"')

def wall_scene():
    body=backdrop('workshop')+rect(89,49,226,9,'edge')+rect(87,46,226,5,'steel')
    for i,(ch,c) in enumerate(zip('HEJ',('violet','aqua','pink'))):
        item=line('M0 0v26','metal',3)+rect(-5,22,10,8,'steel')+pixels(ch,-19,31,7,c)
        body+=group(group(item,attrs=f'class="sway {"alt" if i%2 else ""}"'),f'translate({119+i*79} 51)')
    return body

def chess_scene():
    # A knight jumps two files and one rank on the tiled courtyard board.
    body = backdrop('library')
    body += rect(70, 42, 254, 133, '#362c44') + rect(72, 40, 250, 130, '#b89581')
    for rank in range(8):
        for file in range(8):
            shade = '#cfc3a8' if (file + rank) % 2 else '#658c83'
            body += rect(77 + 30 * file, 45 + 15 * rank, 30, 15, shade)
    rook = path('M0 0h6v6h6V0h6v6h6V0h6v13l-6 5v16h5v6H1v-6h5V18l-6-5z', '#604d70')
    body += group(rook, 'translate(105 54) scale(.8)') + group(rook, 'translate(264 41) scale(.8)')
    body += line('M150 127h60v-15', '#ffe19a', 3)
    knight = sprite("""
        ......XX...... .....XooXX.... ....XoohooX... ...XoooXooX...
        ..XooXooooX... .XooooohooX... XooooXXhoooX.. .XXXX.XhoooX..
        .....XhooooX.. ....XhoooooX.. ...XhooooooX.. ..XoooooooooX.
        ..XXXXXXXXXXX. .XhhhhhhhhhooX .XXXXXXXXXXXXX
        """, {'X':'#46394c','o':'#efbc75','h':'#ffe7ae'}, 131, 87, 2.8)
    return body + group(knight, attrs='class="knight-move"')


def shield_scene():
    body = backdrop('terminal')
    for x,y in ((84,70),(286,64),(93,135),(304,128)):
        body += line(f'M{x} {y}h26l12 12h20', '#4d7481', 2) + rect(x-3,y-3,6,6,'#83cab4')
    outline = 'M200 28l21 11h28v56l-9 22-17 20-23 18-23-18-17-20-9-22V39h28z'
    body += group(line(outline, '#6ad6d1', 4), attrs='class="radar"')
    body += group(path(outline, '#20283c'), 'translate(4 7)') + path(outline, '#95e1c9')
    body += path('M200 39l20 11h18v43l-8 20-13 16-17 13-17-13-13-16-8-20V50h18z','#375777')
    body += path('M200 46v88l15-12 12-15 7-16V54h-16z','#456b88')
    body += path('M200 62l6 13h15l-11 10 4 15-14-8-14 8 4-15-11-10h15z','#ffd581')
    return body + line('M179 110l12 12','#9ee6d3',3)


def print_scene():
    body = backdrop('notes')
    body += rect(143,41,113,49,'#443951') + rect(148,45,103,42,'#a092b9')
    body += rect(155,28,89,54,'#f1e6cf') + rect(169,39,50,4,'#c4b5a7')
    body += path('M126 75h145v7h8v57h-8v7H124v-7h-8V84h10z','#302e41')
    body += rect(123,83,149,51,'#8a9eaa') + rect(128,86,138,7,'#afc6c5')
    body += rect(232,99,25,7,'#35485b') + rect(236,101,7,3,'#92e1b7')
    body += rect(150,113,99,17,'#243446')
    sheet = rect(157,108,85,40,'#f5e7cd') + pixels('RX',164,115,1.7,'#805577')
    sheet += rect(192,116,35,3,'#b0b8ae') + rect(192,123,27,3,'#b0b8ae') + rect(165,136,63,2,'#b0b8ae')
    return body + group(sheet, attrs='class="paper-feed"') + rect(151,106,97,6,'#566578')


def forecast_scene():
    body = backdrop('workshop')
    for x,h in ((65,33),(85,49),(111,65),(137,43),(244,47),(266,69),(288,54),(314,31)):
        body += rect(x,159-h,18,h,'#536879')
        for y in range(164-h,154,10):
            body += rect(x+3,y,3,3,'#c9bb94') + rect(x+11,y,3,3,'#90a8a4')
    body += rect(133,40,136,108,'#293444') + rect(129,36,136,108,'#b7c5af')
    body += rect(136,43,122,94,'#344a58') + pixels('PM2.5',147,53,2.4,'#a8e5d1')
    for y in (89,103,117):
        body += line(f'M147 {y}h98','#4b6974',1)
    body += line('M147 116l12-6 10 4 13-17 12 6 12-12 13 7 12-17 13 6','#ffce8a',3)
    body += group(rect(154,77,2,48,'#8bd6ce'),attrs='class="sensor-scan"')
    return body + rect(190,145,13,12,'#536879') + rect(164,157,67,5,'#9bb1a4')


def midnight_scene():
    body = backdrop('library')
    # The night-side mirror sends a signal across to the daylight gate.
    for x,wall,trim,lit in [(48,'#51436a','#a9a0c9','#c6beff'),(208,'#a7876f','#eac9a0','#ffe8a9')]:
        body += rect(x,111,140,53,wall) + rect(x-4,161,148,5,trim)
        body += path(f'M{x-5} 110l35-31h83l31 31z',trim)
        for col in (12,34,95,117):
            body += rect(x+col,120,12,19,'#39364d') + rect(x+col+3,124,5,10,lit)
    body += path('M93 37h12v6h-7v13h8v6h-15v-5h-7V44h9z','#d9cdff')
    body += rect(293,39,19,19,'#ffda8c') + rect(289,45,27,7,'#ffda8c')
    body += rect(251,117,34,43,'#34334a')
    for x in (252,260,268,276):
        body += group(rect(x,119,4,24,'#edba87'),attrs='class="light-gate"')
    body += rect(128,145,8,14,'#685676') + line('M123 147l15-16','#b5eef1',5)
    body += rect(65,136,10,9,'#d1a4ea') + rect(243,99,10,10,'#92d7c1')
    body += path('M72 140h58l36-36h82','none','class="mirror-beam" stroke="#89efe3" stroke-width="3"')
    return body


def terminal_scene(name='Repository'):
    body=backdrop('terminal')+rect(104,47,195,111,'edge')+rect(100,43,195,111,'steel')+rect(105,58,185,90,'surface')
    body+=line('M118 80l10 8-10 8','aqua',3)+group(rect(140,91,9,3,'pink'),attrs='class="twinkle"')
    return body + label(name,118,125,min(13,250/max(1,len(name))),'ink','class="repo-mark"')


# These entries supply artwork only. The activity feed selects and orders the projects.
TITLES = {
    'feion2/chess-bot_ai-homework': ('Chess Bot', 'A Godot chessboard with AI opponents and replayable games.', chess_scene),
    'hej28/cybersecurity-little-warrior': ('Cybersecurity Little Warrior', 'A game about staying safe online.', shield_scene),
    'hej28/prescription-maker': ('Prescription Maker', 'A prescription workspace with live print previews.', print_scene),
    'hej28/hejs-prescription-maker': ('Hej’s Prescription Maker', 'A macOS simulator for prescriptions and outpatient charts.', rx_scene),
    'jannataktar843408-crypto/pm25-category-forecasting': ('PM2.5 Forecasting', 'Forecasting Beijing air quality one, three and six hours ahead.', forecast_scene),
    'hej28/hejs-pets': ('Hej’s Pets', 'Turn a photo into a pet that wanders across your desktop.', pet_scene),
    'liyouran0820/von-neumann-dreams': ('Midnight Academy', 'Switch worlds and angle mirrors to open logic gates in a campus puzzle game.', midnight_scene),
    'hej28/rle-wiki': ('RLE.wiki','Firsthand accounts of transgender life.',book_scene),
    'hej28/hej-coin': ('Hej Coin','Notes on token development, launch plans and partnerships.',coin_scene),
    'liyouran0820/nailong-university-domains': ('Nailong University','A directory of Nailong domains at universities worldwide.',campus_scene),
    'hej28/nailong-university-domains': ('Nailong University','A directory of Nailong domains at universities worldwide.',campus_scene),
    'hej28/hej28': ('Hej28','My GitHub profile and interactive pixel workshop.',wall_scene),
}


# New repositories can use a matching scene on their first appearance, before any custom caption exists.
ART_RULES = [
    (r'chess', 'feion2/chess-bot_ai-homework'),
    (r'security|cyber|privacy', 'hej28/cybersecurity-little-warrior'),
    (r'prescription|outpatient', 'hej28/hejs-prescription-maker'),
    (r'forecast|air[-_.]?quality|pm2[._]?5', 'jannataktar843408-crypto/pm25-category-forecasting'),
    (r'(?:^|[-_.])pets?(?:$|[-_.])', 'hej28/hejs-pets'),
    (r'wiki|handbook|library', 'hej28/rle-wiki'),
    (r'university|campus', 'liyouran0820/nailong-university-domains'),
    (r'(?:^|[-_.])coin(?:$|[-_.])', 'hej28/hej-coin'),
]


def display_project(repo):
    name = repo['full_name']
    slug = name.lower()
    basename = name.split('/')[1]
    if slug in TITLES:
        title, description, art = TITLES[slug]
    else:
        title, description = basename, name
        match = next((source for pattern, source in ART_RULES if re.search(pattern, basename.lower())), None)
        art = TITLES[match][2] if match else partial(terminal_scene, basename)
    return dict(slug=slug, title=title, description=description, art=art,
                url='https://github.com/' + name, edited=repo['last_edited_at'])
