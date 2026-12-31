# PROTOTYPE - NOT FOR PRODUCTION
# Question: Can a player solve the missing consignment without completing an album?
"""Altıncı Satır • Investigation and stamp folios. See design/story-combined.md."""
from pathlib import Path
import json
import math
import ShiftLayout as L
from RoomWork import processed
from StampStock import ORDINARY, FIRST_WONDER, PER_PAGE

BOOK = json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf-8'))
CHAPTERS = BOOK['chapters']
PIER = {'train', 'bell', 'cabinet'}
SHUTTER = 9
ACQUITTAL = 16
SIGNED = 19
RANG = 20
END = len(CHAPTERS)-1


class ArchiveStory:
    """The investigation owns neither the inventory nor the economic ledger."""

    def __init__(self,c):
        self.data = dict(stage=0,complete=False,revealed=False,answered=False,
                         mill=False,echo=False,shadow=False,seen=[],matched=0,fold=0)
        self.province = 0
        self.focus = None
        self.replay = 0
        self.delay = 0.
        self.shadow = 0.
        self.hint = ''
        self.art = None
        if hasattr(c,'pool'):
            from ArchiveArt import Art
            self.art = Art(c)

    @staticmethod
    def in_platform(g):
        """Check the isolated walkable rail siding, never an archive room."""
        x,y = g.eye[:2]
        return -5660 < x < -4640 and abs(y)<335

    @staticmethod
    def _near(g,place):
        if not place:
            return True
        x,y = g.eye[:2]
        room = BOOK['rooms'].get(place)
        if room:
            if g.active != room:
                return False
            if place != 'shutter':
                x,y = L.local(L.ROOMS[room-1],x,y)
        tx,ty,r = BOOK['landmarks'][place]
        return math.hypot(x-tx,y-ty) < r

    def _missing(self,c):
        d,g = self.data,c.g
        i = d['stage']
        where = CHAPTERS[i][1]
        if where == 'shutter' and c.unlocked<14:
            return 'Önce 14 numaralı odaya ulaş.'
        if i == 4 and (g.intro or g.order):
            return 'Gişe 2’de ilk beş zarfı işle.'
        if i==4 and not d['answered']:
            return 'Gişe 2’de dosyayı kapat ve ikinci zili bekle.'
        if i == SHUTTER and processed(c,14)<1:
            return '14’ten aldığın en az bir zarfın pulunu ayır.'
        if not self._near(g,where):
            if where in PIER and not self.in_platform(g):
                return BOOK['hints']['shutter']
            return BOOK['hints'][where]
        if where=='print':
            echo=g.night.echoes
            if 6 not in echo.visit.seen or echo.active==6:
                return 'Dosyayı kapat. Sütuna doğru yürü, dur ve izin belirmesini bekle.'
        if where in ('wire','shutter'):
            room=BOOK['rooms'][where]
            if g.night.events.active==room:
                return 'Elektriğin geri gelmesini bekle.'
            if room not in g.night.events.finished:
                return ('Dosyayı kapat. Sağdaki süpürgeliğe dön ve teli izle.' if where=='wire'
                        else 'Dosyayı kapat. Kepenge birkaç adım uzaktan bak.')
        return ''

    def restore(self,c):
        """Reapply mutable scenery after restoring the JSON story payload."""
        self.delay = 0.
        self.shadow = 0.
        self.slot_age=0.
        self.focus = None
        self.hint = ''
        if self.art:
            self.art.draw(c,self)

    def exit_slot(self,c):
        if c.page!='postbox':
            return
        self.art.exit_slot(c.g)
        c.page='story'
        c.cursor=0
        # Wait for the restored camera to be sampled before saving its pose.
        c.save_delay=.35

    def tick(self,c,dt):
        """Only local one-shot audio and visuals can advance without an action."""
        g,d = c.g,self.data
        if c.page=='postbox':
            self.art.hold_slot(g)
            old=self.slot_age
            self.slot_age+=dt
            if old<1.65<=self.slot_age:
                g.sound('ShiftWrapper',.24)
            if self.slot_age>=4.2:
                self.exit_slot(c)
        if self.art:
            self.art.draw(c,self)
        self.shadow = max(0.,self.shadow-dt)
        if not g.furnished or c.page or g.sale.busy:
            return
        desk = self._near(g,'desk')
        if desk and getattr(c,'run',1)>1 and not d.get('wrapper') and d['stage']<=3:
            d['wrapper']=True
            g.sound('ShiftWrapper',.15)
        if desk and not d['shadow'] and g.intro==1 and g.order and g.drag>=.5:
            d['shadow']=True
            self.shadow=1.8
            g.sound('PaperTear',.105)
        if g.order:
            return
        if desk and not g.intro and not d['answered']:
            self.delay += dt
            if self.delay >= BOOK['echoDelay']:
                d['answered']=True
                self.delay=0.
                g.sound('CounterBell',.09)
                c.message('Duvarın arkasından ikinci bir zil.  Tab')
        # Room 05 owns the one spatial shred cue, synchronized with its outage.
        if getattr(g,'guide',None) and g.guide.visible:
            return
        clue = ''
        if self.in_platform(g):
            clue = 'Tab   Peron dosyası ve çıkış'
        if not self._missing(c) and CHAPTERS[d['stage']][1]:
            clue='Tab   '+CHAPTERS[d['stage']][0]
        if desk and d['stage']<3:
            clue = 'Tab   Müze dosyası • Gülseren Kaya'
        if self._near(g,'shutter') and d['stage']>SHUTTER:
            clue = 'Tab   Perona gir'
        if clue and not clue in d['seen'] and clue!=self.hint:
            c.message(clue)
            d['seen'].append(clue)
        self.hint = clue

    def _cross(self,c,enter):
        if c.unlocked<14 or self.data['stage']<=SHUTTER:
            return
        if enter and not self._near(c.g,'shutter'):
            return
        if not enter and not self.in_platform(c.g):
            return
        c.go(None)
        c.g.sound('TillLatch',.33)
        c.g.place(tuple(BOOK['arrival' if enter else 'returnPose']))
        c.message('Tab   Peronda incele veya geri dön' if enter else 'Tab   Kanıt dosyası')

    def _advance(self,c,i):
        d,g = self.data,c.g
        if i!=d['stage'] or self._missing(c):
            return
        if i==END:
            c.go(None)
            return
        if i==11:
            # Line up the carriage in world space before accepting the photograph.
            if g.look[1]>-.65:
                c.go(None)
                c.message('Vagon kapısına dönüp Tab menüsünden fotoğrafı kaldır.')
                return
        if i==14:
            d['matched']+=1
            g.sound('TillLatch',.16)
            if d['matched']<len(BOOK['seals']):
                c.go('story')
                return
        d['stage']=i+1
        d['complete']=i+1==END
        if i==END-2 and self.art:
            # Reuse the open dossier's input lock without pushing a history row.
            self.slot_age=0.
            self.art.enter_slot(g)
            c.page='postbox'
            return
        if i==SHUTTER:
            self._cross(c,True)
            return
        if i in (10,16,SIGNED,END-1):
            g.sound('CounterBell',.25)
        elif i in (3,5,11):
            g.sound('TillLatch',.21)
        else:
            g.sound('PaperLift',.16)
        need=self._missing(c)
        if need:
            c.go(None)
            c.message(need+'  Tab')
        else:
            c.go('story')

    def _show_light(self,c):
        if self._can_light(c):
            self.data['revealed']=True
            self.province=len(BOOK['provinces'])
            self.focus=None
            c.go('albumLight')

    def _can_light(self,c):
        return (ACQUITTAL<=self.data['stage']<RANG and
                len(c.g.stock.wonders)==7 and self._near(c.g,'desk'))

    def _new_run(self,c):
        if self.data['complete'] and len(c.g.stock.wonders)==7:
            c.new_game()

    def _read(self,c,n):
        self.replay=n
        c.go('storyRead')

    def _story(self,c,page):
        d,g = self.data,c.g
        i=d['stage']
        if page=='storyLog':
            return 'Kanıt dosyası',[(CHAPTERS[j][0],lambda n=j:self._read(c,n))
                                 for j in range(i)]+[('Bugüne dön',lambda:c.go('story'))]
        if page=='storyRead':
            title,_,lines,_=CHAPTERS[min(i,self.replay)]
            return title,[(l,None) for l in lines.split('|')]+[('Dosyaya dön',lambda:c.go('storyLog'))]
        if page=='storyAgain':
            return 'Yeni tur',[
                ('Yalnızca geliştirmelerini korursun.',None),
                ('Bu turun kapıları ve koleksiyonları sıfırlanır.',None),
                ('Mevcut turda kal',lambda:c.go('story')),
                ('Yeni turu başlat',lambda:self._new_run(c))]
        title,where,lines,action=CHAPTERS[i]
        need=self._missing(c)
        rows=[]
        if self.in_platform(g):
            if where not in PIER:
                rows.append(('Kepenkten 14’e geri dön',lambda:self._cross(c,False)))
            elif need:
                rows.append((need,None))
        if need and where in PIER and self._near(g,'shutter') and i>SHUTTER:
            rows.append(('Perona geri dön',lambda:self._cross(c,True)))
        if need:
            title='Müze Arşivi • Sıradaki kanıt'
            if not rows:
                rows.append((need,None))
        else:
            rows.extend((line,None) for line in lines.split('|'))
            if i==14:
                j=d['matched']
                mark=BOOK['seals'][j]
                rows.append((f'{j+1}/7   Kayıp  {mark:03}   •   Sevk  {mark:03}',None))
                action='Mühürleri eşleştir'
            if self._can_light(c):
                rows.append(('Yedi Harika’yı yeşil lambaya tut',lambda:self._show_light(c)))
            if d['complete'] and len(g.stock.wonders)==7:
                rows.append(('Yeni tur • Yedi Harika',lambda:c.go('storyAgain')))
            rows.append((action,lambda:self._advance(c,i)))
        if self.in_platform(g) and where in PIER:
            rows.append(('14’e geri dön',lambda:self._cross(c,False)))
        if self._near(g,'shutter') and i>SHUTTER and where not in PIER:
            rows.append(('Peronu ziyaret et',lambda:self._cross(c,True)))
        if i:
            rows.append((f'Eski kayıtlar  •  {i}',lambda:c.go('storyLog')))
        rows.append(('Pul albümünü aç',lambda:c.go('album')))
        return title,rows

    def _turn(self,c,index):
        self.focus=None
        self.province=index%(len(BOOK['provinces'])+1)
        c.g.sound('PaperLift',.16)
        c.go('album')

    def _view(self,c,j):
        self.focus=j
        c.go('albumLens')

    def _album(self,c,page):
        final=len(BOOK['provinces'])
        if page=='albumIndex':
            import PrintLedger as Prints
            import ProvinceGallery as Frames
            held=Prints.held(c)
            rows=[]
            for i,city in enumerate(BOOK['provinces']):
                n=sum(ORDINARY+i*PER_PAGE+j in c.album for j in range(PER_PAGE))
                count=sum(Frames.province(s)==i+1 for s in held)
                note=f'   +{count} elde' if count else ''
                rows.append((f'{i+1:02}   {city}   {n}/5    {Frames.area(i+1)}{note}',lambda i=i:self._turn(c,i)))
            return f'İl dizini   {len(c.album)}/405',rows
        if page=='albumLight' and self.data['revealed']:
            return 'Işığa tutulan pullar',[
                (f'{s:03}   {word}',None) for s,word in zip(BOOK['seals'],BOOK['words'])
            ]+[('Yaprağı indir',lambda:c.go('story'))]
        wonder=self.province==final
        marks=BOOK['wonders'] if wonder else BOOK['themes']
        start=FIRST_WONDER if wonder else ORDINARY+self.province*PER_PAGE
        collected=c.g.stock.wonders if wonder else c.album
        title='Yedi Harika' if wonder else f"{self.province+1:02}   {BOOK['provinces'][self.province]}"
        n=sum(start+j in collected for j in range(len(marks)))
        if page=='albumLens' and self.focus is not None:
            mag=BOOK['magnifier'][c.level('lens')+1]
            return title,[(marks[self.focus],None),(f'Büyütme   {mag:g}×',None),
                         ('Sayfaya dön',lambda:self._turn(c,self.province))]
        rows=[]
        for j,label in enumerate(marks):
            ok=start+j in collected
            rows.append((f'{j+1}. {label}' + ('   •' if ok else '   —'),
                         (lambda j=j:self._view(c,j)) if ok else None))
        if wonder and self._can_light(c):
            rows.append(('Yeşil lambaya tut',lambda:self._show_light(c)))
        rows.extend([('İl dizini',lambda:c.go('albumIndex')),
                     ('Sonraki sayfa',lambda:self._turn(c,self.province+1)),
                     ('Önceki sayfa',lambda:self._turn(c,self.province-1))])
        if not wonder:
            rows.append(('Yedi Harika',lambda:self._turn(c,final)))
        rows.append(('Kanıt dosyası',lambda:c.go('story')))
        return f'{title}   {n}/{len(marks)}',rows

    def menu(self,c,page):
        """Return visible choices. Contents are derived from the live collection."""
        return self._album(c,page) if page.startswith('album') else self._story(c,page)
