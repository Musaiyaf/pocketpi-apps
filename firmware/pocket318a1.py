"""Orange Pi Zero 2W, PocketPi portrait ILI9341 + XPT2046. Debian libgpiod 1.x."""
import time,json,math,statistics,os
from pathlib import Path
from contextlib import ExitStack
from PIL import Image,ImageDraw
out=Path(__file__).resolve().with_name('phone_touch.json')

def pixel(m,x,y):
    return tuple(round(a*x+b*y+c) for a,b,c in m)

from PIL import ImageFont
from functools import lru_cache
import shutil
@lru_cache(48)
def font(size):
    try:return ImageFont.truetype('DejaVuSans.ttf',size)
    except OSError:return ImageFont.load_default()

class Phone:
    def __init__(self):
        self.page='Home'
        self.start=None
        self.elapsed=0
        self.buttons=[]
        self.exit=False
        self.dim=False
        self.total=None
        self.op=None
        self.val='0'
        self.fresh=True
    def calc(self,k):
        if k=='C' or self.val=='Error':
            self.val='0'
            self.total=self.op=None
            self.fresh=True
            return
        if k in '0123456789.':
            if self.fresh:self.val='0'
            self.fresh=False
            if len(self.val)>=10 or (k=='.' and '.' in self.val):return
            self.val=k if self.val=='0' and k!='.' else self.val+k
            return
        n=float(self.val)
        if self.op and not self.fresh:
            try:
                a=self.total
                n={'+':lambda:a+n,'-':lambda:a-n,'/':lambda:a/n,'*':lambda:a*n}[self.op]()
                if not math.isfinite(n):raise ArithmeticError
            except ArithmeticError:
                self.val='Error'
                self.op=None
                return
        self.val=format(n,'.8g')
        self.total=n
        self.fresh=True
        self.op=None if k=='=' else k
    def tap(self,x,y):
        for l,t,r,b,k in self.buttons:
            if l<=x<r and t<=y<b:
                if k=='Exit':self.exit=True
                elif k=='Home':self.page=k
                elif k=='Theme':self.dim=not self.dim
                elif k=='Reset':self.start=None; self.elapsed=0
                elif k=='Start':
                    if self.start is None:self.start=getattr(self,'touch_begin',None) or time.monotonic()
                elif k=='Pause':
                    if self.start is not None:
                        self.elapsed+=max(0,(getattr(self,'touch_begin',None) or time.monotonic())-self.start)
                        self.start=None
                elif self.page=='Calculator':self.calc(k)
                else:self.page=k
                break
    def draw(self):
        self.buttons=[]
        bg='#10172b' if not self.dim else '#000000'
        ink='#f6faff'
        mint='#60efd2'
        im=Image.new('RGB',(240,320),bg)
        d=ImageDraw.Draw(im)
        def label(x,y,s,z=15,c=ink):
            f=font(z)
            box=d.textbbox((0,0),s,font=f)
            d.text((x-(box[2]+box[0])/2,y-(box[3]+box[1])/2),s,font=f,fill=c)
        def btn(x,y,w,h,k,color='#233352',title=None,z=15):
            d.rounded_rectangle((x,y,x+w-1,y+h-1),10,fill=color)
            self.buttons.append((x,y,x+w,y+h,k))
            label(x+w/2,y+h/2,title or k,z)
        try: wifi=Path('/sys/class/net/wlan0/operstate').read_text().strip()=='up'
        except OSError:wifi=False
        label(47,16,'POCKET PI',12,mint)
        label(192,16,'Wi-Fi up' if wifi else 'Offline',12)
        if self.page=='Home':
            label(120,62,time.strftime('%H:%M'),44)
            label(120,102,time.strftime('%a, %d %b'),15,'#b4c9e7')
            for i,(k,s,c) in enumerate([('Calculator','+ / =','#15695f'),('Stopwatch','00:00','#394c91'),('Settings','o--o','#814325')]):
                x=10+113*(i%2)
                y=126+73*(i//2)
                btn(x,y,107,67,k,c,' ')
                label(x+53,y+20,s,20)
                label(x+53,y+47,k,14)
            btn(10,276,220,38,'Exit',title='Exit to PuTTY')
        else:
            label(120,46,self.page,19,mint)
            btn(10,276,220,38,'Home')
            if self.page=='Calculator':
                label(137,82,self.val,18)
                for i,k in enumerate('789/456*123-0.=+'):
                    btn(10+56*(i%4),106+42*(i//4),52,39,k,'#15695f' if k in '/*-+=' else '#233352',z=18)
                btn(10,66,32,32,'C','#93404b')
            if self.page=='Settings':
                btn(10,105,220,57,'Theme',title='Switch to '+('navy' if self.dim else 'black'))
                label(120,192,'Theme resets on exit',13)
            if self.page=='Stopwatch':
                running=self.start is not None
                total=self.elapsed+(time.monotonic()-self.start if running else 0)
                secs,tenth=divmod(int(max(0,total)*10),10)
                hours,rest=divmod(secs,3600)
                minutes,seconds=divmod(rest,60)
                stamp=f'{hours:02}:{minutes:02}:{seconds:02}.{tenth}'
                label(120,122,stamp,32 if hours<100 else 25)
                label(120,162,'Running' if running else 'Paused' if self.elapsed else 'Ready',14,mint)
                btn(10,195,107,54,'Pause' if running else 'Start','#15695f',title='Pause' if running else 'Resume' if self.elapsed else 'Start')
                btn(123,195,107,54,'Reset')
        return im

import pwd, textwrap
from PIL import ImageOps

@lru_cache(None)
def sky():
    a,b,sun,near,far=('#122447','#e49394','#ffdfa8','#102341','#574871')
    im=ImageOps.colorize(Image.linear_gradient('L').resize((240,320)),a,b)
    d=ImageDraw.Draw(im)
    d.ellipse((150,65,212,127),fill=sun)
    for x,y in [(12,47),(26,83),(101,30),(155,42),(217,60),(210,32),(114,92)]:
        d.point((x,y),'white')
    d.polygon([(0,111),(44,83),(64,97),(74,94),(117,125),(158,102),(181,113),(211,96),(240,108),(240,320),(0,320)],far)
    d.polygon([(0,106),(42,128),(77,118),(96,124),(131,112),(165,135),(240,102),(240,320),(0,320)],near)
    return im

@lru_cache(48)
def icon(name):
    if name.startswith('App:'):return tile20(name)
    if name in ("Gallery","Music","Video","Browser","App Store","Converter","Dictionary","Tasks","Doc Reader"):return tile20(name)
    im=Image.new('RGBA',(96,96))
    d=ImageDraw.Draw(im)
    white='#ffffff'
    c=dict(Zero='#008f88',Terminal='#255865',Power='#bc4252',Notes='#f4aa27',Files='#388bef',Clock='#e8f4ff',Calculator='#1bb090',Settings='#59748d',Lock='#304765',Calendar='#f25871')[name]
    d.rounded_rectangle((2,2,93,93),29,c)
    if name=='Zero':
        d.rounded_rectangle((16,18,80,58),6,white)
        d.rectangle((23,25,73,51),'#084556')
        for y in (67,77):
            for x in range(21,78,11):d.rectangle((x,y,x+5,y+4),white)
    elif name=='Terminal':
        d.line([(18,29),(37,48),(18,67)],white,6)
        d.line((46,66,72,66),white,6)
    elif name=='Power':
        d.arc((20,22,76,78),-55,235,white,6)
        d.line((48,14,48,47),white,6)
    elif name=='Notes':
        d.rounded_rectangle((25,17,71,78),6,white)
        for y in (32,45,58):d.line((33,y,61 if y!=58 else 51,y),c,4)
    elif name=='Files':
        d.rounded_rectangle((15,26,49,60),6,'#ffc559')
        d.rounded_rectangle((15,35,80,71),6,'#ffe28a')
    elif name=='Clock':
        d.ellipse((14,14,81,81),'#244688')
        d.line((48,23,48,48,65,59),white,6)
        d.ellipse((43,43,53,53),'#ff9756')
    elif name=='Calculator':
        d.line((20,32,42,32),white,5);d.line((31,21,31,43),white,5)
        d.line((54,32,76,32),white,5)
        for y in (56,67):d.line((54,y,76,y),white,5)
        d.line((23,53,39,69),white,5);d.line((39,53,23,69),white,5)
    elif name=='Settings':
        for x,y in [(35,27),(60,48),(40,69)]:
            d.line((20,y,76,y),white,4);d.ellipse((x-8,y-8,x+8,y+8),white)
    elif name=='Lock':
        d.arc((31,18,64,57),180,360,white,6)
        d.rounded_rectangle((24,37,71,73),7,white)
        d.ellipse((44,49,51,60),c)
    elif name=='Calendar':
        d.rounded_rectangle((18,25,77,73),6,white)
        for x in (30,48,66):
            for y in (44,59):d.ellipse((x-4,y-4,x+4,y+4),c)
    return im.resize((46,46),Image.Resampling.LANCZOS)

class Launcher(Phone):
    def __init__(self,home):
        super().__init__()
        self.home=home
        self.index=self.offset=0
        self.note=home/'.pocket-note.txt'
        self.msg=''
        self.text=self.note.read_text()[:500] if self.note.is_file() else ''
        self.shift=self.symbol=False
        self.folder=home
        self.rows=[]
    def files(self,path):
        items=sorted((p for p in path.iterdir() if not p.name.startswith('.') and not p.is_symlink()),key=lambda p:(not p.is_dir(),p.name.casefold()))
        self.folder=path
        self.rows=items
        self.offset=0
    def gesture(self,a,b):
        dx,dy=b[0]-a[0],b[1]-a[1]
        if self.page=='Lock':
            if dy<-40 or (a[1]>250 and abs(dy)<18):self.page='Home'
        elif self.page=='Home' and abs(dx)>35 and abs(dx)>abs(dy):
            self.index^=1
        elif self.page=='Files' and abs(dy)>35:
            self.scrolldir(1 if dy<0 else -1)
        elif max(abs(dx),abs(dy))<22:self.tap(*a)
    def scrolldir(self,direction):
        self.offset=max(0,min(((len(self.rows)-1)//5)*5,self.offset+direction*5))
    def tap(self,x,y):
        k=next((k for l,t,r,b,k in self.buttons if l<=x<r and t<=y<b),None)
        if k is None:return
        self.msg=''
        try:
            if k=='Home':self.page='Home'
            elif k=='Exit':self.exit=True
            elif k=='Next':self.index^=1
            elif self.page=='Home':
                if k=='Files':self.files(self.home)
                self.page=k
            elif self.page=='Notes':
                if k=='Save':
                    import tempfile
                    with tempfile.NamedTemporaryFile('w',dir=self.home,delete=False) as f:f.write(self.text)
                    os.replace(f.name,self.note)
                    self.msg='Saved'
                elif k=='Del':self.text=self.text[:-1]
                elif k=='Shift':self.shift=not self.shift
                elif k=='123' or k=='ABC':self.symbol=not self.symbol
                elif len(self.text)<500:
                    self.text+=' ' if k=='Space' else k
                    self.shift=False
            elif self.page=='Files':
                if k=='Up':self.files(self.folder.parent if self.folder!=self.home else self.home)
                elif k in ('Prev','More'):self.scrolldir(1 if k=='More' else -1)
                else:
                    p=self.rows[k]
                    if p.is_dir():self.files(p)
                    else:self.msg=f'{p.stat().st_size:,} bytes'
            else:super().tap(x,y)
        except OSError:self.msg='Access error'
    def draw(self):
        if self.page in ('Stopwatch','Calculator'):return super().draw()
        self.buttons=[]
        im=sky().copy() if self.page in ('Home','Lock') else Image.new('RGB',(240,320),'#0d1c31')
        d=ImageDraw.Draw(im)
        def txt(x,y,s,z=14,c='white'):
            f=font(z)
            l,t,r,b=d.textbbox((0,0),s,font=f)
            d.text((x-(l+r)/2,y-(t+b)/2),s,font=f,fill=c)
        def button(x,y,w,h,k,title=None,color='#28405b',z=14):
            self.buttons.append((x,y,x+w,y+h,k))
            d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),min(10,h//4),color)
            txt(x+w/2,y+h/2,str(k) if title is None else title,z)
        try:online=Path('/sys/class/net/wlan0/operstate').read_text().strip()=='up'
        except OSError:online=False
        txt(40,13,'PocketPi',12)
        txt(202,13,'Wi-Fi' if online else 'Offline',12)
        if self.page in ('Home','Lock'):
            txt(79,56,time.strftime('%H:%M'),39)
            txt(78,89,time.strftime('%a, %d %b'),14)
            if self.page=='Lock':
                txt(120,223,'Swipe up to open',16)
                button(35,257,170,48,'Home','Unlock')
                return im
            names=[['Zero','Notes','Files'],['Calendar',None,'Lock'],['Clock',None,'Power']][self.index]+['Calculator','Terminal','Settings']
            for j,k in enumerate(names):
                if k is None:continue
                x=40+80*(j%3)
                y=150+76*(j//3)
                pic=icon('Clock' if k=='Stopwatch' else k)
                im.paste(pic,(x-23,y-23),pic)
                txt(x,y+34,k,13)
                self.buttons.append((x-39,y-30,x+39,y+43,k))
            for j in range(3):
                x=104+j*16
                d.ellipse((x-2,269,x+2,273),'white' if j==self.index else '#65859c')
            self.buttons.append((40,267,200,278,'Next'))
            return im
        txt(120,38,self.page,19)
        button(6,278,228,40,'Home')
        if self.page=='Clock':
            txt(120,105,time.strftime('%H:%M:%S'),34)
            date=time.strftime('%A, %d %B')
            txt(120,148,date if d.textlength(date,font=font(15))<=224 else time.strftime('%a, %d %b'),15)
            button(18,192,204,52,'Stopwatch')
        elif self.page=='Settings':
            for i,k in enumerate(['Lock','Exit']):
                button(12,56+i*54,216,49,k,'Exit to PuTTY' if k=='Exit' else k)
        elif self.page=='Calendar':
            import calendar
            t=time.localtime()
            txt(120,66,time.strftime('%B %Y'),16)
            for j,ch in enumerate('MTWTFSS'):txt(24+32*j,92,ch,12,'#69e5c9')
            for i,row in enumerate(calendar.monthcalendar(t.tm_year,t.tm_mon)):
                for j,v in enumerate(row):
                    if v:
                        x,y=24+j*32,119+i*27
                        if v==t.tm_mday:d.ellipse((x-12,y-12,x+12,y+12),'#147c73')
                        txt(x,y,str(v))
        elif self.page=='Files':
            txt(120,61,self.msg or self.folder.name[:23],13,'#69e5c9')
            for j,p in enumerate(self.rows[self.offset:self.offset+5]):
                button(6,75+32*j,228,32,self.offset+j,('> ' if p.is_dir() else '')+p.name[:20],z=13)
            for i,k in enumerate(['Prev','Up','More']):button(6+76*i,238,76,37,k)
        elif self.page=='Notes':
            lines=textwrap.wrap(self.text+'|',24,replace_whitespace=False) or ['|']
            for j,s in enumerate(lines[-3:]):txt(120,63+16*j,s,13)
            txt(53,116,self.msg or f'{len(self.text)}/500',13,'#69e5c9')
            button(130,101,104,32,'Save',color='#15766e')
            rows=['1234567890','.,?!:;@/-','()+=#%_'] if self.symbol else ['qwertyuiop','asdfghjkl','zxcvbnm']
            for i,row in enumerate(rows):
                for j,ch in enumerate(row):
                    button(120-len(row)*12+24*j,135+i*34,24,34,ch.upper() if self.shift else ch,z=15)
            for x,w,k in [(0,54,'ABC' if self.symbol else '123'),(54,54,'Shift'),(108,78,'Space'),(186,54,'Del')]:
                button(x,238,w,38,k,z=13)
        return im

import subprocess as sp, socket, re, signal, struct, fcntl, termios, pty, sys
try:import pyte
except ImportError:
    if '--check' not in sys.argv and '--verify' not in sys.argv:raise
    pyte=None

WIFI_IFACE='wlan0'
WIFI_CONFIG=Path('/etc/NetworkManager/system-connections')
def nm_split(line):
    fields=[];part=[];escaped=False
    for c in line:
        if escaped:part.append(c);escaped=False
        elif c=='\\':escaped=True
        elif c==':':fields.append(''.join(part));part=[]
        else:part.append(c)
    if escaped:part.append('\\')
    fields.append(''.join(part))
    return fields
def wifi_nm(call,*args):
    return call('/usr/bin/nmcli',*args).strip('\n')
def wifi_profiles(call):
    res=[]
    for line in wifi_nm(call,'-t','-e','yes','-f','UUID,TYPE,NAME','connection','show').splitlines():
        a=nm_split(line)
        if len(a)==3 and a[1] in ('wifi','802-11-wireless') and re.fullmatch('[0-9a-fA-F-]{36}',a[0]):res.append([a[0],a[2][:100]])
    return res[:64]
def wifi_active(call):
    for line in wifi_nm(call,'-t','-e','yes','-f','UUID,DEVICE','connection','show','--active').splitlines():
        a=nm_split(line)
        if len(a)==2 and a[1]==WIFI_IFACE:return a[0]
    return ''
def wifi_security(s):
    v=s.upper().strip()
    if v in ('','--','NONE'):return 'open'
    if '802.1X' in v or 'EAP' in v or 'WEP' in v or 'OWE' in v:return 'unsupported'
    if 'WPA3' in v and 'WPA2' not in v and 'WPA1' not in v:return 'sae'
    if 'WPA' in v:return 'wpa-psk'
    return 'unsupported'
def wifi_scan(call,rescan):
    data=wifi_nm(call,'-w','15','-t','-e','yes','-f','IN-USE,SSID,SIGNAL,SECURITY','device','wifi','list','ifname',WIFI_IFACE,'--rescan','yes' if rescan else 'no')
    by={}
    for line in data.splitlines():
        a=nm_split(line)
        if len(a)!=4 or not a[1] or a[1]=='--':continue
        active,name,signal,security=a
        if not signal.isdigit():continue
        try:
            if not 1<=len(name.encode('utf8'))<=32 or not name.isprintable():continue
        except UnicodeError:continue
        n={'ssid':name,'signal':max(0,min(100,int(signal))),'security':security[:60],'active':active=='*'}
        old=by.get((name,security))
        if old is None or n['active'] or not old['active'] and n['signal']>old['signal']:by[(name,security)]=n
    return sorted(by.values(),key=lambda n:(not n['active'],-n['signal'],n['ssid'].casefold()))[:64]
def wifi_report(call,scan=False):
    radio=wifi_nm(call,'radio','wifi').strip()=='enabled'
    profiles=wifi_profiles(call)
    active=wifi_active(call)
    info={}
    for line in wifi_nm(call,'-t','-e','yes','-f','GENERAL.STATE,GENERAL.CONNECTION,GENERAL.HWADDR,IP4.ADDRESS,IP4.GATEWAY,IP4.DNS','device','show',WIFI_IFACE).splitlines():
        a=nm_split(line)
        if len(a)==2:
            key=a[0].split('[')[0]
            if key not in info:info[key]=a[1][:120]
    scan_error=''
    try:aps=wifi_scan(call,scan) if radio else []
    except (OSError,sp.SubprocessError):aps=[];scan_error='Scan unavailable; try again'
    name=next((p[1] for p in profiles if p[0]==active),'')
    return dict(wifi=True,radio='enabled' if radio else 'disabled',profiles=profiles,active=active,connection=name,details=info,networks=aps,message=scan_error)
def keyfile_value(s):
    # GLib keyfile escaping, including leading and trailing spaces.
    return s.replace('\\','\\\\').replace(' ','\\s').replace('\t','\\t')
def wifi_new_profile(call,ssid,kind,password,hidden=False):
    if not isinstance(ssid,str) or not 1<=len(ssid.encode('utf-8'))<=32 or not ssid.isprintable():raise ValueError('Invalid network name')
    if kind not in ('open','wpa-psk','sae'):raise ValueError('Unsupported security')
    if not isinstance(password,str) or not password.isascii() or any(ord(c)<32 or ord(c)>126 for c in password):raise ValueError('Invalid password')
    if kind=='wpa-psk' and not (8<=len(password)<=63 or re.fullmatch('[0-9a-fA-F]{64}',password)):raise ValueError('Use 8–63 characters or 64 hex digits')
    if kind=='sae' and not 1<=len(password)<=63:raise ValueError('Use a 1–63 character password')
    if kind=='open' and password:raise ValueError('Open network needs no password')
    old=wifi_active(call)
    uid=str(uuid4())
    dest=WIFI_CONFIG/('pocketpi-'+uid+'.nmconnection')
    # Encode SSID as a byte list, a documented NetworkManager keyfile form.
    ssid_bytes=''.join(str(b)+';' for b in ssid.encode('utf8'))
    text='[connection]\nid='+keyfile_value(ssid)+'\nuuid='+uid+'\ntype=wifi\ninterface-name='+WIFI_IFACE+'\nautoconnect=false\n\n[wifi]\nmode=infrastructure\nssid='+ssid_bytes+'\n'
    if hidden:text+='hidden=true\n'
    if kind!='open':text+='\n[wifi-security]\nkey-mgmt='+kind+'\npsk='+keyfile_value(password)+'\n'
    text+='\n[ipv4]\nmethod=auto\n\n[ipv6]\nmethod=auto\n'
    created=False;loaded=False
    try:
        fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600);created=True
        with os.fdopen(fd,'w') as f:
            f.write(text);f.flush();os.fsync(f.fileno())
        wifi_nm(call,'connection','load',str(dest));loaded=True
        wifi_nm(call,'-w','25','connection','up','uuid',uid,'ifname',WIFI_IFACE)
    except (OSError,sp.SubprocessError):
        if loaded:
            try:wifi_nm(call,'connection','delete','uuid',uid)
            except (OSError,sp.SubprocessError):pass
        if created:
            try:dest.unlink(missing_ok=True)
            except OSError:pass
        if old and re.fullmatch('[0-9a-fA-F-]{36}',old):
            try:
                if wifi_active(call)!=old:wifi_nm(call,'-w','15','connection','up','uuid',old,'ifname',WIFI_IFACE)
            except (OSError,sp.SubprocessError):pass
        raise ValueError('Connection failed; check password or signal') from None
    try:wifi_nm(call,'connection','modify','uuid',uid,'connection.autoconnect','yes')
    except (OSError,sp.SubprocessError):return 'Connected; auto-connect not enabled'
    return 'Connected'
def wifi_action(req,call):
    if not isinstance(req,dict):raise ValueError('Invalid request')
    op=req.get('wifi')
    msg=''
    if op in ('status','scan'):pass
    elif op in ('on','off'):wifi_nm(call,'radio','wifi',op);msg='Wi-Fi '+('enabled' if op=='on' else 'disabled')
    elif op=='disconnect':
        wifi_nm(call,'-w','12','device','disconnect',WIFI_IFACE);msg='Disconnected'
    elif op in ('saved','forget'):
        uid=req.get('uuid')
        if not isinstance(uid,str) or uid not in {p[0] for p in wifi_profiles(call)}:raise ValueError('Unknown Wi-Fi profile')
        if op=='saved':wifi_nm(call,'-w','25','connection','up','uuid',uid,'ifname',WIFI_IFACE);msg='Connected'
        else:wifi_nm(call,'connection','delete','uuid',uid);msg='Network forgotten'
    elif op=='new':
        msg=wifi_new_profile(call,req.get('ssid'),req.get('kind'),req.get('password',''),req.get('hidden') is True)
    else:raise ValueError('Invalid Wi-Fi request')
    result=wifi_report(call,op in ('scan','on'))
    if msg:result['message']=msg
    return result

def quick_action(req,call):
    """Small, fixed-command quick-panel requests. No Wi-Fi scan on status."""
    if not isinstance(req,dict):raise ValueError('Invalid request')
    op=req.get('quick')
    if op not in ('status','wifi-on','wifi-off','bt-on','bt-off'):raise ValueError('Unknown quick control')
    errors=[]
    if op in ('wifi-on','wifi-off'):
        try:wifi_nm(call,'radio','wifi',op[5:])
        except (OSError,sp.SubprocessError):errors.append('Wi-Fi change failed')
    bt=None
    if op in ('bt-on','bt-off'):
        try:bt=settings_action({'settings':op},call)
        except (OSError,sp.SubprocessError):errors.append('Bluetooth change failed')
    radio='unavailable';name=''
    try:
        value=wifi_nm(call,'radio','wifi').strip()
        if value in ('enabled','disabled'):radio=value
        if radio=='enabled':
            try:
                name=wifi_nm(call,'-g','GENERAL.CONNECTION','device','show',WIFI_IFACE).strip()
                name='' if name=='--' else ''.join(c for c in name if c.isprintable())[:80]
            except (OSError,sp.SubprocessError):pass
    except (OSError,sp.SubprocessError):errors.append('Wi-Fi status unavailable')
    if bt is None:
        try:bt=settings_action({'settings':'bt-status'},call)
        except (OSError,sp.SubprocessError):bt={'bluetooth':'unavailable'}
    if op=='bt-on' and bt.get('bluetooth')!='yes':errors.append('Bluetooth unavailable')
    return {'quick':True,'radio':radio,'connection':name,'bluetooth':bt.get('bluetooth','unavailable'),
            'bt_info':bt,'error':' · '.join(errors)}

# Temporary Bluetooth discovery and incoming pairing sessions.
def bt42_packet(server,fields):
    server.send(json.dumps(fields,ensure_ascii=True).encode())

def bt42_command(server,seconds=0):
    if not select.select([server],[],[],seconds)[0]:return {}
    data=server.recv(4096)
    if not data:return {'closed':True}
    try:
        msg=json.loads(data)
        return msg if isinstance(msg,dict) else {}
    except (ValueError,UnicodeError):return {}

def bt42_scan(server,req,rpc,objects,listing,base,adapter,Gio):
    token=req.get('session','');deadline=time.monotonic()+30
    own=False;msg='Scan complete';latest=[]
    try:
        try:rpc(base,adapter,'StartDiscovery');own=True
        except Exception as e:
            if Gio.DBusError.get_remote_error(e)!='org.bluez.Error.InProgress':raise
        while True:
            latest=listing(objects())[:48]
            left=max(0,math.ceil(deadline-time.monotonic()))
            bt42_packet(server,dict(bt_update=True,session=token,mode='scan',devices=latest,seconds=left))
            if not left:break
            cmd=bt42_command(server,min(1.0,max(0,deadline-time.monotonic())))
            if cmd.get('closed') or cmd.get('bt-stop')==token and token:
                msg='Scan stopped';break
    finally:
        if own:
            try:rpc(base,adapter,'StopDiscovery')
            except Exception:pass
    return latest,msg

def bt42_incoming(server,req,bus,rpc,objects,listing,base,adapter,dev,Gio,GLib):
    agent='/org/pocketpi/Incoming42';manager='org.bluez.AgentManager1';manager_path='/org/bluez'
    properties='org.freedesktop.DBus.Properties';token=req.get('session','')
    old=objects()[base][adapter]
    label=str(old.get('Alias') or old.get('Name') or 'Orange Pi')[:64]
    owner=bus.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','GetNameOwner',GLib.Variant('(s)',('org.bluez',)),None,0,3000,None).unpack()[0]
    signatures={'RequestConfirmation':'ou','RequestAuthorization':'o','DisplayPasskey':'ouq','DisplayPinCode':'os','AuthorizeService':'os','RequestPinCode':'o','RequestPasskey':'o','Cancel':'','Release':''}
    returns={'RequestPinCode':'s','RequestPasskey':'u'}
    xml='<node><interface name="org.bluez.Agent1">'+''.join('<method name="'+k+'">'+''.join('<arg type="'+v+'" direction="in"/>' for v in sig)+('<arg type="'+returns[k]+'" direction="out"/>' if k in returns else '')+'</method>' for k,sig in signatures.items())+'</interface></node>'
    node=Gio.DBusNodeInfo.new_for_xml(xml)
    deadline=time.monotonic()+60
    pending=None;target=None;accepted=False;registered=False;enabled=False;released=False
    msg='Pairing timed out'
    def set_prop(name,sig,val):
        rpc(base,properties,'Set',GLib.Variant('(ssv)',(adapter,name,GLib.Variant(sig,val))))
    def reject(reason):
        nonlocal pending
        if pending:
            inv,_,_=pending;pending=None
            inv.return_dbus_error('org.bluez.Error.Rejected',reason)
    def agent_call(conn,sender,obj,iface,method,params,reply):
        nonlocal pending,target,accepted,released
        if sender!=owner:
            reply.return_dbus_error('org.bluez.Error.Rejected','Invalid sender');return
        if method in ('Release','Cancel'):
            reject('Pairing cancelled by device');reply.return_value(None)
            if method=='Release':released=True
            return
        if method not in ('RequestConfirmation','RequestAuthorization') or pending is not None or accepted or not enabled or time.monotonic()>=deadline:
            reply.return_dbus_error('org.bluez.Error.Rejected','Pairing not approved');return
        args=params.unpack()
        try:
            row=next((r for r in listing(objects()) if r['path']==args[0] and not r['paired']),None)
            if not row:raise ValueError('Unknown device')
            code=str(int(args[1])).zfill(6) if method=='RequestConfirmation' else ''
            prompt=os.urandom(12).hex()
            pending=(reply,prompt,time.monotonic()+min(25,max(0,deadline-time.monotonic())))
            target=row['path']
            bt42_packet(server,dict(bt_prompt=prompt,code=code,mac=row['mac'],name=row['name'],display=False,incoming=True,session=token))
        except Exception:
            if pending:reject('Pairing unavailable')
            else:reply.return_dbus_error('org.bluez.Error.Rejected','Pairing unavailable')
    handle=bus.register_object(agent,node.interfaces[0],agent_call,None,None)
    try:
        rpc(manager_path,manager,'RegisterAgent',GLib.Variant('(os)',(agent,'DisplayYesNo')));registered=True
        rpc(manager_path,manager,'RequestDefaultAgent',GLib.Variant('(o)',(agent,)))
        # Limit the exposure even if the UI or broker is unexpectedly stopped.
        set_prop('DiscoverableTimeout','u',60)
        set_prop('PairableTimeout','u',60)
        set_prop('Pairable','b',True)
        set_prop('Discoverable','b',True);enabled=True
        deadline=time.monotonic()+60
        context=GLib.MainContext.default()
        next_update=0
        while time.monotonic()<deadline and not released:
            while context.pending():context.iteration(False)
            now=time.monotonic()
            if now>=next_update:
                data=objects()
                if accepted and target and data.get(target,{}).get(dev,{}).get('Paired'):
                    msg='Pairing completed';break
                bt42_packet(server,dict(bt_update=True,session=token,mode='incoming',adapter_name=label,seconds=max(0,math.ceil(deadline-now)),devices=listing(data)[:48],accepted=accepted,prompt_active=bool(pending)))
                next_update=now+0.8
            if pending and now>=pending[2]:
                reject('Approval timed out');msg='Approval timed out';break
            cmd=bt42_command(server,.10)
            if cmd.get('closed') or cmd.get('bt-stop')==token and token:
                msg='Pairing cancelled';break
            if pending:
                if cmd.get('accept')==pending[1]:
                    inv,_,_=pending;pending=None;accepted=True;inv.return_value(None)
                elif cmd.get('reject')==pending[1]:
                    reject('Pairing declined');msg='Pairing declined';break
    finally:
        enabled=False
        reject('Pairing window closed')
        if target and msg!='Pairing completed':
            try:
                if not objects().get(target,{}).get(dev,{}).get('Paired'):rpc(target,dev,'CancelPairing',ms=1500)
            except Exception:pass
        # Close discoverability and put the normal pairing settings back.
        for name,sig,val in (('Discoverable','b',False),('Pairable','b',bool(old.get('Pairable',False))),('PairableTimeout','u',int(old.get('PairableTimeout',0))),('DiscoverableTimeout','u',int(old.get('DiscoverableTimeout',180)))):
            try:set_prop(name,sig,val)
            except Exception:pass
        if registered:
            try:rpc(manager_path,manager,'UnregisterAgent',GLib.Variant('(o)',(agent,)))
            except Exception:pass
        bus.unregister_object(handle)
    return msg

BT_OPS=('bt-list','bt-scan','bt-incoming','bt-pair','bt-connect','bt-disconnect','bt-forget')
def bt_manager(req,server):
    import select
    try:from gi.repository import Gio,GLib
    except ImportError:return {'settings':True,'error':'Install python3-gi and gir1.2-glib-2.0'}
    op=req['settings'];mac=req.get('mac','')
    if op not in BT_OPS:raise ValueError('Unknown action')
    if op not in ('bt-list','bt-scan','bt-incoming') and not re.fullmatch(r'(?:[A-F0-9]{2}:){5}[A-F0-9]{2}',mac):raise ValueError('Bad address')
    bus=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
    def rpc(path,iface,method,args=None,ms=6000):
        return bus.call_sync('org.bluez',path,iface,method,args,None,0,ms,None).unpack()
    def objects():return rpc('/','org.freedesktop.DBus.ObjectManager','GetManagedObjects')[0]
    devices=objects();adapter='org.bluez.Adapter1';dev='org.bluez.Device1'
    base=next((p for p in sorted(devices) if devices[p].get(adapter,{}).get('Powered')),None)
    if not base:return {'settings':True,'bluetooth':'no','devices':[],'error':'Turn Bluetooth on first'}
    def listing(data):
        rows=[]
        for path,obj in data.items():
            d=obj.get(dev,{})
            addr=d.get('Address','').upper()
            if d.get('Adapter')!=base or not re.fullmatch(r'(?:[A-F0-9]{2}:){5}[A-F0-9]{2}',addr):continue
            label=''.join(c for c in (d.get('Alias') or d.get('Name') or addr) if c.isprintable())[:40]
            rows.append(dict(mac=addr,name=label or addr,paired=bool(d.get('Paired')),connected=bool(d.get('Connected')),path=path))
        return sorted(rows,key=lambda r:(not r['paired'],not r['connected'],r['name'].replace('-',':').upper()==r['mac'],r['name'].lower()))
    def pair(path):
        agent='/org/pocketpi/Pair';manager='org.bluez.AgentManager1'
        signatures={'RequestConfirmation':'ou','RequestAuthorization':'o','DisplayPasskey':'ouq','DisplayPinCode':'os','Cancel':'','Release':''}
        xml='<node><interface name="org.bluez.Agent1">'+''.join('<method name="'+k+'">'+''.join('<arg type="'+t+'" direction="in"/>' for t in sig)+'</method>' for k,sig in signatures.items())+'</interface></node>'
        owner=bus.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','GetNameOwner',GLib.Variant('(s)',('org.bluez',)),None,0,3000,None).unpack()[0]
        def agent_call(conn,sender,obj,iface,method,params,reply):
            def deny():reply.return_dbus_error('org.bluez.Error.Rejected','Pairing declined')
            if sender!=owner:return deny()
            if method in ('Release','Cancel'):return reply.return_value(None)
            args=params.unpack()
            if args[0]!=path:return deny()
            code=str(args[1]).zfill(6) if method in ('RequestConfirmation','DisplayPasskey') else str(args[1])[:16] if method=='DisplayPinCode' else ''
            token=os.urandom(12).hex()
            display=method.startswith('Display')
            try:
                server.send(json.dumps(dict(bt_prompt=token,code=code,mac=mac,display=display)).encode())
                if display:return reply.return_value(None)
                if not select.select([server],[],[],22)[0]:return deny()
                if json.loads(server.recv(512))!={'accept':token}:return deny()
                reply.return_value(None)
            except (OSError,ValueError):deny()
        node=Gio.DBusNodeInfo.new_for_xml(xml)
        handle=bus.register_object(agent,node.interfaces[0],agent_call,None,None)
        loop=GLib.MainLoop();errors=[]
        def done(conn,res,*unused):
            try:conn.call_finish(res)
            except GLib.Error as exc:errors.append(exc)
            finally:loop.quit()
        try:
            rpc('/org/bluez',manager,'RegisterAgent',GLib.Variant('(os)',(agent,'DisplayYesNo')))
            try:
                bus.call('org.bluez',path,dev,'Pair',None,None,0,55000,None,done,None)
                loop.run()
                if errors:
                    try:rpc(path,dev,'CancelPairing')
                    except GLib.Error:pass
                    raise errors[0]
            finally:rpc('/org/bluez',manager,'UnregisterAgent',GLib.Variant('(o)',(agent,)))
        finally:bus.unregister_object(handle)
    msg=''
    scan_rows=None
    try:
        if op=='bt-scan':
            scan_rows,msg=bt42_scan(server,req,rpc,objects,listing,base,adapter,Gio)
        elif op=='bt-incoming':
            msg=bt42_incoming(server,req,bus,rpc,objects,listing,base,adapter,dev,Gio,GLib)
            devices=objects()
        elif op!='bt-list':
            row=next((r for r in listing(devices) if r['mac']==mac),None)
            if not row:raise ValueError('Device unavailable. Scan again')
            path=row['path']
            if op=='bt-pair':
                if row['paired']:raise ValueError('Already paired')
                pair(path);msg='Pairing completed'
            elif op=='bt-forget':
                if not row['paired']:raise ValueError('Device is not paired')
                rpc(base,adapter,'RemoveDevice',GLib.Variant('(o)',(path,)));msg='Pairing removed'
            elif op=='bt-connect':
                if not row['paired']:raise ValueError('Pair first')
                rpc(path,dev,'Connect',ms=30000);msg='Connected'
            elif op=='bt-disconnect':
                rpc(path,dev,'Disconnect',ms=15000);msg='Disconnected'
            devices=objects()
    except (GLib.Error,ValueError) as exc:
        msg=str(exc) if isinstance(exc,ValueError) else (Gio.DBusError.get_remote_error(exc) or 'Bluetooth request failed').split('.')[-1]
        devices=objects()
    rows=scan_rows if scan_rows is not None else listing(devices)
    return dict(settings=True,bluetooth='yes',devices=rows[:48],message=msg or ('Showing first 48 devices' if len(rows)>48 else ''))

import hashlib,hmac,select
CPU_POLICY=Path('/sys/devices/system/cpu/cpufreq/policy0')
PROFILES={'Balanced':('schedutil','ondemand','conservative'),'Power saving':('powersave','conservative'),'Performance':('performance',)}
def profile_options():
    known=settings_read(CPU_POLICY/'scaling_available_governors').split()
    return {label:next((g for g in options if g in known),None) for label,options in PROFILES.items()}
class Governor:
    def __init__(self):
        self.before=None;self.applied=None;self.until=0
    def restore(self):
        p=CPU_POLICY/'scaling_governor'
        if self.before and settings_read(p)==self.applied:p.write_text(self.before)
        self.before=self.applied=None;self.until=0
    def check(self):
        if self.until:
            temp=settings_stats()[2]
            if time.monotonic()>=self.until or temp is None or temp>=75:self.restore()
    def set(self,label):
        p=CPU_POLICY/'scaling_governor'
        if label=='Restore':
            self.restore();return 'Original mode restored'
        choice=profile_options().get(label)
        if not choice:return 'Mode unavailable'
        if label=='Performance':
            temp=settings_stats()[2]
            if temp is None or temp>=70:return 'CPU too warm or sensor unavailable'
        old=settings_read(p)
        if old not in settings_read(CPU_POLICY/'scaling_available_governors').split():return 'Unknown CPU policy'
        p.write_text(choice)
        if not self.before:self.before=old
        self.applied=choice
        self.until=time.monotonic()+600 if label=='Performance' else 0
        return 'Mode applied' if settings_read(p)==choice else 'Check CPU policy'
def release_info(path):
    try:
        st=path.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_size>2**20:return 'Invalid'
        data=path.read_bytes()
        m=re.search(rb'PocketPi ([0-9]+\.[0-9]+(?: RC[0-9]+| Alpha [0-9]+| Beta)?)',data)
        return m[1].decode() if m else 'Older build'
    except FileNotFoundError:return 'None'
    except OSError:return 'Unavailable'
def protected_build(path):
    try:
        st=path.lstat()
        return stat.S_ISREG(st.st_mode) and not st.st_uid and not st.st_mode&0o022 and 0<st.st_size<=2**20
    except OSError:return False
def schedule_build(action,call,sha=None):
    if Path(__file__).resolve()!=ACTIVE or not protected_build(ACTIVE):return 'Install this build before using this'
    path=BACKUP if action=='rollback' else STAGED
    if not protected_build(path):return 'No approved build'
    flag='--rollback' if action=='rollback' else '--apply-staged'
    details=build_details(path)
    if not details or (sha is not None and sha!=details['sha']):return 'Approved build changed; recheck'
    call('/usr/bin/systemd-run','--unit=pocketpi-update','--collect','--no-block','/usr/bin/python3','-I',str(ACTIVE),flag,'--expect-sha',details['sha'])
    return 'Update queued. Check after restart'
def pin_digest(pin,salt):
    return hashlib.scrypt(pin.encode('ascii'),salt=bytes.fromhex(salt),n=16384,r=8,p=1,dklen=32).hex()
def storage_scan(home):
    # Bound the scan on the SD card. Only user-visible files count toward the ranking.
    large=[];count=0;cache=[];partial=False
    def walk(base,limit,hidden):
        nonlocal partial
        stack=[base];seen=0
        while stack:
            folder=stack.pop()
            try:
                if folder.is_symlink() or folder.resolve()!=folder:continue
                with os.scandir(folder) as entries:
                    for e in entries:
                        seen+=1
                        if seen>limit:partial=True;return
                        if not hidden and e.name.startswith('.'):continue
                        if e.is_dir(follow_symlinks=False):stack.append(Path(e.path))
                        elif e.is_file(follow_symlinks=False):yield Path(e.path),e.stat(follow_symlinks=False)
            except OSError:continue
    for q,st in walk(home,4000,False):
        count+=1
        if st.st_size>=1024**2:large.append((st.st_size,q))
    for group in ('thumbnails','pip/http','pip/http-v2'):
        for q,st in walk(home/'.cache'/group,1500,True):
            if st.st_uid==os.getuid() and st.st_nlink==1 and st.st_mtime<time.time()-30*86400:
                cache.append((q,st))
    return sorted(large,reverse=True)[:30],cache,count,partial
def clean_cache(home,items):
    freed=skipped=0
    for path,old in items:
        fd=None
        try:
            parts=path.relative_to(home).parts
            if parts[:2]!=('.cache','thumbnails') and parts[:3] not in (('.cache','pip','http'),('.cache','pip','http-v2')):raise ValueError()
            flags=os.O_DIRECTORY|os.O_NOFOLLOW|os.O_RDONLY
            fd=os.open(home,flags)
            for part in parts[0:-1]:
                if part in ('.','..'):raise ValueError()
                new=os.open(part,flags,dir_fd=fd);os.close(fd);fd=new
            st=os.stat(parts[-1],dir_fd=fd,follow_symlinks=False)
            if (not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1 or
                not os.path.samestat(st,old) or st.st_mtime_ns!=old.st_mtime_ns or st.st_mtime>=time.time()-30*86400):raise ValueError()
            os.unlink(parts[-1],dir_fd=fd);freed+=st.st_blocks*512
        except (ValueError,OSError):skipped+=1
        finally:
            if fd is not None:os.close(fd)
    return freed,skipped

def broker(stack):
    # Private inherited socket, no listening port. Only fixed actions and saved wireless UUIDs.
    client,server=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    pid=os.fork()
    if pid:
        server.close()
        stack.callback(client.close)
        client.setblocking(False)
        return client
    client.close()
    def call(*args):
        return sp.check_output(args,stderr=sp.STDOUT,timeout=35,text=True,env={'PATH':'/usr/bin:/usr/sbin','LC_ALL':'C.UTF-8'})
    def profiles():
        rows=call('/usr/bin/nmcli','-t','-e','no','-f','UUID,TYPE,NAME','con','show')
        return {a:c for a,b,c in (line.split(':',2) for line in rows.splitlines()) if b in ('wifi','802-11-wireless')}
    governor=Governor()
    def finish_broker(*args):raise SystemExit
    signal.signal(signal.SIGTERM,finish_broker)
    try:
        while True:
            if governor.until:
                governor.check()
                if not select.select([server],[],[],3)[0]:continue
            data=server.recv(4096)
            if not data:break
            cmd=data.decode()
            if cmd.startswith(('{"accept":','{"reject":','{"bt-stop":')):continue
            try:
                result={}
                if cmd.startswith('{'):
                    try:
                        req=json.loads(cmd)
                        if isinstance(req,dict) and 'settings' in req:
                            try:
                                if req['settings']=='cpu-profile':result=dict(settings=True,message=governor.set(req.get('profile')))
                                elif req['settings']=='local-update' and req.get('action') in ('apply','rollback'):
                                    result=dict(settings=True,message=schedule_build(req['action'],call,req.get('sha')))
                                elif req['settings']=='ota47-install':
                                    sha=req.get('sha')
                                    ota45_stage(Path('/home/orangepi'),sha)
                                    message=schedule_build('apply',call,sha)
                                    if not message.startswith('Update queued.'):raise ValueError(message)
                                    result=dict(settings=True,ota47=True,message=message)
                                elif req['settings']=='ota45-stage':
                                    result=dict(settings=True,ota45=True,message=ota45_stage(Path('/home/orangepi'),req.get('sha')))
                                elif req['settings'] in BT_OPS:result=bt_manager(req,server)
                                else:result=settings_action(req,call)
                            except Exception as exc:
                                if req['settings'] in BT_OPS:
                                    print('Bluetooth:',type(exc).__name__,flush=True)
                                    result={'settings':True,'error':'Check Bluetooth service and adapter'}
                                elif req['settings'] in ('ota45-stage','ota47-install'):result={'settings':True,'error':str(exc)[:100]}
                                else:result={'settings':True,'error':'Setting unavailable or failed'}

                        elif isinstance(req,dict) and 'quick' in req:
                            try:result=quick_action(req,call)
                            except Exception:result={'quick':True,'error':'Quick control unavailable'}
                        else:result=wifi_action(req,call)
                    except Exception as e:
                        # Refresh after a failed action, since connectivity may have changed.
                        try:result=wifi_report(call,False)
                        except Exception:result={'wifi':True}
                        result['error']=str(e)[:120] if type(e) is ValueError else 'Network operation failed'

                elif cmd in ('poweroff','reboot'):
                    call('/usr/bin/systemctl',cmd)
                    result={'power':cmd,'message':'Shutdown requested' if cmd=='poweroff' else 'Restart requested'}
                elif cmd in ('net','on','off') or re.fullmatch('[0-9a-f-]{36}',cmd):
                    if cmd in ('on','off'):call('/usr/bin/nmcli','radio','wifi',cmd)
                    elif cmd!='net':
                        if cmd not in profiles():raise ValueError()
                        call('/usr/bin/nmcli','-w','12','con','up','uuid',cmd)
                    result=dict(profiles=list(profiles().items())[:64],radio=call('/usr/bin/nmcli','radio','wifi').strip())
                else:raise ValueError()
            except Exception:
                result={'error':'Failed - check PuTTY'}
                if cmd in ('poweroff','reboot'):result['power']=cmd
            server.send(json.dumps(result).encode())
    finally:
        try:governor.restore()
        finally:os._exit(0)

class Shell:
    def __init__(self):
        self.screen=pyte.Screen(32,8)
        self.stream=pyte.ByteStream(self.screen)
        self.pid,self.fd=pty.fork()
        if not self.pid:
            try:
                os.closerange(3,65536)
                fcntl.ioctl(0,termios.TIOCSWINSZ,struct.pack('HHHH',8,32,0,0))
                os.environ.update(TERM='xterm',PS1='$ ',HISTFILE='/dev/null')
                os.execl('/bin/bash','bash','--norc','-i')
            finally:os._exit(127)
        os.set_blocking(self.fd,False)
    def poll(self):
        try:
            for i in range(4):
                data=os.read(self.fd,2048)
                if not data:return False
                self.stream.feed(data)
        except BlockingIOError:pass
        except OSError:return False
        return True
    def close(self):
        os.close(self.fd)
        try:os.kill(self.pid,signal.SIGHUP)
        except ProcessLookupError:pass
        os.waitpid(self.pid,os.WNOHANG)

class Plus(Launcher):
    def __init__(self,home,control=None):
        super().__init__(home)
        self.control=control
        self.shell=None
        self.profiles=[]
        self.netpage=0
        self.status='Saved networks'
        self.wait=False
        self.recent=[]
        self.preview=''
        self.position=0
    def request(self,k):
        if self.wait:return
        try:
            self.control.send(k.encode())
            self.wait=True
            self.status='Working...'
        except (AttributeError,OSError):self.status='Service unavailable'
    def poll(self):
        if self.shell and not self.shell.poll():
            self.shell.close()
            self.shell=None
            if self.page=='Terminal':self.page='Home'
        if self.wait:
            try:
                result=json.loads(self.control.recv(65536))
                if 'bt_update' in result:
                    if hasattr(self,'bt_update42'):self.bt_update42(result)
                    return
                if 'bt_prompt' in result:
                    if result.get('incoming') and hasattr(self,'bt_prompt42'):
                        self.bt_prompt42(result)
                    else:
                        self.bt_prompt=result
                        if self.page!='BtDevice' or self.bt_choice.get('mac')!=result.get('mac'):self.bt_answer(False)
                    return
                self.profiles=result.get('profiles',self.profiles)
                self.status=result.get('error','Wi-Fi '+result.get('radio',''))
                self.wait=False
                if result.get('wifi') and hasattr(self,'wifi_result'):self.wifi_result(result)
                if result.get('settings') and hasattr(self,'settings_result'):self.settings_result(result)
                if result.get('power') and hasattr(self,'power_result'):self.power_result(result)
                if result.get('quick') and hasattr(self,'quick_result'):self.quick_result(result)
            except BlockingIOError:pass
            except (ValueError,OSError):
                self.wait=False
                self.status='Service unavailable'
    def gesture(self,a,b):
        dx,dy=b[0]-a[0],b[1]-a[1]
        if self.page=='Lock':return super().gesture(a,b)
        if a[1]<45 and dy>42 and self.page!='Confirm':
            self.page='Quick'
        elif self.page=='Home' and abs(dx)>35 and abs(dx)>abs(dy):
            self.index=(self.index+(1 if dx<0 else -1))%3
        elif self.page=='Reader' and abs(dy)>30:self.scroll(1 if dy<0 else -1)
        else:super().gesture(a,b)
    def scroll(self,n):self.position=max(0,min(len(self.preview)-1,self.position+n))
    def openapp(self,k):
        self.msg=''
        if k=='Gallery':self.scan21()
        if k=='Files':self.files(self.home)
        if k=='Wi-Fi':
            self.netpage=0
            self.request('net')
        if k=='Terminal' and not self.shell:self.shell=Shell()
        if k not in ('Home','Quick','Recent','Lock','Confirm'):
            self.recent=([k]+[v for v in self.recent if v!=k])[:4]
        self.page=k
    def tap(self,x,y):
        k=next((k for l,t,r,b,k in self.buttons if l<=x<r and t<=y<b),None)
        if k is None:return
        p=self.page
        if k=='Back':
            self.page={'Reader':'Files','Confirm':'Power','Stopwatch':'Clock','Power':'Quick'}.get(p,'Home')
        elif k in ('Home','Recent','Quick'):self.page=k
        elif k=='Next':self.index=(self.index+1)%3
        elif k=='Exit':self.exit=True
        elif p=='Terminal':
            if k=='Shift':self.shift=not self.shift
            elif k in ('123','ABC'):self.symbol=not self.symbol
            elif self.shell:
                key={'Del':chr(127),'Space':' ','Enter':chr(13),'Ctrl+C':chr(3),'Up':chr(27)+'[A','Tab':chr(9)}.get(k,k)
                try:os.write(self.shell.fd,key.encode())
                except OSError:pass
                self.shift=False
        elif p=='Wi-Fi':
            if k=='More':self.netpage=(self.netpage+1)%max(1,math.ceil(len(self.profiles)/3))
            else:self.request(k)
        elif p=='Power':
            self.action=k
            self.page='Confirm'
        elif p=='Confirm':
            self.request(self.action)
            self.page='Power'
        elif p=='Reader':self.scroll(1 if k=='More' else -1)
        elif p=='Files' and isinstance(k,int) and not self.rows[k].is_dir():
            item=self.rows[k]
            try:
                if not item.is_file():raise ValueError()
                with item.open('rb') as f:data=f.read(8193)
                if bytes([0]) in data:raise ValueError()
                text=data[:8192].decode('utf8','replace')
                lines=[s for row in text.splitlines() for s in (textwrap.wrap(row,25) or [''])]
                if len(data)>8192:lines.append('[Preview ends]')
                self.preview=[lines[i:i+10] for i in range(0,len(lines),10)] or [['Empty file']]
                self.position=0
                self.page='Reader'
            except (ValueError,OSError):self.msg='No text preview'
        elif p in ('Home','Quick','Recent','Settings'):self.openapp(k)
        else:super().tap(x,y)
    def draw(self):
        p=self.page
        special=p in ('Terminal','Quick','Recent','Settings','Reader','Wi-Fi','Power','Confirm')
        im=Image.new('RGB',(240,320),'#0d1c31') if special else super().draw()
        if p=='Lock':return im
        if special:self.buttons=[]
        d=ImageDraw.Draw(im)
        def txt(x,y,t,z=14,c='white'):
            f=font(z)
            l,a,r,b=d.textbbox((0,0),t,font=f)
            d.text((x-(l+r)/2,y-(a+b)/2),t,font=f,fill=c)
        def btn(x,y,w,h,k,title=None,c='#27435b',z=14):
            self.buttons.append((x,y,x+w,y+h,k))
            d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),8,c)
            txt(x+w/2,y+h/2,title or k,z)
        if special and p!='Terminal':txt(120,23,{'Quick':'Quick settings','Recent':'Recent apps','Reader':'Text preview'}.get(p,p),18)
        if p=='Terminal':
            if self.shell:
                for i,line in enumerate(self.shell.screen.display):
                    for j,ch in enumerate(line[:32]):txt(8+j*7,8+i*12,ch,11,'#aaf9de')
            for i,k in enumerate(['Ctrl+C','Tab','Up','Enter']):btn(i*60,98,60,34,k,z=13)
            rows=['1234567890','-./_:|~*=','+?!@,()'] if self.symbol else ['qwertyuiop','asdfghjkl','zxcvbnm']
            for i,row in enumerate(rows):
                for j,ch in enumerate(row):btn(120-12*len(row)+24*j,133+35*i,24,35,ch.upper() if self.shift else ch)
            for i,k in enumerate(['ABC' if self.symbol else '123','Shift','Space','Del']):btn(60*i,238,60,39,k)
        if p in ('Quick','Settings','Recent'):
            items={'Quick':['Wi-Fi','Terminal','Lock','Power'],'Settings':['Wi-Fi','Power','Exit'],'Recent':self.recent}[p]
            if not items:txt(120,134,'No apps yet')
            for i,k in enumerate(items):btn(10,45+i*46,220,43,k,'Exit launcher' if k=='Exit' else k)
        if p=='Wi-Fi':
            txt(120,50,self.status,13)
            for i,k in enumerate(['on','off','net']):btn(6+i*76,65,76,38,k,['On','Off','Refresh'][i])
            for i,(key,name) in enumerate(self.profiles[self.netpage*3:self.netpage*3+3]):
                btn(8,110+i*40,224,39,key,name[:20])
            if not self.profiles:txt(120,157,'Add profiles via nmtui',13)
            btn(8,235,224,37,'More','More saved networks')
        if p=='Power':
            btn(12,71,216,58,'reboot','Restart')
            btn(12,141,216,58,'poweroff','Shut down',c='#883d48')
            if self.wait or 'Failed' in self.status:txt(120,229,self.status)
        if p=='Confirm':
            txt(120,90,'Restart device?' if self.action=='reboot' else 'Shut down device?',19)
            txt(120,122,'Unsaved work will be lost.',13)
            btn(10,155,220,50,'Yes','Confirm',c='#883d48')
            btn(10,212,220,46,'Back','Cancel')
        if p=='Reader':
            for i,line in enumerate(self.preview[self.position]):d.text((7,42+18*i),line,font=font(13),fill='white')
            btn(6,231,112,43,'Prev')
            btn(121,231,112,43,'More')
        self.buttons=[v for v in self.buttons if v[1]<277 and v[4]!='Home']
        d.rectangle((0,278,239,319),'#07111e')
        for i,k in enumerate(['Back','Home','Recent']):
            self.buttons.append((80*i,278,80*i+80,320,k))
        c='#d4edf7'
        d.line([(44,292),(36,299),(44,306)],c,2)
        d.ellipse((112,291,128,307),outline=c,width=2)
        d.rounded_rectangle((193,292,207,306),3,outline=c,width=2)
        return im

C=r"""
#define _GNU_SOURCE
#include <linux/fb.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <dlfcn.h>
#include <fcntl.h>
static const char *redirect(const char *p){
 return !strcmp(p,"/proc/fb")?"/tmp/pfr-index":p;
}
#define STREAM(fn) FILE *fn(const char *p,const char *m){ \
 FILE *(*real)(const char*,const char*)=dlsym(RTLD_NEXT,#fn);return real(redirect(p),m);}
STREAM(fopen)
STREAM(fopen64)
#define OPEN(fn) int fn(const char *p,int flags,...){ \
 mode_t mode=0;if(flags&O_CREAT || (flags&O_TMPFILE)==O_TMPFILE){va_list v;va_start(v,flags);mode=va_arg(v,mode_t);va_end(v);} \
 return syscall(SYS_openat,AT_FDCWD,redirect(p),flags,mode);}
OPEN(open)
OPEN(open64)
int ioctl(int fd,unsigned long op,...){
 va_list v; va_start(v,op); unsigned long a=va_arg(v,unsigned long); va_end(v);
 struct stat s,t;
 if((op>>8 & 255)!=0x46 || fstat(fd,&s) || stat("/dev/fb1",&t) ||
    s.st_dev!=t.st_dev || s.st_ino!=t.st_ino) return syscall(SYS_ioctl,fd,op,a);
 if(op==FBIOGET_VSCREENINFO){
  struct fb_var_screeninfo b={.xres=320,.xres_virtual=320,.yres=170,.yres_virtual=170,
    .bits_per_pixel=16,.red={11,5,0},.green={5,6,0},.blue={0,5,0},.width=42,.height=22};
  memcpy((void*)a,&b,sizeof b); return 0;
 }
 if(op==FBIOGET_FSCREENINFO){
  struct fb_fix_screeninfo b={.id="fb_st7789v",.smem_len=108800,.line_length=640,
   .type=FB_TYPE_PACKED_PIXELS,.visual=FB_VISUAL_TRUECOLOR};
  memcpy((void*)a,&b,sizeof b); return 0;
 }
 if(op==FBIOPUT_VSCREENINFO || op==FBIOPAN_DISPLAY || op==FBIOBLANK)return 0;
 if(op==FBIO_WAITFORVSYNC){usleep(16000);return 0;}
 fprintf(stderr,"PFR unsupported fb ioctl %lx\n",op);
 errno=ENOTTY;return -1;
}
"""
def mapping(dev):
    rdev=dev.stat().st_rdev
    meta='/run/udev/data/c%d:%d'%(os.major(rdev),os.minor(rdev))
    print('CardKB:',dev,'read:',os.access(dev,os.R_OK),'write:',os.access(dev,os.W_OK),'udev:',Path(meta).exists(),flush=True)
    if not os.access(dev,os.R_OK):
        sys.exit('No CardKB read access. Please share this output. Do not run PFR as root.')
    b=['--ro-bind','/sys','/sys','--dev-bind',str(dev),str(dev),
       '--symlink',str(dev),'/dev/input/by-path/platform-3f804000.i2c-event']
    if Path(meta).exists():
        b+=['--ro-bind',meta,meta]
    return b

import tempfile
# The supervisor only mounts the explicitly selected trusted disk image.
def cp0_dns_target(root):
    # Resolve only the image's conventional resolver symlinks, never a host symlink.
    path=Path(root)/'etc/resolv.conf'
    if not path.is_symlink():
        return '/etc/resolv.conf' if path.is_file() else ''
    target=os.path.normpath(os.path.join('/etc',os.readlink(path)))
    if target in ('/run/systemd/resolve/stub-resolv.conf','/run/systemd/resolve/resolv.conf',
                  '/run/NetworkManager/resolv.conf','/run/resolvconf/resolv.conf','/run/resolv.conf'):
        return target
    return ''

STORE_FAST=r'''#!/usr/bin/env python3
import time,sys,os,json,subprocess,shutil,functools
from pathlib import Path
# Import the image's own CLI without invoking its main block.
import runpy
api=runpy.run_path('/tmp/pocket_original.py',run_name='cp0_backend')['main'].__globals__
api['__file__']=__file__
def log(msg):
    try:
        with open('/tmp/pocket_status','a') as out:print(msg,file=out,flush=True)
    except OSError:pass
original=api['request_json']
def request(url):
    if url!=api['DEFAULT_REGISTRY_URL'] or not shutil.which('curl'):return original(url)
    start=time.monotonic()
    try:
        data=subprocess.check_output(['curl','-q','-4','-fsSL','--proto','=https','--max-time','15','--max-filesize','8388608','-H','Cache-Control: no-cache',api['cache_busted_url'](url)])
        obj=json.loads(data)
        if not isinstance(obj,dict) or not isinstance(obj.get('apps'),list) or not obj['apps']:raise ValueError('empty catalog')
        log('Live HTTPS OK: %d apps in %.1fs'%(len(obj['apps']),time.monotonic()-start))
        return obj
    except Exception as exc:
        log('Live fetch failed: '+type(exc).__name__)
        raise
api['request_json']=request
api['cache_icon']=lambda *a,**kw:''
old=api['package_installed']
@functools.lru_cache(maxsize=1)
def packages():
    try:
        raw=subprocess.check_output(['dpkg-query','-W','-f=${Package}\\t${Architecture}\\t${db:Status-Status}\\n'],text=True,timeout=6)
        known=set()
        for line in raw.splitlines():
            name,arch,status=line.split('\t')
            if status=='installed':known.update([name,name+':'+arch])
        if known:return known
    except Exception as exc:print(exc,file=sys.stderr)
    return None
def installed(package):
    known=packages()
    return old(package) if known is None else package in known
if not any(arg in sys.argv for arg in ('--install','--uninstall','--upgrade','--reinstall')):
    api['package_installed']=installed
    api['installed_records']=functools.lru_cache(maxsize=1)(api['installed_records'])
# Portable CP0 apps: extract regular files without invoking package scripts.
import tarfile,fcntl,tempfile,re,shlex
ROOT=Path('/usr/share/APPLaunch')
STATE=Path(os.environ['M5APPSTORE_STATE_DIR'])
LIMIT=256*1024**2
def check_space(n):
    if shutil.disk_usage(STATE).free<n+1024**3:raise ValueError('Keep 1 GiB free on SD card')
def safe_file(path):
    rel=path.relative_to(ROOT)
    if '..' in rel.parts or not rel.parts:raise ValueError('Unsafe destination')
    cur=ROOT
    for part in rel.parts:
        cur=cur/part
        if cur.is_symlink():raise ValueError('Symbolic link in destination')
    return cur
def unpack(deb,package,stage):
    actual=subprocess.check_output(['dpkg-deb','-f',str(deb),'Package'],text=True,timeout=15).strip()
    arch=subprocess.check_output(['dpkg-deb','-f',str(deb),'Architecture'],text=True,timeout=15).strip()
    if actual!=package or not re.fullmatch('[a-z0-9][a-z0-9+.-]*',actual) or arch not in ('arm64','all'):
        raise ValueError('Package name or architecture mismatch')
    paths={};redirect={};desktops=[];total=0
    with subprocess.Popen(['dpkg-deb','--fsys-tarfile',str(deb)],stdout=subprocess.PIPE) as proc:
        try:
            with tarfile.open(fileobj=proc.stdout,mode='r|') as tar:
                for item in tar:
                    if item.isdir():continue
                    name=Path(item.name)
                    if name.is_absolute() or '..' in name.parts or not item.isfile():
                        raise ValueError('Unsupported link or special file')
                    src=Path('/')/name
                    if src.is_relative_to('/usr/share/doc') or src.is_relative_to('/usr/share/man'):continue
                    if src.is_relative_to(ROOT):dest=src
                    elif src.parent in (Path('/usr/bin'),Path('/usr/local/bin')):
                        dest=ROOT/'apps'/package/'bin'/src.name
                        redirect[str(src)]=redirect[src.name]=str(dest)
                    else:raise ValueError('Requires system path '+str(src)[:100])
                    dest=safe_file(dest)
                    if dest in paths or dest.exists():raise ValueError('File already exists: '+dest.name)
                    total+=item.size
                    if item.size<0 or total>LIMIT or len(paths)>=6000:raise ValueError('Portable package too large')
                    if not paths or item.size>1048576:check_space(item.size)
                    tmp=stage/str(len(paths))
                    with tar.extractfile(item) as reader,tmp.open('xb') as out:shutil.copyfileobj(reader,out,65536)
                    tmp.chmod(0o755 if item.mode&0o111 else 0o644)
                    paths[dest]=tmp
                    if dest.parent==ROOT/'applications' and dest.suffix=='.desktop':desktops.append(dest)
            while proc.stdout.read(65536):pass
            if proc.wait()!=0:raise ValueError('Broken package archive')
        finally:
            if proc.poll() is None:proc.kill()
    if not desktops:raise ValueError('Missing APPLaunch desktop entry')
    for desktop in desktops:
        f=paths[desktop]
        if f.stat().st_size>65536:raise ValueError('Desktop file too large')
        lines=f.read_text().splitlines();found=False
        for i,line in enumerate(lines):
            if not line.startswith('Exec='):continue
            argv=shlex.split(line[5:])
            if not argv:raise ValueError('Empty Exec')
            if argv[0] in ('python3','/usr/bin/python3'):
                args=argv[1:];flags=[]
                while args and args[0] in ('-B','-u','-E','-s','-O','-OO'):
                    flags.append(args.pop(0))
                if not args or args[0].startswith('-'):raise ValueError('Python requires a bundled script')
                name=args.pop(0);script=Path(redirect.get(name,name))
                if '..' in script.parts:raise ValueError('Unsafe Python script path')
                candidates=[script] if script.is_absolute() else [ROOT/script,ROOT/'bin'/script,ROOT/'apps'/package/script]
                if not script.is_absolute():
                    for field in lines:
                        if field.startswith('Path='):
                            folder=Path(field[5:].strip())
                            if folder.is_absolute():candidates.append(folder/script)
                matches={q for q in candidates if q in paths and q not in desktops}
                if len(matches)!=1:raise ValueError('Cannot locate packaged Python script: '+name[:90])
                script=matches.pop()
                if not Path('/usr/bin/python3').is_file():raise ValueError('Guest Python 3 is missing')
                if script.suffix!='.py' and not paths[script].open('rb').read(128).split(b'\n')[0].startswith((b'#!/usr/bin/python3',b'#!/usr/bin/env python3')):
                    raise ValueError('Unsupported Python entry type')
                entry=safe_file(ROOT/'apps'/package/('pocket-entry-'+str(len(paths))))
                if entry in paths or entry.exists():raise ValueError('Entry already exists')
                tmp=stage/str(len(paths))
                run=['/usr/bin/python3']+flags+[str(script)]+args
                tmp.write_text('#!/usr/bin/python3\nimport os\nos.execv("/usr/bin/python3", '+repr(run)+')\n')
                tmp.chmod(0o755);paths[entry]=tmp
                lines[i]='Exec='+str(entry);found=True
                log('Python entry: '+script.name)
                continue
            target=Path(redirect.get(argv[0],argv[0]))
            if not target.is_absolute():
                target=ROOT/target if (ROOT/target) in paths else ROOT/'bin'/target
            if target not in paths or not paths[target].stat().st_mode&0o111:
                raise ValueError('Needs external launcher: '+argv[0][:70])
            if argv[0] in redirect:lines[i]='Exec='+shlex.join([str(target)]+argv[1:])
            found=True
        if not found:raise ValueError('Missing Exec')
        f.write_text('\n'.join(lines)+'\n')
    return sorted(paths.items(),key=lambda v:v[0] in desktops)
def portable_install(app_id,reinstall=False,upgrade=False):
    emit=api['emit'];made=[]
    try:
        if reinstall or upgrade:raise ValueError('Remove the portable app first')
        app=api['find_app'](app_id)
        if not app or not api['is_installable'](app):raise ValueError('Only approved apps supported')
        package=api['deb_package_name'](app);key=api['app_key'](app)
        with (STATE/'portable.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            records=api['installed_records']()
            if key in records or installed(package):raise ValueError('Already installed')
            check_space(LIMIT)
            log('Downloading '+str(package))
            deb=Path(api['download_deb'](app))
            emit('PROGRESS','install',0,0,-1,'Checking portable app')
            with tempfile.TemporaryDirectory(dir=ROOT,prefix='.stage-') as td:
                files=unpack(deb,package,Path(td))
                for dest,tmp in files:
                    safe_file(dest).parent.mkdir(parents=True,exist_ok=True)
                    os.link(tmp,dest);made.append(str(dest))
                title=api['localized_text'](app,'title',api['resolve_locale']()) or app.get('title') or key
                records[key]=dict(portable=True,title=title,installed_at=api['now_text'](),package=package,files=made,deb_path=str(deb),exec=api['applaunch_exec'](app))
                api['write_json'](api['installed_path'](),records)
    except Exception as e:
        for name in reversed(made):
            try:Path(name).unlink()
            except OSError:pass
        log('Install failed: '+str(e)[:180]);emit('ERROR',str(e)[:200]);return 1
    log('Installed '+package+'; reopen CP0 to refresh')
    emit('PROGRESS','install',1,1,100,'Install complete');emit('INSTALLED',key,title);return 0
def portable_remove(app_id):
    try:
        with (STATE/'portable.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            app=api['find_app'](app_id);key=api['app_key'](app) if app else app_id
            records=api['installed_records']();record=records.get(key,{})
            if not record.get('portable'):raise ValueError('Only portable apps can be removed')
            paths=[safe_file(Path(f)) for f in record['files']]
            for path in paths:path.unlink(missing_ok=True)
            del records[key];api['write_json'](api['installed_path'](),records)
        api['emit']('UNINSTALLED',app_id);return 0
    except Exception as e:
        log('Remove failed: '+str(e)[:180]);api['emit']('ERROR',str(e)[:200]);return 1
previous_installed=api['is_installed']
def portable_status(app):
    if api['installed_records']().get(api['app_key'](app),{}).get('portable'):return True
    return previous_installed(app)
api.update(install=portable_install,uninstall=portable_remove,is_installed=portable_status)
log('Portable backend ready')
begin=time.monotonic()
try:
    raise SystemExit(api['main']())
finally:
    log('Store %s finished in %.2fs'%('sync' if '--sync' in sys.argv else 'query',time.monotonic()-begin))
'''

CP0_START=r"""
export XDG_CACHE_HOME=/tmp/home/.cache XDG_CONFIG_HOME=/tmp/home/.config XDG_DATA_HOME=/tmp/home/.local/share XDG_STATE_HOME=/tmp/home/.local/state
export M5APPSTORE_STATE_DIR="$XDG_DATA_HOME/cardputerzero-appstore"
export M5APPSTORE_APP_ROOT=/usr/share/APPLaunch
mkdir -p "$XDG_CACHE_HOME" "$XDG_CONFIG_HOME" "$M5APPSTORE_STATE_DIR" "$XDG_STATE_HOME"
echo '[Catalog] Preparing CP0 Python catalog (up to 35 seconds)'
timeout -k 2 35 python3 -I -u - <<'PY'
import importlib.util, pathlib, json, subprocess, shutil, urllib.request, sys, traceback
backend=pathlib.Path('/tmp/pocket_original.py')
spec=importlib.util.spec_from_file_location('cp0store',backend)
store=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=store
spec.loader.exec_module(store)
print('[Catalog] Backend:',backend,'State:',store.state_dir())
store.ensure_dirs()
def fetch(url):
    if url!=store.DEFAULT_REGISTRY_URL:
        raise ValueError('Unexpected registry URL')
    if shutil.which('curl'):
        body=subprocess.check_output(['curl','-q','-4','-fsSL','--proto','=https','--max-time','18','--max-filesize','8388608',url])
    else:
        with urllib.request.urlopen(url,timeout=15) as response:body=response.read(8388609)
    if len(body)>8388608:raise ValueError('Catalog too large')
    data=json.loads(body)
    if not isinstance(data,dict) or not isinstance(data.get('apps'),list) or not data['apps']:
        raise ValueError('No apps in catalog response')
    print('[Catalog] Downloaded',len(data['apps']),'entries')
    return data
catalog=fetch(store.DEFAULT_REGISTRY_URL)
# Restrict these overrides to this one helper process.
def local_registry(url):
    if store.clean_json_url(url)!=store.clean_json_url(store.DEFAULT_REGISTRY_URL):
        raise ValueError('Unexpected catalog request')
    return catalog
store.request_json=local_registry
store.cache_icon=lambda *args,**kwargs:''
store.load_config()
rec=store.sync_one_registry(dict(name=store.DEFAULT_REGISTRY_NAME,url=store.DEFAULT_REGISTRY_URL,enabled=True))
print('[Catalog] Cache:',rec.get('status'),str(rec.get('error',''))[:160])
records=store.load_registry_records(sync_if_empty=False)
apps=store.merge_apps(records)
print('[Catalog] Backend sees',len(apps),'apps in',len(records),'registries')
if not apps:raise SystemExit(2)

PY
echo "[Catalog] Python helper exit=$?"
echo '[Catalog] Starting CP0 menu'
exec env LD_PRELOAD=/tmp/screen.so ./bin/M5CardputerZero-APPLaunch
"""

def image_partition(image):
    image=Path(image).resolve(strict=True)
    if not image.is_file():raise SystemExit('Use a raw .img file')
    table=json.loads(sp.check_output(['sfdisk','--json',str(image)],timeout=15))['partitiontable']
    part=table['partitions'][1]
    size=table.get('sectorsize',512)
    off,length=part['start']*size,part['size']*size
    if off<0 or length<2048 or off+length>image.stat().st_size:raise SystemExit('Invalid partition')
    with image.open('rb') as f:
        f.seek(off+1080)
        if f.read(2)!=b'\x53\xef':raise SystemExit('Expected ext4 in partition 2')
    return off,length

def supervise(image,verify=False):
    image=Path(image).resolve(strict=True)
    if not all(shutil.which(t) for t in ('gcc','bwrap','sfdisk','mount','umount')):
        raise SystemExit('Install gcc, libc6-dev, fdisk, util-linux and bubblewrap')
    off,length=image_partition(image)
    root=tempfile.mkdtemp(dir='/run',prefix='pocket-cp0-')
    try:
        sp.run(['mount','-t','ext4','-o',f'ro,noload,nodev,nosuid,loop,offset={off},sizelimit={length}',str(image),root],check=True)
        if not (Path(root)/'usr/share/APPLaunch/bin/M5CardputerZero-APPLaunch').is_file():
            raise SystemExit('Missing Cardputer Zero launcher in this image')
        env=dict(os.environ,CP0_MOUNT=root,CP0_DNS_TARGET=cp0_dns_target(root))
        env['POCKET_PANEL_TEST']='1' if verify else '0'
        proc=sp.Popen([sys.executable,'-I',str(Path(__file__).resolve())],env=env)
        try:return proc.wait()
        except KeyboardInterrupt:
            try:return proc.wait(4)
            except sp.TimeoutExpired:proc.terminate();return proc.wait()
    finally:
        if os.path.ismount(root):sp.run(['umount',root],check=True)
        os.rmdir(root)

def make_keyboard(stack):
    from evdev import UInput,ecodes
    sp.run(['modprobe','uinput'],check=False)
    kb=UInput({ecodes.EV_KEY:list(range(1,84))+list(range(102,112))+[ecodes.KEY_FN]},name='M5Stack CardKB')
    stack.callback(kb.close)
    dev=Path(kb.device.path)
    if shutil.which('udevadm'):sp.run(['udevadm','settle','--timeout=4'])
    os.chown(dev,pwd.getpwnam('orangepi').pw_uid,-1)
    return kb,dev

KEYS={'Esc':1,'Tab':15,'Enter':28,'Del':14,'Space':57,'Left':105,'Right':106,'Up':103,'Down':108}
for base,row in [(2,'1234567890-='),(16,'qwertyuiop[]'),(30,"asdfghjkl;'"),(44,'zxcvbnm,./')]:
    KEYS.update({ch:base+i for i,ch in enumerate(row)})
SHIFTED=dict(zip('!@#$%^&*()_+{}:"<>?',"1234567890-=[];',./"))

CP0_FN=464
CP0_DIRECTIONS={'Up':'f','Down':'x','Left':'z','Right':'c'}
class Guest:
    def __init__(self,hardware=None):
        self.store_log=None;self.log_offset=0;self.key_release=None
        self.hw=hardware
        self.fn=False;self.pad_mode=0
        self.esc_until=0
        self.proc=self.tmp=None
        self.keyboard=self.shift=self.symbol=False
        self.demo=''
        self.pos=0
        self.prev=None
        self.status=''
        self.error=False
    def start(self):
        if self.proc or not self.hw:return
        self.error=False
        self.status='Starting...'
        self.prev=None
        try:
            kb,dev=self.hw
            self.tmp=tempfile.TemporaryDirectory(prefix='zero-')
            d=Path(self.tmp.name)
            self.fb=d/'screen'
            self.fb.write_bytes(bytes(108800))
            (d/'index').write_text('1 fb_st7789v\n')
            lib=d/'screen.so'
            sp.run(['gcc','-shared','-fPIC','-O2','-x','c','-','-o',str(lib),'-ldl'],input=C,text=True,check=True)
            root=os.environ['CP0_MOUNT']
            cmd=['bwrap','--unshare-all','--share-net','--die-with-parent','--new-session','--cap-drop','ALL',
                '--ro-bind',root,'/','--dev','/dev','--proc','/proc','--tmpfs','/tmp','--tmpfs','/run',
                '--dir','/tmp/home','--dir','/run/user/1000','--dir','/dev/input','--dir','/dev/input/by-path',
                '--clearenv','--setenv','HOME','/tmp/home','--setenv','LANG','C.UTF-8',
                '--setenv','PATH','/usr/local/bin:/usr/bin:/bin','--setenv','XDG_RUNTIME_DIR','/run/user/1000',
                '--setenv','USER','pocketpi','--chdir','/usr/share/APPLaunch']+mapping(dev)
            # Create private storage only after dropping host privileges.
            if os.geteuid()==0:raise RuntimeError("CP0 data requires the regular user")
            data=Path.home()/'.pocket-cp0-v021'
            data.mkdir(mode=0o700,exist_ok=True)
            if data.is_symlink() or data.stat().st_uid!=os.getuid():raise RuntimeError('Unsafe CP0 data folder')
            home=data/'home';home.mkdir(mode=0o700,exist_ok=True)
            tree=data/'APPLaunch'
            if home.is_symlink() or tree.is_symlink():raise RuntimeError('Unsafe CP0 data path')
            if not tree.exists():
                source=Path(root)/'usr/share/APPLaunch'
                print('[Portable] Preparing launcher files once',flush=True)
                if shutil.disk_usage(data).free<1536*1024**2:raise RuntimeError('Insufficient free space')
                with tempfile.TemporaryDirectory(dir=data) as stage:
                    tmp=Path(stage)/'APPLaunch'
                    shutil.copytree(source,tmp,symlinks=True,copy_function=shutil.copy)
                    for folder,dirs,files in os.walk(tmp):
                        path=Path(folder);path.chmod(0o755)
                    tmp.rename(tree)
            if (tree/'bin').is_symlink() or (tree/'bin/appstore.py').is_symlink():raise RuntimeError('Unexpected backend link')
            cmd+=['--bind',str(tree),'/usr/share/APPLaunch','--bind',str(home),'/tmp/home']
            print('[Portable] CP0 storage:',data,flush=True)
            backend='/usr/share/APPLaunch/bin/appstore.py'
            patch=d/'fast.py';patch.write_text(STORE_FAST);patch.chmod(0o755)
            self.store_log=d/'log';self.log_offset=0;self.store_log.touch()
            cmd+=['--ro-bind',root+backend,'/tmp/pocket_original.py',
                  '--ro-bind',str(patch),backend,'--bind',str(self.store_log),'/tmp/pocket_status']
            target=os.environ.get('CP0_DNS_TARGET','')
            if target and Path('/etc/resolv.conf').is_file():
                cmd+=['--ro-bind','/etc/resolv.conf',target]
            else:print('[CP0] Using image DNS. Host resolver could not be mapped.',flush=True)
            if Path('/proc/fb').exists():cmd+=['--ro-bind',str(d/'index'),'/proc/fb']
            cmd+=['--ro-bind',str(d/'index'),'/tmp/pfr-index','--bind',str(self.fb),'/dev/fb1',
                  '--bind',str(self.fb),'/dev/fb0','--ro-bind',str(lib),'/tmp/screen.so',
                  '--','/bin/sh','-c',CP0_START]
            self.proc=sp.Popen(cmd,stdin=sp.DEVNULL)
        except Exception as exc:
            print('Cardputer:',exc,flush=True)
            self.stop()
            self.error=True
    def watch_store(self):
        if not self.store_log:return
        try:
            if self.store_log.stat().st_size<=self.log_offset:return
            with self.store_log.open('rb') as f:
                f.seek(self.log_offset);data=f.read(4096);self.log_offset=f.tell()
            for line in data.decode('ascii','replace').splitlines():
                print('[Store]', ''.join(c for c in line if c.isprintable())[:120],flush=True)
        except OSError:pass
    def release_key(self,force=False):
        if self.key_release and (force or time.monotonic()>=self.key_release[0]):
            _,code,shift,fn=self.key_release;self.key_release=None
            kb,_=self.hw;kb.write(1,code,0)
            if shift:kb.write(1,42,0)
            if fn:kb.write(1,CP0_FN,0)
            kb.syn()
    def esc_poll(self,force=False):
        self.release_key(force)
        if self.esc_until and (force or time.monotonic()>=self.esc_until):
            self.esc_until=0
            if self.hw:
                kb,_=self.hw
                kb.write(1,KEYS['Esc'],0);kb.syn()
            return True
        return False
    def stop(self):
        self.esc_poll(True);self.store_log=None;self.fn=False;self.pad_mode=0
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:self.proc.wait(2)
            except sp.TimeoutExpired:self.proc.kill();self.proc.wait()
        self.proc=None
        if self.tmp:self.tmp.cleanup()
        self.tmp=None
    def press(self,key):
        self.esc_poll()
        if self.esc_until:return
        self.release_key(True)
        if key=='HoldEsc':
            if self.hw and self.proc and self.proc.poll() is None:
                kb,_=self.hw
                kb.write(1,KEYS['Esc'],1);kb.syn()
                self.esc_until=time.monotonic()+3.35
                print('[CP0] Holding Esc for 3.35 seconds',flush=True)
            elif not self.hw:self.demo=''
            return
        if key in ('Keys','Pad'):self.keyboard=key=='Keys';self.fn=False;return
        if key=='PadMode':self.pad_mode=(self.pad_mode+1)%3;return
        if key=='Fn':self.fn=not self.fn;return
        if key=='Shift':self.shift=not self.shift;return
        if key in ('123','ABC'):self.symbol=not self.symbol;return
        fn=self.fn
        self.fn=False
        if key in CP0_DIRECTIONS and self.pad_mode and self.hw:
            fn=self.pad_mode==1
            key=CP0_DIRECTIONS[key]
        if not self.hw:
            if key in ('Right','Down','Left','Up'):
                self.pos=(self.pos+(1 if key in ('Right','Down') else -1))%3
                self.demo=''
            elif key=='Del':self.demo=self.demo[:-1]
            elif key=='Esc':self.demo=''
            elif key=='Enter':self.demo='Selected '+['Clock','Files','Calc'][self.pos]
            else:self.demo+=(' ' if key=='Space' else key)
        elif self.proc and self.proc.poll() is None:
            kb,_=self.hw
            code=KEYS[SHIFTED.get(key,key.lower() if len(key)==1 else key)]
            shift=key in SHIFTED or (len(key)==1 and key.isupper())
            if fn:kb.write(1,CP0_FN,1);kb.syn()
            if shift:kb.write(1,42,1)
            kb.write(1,code,1);kb.syn()
            self.key_release=(time.monotonic()+(.09 if fn else .045),code,shift,fn)
        self.shift=False
    def display(self):
        self.watch_store()
        if self.hw and self.proc:
            if self.proc.poll() is not None:
                print('Launcher exited:',self.proc.returncode,flush=True)
                self.stop()
                self.error=True
            else:
                data=self.fb.read_bytes()
                if len(data)==108800 and (self.prev or any(data)):
                    if data!=self.prev:
                        self.prev=data
                        self.pic=Image.frombytes('RGB',(320,170),data,'raw','BGR;16').resize((240,128),Image.Resampling.LANCZOS)
                    return self.pic
        im=Image.new('RGB',(240,128),'#07111e')
        d=ImageDraw.Draw(im)
        def text(x,y,s,size=13,c='white'):
            d.text((x-d.textlength(s,font=font(size))/2,y),s,font=font(size),fill=c)
        if self.hw:
            text(120,39,'Check PuTTY output' if self.error else 'Starting launcher...')
            text(120,67,'Close and retry' if self.error else 'Cardputer Zero')
        else:
            text(120,6,'ZERO   /   CONTROL PREVIEW',12,'#6de8ce')
            for i,(name,sign) in enumerate(zip(['Clock','Files','Calc'],['12','/','+'])):
                x=42+i*78
                d.rounded_rectangle((x-23,31,x+23,76),12,'#235968' if i==self.pos else '#182e49',outline='#ffda68' if i==self.pos else '#355070',width=2)
                text(x,37,sign,23)
                text(x,79,name)
            text(120,105,self.demo[-22:] or 'No firmware loaded',12,'#ffda68')
        return im

class Pocket(Plus):
    def __init__(self,home,control=None,hardware=None):
        super().__init__(home,control)
        self.zero=Guest(hardware)
    def openapp(self,k):
        if k=='Zero':self.zero.start()
        super().openapp(k)
    def gesture(self,a,b):
        if self.page!='Zero':return super().gesture(a,b)
        if max(abs(i-j) for i,j in zip(a,b))>22:return
        x,y=a
        for l,t,r,h,k in self.buttons:
            if l<=x<r and t<=y<h:
                if k=='Close':
                    self.zero.stop()
                    self.page='Home'
                elif k=='Home':self.page='Home'
                else:self.zero.press(k)
                return
    def draw(self):
        if self.page!='Zero':return super().draw()
        self.buttons=[]
        im=Image.new('RGB',(240,320),'#101f32')
        im.paste(self.zero.display())
        d=ImageDraw.Draw(im)
        def button(x,y,w,h,k,title=None,c='#294460',z=14):
            self.buttons.append((x,y,x+w,y+h,k))
            d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),7,c)
            s=title or k
            f=font(z)
            l,t,r,b=d.textbbox((0,0),s,font=f)
            d.text((x+(w-l-r)/2,y+(h-t-b)/2),s,font=f,fill='white')
        teal='#107669'
        for j,k in enumerate(['Pad','Keys','Home','Close']):
            button(j*60,129,60,35,k,c=teal if j==int(self.zero.keyboard) else '#743d50' if j==3 else '#20334b')
        if not self.zero.keyboard:
            for x,y,k,label in [(53,167,'Up','↑'),(53,268,'Down','↓'),(3,217,'Left','←'),(103,217,'Right','→'),(53,217,'Enter','OK')]:
                if k in CP0_DIRECTIONS and self.zero.pad_mode:
                    label=label+' '+CP0_DIRECTIONS[k].upper()
                button(x,y,50,50,k,label,teal if k=='Enter' else '#294460',16 if self.zero.pad_mode or k=='Enter' else 24)
            button(103,167,50,49,'PadMode',('Arrows','Fn','ABC')[self.zero.pad_mode],teal if self.zero.pad_mode else '#376585',12)
            button(2,167,50,49,'HoldEsc','Wait' if self.zero.esc_until else 'Esc 3s','#8b4555' if self.zero.esc_until else '#376585',12)
            button(2,268,50,49,'r','Reload','#376585',11)
            for j,k in enumerate(['Esc','Tab','Space']):button(159,167+j*50,79,49,k,c='#423f72')
        else:
            rows=['1234567890','-_=+.,/:;?','!@#$%&*()'] if self.zero.symbol else ['qwertyuiop','asdfghjkl','zxcvbnm']
            for i,row in enumerate(rows):
                for j,ch in enumerate(row):button(120-12*len(row)+j*24,165+i*38,24,38,ch.upper() if self.zero.shift else ch)
            for x,w,k in [(0,35,'ABC' if self.zero.symbol else '123'),(35,38,'Shift'),(73,34,'Fn'),(107,48,'Space'),(155,35,'Del'),(190,50,'Enter')]:
                button(x,279,w,41,k,c='#ad622e' if k=='Fn' and self.zero.fn else teal if k=='Enter' or (k=='Shift' and self.zero.shift) else '#294460',z=12)
        return im


def wifi_address():
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sk:
            return socket.inet_ntoa(fcntl.ioctl(sk.fileno(),0x8915,struct.pack('256s',b'wlan0'))[20:24])
    except OSError:return 'No IPv4 address'

def splash():
    im=nature_wallpaper(False).copy()
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((86,78,154,146),radius=20,fill='#78dfb1')
    d.rounded_rectangle((104,90,136,134),radius=8,fill='#0b2840')
    d.rounded_rectangle((108,95,132,120),radius=4,fill='#78dfb1')
    d.ellipse((118,125,122,129),fill='white')
    for y,title,z,c in [(175,'PocketPi',29,'white'),(208,'OS   /   3.18 Alpha 1',12,'#74d7ca')]:
        d.text((120,y),title,font=font(z),fill=c,anchor='mm')
    return im

class Phone04(Pocket):
    apps=['Calculator','Calendar','Clock','Files','Gallery','Music','Video','Lock','Notes','Power','Settings','Stopwatch','Terminal','Wi-Fi','Zero','Browser','App Store']
    def gesture(self,a,b):
        if self.page=='Home' and a[1]-b[1]>45 and a[1]-b[1]>abs(a[0]-b[0]):
            self.page='Apps'
            return
        if self.page=='Apps':
            if b[1]-a[1]>45 or a[1]>=278:
                self.page='Home'
            elif max(abs(b[0]-a[0]),abs(b[1]-a[1]))<22:
                for l,t,r,h,k in self.buttons:
                    if l<=a[0]<r and t<=a[1]<h:
                        self.openapp(k)
                        return
            return
        if self.page=='Home' and a[1]>=278 and 80<=a[0]<160:
            self.index=0
        super().gesture(a,b)
    def draw(self):
        if self.page!='Apps':
            im=super().draw()
            if self.page=='Quick':
                d=ImageDraw.Draw(im)
                d.rectangle((0,0,239,43),'#0d1c31')
                d.text((120,12),'Quick settings',font=font(15),anchor='mm',fill='white')
                d.text((120,32),wifi_address(),font=font(13),anchor='mm',fill='#69e5c9')
            return im
        im=Image.new('RGB',(240,320),'#0d1c31')
        d=ImageDraw.Draw(im)
        d.text((120,16),'All apps',font=font(17),fill='white',anchor='mm')
        self.buttons=[]
        for i,k in enumerate(self.drawer_apps()):
            x=4+116*(i%2)
            y=32+35*(i//2)
            d.rounded_rectangle((x+1,y+1,x+113,y+32),7,fill='#20334b')
            pic=icon({'Stopwatch':'Clock','Wi-Fi':'Settings'}.get(k,k)).resize((22,22))
            im.paste(pic,(x+5,y+6),pic)
            if k in self.prefs['pinned']:
                d.rounded_rectangle((x+1,y+1,x+113,y+32),7,outline='#80baff',width=2)
            d.text((x+31,y+17),k,font=font(13),anchor='lm',fill='white')
            self.buttons.append((x,y,x+115,y+34,k))
        d.text((120,299),'Home',font=font(16),anchor='mm',fill='#69e5c9')
        return im

from datetime import datetime
from zoneinfo import ZoneInfo
CITIES=dict(x.split('=') for x in """Colombo=Asia/Colombo
London=Europe/London
New York=America/New_York
Tokyo=Asia/Tokyo
Dubai=Asia/Dubai
Dhaka=Asia/Dhaka
Delhi=Asia/Kolkata
Singapore=Asia/Singapore
Sydney=Australia/Sydney
Paris=Europe/Paris
Seoul=Asia/Seoul
Los Angeles=America/Los_Angeles
Bangkok=Asia/Bangkok
Beijing=Asia/Shanghai
Berlin=Europe/Berlin
Cairo=Africa/Cairo
Chicago=America/Chicago
Doha=Asia/Qatar
Hong Kong=Asia/Hong_Kong
Istanbul=Europe/Istanbul
Jakarta=Asia/Jakarta
Karachi=Asia/Karachi
Kathmandu=Asia/Kathmandu
Kuala Lumpur=Asia/Kuala_Lumpur
Malé=Indian/Maldives
Manila=Asia/Manila
Melbourne=Australia/Melbourne
Moscow=Europe/Moscow
Muscat=Asia/Muscat
Riyadh=Asia/Riyadh
Toronto=America/Toronto
UTC=UTC""".splitlines())
def hms(n):
    h,r=divmod(int(n),3600)
    return '%02d:%02d:%02d'%(h,r//60,r%60)
def stamp(n):
    s,f=divmod(int(max(n,0)*10),10)
    return hms(s)+'.'+str(f)
class OneClock(Phone04):
    tabs=('Clock','Stopwatch','Timer')
    def __init__(self,*args):
        super().__init__(*args)
        self.cityfile=self.home/'.pocket-clock-cities.json'
        self.cities=list(CITIES)[:3]
        try:
            a=json.loads(self.cityfile.read_text())
            if isinstance(a,list) and a and all(isinstance(x,str) and x in CITIES for x in a):
                self.cities=list(dict.fromkeys(a))
        except (OSError,ValueError):pass
        self.cp=self.pick=self.lp=0
        self.duration=300
        self.deadline=self.left=None
        self.alarm=False
        self.laps=[]
        self.notice=''
    def tick(self):
        if self.deadline is not None and time.monotonic()>=self.deadline:
            self.deadline=self.left=None
            self.alarm=True
            return True
        return False
    def sw_total(self,now):
        return self.elapsed+(max(0,now-self.start) if self.start is not None else 0)
    def pages(self):
        if self.page=='Cities':return 'pick',(len(CITIES)+4)//5
        if self.page=='Clock':return 'cp',(len(self.cities)+2)//3
        return 'lp',max(1,(len(self.laps)+2)//3)
    def turn(self,step):
        key,n=self.pages()
        setattr(self,key,(getattr(self,key)+step)%n)
    def gesture(self,a,b):
        if self.tick():return
        if not self.alarm and self.page not in self.tabs+('Cities',):return super().gesture(a,b)
        x,y=a;dx,dy=b[0]-x,b[1]-y
        if self.alarm:
            if 26<=x<214 and 193<=y<245 and max(abs(dx),abs(dy))<23:self.alarm=False
            return
        if max(abs(dx),abs(dy))>=23:
            if self.page!='Timer' and abs(dy)>35:self.turn(1 if dy<0 else -1)
            return
        k=next((k for l,t,r,h,k in self.buttons if l<=x<r and t<=y<h),None)
        now=getattr(self,'touch_begin',None) or time.monotonic()
        if k in self.tabs:self.openapp(k)
        elif k=='Back':self.page='Clock' if self.page!='Clock' else 'Home'
        elif k in ('Home','Recent'):self.page=k
        elif k=='Cities':self.page=k;self.pick=0;self.notice=''
        elif k=='More':self.turn(1)
        elif k in CITIES:
            if k in self.cities:
                if len(self.cities)==1:self.notice='Keep one city';return
                self.cities.remove(k)
            else:self.cities.append(k)
            self.cp=(len(self.cities)-1)//3
            self.notice=''
            try:
                with tempfile.NamedTemporaryFile('w',dir=self.home,delete=False) as f:json.dump(self.cities,f)
                os.replace(f.name,self.cityfile)
            except OSError:self.notice='Session only'
        elif k=='Start':self.start=now
        elif k=='Pause':self.elapsed=self.sw_total(now);self.start=None
        elif k=='Reset':self.elapsed=0;self.laps=[];self.lp=0
        elif k=='Lap' and len(self.laps)<999:self.laps.append(self.sw_total(now));self.lp=0
        elif k=='Run':
            seconds=self.duration if self.left is None else self.left
            if seconds>0:self.deadline=now+seconds;self.left=None
        elif k=='Hold' and self.deadline is not None:
            self.left=max(0,self.deadline-now);self.deadline=None
        elif k=='Cancel':self.deadline=self.left=None
        elif isinstance(k,int):self.duration=k
        elif isinstance(k,tuple):
            unit,step=k
            limit=100 if unit==3600 else 60
            old=(self.duration//unit)%limit
            self.duration+=unit*((old+step)%limit-old)
    def draw(self):
        self.tick()
        p=self.page
        if not self.alarm and p not in self.tabs+('Cities',):return super().draw()
        self.buttons=[]
        im=backdrop(self.light,self.accent).copy()
        d=NatureDraw(im,self.colors)
        white=self.colors['ink'];gray=self.colors['sub'];blue=self.colors['accent'];tile=self.colors['card'];go=self.colors['selected'];red=self.colors['selected']
        def text(x,y,s,z=14,c=white,a='mm'):
            d.text((x,y),str(s),font=font(z),fill=c,anchor=a)
        def btn(x,y,w,h,k,title,color=tile,z=14,ink=white):
            self.buttons.append((x,y,x+w,y+h,k))
            if color:d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),min(22,h//2),color)
            text(x+w//2,y+h//2,title,z,ink)
        def pager(y):
            key,n=self.pages()
            if n>1:btn(67,y,106,30,'More',f'{getattr(self,key)+1} / {n}   ›',None,14,blue)
        if self.alarm:
            text(120,74,'Timer',19,gray)
            text(120,127,"Time’s up",32)
            btn(26,193,188,52,'Dismiss','Dismiss',go,17)
            return im
        if p=='Clock':
            text(11,20,'World clock',21,white,'lm')
            btn(179,1,58,39,'Cities','+',None,28,blue)
            dt=datetime.now().astimezone()
            text(12,51,dt.strftime('%H:%M:%S'),19,blue,'lm')
            text(228,51,dt.strftime('%a, %d %b'),13,gray,'rm')
            for i,name in enumerate(self.cities[self.cp*3:self.cp*3+3]):
                y=67+47*i
                d.rounded_rectangle((7,y,232,y+43),16,tile)
                text(18,y+14,name,14,white,'lm')
                try:city=dt.astimezone(ZoneInfo(CITIES[name]))
                except (KeyError,ValueError,OSError):
                    text(18,y+31,'Need tzdata',11,gray,'lm');continue
                day=(city.date()-dt.date()).days
                text(18,y+31,{-1:'Yesterday',0:'Today',1:'Tomorrow'}.get(day,city.strftime('%a')),11,gray,'lm')
                text(221,y+22,city.strftime('%H:%M'),22,white,'rm')
            pager(207)
        elif p=='Cities':
            text(12,20,self.notice or 'Choose cities',17,white,'lm')
            btn(165,0,73,40,'Clock','Done',None,15,blue)
            for i,name in enumerate(sorted(CITIES)[5*self.pick:5*self.pick+5]):
                btn(8,41+39*i,224,38,name,('✓  ' if name in self.cities else '+  ')+name,go if name in self.cities else tile)
            pager(240)
        elif p=='Stopwatch':
            running=self.start is not None
            text(120,22,'Stopwatch',19)
            value=self.sw_total(time.monotonic())
            text(120,64,stamp(value),32 if value<360000 else 24)
            if self.laps:
                for i in range(3):
                    n=len(self.laps)-1-self.lp*3-i
                    if n<0:break
                    y=100+i*23
                    text(16,y,'Lap '+str(n+1),13,blue,'lm')
                    text(222,y,stamp(self.laps[n]),14,white,'rm')
                pager(156)
            else:text(120,127,'Running' if running else 'Paused' if self.elapsed else 'Ready',14,gray)
            btn(8,188,108,44,'Lap' if running else 'Reset',('Lap' if len(self.laps)<999 else 'Full') if running else 'Reset')
            btn(124,188,108,44,'Pause' if running else 'Start','Pause' if running else 'Resume' if self.elapsed else 'Start',red if running else go)
        else:
            text(120,20,'Timer',19)
            active=self.deadline is not None
            if active or self.left is not None:
                remain=max(0,self.deadline-time.monotonic()) if active else self.left
                d.ellipse((51,40,189,178),outline=tile,width=5)
                d.arc((51,40,189,178),-90,-90+360*min(1,remain/self.duration),fill=blue,width=5)
                text(120,101,hms(math.ceil(remain)),23)
                text(120,130,'Counting' if active else 'Paused',12,gray)
                btn(8,188,108,44,'Cancel','Cancel')
                btn(124,188,108,44,'Hold' if active else 'Run','Pause' if active else 'Resume',red if active else go)
            else:
                for i,(label,u) in enumerate(zip(['Hours','Minutes','Seconds'],[3600,60,1])):
                    x=6+i*77
                    text(x+37,44,label,12,gray)
                    btn(x,54,74,32,(u,1),'+',tile,21,blue)
                    text(x+37,104,hms(self.duration).split(':')[i],26)
                    btn(x,122,74,32,(u,-1),'−',tile,21,blue)
                    btn(x,155,74,31,[60,300,600][i],['1 min','5 min','10 min'][i],None,13,blue)
                btn(46,189,148,42,'Run','Start' if self.duration else 'Set time',go if self.duration else tile)
        if p!='Cities':
            for i,(key,title) in enumerate(zip(self.tabs,['World','Stopwatch','Timer'])):
                btn(80*i,236,80,42,key,title,None,13,blue if key==p else gray)
                if key==p:d.rounded_rectangle((i*80+24,272,i*80+56,274),1,blue)
        for i,k in enumerate(['Back','Home','Recent']):btn(i*80,278,80,42,k,'',None)
        d.line([(44,292),(36,299),(44,306)],gray,2)
        d.ellipse((112,291,128,307),outline=gray,width=2)
        d.rounded_rectangle((193,292,207,306),3,outline=gray,width=2)
        return im

from decimal import Decimal, localcontext, DecimalException
TOKENS=re.compile(r'\d+(?:\.\d*)?(?:[eE][+-]?\d+)?|\.\d+|[a-z]+|[+*/^()%!\-]')
FUNCS={'sin','cos','tan','asin','acos','atan','sqrt','ln','log','abs'}
class CalcError(ValueError):pass
def calc_value(expr,deg=True):
    if not expr or len(expr)>256:raise CalcError('Enter a calculation')
    tokens=TOKENS.findall(expr)
    if ''.join(tokens)!=expr or len(tokens)>150:raise CalcError('Invalid expression')
    i=0
    # A node keeps track of an explicit percentage for additive calculations.
    def parse(minbp=0,depth=0):
        nonlocal i
        if depth>40 or i>=len(tokens):raise CalcError('Incomplete expression')
        k=tokens[i];i+=1
        if k in ('+','-'):
            n=parse(25,depth+1);a=(n[0] if k=='+' else -n[0],n[1])
        elif k=='(' or k in FUNCS:
            if k!='(':
                if i>=len(tokens) or tokens[i]!='(':raise CalcError('Missing (')
                i+=1
            x=parse(0,depth+1)
            if i>=len(tokens) or tokens[i]!=')':raise CalcError('Missing )')
            i+=1
            if k=='(':a=x
            elif k=='sqrt':a=(x[0].sqrt(),False)
            elif k=='abs':a=(abs(x[0]),False)
            else:
                v=float(x[0])
                if k in ('sin','cos','tan') and deg:v=math.radians(v)
                if k=='tan' and abs(math.cos(v))<1e-14:raise CalcError('Undefined tangent')
                r=getattr(math,{'ln':'log','log':'log10'}.get(k,k))(v)
                if deg and k in ('asin','acos','atan'):r=math.degrees(r)
                if abs(r)<1e-15 and k in ('sin','cos','tan'):r=0
                a=(Decimal(format(r,'.15g')),False)
        elif k in ('pi','e'):
            a=(Decimal('3.141592653589793238462643383') if k=='pi' else Decimal('2.718281828459045235360287471'),False)
        else:a=(Decimal(k),False)
        while i<len(tokens):
            k=tokens[i]
            if k in ('%','!'):
                if 40<minbp:break
                i+=1
                if k=='%':a=(a[0]/100,True)
                else:
                    n=a[0]
                    if n<0 or n>170 or n!=int(n):raise CalcError('Use integer 0–170')
                    a=(Decimal(math.factorial(int(n))),False)
                continue
            bp={'+':10,'-':10,'*':20,'/':20,'^':30}.get(k,-1)
            if bp<minbp:break
            i+=1;b=parse(bp if k=='^' else bp+1,depth+1)
            x,y=a[0],b[0]
            if b[1] and k in ('+','-'):y=x*y
            if k=='^' and abs(y)>10000:raise CalcError('Exponent too large')
            a=({'+':lambda:x+y,'-':lambda:x-y,'*':lambda:x*y,'/':lambda:x/y,'^':lambda:x**y}[k](),False)
        if not a[0].is_finite():raise CalcError('Result out of range')
        return a
    with localcontext() as ctx:
        ctx.prec=28;ctx.Emax=999;ctx.Emin=-999
        try:
            result=parse()[0]
            if i!=len(tokens):raise CalcError('Invalid expression')
            return result
        except (DecimalException,ValueError,OverflowError,ZeroDivisionError) as e:
            if isinstance(e,CalcError):raise
            raise CalcError('Math error') from None
def calc_format(v):
    if not v:return '0'
    with localcontext() as c:
        c.prec=16
        v=(+v).normalize()
        if -8<=v.adjusted()<16:return format(v,'f')
        return format(v,'E').replace('E','e')
def calc_pretty(x):
    return x.replace('sqrt','√').replace('pi','π').replace('*','×').replace('/','÷').replace('-','−')
UNITS={
'Length':{'m':'1','km':'1000','cm':'.01','mm':'.001','mi':'1609.344','ft':'.3048','in':'.0254'},
'Mass':{'kg':'1','g':'.001','mg':'.000001','lb':'.45359237','oz':'.028349523125'},
'Area':{'m²':'1','km²':'1000000','cm²':'.0001','ha':'10000','ft²':'.09290304'},
'Volume':{'L':'1','mL':'.001','m³':'1000','US gal':'3.785411784','US fl oz':'.0295735295625'},
'Temperature':{'°C':'1','°F':'1','K':'1'},
'Time':{'s':'1','min':'60','h':'3600','day':'86400','week':'604800'},
'Speed':{'m/s':'1','km/h':'0.2777777777777777777777777778','mph':'.44704','knot':'.5144444444444444444444444444'},
'Data':{'B':'1','KB':'1000','MB':'1000000','GB':'1000000000','KiB':'1024','MiB':'1048576','GiB':'1073741824'}}
def convert_value(value,cat,src,dst):
    v=Decimal(value)
    if cat=='Temperature':
        c=(v-32)*5/9 if src=='°F' else v-Decimal('273.15') if src=='K' else v
        if c<Decimal('-273.15'):raise CalcError('Below absolute zero')
        return c*9/5+32 if dst=='°F' else c+Decimal('273.15') if dst=='K' else c
    return v*Decimal(UNITS[cat][src])/Decimal(UNITS[cat][dst])
class PocketCalc(OneClock):
    calc_pages=('Calculator','CalcHistory','CalcUnits')
    def __init__(self,*args):
        super().__init__(*args)
        self.expression=''
        self.calcdone=False
        self.calc_info=''
        self.science=False
        self.deg=True
        self.histpath=self.home/'.pocket-calc-history.json'
        self.history=[]
        self.histpage=0
        self.clearhistory=False
        try:
            if self.histpath.stat().st_size<=65536:
                h=json.loads(self.histpath.read_text())
                if isinstance(h,list):self.history=[r for r in h if isinstance(r,list) and len(r)==2 and all(isinstance(v,str) and len(v)<=256 for v in r)][:60]
        except (OSError,ValueError):pass
        self.cat=0;self.src=0;self.dst=1;self.unitval='0'
    def save_history(self):
        try:
            with tempfile.NamedTemporaryFile('w',dir=self.home,delete=False) as f:json.dump(self.history,f)
            os.replace(f.name,self.histpath)
        except OSError:self.calc_info='History not saved'
    def evaluate_calc(self):
        exp=self.expression
        missing=exp.count('(')-exp.count(')')
        if missing>0:exp+=')'*missing
        return exp,calc_format(calc_value(exp,self.deg))
    def calc_key(self,k):
        e=self.expression
        self.calc_info=''
        if k=='AC':self.expression='';self.calcdone=False;return
        if k=='DEL':
            if e.endswith('('):
                m=re.search(r'[a-z]+\($',e);e=e[:m.start()] if m else e[:-1]
            else:e=e[:-1]
            self.expression=e;self.calcdone=False;return
        if k=='=':
            try:exp,result=self.evaluate_calc()
            except CalcError as err:self.calc_info=str(err);return
            self.history=([[exp,result]]+self.history)[:60];self.save_history()
            self.expression=result;self.calcdone=True;return
        if k=='sign':
            if not e:self.expression='-'
            else:
                m=re.search(r'(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$',e)
                if m:
                    p=e[:m.start()]
                    if p.endswith('-') and (len(p)==1 or p[-2] in '+-*/^('):
                        self.expression=p[:-1]+m[0]
                    else:self.expression=p+'-'+m[0]
                else:self.expression='-('+e+')'
            self.calcdone=False;return
        if len(e)>=230:return
        if self.calcdone and (k.isdigit() or k=='.'):e=''
        self.calcdone=False
        if k in FUNCS:k=k+'('
        if k=='square':k='^2'
        if k=='inv':k='^(-1)'
        if k in ('+','-','*','/','^'):
            if not e and k!='-':return
            if e and e[-1] in '+-*/^' and k!='-':e=e[:-1]
        elif k=='.':
            m=re.search(r'[0-9.]+$',e)
            if m and '.' in m[0]:return
            if not m:k='0.'
        elif k==')':
            if e.count('(')<=e.count(')') or not e or e[-1] in '+-*/^(':return
        elif k in ('%','!','^2','^(-1)'):
            if not e or e[-1] in '+-*/^(':return
        if e and ((k=='(' or k.endswith('(') or k in ('pi','e')) and (e[-1].isdigit() or e[-1] in ')%!ie') or (k[0].isdigit() and e[-1] in ')%!ie')):e+='*'
        self.expression=e+k
    def gesture(self,a,b):
        if self.alarm or self.tick() or self.page not in self.calc_pages:return super().gesture(a,b)
        dx,dy=b[0]-a[0],b[1]-a[1]
        if max(abs(dx),abs(dy))>=23:
            if self.page=='CalcHistory' and abs(dy)>30:self.histpage=max(0,min(max(0,(len(self.history)-1)//4),self.histpage+(1 if dy<0 else -1)))
            return
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if k is None:return
        if k=='Back':self.page='Home' if self.page=='Calculator' else 'Calculator';self.clearhistory=False
        elif k in ('Home','Recent'):self.page=k
        elif k=='history':self.page='CalcHistory';self.histpage=0;self.clearhistory=False
        elif k=='units':self.page='CalcUnits'
        elif k=='science':self.science=not self.science
        elif k=='angle':self.deg=not self.deg
        elif self.page=='CalcHistory':
            if k=='prev':self.histpage=max(0,self.histpage-1)
            elif k=='next':self.histpage=min(max(0,(len(self.history)-1)//4),self.histpage+1)
            elif k=='clear':self.clearhistory=True
            elif k=='confirm':self.history=[];self.histpage=0;self.clearhistory=False;self.save_history()
            elif k=='cancel':self.clearhistory=False
            elif isinstance(k,int):self.expression=self.history[k][1];self.calcdone=True;self.page='Calculator'
        elif self.page=='CalcUnits':
            cat=list(UNITS)[self.cat];n=len(UNITS[cat])
            if k=='cat':self.cat=(self.cat+1)%len(UNITS);self.src=0;self.dst=1
            elif k=='src':self.src=(self.src+1)%n
            elif k=='dst':self.dst=(self.dst+1)%n
            elif k=='swap':self.src,self.dst=self.dst,self.src
            elif k=='AC':self.unitval='0'
            elif k=='DEL':self.unitval=self.unitval[:-1] or '0'
            elif k=='sign':self.unitval=self.unitval[1:] if self.unitval.startswith('-') else '-'+self.unitval
            elif len(self.unitval)<16 and (k.isdigit() or k=='.' and '.' not in self.unitval):
                self.unitval=k if self.unitval=='0' and k!='.' else self.unitval+k
        else:self.calc_key(k)
    def draw(self):
        self.tick()
        if self.alarm or self.page not in self.calc_pages:return super().draw()
        self.buttons=[]
        im=backdrop(self.light,self.accent).copy()
        d=NatureDraw(im,self.colors)
        white=self.colors['ink'];gray=self.colors['sub'];mint=self.colors['accent'];key=self.colors['card'];op=self.colors['faint']
        def text(x,y,s,z=14,c=white,a='mm',width=220):
            s=str(s)
            while z>10 and d.textlength(s,font=font(z))>width:z-=1
            if d.textlength(s,font=font(z))>width:
                while len(s)>1 and d.textlength('…'+s,font=font(z))>width:s=s[1:]
                s='…'+s
            d.text((x,y),s,font=font(z),fill=c,anchor=a)
        def btn(x,y,w,h,k,label=None,col=key,c=white,z=18):
            self.buttons.append((x,y,x+w,y+h,k))
            if col:d.rounded_rectangle((x+2,y+2,x+w-3,y+h-3),9,col)
            text(x+w//2,y+h//2,k if label is None else label,z,c,width=w-8)
        if self.page=='Calculator':
            text(12,13,'Calculator',14,gray,'lm')
            text(230,36,calc_pretty(self.expression or '0'),24,white,'rm')
            r=self.calc_info
            if not r and not self.calcdone:
                try:r='= '+self.evaluate_calc()[1]
                except CalcError:pass
            text(230,61,r,17,mint,'rm')
            for j,(k,l) in enumerate([('history','History'),('units','Units'),('science','123' if self.science else 'ƒx'),('angle','DEG' if self.deg else 'RAD')]):
                btn(j*60,75,60,29,k,l,None,mint,12)
            keys=[['AC','(',')','DEL'],['7','8','9','/'],['4','5','6','*'],['1','2','3','-'],['sign','0','.','+'],['%','^','inv','=']]
            if self.science:keys=[['sin','cos','tan','DEL'],['asin','acos','atan','angle'],['ln','log','sqrt','^'],['pi','e','square','inv'],['(',')','!','%'],['AC','sign','science','=']]
            labels={'DEL':'⌫','sign':'±','square':'x²','inv':'1/x','sqrt':'√','pi':'π','^':'xʸ','/':'÷','*':'×','-':'−','science':'123','angle':'DEG' if self.deg else 'RAD'}
            for i,row in enumerate(keys):
                for j,k in enumerate(row):
                    color=mint if k=='=' else op if k in ('/','*','-','+','%','^','inv','AC','DEL') else key
                    btn(j*60,106+i*28,60,28,k,labels.get(k,k),color,self.colors['reverse'] if k=='=' else mint if color==op else white,16 if len(labels.get(k,k))<4 else 12)
        elif self.page=='CalcHistory':
            text(12,20,'History',21,white,'lm')
            btn(172,3,64,34,'clear','Clear',None,mint,13)
            if self.clearhistory:
                text(120,106,'Clear all history?',17)
                btn(10,139,108,44,'cancel','Cancel',key)
                btn(122,139,108,44,'confirm','Clear',op,mint)
            else:
                if not self.history:text(120,123,'No calculations yet',14,gray)
                for i,(ex,res) in enumerate(self.history[self.histpage*4:self.histpage*4+4]):
                    y=43+i*48
                    d.rounded_rectangle((7,y,232,y+44),9,key)
                    text(222,y+13,calc_pretty(ex),13,gray,'rm',204)
                    text(222,y+32,'= '+res,17,mint,'rm',204)
                    self.buttons.append((7,y,233,y+44,self.histpage*4+i))
                btn(8,240,64,32,'prev','‹',key)
                text(120,256,f'{self.histpage+1} / {max(1,(len(self.history)+3)//4)}',12,gray)
                btn(168,240,64,32,'next','›',key)
        else:
            cat=list(UNITS)[self.cat];units=list(UNITS[cat]);src,dst=units[self.src],units[self.dst]
            btn(5,2,230,33,'cat',cat+'  ▾',key,mint,17)
            btn(5,40,76,39,'src',src+' ▾',op,mint,13)
            text(230,59,self.unitval,23,white,'rm',145)
            btn(5,83,76,39,'dst',dst+' ▾',op,mint,13)
            try:out=calc_format(convert_value(self.unitval,cat,src,dst))
            except (DecimalException,ValueError):out='Invalid value'
            text(230,102,out,20,mint,'rm',145)
            for i,row in enumerate([['7','8','9','AC'],['4','5','6','DEL'],['1','2','3','swap'],['sign','0','.','Back']]):
                for j,k in enumerate(row):btn(j*60,127+i*37,60,37,k,{'sign':'±','swap':'⇅','DEL':'⌫','Back':'Done'}.get(k,k),key,white,17)
        d.rectangle((0,278,239,319),self.colors['nav'])
        for i,k in enumerate(['Back','Home','Recent']):btn(i*80,278,80,42,k,'',None)
        d.line([(44,292),(36,299),(44,306)],gray,2)
        d.ellipse((112,291,128,307),outline=gray,width=2)
        d.rounded_rectangle((193,292,207,306),3,outline=gray,width=2)
        return im

import calendar as calmod
from datetime import date, timedelta
from uuid import uuid4
CAL_REMINDERS=(-1,0,5,10,30,60,1440)
def cal_month(d,delta):
    m=d.year*12+d.month-1+delta
    y,m=divmod(m,12)
    if not 1900<=y<=2100:return d
    return date(y,m+1,min(d.day,calmod.monthrange(y,m+1)[1]))
def event_time(e):
    if e['minute'] is None:return 'All day'
    h,m=divmod(e['minute'],60)
    return f'{h:02d}:{m:02d}'
def event_due(e):
    if e['remind']<0:return None
    day=date.fromisoformat(e['date'])
    n=540 if e['minute'] is None else e['minute']
    return datetime(day.year,day.month,day.day,n//60,n%60).timestamp()-60*e['remind']
def remind_text(e):
    r=e['remind']
    if r<0:return 'Off'
    if r==0:return 'At 09:00' if e['minute'] is None else 'At event time'
    return '1 day before' if r==1440 else '1 hour before' if r==60 else f'{r} min before'
def valid_event(e):
    try:
        if not isinstance(e,dict):return False
        d=date.fromisoformat(e['date'])
        return (1900<=d.year<=2100 and isinstance(e['id'],str) and len(e['id'])==32
            and isinstance(e['title'],str) and 0<len(e['title'])<=80 and (e['minute'] is None or type(e['minute']) is int and 0<=e['minute']<1440)
            and type(e['remind']) is int and e['remind'] in CAL_REMINDERS and type(e['seen']) is bool)
    except (KeyError,ValueError,TypeError):return False
class PocketCalendar(PocketCalc):
    calendar_pages=('Calendar','CalDay','CalAgenda','CalEdit','CalTitle','CalTime')
    def __init__(self,*args):
        super().__init__(*args)
        self.calfile=self.home/'.pocket-calendar.json'
        self.events=[]
        self.caldate=date.today()
        self.caloffset=0
        self.draft=None
        self.cal_err=''
        self.cal_upper=True
        self.cal_symbols=False
        self.cal_delete=False
        self.cal_notice=None
        self.cal_checked=0
        self.cal_load_ok=True
        try:
            if self.calfile.stat().st_size>1024*1024:raise ValueError('Calendar too large')
            data=json.loads(self.calfile.read_text())
            if not isinstance(data,list) or not all(valid_event(e) for e in data) or len({e['id'] for e in data})!=len(data):raise ValueError('Invalid calendar')
            self.events=data
        except FileNotFoundError:pass
        except (OSError,ValueError):
            self.cal_load_ok=False
            self.cal_err='Calendar data unreadable'
    def cal_save(self,events):
        if not self.cal_load_ok:
            self.cal_err='Repair calendar data first'
            return False
        tmp=None
        try:
            with tempfile.NamedTemporaryFile('w',dir=self.home,delete=False) as f:
                tmp=f.name
                json.dump(events,f,ensure_ascii=False)
                f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.calfile)
            self.events=events
            self.cal_err=''
            self.cal_checked=0
            return True
        except OSError:
            self.cal_err='Could not save'
            if tmp:
                try:os.unlink(tmp)
                except OSError:pass
            return False
    def tick(self):
        changed=super().tick()
        now=time.monotonic()
        if self.cal_notice is None and now>=self.cal_checked:
            self.cal_checked=now+1
            wall=time.time()
            for e in self.events:
                due=event_due(e)
                if not e['seen'] and due is not None and due<=wall<=due+86400:
                    self.cal_notice=e.copy();changed=True;break
        return changed
    def cal_list(self):
        day=self.caldate.isoformat()
        prefix=day[:7] if self.page=='CalAgenda' else day
        return sorted((e for e in self.events if e['date'].startswith(prefix)),key=lambda e:(e['date'], -1 if e['minute'] is None else e['minute'],e['title'].lower()))
    def cal_new(self):
        self.draft=dict(id=uuid4().hex,title='',date=self.caldate.isoformat(),minute=540,remind=10,seen=False)
        self.cal_delete=False
        self.cal_upper=True
        self.cal_symbols=False
        self.page='CalTitle'
    def cal_reminder_ack(self,view=False):
        e=self.cal_notice
        items=[dict(v,seen=True) if v['id']==e['id'] else v for v in self.events]
        if not self.cal_save(items):
            # Keep acknowledgement for this running session if the card is read-only.
            self.events=items
        self.cal_notice=None
        if view:
            self.caldate=date.fromisoformat(e['date'])
            self.draft=dict(e,seen=True)
            self.cal_delete=False
            self.page='CalEdit'
    def gesture(self,a,b):
        self.tick()
        if self.alarm:return super().gesture(a,b)
        dx,dy=b[0]-a[0],b[1]-a[1]
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if self.cal_notice:
            if max(abs(dx),abs(dy))<23 and k in ('cal-dismiss','cal-view'):self.cal_reminder_ack(k=='cal-view')
            return
        p=self.page
        if p not in self.calendar_pages:return super().gesture(a,b)
        if max(abs(dx),abs(dy))>=23:
            if p=='Calendar' and abs(dx)>40 and abs(dx)>abs(dy):self.caldate=cal_month(self.caldate,1 if dx<0 else -1)
            elif p in ('CalDay','CalAgenda') and abs(dy)>30:self.caloffset=max(0,min(max(0,(len(self.cal_list())-1)//4),self.caloffset+(1 if dy<0 else -1)))
            return
        if k is None:return
        if k=='Back':
            self.page={'Calendar':'Home','CalDay':'Calendar','CalAgenda':'Calendar','CalEdit':'CalDay','CalTitle':'CalEdit','CalTime':'CalEdit'}[p]
            self.cal_delete=False
        elif k in ('Home','Recent'):
            self.cal_delete=False;self.page=k
        elif p=='Calendar':
            if isinstance(k,date):self.caldate=k;self.caloffset=0
            elif k=='prev':self.caldate=cal_month(self.caldate,-1)
            elif k=='next':self.caldate=cal_month(self.caldate,1)
            elif k=='today':self.caldate=date.today()
            elif k=='add':self.cal_new()
            elif k in ('CalDay','CalAgenda'):self.page=k;self.caloffset=0
        elif p in ('CalDay','CalAgenda'):
            if k=='add':self.cal_new()
            elif k=='prev':self.caloffset=max(0,self.caloffset-1)
            elif k=='next':self.caloffset=min(max(0,(len(self.cal_list())-1)//4),self.caloffset+1)
            elif isinstance(k,tuple) and k[0]=='event':
                event=next((e for e in self.events if e['id']==k[1]),None)
                if event:
                    self.draft=event.copy();self.caldate=date.fromisoformat(event['date'])
                    self.cal_delete=False;self.page='CalEdit'
        elif p=='CalTitle':
            if k=='shift':self.cal_upper=not self.cal_upper
            elif k=='symbols':self.cal_symbols=not self.cal_symbols
            elif k=='del':self.draft['title']=self.draft['title'][:-1]
            elif k=='done':self.page='CalEdit'
            elif k=='clear-title':self.draft['title']=''
            elif k=='space':self.draft['title']=(self.draft['title']+' ')[:80]
            elif isinstance(k,tuple):self.draft['title']=(self.draft['title']+k[1])[:80];self.cal_upper=False
        elif p=='CalTime':
            if k=='done':self.page='CalEdit'
            elif k=='all-day':self.draft['minute']=None if self.draft['minute'] is not None else 540
            elif isinstance(k,int) and self.draft['minute'] is not None:
                n=self.draft['minute'];h,m=divmod(n,60)
                self.draft['minute']=(h+(k//60 if abs(k)==60 else 0))%24*60+(m+(k if abs(k)!=60 else 0))%60
        elif p=='CalEdit':
            d=self.draft
            if self.cal_delete:
                if k=='confirm-delete':
                    if self.cal_save([e for e in self.events if e['id']!=d['id']]):self.page='CalDay';self.cal_delete=False;self.caloffset=0
                elif k=='cancel-delete':self.cal_delete=False
                return
            if k=='title':self.page='CalTitle'
            elif k=='time':self.page='CalTime'
            elif k=='remind':d['remind']=CAL_REMINDERS[(CAL_REMINDERS.index(d['remind'])+1)%len(CAL_REMINDERS)]
            elif k in ('day-','day+'):
                day=date.fromisoformat(d['date'])+timedelta(days=1 if k=='day+' else -1)
                if 1900<=day.year<=2100:d['date']=day.isoformat();self.caldate=day
            elif k=='delete':self.cal_delete=True
            elif k=='save':
                d['title']=d['title'].strip()
                if not d['title']:self.cal_err='Enter an event title';return
                if len(self.events)>=500 and not any(e['id']==d['id'] for e in self.events):self.cal_err='500 event limit';return
                original=next((e for e in self.events if e['id']==d['id']),None)
                if not original or any(d[key]!=original[key] for key in ('date','minute','remind')):d['seen']=False
                if self.cal_save([e for e in self.events if e['id']!=d['id']]+[d.copy()]):
                    self.caldate=date.fromisoformat(d['date']);self.caloffset=0;self.page='CalDay'
    def draw(self):
        self.tick()
        if self.alarm or (self.cal_notice is None and self.page not in self.calendar_pages):return super().draw()
        self.buttons=[]
        im=backdrop(self.light,self.accent).copy()
        dr=NatureDraw(im,self.colors)
        white=self.colors['ink'];gray=self.colors['sub'];blue=self.colors['accent'];accent=self.colors['selected'];tile=self.colors['card'];mint=self.colors['accent']
        def txt(x,y,s,z=14,c=white,a='mm',width=220):
            s=str(s)
            while z>10 and dr.textlength(s,font=font(z))>width:z-=1
            if dr.textlength(s,font=font(z))>width:
                while s and dr.textlength(s+'…',font=font(z))>width:s=s[:-1]
                s+='…'
            dr.text((x,y),s,font=font(z),fill=c,anchor=a)
        def btn(x,y,w,h,k,label,col=tile,c=white,z=14):
            self.buttons.append((x,y,x+w,y+h,k))
            if col:dr.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),min(10,h//2),col)
            txt(x+w//2,y+h//2,label,z,c,width=w-6)
        p=self.page
        if self.cal_notice:
            e=self.cal_notice
            txt(120,44,'Calendar reminder',19,blue)
            txt(120,105,e['title'],25)
            txt(120,148,date.fromisoformat(e['date']).strftime('%a, %d %b'),15,gray)
            txt(120,174,event_time(e),19)
            btn(8,220,108,48,'cal-dismiss','Dismiss')
            btn(124,220,108,48,'cal-view','View',accent)
            return im
        if p=='Calendar':
            dt=self.caldate;today=date.today()
            txt(12,14,'Calendar',13,gray,'lm')
            btn(176,1,61,27,'today','Today',None,blue,12)
            btn(4,31,36,32,'prev','‹',None,blue,25)
            txt(120,47,dt.strftime('%B %Y'),22)
            btn(200,31,36,32,'next','›',None,blue,25)
            days={e['date'] for e in self.events if e['date'].startswith(dt.isoformat()[:7])}
            for j,s in enumerate(['Mo','Tu','We','Th','Fr','Sa','Su']):txt(17+34*j,75,s,11,gray if j<5 else blue)
            for i,row in enumerate(calmod.Calendar().monthdayscalendar(dt.year,dt.month)):
                for j,n in enumerate(row):
                    if not n:continue
                    day=date(dt.year,dt.month,n);x=17+34*j;y=96+i*24
                    if day==dt:dr.rounded_rectangle((x-13,y-11,x+13,y+11),7,accent)
                    elif day==today:dr.rounded_rectangle((x-13,y-11,x+13,y+11),7,outline=blue,width=1)
                    txt(x,y,str(n),13,white if j<5 or day==dt else blue)
                    if day.isoformat() in days:dr.ellipse((x-2,y+7,x+2,y+10),mint)
                    self.buttons.append((34*j,y-12,34*j+34,y+12,day))
            count=sum(e['date']==dt.isoformat() for e in self.events)
            txt(10,243,dt.strftime('%d %b')+'  ·  '+str(count)+(' event' if count==1 else ' events'),12,blue,'lm',128)
            btn(140,230,58,44,'CalDay','Day',tile,white,13)
            btn(200,230,36,44,'add','+',accent,white,24)
            btn(5,252,130,22,'CalAgenda','Month agenda',None,gray,12)
        elif p in ('CalDay','CalAgenda'):
            txt(10,17,self.caldate.strftime('%a, %d %b') if p=='CalDay' else self.caldate.strftime('%B agenda'),19,white,'lm',172)
            btn(192,1,44,35,'add','+',accent,white,23)
            entries=self.cal_list()
            if not entries:txt(120,132,'No events',16,gray)
            for i,e in enumerate(entries[self.caloffset*4:self.caloffset*4+4]):
                y=42+i*47
                dr.rounded_rectangle((6,y,233,y+43),9,tile)
                dr.rounded_rectangle((9,y+7,12,y+36),2,mint)
                txt(19,y+12,e['title'],15,white,'lm',208)
                label=(date.fromisoformat(e['date']).strftime('%d %b')+' · ' if p=='CalAgenda' else '')+event_time(e)
                txt(19,y+31,label,12,gray,'lm')
                self.buttons.append((6,y,234,y+44,('event',e['id'])))
            btn(6,240,60,34,'prev','‹',tile,blue,20)
            txt(120,256,f'{self.caloffset+1} / {max(1,(len(entries)+3)//4)}',12,gray)
            btn(174,240,60,34,'next','›',tile,blue,20)
        elif p=='CalTitle':
            txt(10,17,'Event title',20,white,'lm')
            btn(172,1,64,34,'done','Done',accent,white,13)
            txt(10,53,self.draft['title'] or 'Enter title',17,white if self.draft['title'] else gray,'lm')
            btn(6,71,228,27,'clear-title','Clear title',None,gray,12)
            rows=('1234567890','@#$%&*+-=','.,!?()/:') if self.cal_symbols else ('qwertyuiop','asdfghjkl','zxcvbnm')
            keyboard3(self,im,105,rows,self.cal_upper,[(50,'symbols','ABC' if self.cal_symbols else '123'),(44,'shift','↑'),(96,'space','Space'),(50,'del','⌫')])
        elif p=='CalTime':
            txt(10,17,'Event time',20,white,'lm')
            btn(172,1,64,34,'done','Done',accent,white,13)
            n=self.draft['minute']
            btn(8,42,224,43,'all-day','All day  '+('ON' if n is None else 'OFF'),accent if n is None else tile)
            if n is not None:
                h,m=divmod(n,60)
                for i,(v,name,u) in enumerate([(h,'Hour',60),(m,'Minute',1)]):
                    x=8+120*i
                    txt(x+52,104,name,13,gray)
                    btn(x,117,104,40,u,'+',tile,blue,22)
                    txt(x+52,180,f'{v:02d}',32)
                    btn(x,203,104,42,-u,'−',tile,blue,22)
        else:
            e=self.draft
            txt(10,17,'Event',21,white,'lm')
            if self.cal_delete:
                txt(120,110,'Delete this event?',18)
                btn(8,146,108,44,'cancel-delete','Cancel')
                btn(124,146,108,44,'confirm-delete','Delete',self.colors['selected'])
            else:
                btn(5,40,230,42,'title',e['title'] or 'Add title',tile,white,15)
                btn(5,90,39,40,'day-','‹',tile,blue,20)
                txt(120,110,date.fromisoformat(e['date']).strftime('%a, %d %b %Y'),14,white)
                btn(196,90,39,40,'day+','›',tile,blue,20)
                btn(5,137,230,41,'time','Time   ·   '+event_time(e),tile,white,15)
                btn(5,185,230,41,'remind','Reminder   ·   '+remind_text(e),tile,blue,13)
                btn(5,234,110,39,'delete' if any(v['id']==e['id'] for v in self.events) else 'Back','Delete' if any(v['id']==e['id'] for v in self.events) else 'Cancel',tile,gray,14)
                btn(122,234,113,39,'save','Save',accent,white,15)
        if self.cal_err:txt(120,277,self.cal_err,11,self.colors['danger'],a='mb')
        dr.rectangle((0,278,239,319),self.colors['nav'])
        for i,k in enumerate(['Back','Home','Recent']):btn(80*i,278,80,42,k,'',None)
        dr.line([(44,292),(36,299),(44,306)],gray,2)
        dr.ellipse((112,291,128,307),outline=gray,width=2)
        dr.rounded_rectangle((193,292,207,306),3,outline=gray,width=2)
        return im

NOTE_LIMIT=8000
def note_title(n):
    return n['title'].strip() or next((s.strip() for s in n['body'].splitlines() if s.strip()),'Untitled')[:60]
def valid_note(n):
    return (isinstance(n,dict) and isinstance(n.get('id'),str) and len(n['id'])==32
        and isinstance(n.get('title'),str) and len(n['title'])<=80
        and isinstance(n.get('body'),str) and len(n['body'])<=NOTE_LIMIT
        and type(n.get('updated')) in (int,float) and math.isfinite(n['updated']) and 0<=n['updated']<=253402300799
        and type(n.get('pinned')) is bool and type(n.get('deleted')) is bool)
class PocketNotes(PocketCalendar):
    note_pages=('Notes','NoteEdit','NoteSearch','NoteTrash')
    def __init__(self,*args):
        super().__init__(*args)
        self.notes_path=self.home/'.pocket-notes.json'
        self.notes=[]
        self.note_error=''
        self.note_load_ok=True
        self.note_dirty=False
        self.note_due=0
        self.note_offset=0
        self.note_query=''
        self.note_active=None
        self.note_scroll=0
        self.note_cursor=0
        self.note_field='body'
        self.note_keyboard=False
        self.note_upper=False
        self.note_symbols=False
        self.note_confirm=False
        self.note_return='Notes'
        self.note_undo=[]
        self.note_redo=[]
        self.note_sort='recent'
        try:
            if self.notes_path.stat().st_size>8*1024*1024:raise ValueError('Notes too large')
            data=json.loads(self.notes_path.read_text())
            if not isinstance(data,list) or len(data)>200 or not all(valid_note(n) for n in data) or len({n['id'] for n in data})!=len(data):raise ValueError('Invalid notes')
            self.notes=data
        except FileNotFoundError:
            # Migrate once, without changing or deleting the original note.
            try:
                if self.note.is_file() and self.note.stat().st_size<=65536:
                    legacy=self.note.read_text(errors='replace')
                    if legacy.strip():
                        n=self.make_note();n['title']='Original note';n['body']=legacy[:NOTE_LIMIT]
                        self.notes.append(n);self.note_dirty=True;self.note_flush()
            except OSError:self.note_error='Legacy import failed'
        except (OSError,ValueError):
            self.note_load_ok=False;self.note_error='Notes data unreadable'
    def make_note(self):
        return dict(id=uuid4().hex,title='',body='',updated=time.time(),pinned=False,deleted=False)
    def note_flush(self):
        if not self.note_dirty:return True
        if not self.note_load_ok:self.note_error='Repair notes data first';return False
        tmp=None
        try:
            with tempfile.NamedTemporaryFile('w',dir=self.home,delete=False) as f:
                tmp=f.name;json.dump(self.notes,f,ensure_ascii=False)
                f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.notes_path)
            self.note_dirty=False;self.note_error=''
            return True
        except OSError:
            self.note_error='Save failed — retry'
            self.note_due=time.monotonic()+10
            if tmp:
                try:os.unlink(tmp)
                except OSError:pass
            return False
    def note_change(self,n=None):
        if n is not None:n['updated']=time.time()
        self.note_dirty=True;self.note_due=time.monotonic()+1
    def tick(self):
        changed=super().tick()
        if self.note_dirty and time.monotonic()>=self.note_due:
            self.note_flush();changed=True
        return changed
    def note_list(self,trash=False):
        q=self.note_query.casefold() if not trash else ''
        return sorted([n for n in self.notes if n['deleted']==trash and (not q or q in (n['title']+'\n'+n['body']).casefold())], key=lambda n:(not n['pinned'],note_title(n).casefold() if self.note_sort=='title' else -n['updated']))
    def note_get(self):
        return next((n for n in self.notes if n['id']==self.note_active),None)
    def note_open(self,n,field='body'):
        self.note_active=n['id'];self.note_field=field;self.note_cursor=len(n[field]);self.note_keyboard=False
        self.note_scroll=0;self.note_undo=[];self.note_redo=[];self.note_confirm=False
        self.note_upper=False;self.note_symbols=False;self.note_return=self.page
        self.page='NoteEdit'
    def note_edit(self,k):
        n=self.note_get()
        if n is None or n['deleted']:return
        f=self.note_field;v=n[f];i=self.note_cursor
        if k=='left':self.note_cursor=max(0,i-1);return
        if k=='right':self.note_cursor=min(len(v),i+1);return
        if k=='undo':
            if self.note_undo:
                self.note_redo.append((f,v,i));f,v,i=self.note_undo.pop()
                n[f]=v;self.note_field=f;self.note_cursor=i;self.note_change(n)
            return
        if k=='redo':
            if self.note_redo:
                self.note_undo.append((f,v,i));f,v,i=self.note_redo.pop()
                n[f]=v;self.note_field=f;self.note_cursor=i;self.note_change(n)
            return
        if k=='del':new=v[:max(0,i-1)]+v[i:];j=max(0,i-1)
        else:
            s={'space':' ','enter':'\n' if f=='body' else ' '}.get(k) if isinstance(k,str) else k[1] if isinstance(k,tuple) and k[0]=='char' else None
            if s is None:return
            if len(v)+len(s)>(80 if f=='title' else NOTE_LIMIT):self.note_error='Text limit reached';return
            new=v[:i]+s+v[i:];j=i+len(s)
        if new!=v:
            self.note_undo.append((f,v,i));self.note_undo=self.note_undo[-40:];self.note_redo=[]
            n[f]=new;self.note_cursor=j;self.note_change(n);self.note_upper=False
    def note_leave(self,p):
        self.note_flush()
        self.note_keyboard=False;self.note_confirm=False
        self.note_offset=0;self.page=p
    def gesture(self,a,b):
        self.tick()
        if self.alarm or self.cal_notice or self.page not in self.note_pages:return super().gesture(a,b)
        p=self.page;dx,dy=b[0]-a[0],b[1]-a[1]
        n=self.note_get()
        if max(abs(dx),abs(dy))>=23:
            if abs(dy)>30 and p in ('Notes','NoteTrash'):
                count=len(self.note_list(p=='NoteTrash'))
                self.note_offset=max(0,min(max(0,(count-1)//3),self.note_offset+(1 if dy<0 else -1)))
            elif abs(dy)>30 and p=='NoteEdit' and not self.note_keyboard:
                self.note_scroll=max(0,min(self.note_scroll+(5 if dy<0 else -5),max(0,len(self.note_lines(n['body'] if n else ''))-8)))
            return
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if k is None:return
        if k=='Home' or k=='Recent':self.note_leave(k);return
        if k=='Back':
            if p=='NoteEdit' and self.note_keyboard:self.note_keyboard=False;self.note_flush()
            elif p=='NoteEdit' and self.note_confirm:self.note_confirm=False
            else:self.note_leave(self.note_return if p=='NoteEdit' else 'Home' if p=='Notes' else 'Notes')
            return
        if p in ('Notes','NoteTrash'):
            trash=p=='NoteTrash'
            if k=='new':
                if not self.note_load_ok:self.note_error='Repair notes data first';return
                if len(self.notes)>=200:self.note_error='200 note limit';return
                item=self.make_note();self.notes.append(item);self.note_change(item);self.note_open(item,'title')
                self.note_keyboard=True;self.note_upper=True
            elif k=='search':self.note_upper=False;self.note_symbols=False;self.page='NoteSearch'
            elif k=='trash':self.page='NoteTrash';self.note_offset=0
            elif k=='sort':self.note_sort='title' if self.note_sort=='recent' else 'recent';self.note_offset=0
            elif k=='prev':self.note_offset=max(0,self.note_offset-1)
            elif k=='next':self.note_offset=min(max(0,(len(self.note_list(trash))-1)//3),self.note_offset+1)
            elif isinstance(k,tuple) and k[0]=='note':
                item=next((v for v in self.notes if v['id']==k[1]),None)
                if item:self.note_open(item)
        elif p=='NoteSearch':
            if k=='done':self.note_leave('Notes')
            elif k=='clear':self.note_query=''
            elif k=='shift':self.note_upper=not self.note_upper
            elif k=='symbols':self.note_symbols=not self.note_symbols
            elif k=='del':self.note_query=self.note_query[:-1]
            elif k=='space':self.note_query=(self.note_query+' ')[:80]
            elif isinstance(k,tuple):self.note_query=(self.note_query+k[1])[:80];self.note_upper=False
        elif n:
            if self.note_confirm:
                if k=='cancel':self.note_confirm=False
                elif k=='confirm':
                    self.notes=[v for v in self.notes if v['id']!=n['id']]
                    self.note_change();self.note_leave('NoteTrash')
                return
            if k=='restore':
                n['deleted']=False;self.note_change(n);self.note_leave('Notes')
            elif k=='delete':
                if n['deleted']:self.note_confirm=True
                else:n['deleted']=True;self.note_change(n);self.note_leave('Notes')
            elif k=='pin' and not n['deleted']:n['pinned']=not n['pinned'];self.note_change(n)
            elif k=='export' and not n['deleted']:
                # Unique filename; never overwrite an existing export.
                try:
                    with tempfile.NamedTemporaryFile('w',dir=self.home,prefix='PocketNote-',suffix='.txt',delete=False) as f:
                        f.write(note_title(n)+'\n\n'+n['body'])
                    self.note_error='Exported '+Path(f.name).name
                except OSError:self.note_error='Export failed'
            elif k in ('title','body') and not n['deleted']:
                self.note_field=k;self.note_cursor=len(n[k]);self.note_keyboard=True
            elif k=='done':
                if self.note_field=='title' and not n['deleted']:
                    self.note_field='body';self.note_cursor=len(n['body']);self.note_upper=True
                    self.note_flush()
                else:self.note_keyboard=False;self.note_flush()
            elif k=='shift':self.note_upper=not self.note_upper
            elif k=='symbols':self.note_symbols=not self.note_symbols
            else:self.note_edit(k)
    def note_lines(self,text):
        lines=[]
        for paragraph in text.split('\n'):
            lines.extend(textwrap.wrap(paragraph,28,replace_whitespace=False,drop_whitespace=False) or [''])
        return lines or ['']
    def draw(self):
        self.tick()
        if self.alarm or self.cal_notice or self.page not in self.note_pages:return super().draw()
        self.buttons=[]
        im=backdrop(self.light,self.accent).copy()
        d=NatureDraw(im,self.colors)
        white=self.colors['ink'];gray=self.colors['sub'];amber=self.colors['accent'];card=self.colors['card'];paper=self.colors['faint']
        def txt(x,y,s,z=14,c=white,a='mm',width=220):
            s=str(s).replace('\n',' ')
            while z>10 and d.textlength(s,font=font(z))>width:z-=1
            if d.textlength(s,font=font(z))>width:
                while s and d.textlength(s+'…',font=font(z))>width:s=s[:-1]
                s+='…'
            d.text((x,y),s,font=font(z),fill=c,anchor=a)
        def btn(x,y,w,h,k,label,col=card,c=white,z=14):
            self.buttons.append((x,y,x+w,y+h,k))
            if col:d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),min(9,h//2),col)
            txt(x+w//2,y+h//2,label,z,c,width=w-5)
        def keyboard(search=False):
            rows=('1234567890','@#$%&*+-=','.,!?()/:') if self.note_symbols else ('qwertyuiop','asdfghjkl','zxcvbnm')
            keyboard3(self,im,142,rows,self.note_upper,[(42,'symbols','ABC' if self.note_symbols else '123'),(38,'shift','↑'),(73,'space','Space'),(45,'done' if search else 'enter','Go' if search else '↵'),(42,'del','⌫')])
        p=self.page
        if p in ('Notes','NoteTrash'):
            trash=p=='NoteTrash';items=self.note_list(trash)
            txt(10,18,'Recycle bin' if trash else 'Notes',22,white,'lm')
            if not trash:
                btn(192,2,44,33,'new','+',amber,self.colors['reverse'],23)
                btn(6,39,104,31,'search',self.note_query or 'Search',card,gray,13)
                btn(112,39,68,31,'sort','A–Z' if self.note_sort=='title' else 'Recent',None,amber,12)
                btn(182,39,54,31,'trash','Bin',None,gray,13)
            else:txt(10,51,'Restore or delete notes',13,gray,'lm')
            if not items:txt(120,145,'No deleted notes' if trash else 'No notes found',16,gray)
            for i,n in enumerate(items[self.note_offset*3:self.note_offset*3+3]):
                y=76+i*53
                d.rounded_rectangle((6,y,233,y+49),10,card)
                txt(16,y+12,note_title(n),16,white,'lm',190)
                if n['pinned']:txt(222,y+12,'★',13,amber,'rm',22)
                snippet=' '.join(n['body'].split())[:100] or 'Empty note'
                txt(16,y+32,snippet,12,gray,'lm',145)
                txt(224,y+34,datetime.fromtimestamp(n['updated']).strftime('%d %b'),10,gray,'rm',52)
                self.buttons.append((6,y,234,y+50,('note',n['id'])))
            btn(6,239,64,35,'prev','‹',card,amber,21)
            txt(120,255,f'{self.note_offset+1} / {max(1,(len(items)+2)//3)}',12,gray)
            btn(170,239,64,35,'next','›',card,amber,21)
        elif p=='NoteSearch':
            txt(10,19,'Find notes',21,white,'lm')
            btn(171,1,65,36,'done','Done',amber,self.colors['reverse'],13)
            d.rounded_rectangle((6,49,233,91),10,card)
            txt(14,70,(self.note_query or 'Search text')+'|',16,white if self.note_query else gray,'lm',198)
            btn(5,104,230,30,'clear','Clear search',None,gray,13)
            keyboard(True)
        else:
            n=self.note_get()
            if n is None:txt(120,120,'Note unavailable',16)
            elif self.note_confirm:
                txt(120,104,'Delete permanently?',19)
                txt(120,133,'This cannot be undone.',13,gray)
                btn(7,172,108,48,'cancel','Cancel')
                btn(125,172,108,48,'confirm','Delete',self.colors['selected'])
            elif self.note_keyboard:
                txt(10,16,'Title' if self.note_field=='title' else 'Edit note',18,white,'lm')
                btn(175,1,61,31,'done','Next' if self.note_field=='title' else 'Done',amber,self.colors['reverse'],13)
                text=n[self.note_field]
                cursor=self.note_cursor
                lines=self.note_lines(text[:cursor]+'|'+text[cursor:])
                before=self.note_lines(text[:cursor]+'|')
                start=max(0,len(before)-3)
                d.rounded_rectangle((6,36,233,106),9,paper)
                for j,line in enumerate(lines[start:start+3]):txt(12,48+j*23,line,15,white,'lm',216)
                for i,(k,label) in enumerate([('left','‹'),('right','›'),('undo','Undo'),('redo','Redo')]):btn(i*60,109,60,31,k,label,None,amber,13)
                keyboard()
            else:
                txt(10,19,note_title(n),21,white,'lm',190)
                if not n['deleted']:
                    btn(199,1,37,33,'pin','★' if n['pinned'] else '☆',None,amber,20)
                    btn(7,38,107,32,'title','Edit title',None,amber,13)
                    btn(126,38,107,32,'body','Edit text',None,amber,13)
                else:txt(10,51,'In recycle bin',13,gray,'lm')
                lines=self.note_lines(n['body'])
                d.rounded_rectangle((6,73,233,232),10,paper)
                for j,line in enumerate(lines[self.note_scroll:self.note_scroll+8]):txt(13,84+j*18,line,14,white,'lm',213)
                if n['deleted']:
                    btn(6,237,112,37,'restore','Restore',amber,self.colors['reverse'],13)
                    btn(122,237,112,37,'delete','Delete',card,white,13)
                else:
                    btn(6,237,76,37,'delete','Bin',card,gray,13)
                    btn(83,237,76,37,'export','Export',card,amber,13)
                    txt(197,256,'Saving…' if self.note_dirty else 'Saved',12,gray,width=72)
        if self.note_error:
            d.rectangle((0,271,239,277),self.colors['bg'])
            txt(120,278,self.note_error,10,self.colors['danger'],a='mb',width=235)
        d.rectangle((0,278,239,319),self.colors['nav'])
        for i,k in enumerate(['Back','Home','Recent']):btn(i*80,278,80,42,k,'',None)
        d.line([(44,292),(36,299),(44,306)],gray,2)
        d.ellipse((112,291,128,307),outline=gray,width=2)
        d.rounded_rectangle((193,292,207,306),3,outline=gray,width=2)
        return im

import stat,ctypes,errno
FILE_GROUPS={'Images':{'.jpg','.jpeg','.png','.gif','.bmp','.webp','.tiff'},'Documents':{'.txt','.md','.pdf','.doc','.docx','.odt','.csv','.xls','.xlsx','.ppt','.pptx','.rtf'},'Audio':{'.wav','.mp3','.flac','.ogg','.m4a','.aac'},'Videos':{'.mp4','.mkv','.mov','.avi','.webm'},'Archives':{'.zip','.tar','.gz','.xz','.7z','.rar','.bz2'}}
def fm_size(n):
    for unit in ('B','KiB','MiB','GiB','TiB'):
        if abs(n)<1024 or unit=='TiB':return str(int(n))+' B' if unit=='B' else f'{n:.1f} {unit}'
        n/=1024
def fm_rename(src,dst):
    # Linux atomic no-clobber rename. No fallback that can overwrite.
    libc=ctypes.CDLL(None,use_errno=True)
    fn=getattr(libc,'renameat2',None)
    if fn is None:raise OSError(errno.ENOSYS,'No safe rename support')
    fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
    if fn(-100,os.fsencode(src),-100,os.fsencode(dst),1):
        e=ctypes.get_errno();raise OSError(e,os.strerror(e),str(dst))
class PocketFiles(PocketNotes):
    fm_pages=('Files','FileList','FileActions','FilePreview','FileInput','FileTrash','FileTrashAction','FileCopy')
    def __init__(self,*args):
        super().__init__(*args)
        self.fmroot=self.home.resolve()
        self.fmfolder=self.fmroot
        self.fmtrash=self.fmroot/'.pocket-file-trash'
        self.fmcategory=None
        self.fmquery=''
        self.fmitems=[]
        self.fmoffset=0
        self.fmselected=None
        self.fmselect=False
        self.fmclip=None
        self.fmmsg=''
        self.fmtruncated=False
        self.fmsort='name'
        self.fminput=''
        self.fminput_mode=''
        self.fmshift=False
        self.fmsymbols=False
        self.fmreturn='FileList'
        self.fmpreview=None
        self.fmtext=[]
        self.fmpage=0
        self.fmjob=None
        self.fmconfirm=False
        self.fmtrash_id=None
        self.fmstars=self.fm_favorites();self.fmmarked=[]
    def fm_favorites(self):
        try:
            with (self.fmroot/'.pocket-stars.json').open('rb') as f:
                data=json.loads(f.read(131073))
            if isinstance(data,list):
                return [v for v in data if isinstance(v,str) and 0<len(v)<=1024 and '\0' not in v][:100]
        except (OSError,ValueError,RecursionError):pass
        return []
    def fm_star(self):
        key=str(self.fm_safe(self.fmselected).relative_to(self.fmroot))
        add=key not in self.fmstars
        stars=[v for v in self.fmstars if v!=key]
        if add:stars.insert(0,key)
        if len(stars)>100 or len(json.dumps(stars))>131072 or len(key)>1024:raise ValueError('Favorites limit reached')
        with tempfile.NamedTemporaryFile('w',dir=self.fmroot,delete=False) as f:
            tmp=Path(f.name)
            try:
                json.dump(stars,f);f.flush()
                os.replace(tmp,self.fmroot/'.pocket-stars.json')
            finally:tmp.unlink(missing_ok=True)
        self.fmstars=stars
        self.fm_refresh();self.fmmsg='Added to favorites' if add else 'Removed from favorites'
    def fm_zip(self,src):
        import zipfile
        if not src.is_file() or src.stat().st_size>256*1024**2:raise ValueError('ZIP limit is 256 MiB')
        # Bound the central directory before Python builds the entry list.
        try:
            with src.open('rb') as f:
                end=zipfile._EndRecData(f)
                if not end or end[5]>512*1024 or end[4]>512:raise ValueError('Invalid or large ZIP')
            z=zipfile.ZipFile(src)
        except (zipfile.BadZipFile,UnicodeError,NotImplementedError,struct.error,OverflowError,IndexError,RuntimeError):raise ValueError('Invalid ZIP')
        try:
            entries=z.infolist()
            if not 1<=len(entries)<=512:raise ValueError('Expected 1 to 512 entries')
            total=0;seen=set()
            for info in entries:
                name=info.orig_filename
                pieces=(name[:-1] if info.is_dir() else name).split('/')
                kind=stat.S_IFMT(info.external_attr>>16)
                if (name!=info.filename or '\\' in name or len(name)>512 or len(pieces)>16 or
                    any(not part or part.startswith('.') or len(os.fsencode(part))>200 for part in pieces)
                    or any(ord(c)<32 for c in name) or name in seen or kind not in (0,stat.S_IFDIR,stat.S_IFREG)):
                    raise ValueError('Unsafe ZIP path or link')
                if info.flag_bits&1 or info.compress_type not in (0,8):raise ValueError('Unsupported ZIP format')
                seen.add(name);total+=info.file_size
                if total>512*1024**2:raise ValueError('Extracted size exceeds 512 MiB')
            return z,total
        except BaseException:z.close();raise
    def fm_unpack(self):
        src=self.fm_safe(self.fmselected)
        dest=self.fm_safe(src.with_name(src.stem+' extracted'))
        if os.path.lexists(dest):raise ValueError('Extracted folder already exists')
        z,total=self.fm_zip(src)
        try:
            if shutil.disk_usage(src.parent).free<total+64*1024**2:raise ValueError('Insufficient storage')
            job=dict(dest=dest,total=total,done=0,start=time.monotonic(),next=0,display=0)
            job['unpack']=self.fm_chunks(z,job)
            job['zip']=z
            self.fmjob=job;self.page='FileCopy';self.fmmsg=''
        except BaseException:z.close();raise
    def fm_chunks(self,z,job):
        dest=job['dest']
        tmp=Path(tempfile.mkdtemp(prefix='.pocket-zip-',dir=dest.parent))
        try:
            for info in z.infolist():
                path=tmp/info.filename
                if info.is_dir():path.mkdir(parents=True,exist_ok=True)
                else:
                    path.parent.mkdir(parents=True,exist_ok=True)
                    with z.open(info) as reader,path.open('xb') as writer:
                        left=info.file_size
                        while True:
                            block=reader.read(262144)
                            if not block:break
                            left-=len(block)
                            if left<0:raise ValueError('ZIP size mismatch')
                            writer.write(block);job['done']+=len(block)
                            yield
                        if left:raise ValueError('Incomplete ZIP')
                yield
            self.fm_safe(dest);fm_rename(tmp,dest)
        finally:
            if tmp.exists():shutil.rmtree(tmp,ignore_errors=True)
    def fm_batch(self,paths):
        if len({p.name for p in paths})!=len(paths):raise ValueError('Duplicate filenames')
        total=0
        for q in paths:
            if not self.fm_safe(q).is_file():raise ValueError('Select regular files only')
            if os.path.lexists(self.fm_safe(self.fmfolder/q.name)):raise ValueError('Destination name in use')
            total+=q.stat().st_size
        if shutil.disk_usage(self.fmfolder).free<total+64*1024**2:raise ValueError('Insufficient storage')
        self.fmclip=('copy',paths[0])
        try:self.fm_paste()
        except BaseException:self.fmclip=('files',paths);raise
        self.fmjob.update(batch=paths,index=0)
    def openapp(self,k):
        if k=='Files':
            self.fmfolder=self.fmroot;self.fmcategory=None;self.fmquery='';self.fmselect=False;self.fmmsg=''
            self.page=k
            self.recent=([k]+[v for v in self.recent if v!=k])[:4]
        else:super().openapp(k)
    def fm_safe(self,p,allow_root=False):
        p=Path(p)
        if not p.is_absolute():raise ValueError('Invalid path')
        rel=p.relative_to(self.fmroot)
        if not rel.parts:
            if allow_root:return p
            raise ValueError('Home folder is protected')
        if any(x.startswith('.') or x=='..' for x in rel.parts):raise ValueError('Hidden paths are protected')
        q=self.fmroot
        for name in rel.parts:
            q=q/name
            if q.is_symlink():raise ValueError('Symbolic links are protected')
        if p.resolve(strict=False)!=p:raise ValueError('Unsafe path')
        return p
    def fm_trashroot(self):
        if self.fmtrash.is_symlink():raise ValueError('Unsafe recycle bin')
        self.fmtrash.mkdir(mode=0o700,exist_ok=True)
        st=self.fmtrash.stat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid!=os.getuid():raise ValueError('Unsafe recycle bin')
        return self.fmtrash
    def fm_refresh(self):
        self.fmtruncated=False
        items=[]
        if self.fmcategory=='Favorites':
            for key in self.fmstars:
                try:
                    q=self.fm_safe(self.fmroot/key)
                    if q.is_file() or q.is_dir():items.append(q)
                except (OSError,ValueError):continue
        elif self.fmcategory or self.fmquery:
            seen=0
            for base,dirs,files in os.walk(self.fmroot,followlinks=False):
                dirs[:]=sorted(d for d in dirs if not d.startswith('.') and not (Path(base)/d).is_symlink())
                for name in dirs+files:
                    seen+=1
                    p=Path(base)/name
                    if seen>4000:break
                    if name.startswith('.') or p.is_symlink():continue
                    if self.fmquery and self.fmquery.casefold() not in name.casefold():continue
                    if self.fmcategory and (not p.is_file() or self.fmcategory!='Recent files' and p.suffix.lower() not in FILE_GROUPS[self.fmcategory]):continue
                    if p.is_file() or p.is_dir():items.append(p)
                if seen>4000:
                    self.fmtruncated=True;break
        else:
            self.fm_safe(self.fmfolder,True)
            for i,p in enumerate(self.fmfolder.iterdir()):
                if i>=4000:self.fmtruncated=True;break
                if not p.name.startswith('.') and not p.is_symlink() and (p.is_file() or p.is_dir()):items.append(p)
        if self.fmsort=='date' or self.fmcategory=='Recent files':
            def sort_key(p):
                try:return (not p.is_dir(),-p.stat().st_mtime,p.name.casefold())
                except OSError:return (True,0,p.name.casefold())
        else:
            def sort_key(p):return (not p.is_dir(),p.name.casefold())
        self.fmitems=sorted(items,key=sort_key)
        self.fmoffset=min(self.fmoffset,max(0,(len(self.fmitems)-1)//4))
    def fm_list(self,folder=None,category=None,query=''):
        self.fmmarked=[]
        if folder is not None:self.fmfolder=self.fm_safe(folder,True)
        self.fmcategory=category;self.fmquery=query;self.fmoffset=0;self.fmselect=False;self.fmmsg=''
        self.fm_refresh();self.page='FileList'
    def fm_name(self,name):
        name=name.strip()
        if not name or name.startswith('.') or '/' in name or '\x00' in name or len(os.fsencode(name))>200:raise ValueError('Invalid filename')
        return name
    def fm_input(self,mode,value=''):
        self.fminput_mode=mode;self.fminput=value;self.fmshift=False;self.fmsymbols=False
        self.fmreturn=self.page;self.page='FileInput';self.fmmsg=''
    def fm_submit(self):
        mode=self.fminput_mode
        if mode=='search':
            self.fm_list(self.fmroot,query=self.fminput.strip());return
        name=self.fm_name(self.fminput)
        if mode=='folder':
            dest=self.fm_safe(self.fmfolder/name)
            dest.mkdir();self.fm_refresh();self.page='FileList';self.fmmsg='Folder created'
        else:
            src=self.fm_safe(self.fmselected);dest=self.fm_safe(src.parent/name)
            if src!=dest:fm_rename(src,dest)
            self.fmselected=dest;self.fm_refresh();self.page='FileList';self.fmmsg='Renamed'
    def fm_to_trash(self):
        src=self.fm_safe(self.fmselected)
        root=self.fm_trashroot()
        entry=root/uuid4().hex;entry.mkdir(mode=0o700)
        try:
            (entry/'meta.json').write_text(json.dumps({'path':str(src.relative_to(self.fmroot)),'time':time.time()}))
            fm_rename(src,entry/'item')
        except BaseException:
            if not (entry/'item').exists():
                (entry/'meta.json').unlink(missing_ok=True);entry.rmdir()
            raise
        self.fm_refresh();self.page='FileList';self.fmmsg='Moved to recycle bin'
    def fm_trash_entries(self):
        root=self.fm_trashroot();items=[]
        for entry in root.iterdir():
            if entry.is_symlink() or not entry.is_dir() or not re.fullmatch('[0-9a-f]{32}',entry.name):continue
            try:
                if (entry/'meta.json').is_symlink() or (entry/'meta.json').stat().st_size>8192:continue
                m=json.loads((entry/'meta.json').read_text());target=self.fmroot/m['path']
                if not isinstance(m['path'],str):continue
                self.fm_safe(target)
                item=entry/'item'
                if item.is_symlink() or not (item.is_file() or item.is_dir()):continue
                items.append((entry.name,target,float(m['time'])))
            except (OSError,ValueError,KeyError,TypeError):continue
        return sorted(items,key=lambda x:-x[2])
    def fm_restore(self):
        root=self.fm_trashroot()
        row=next((e for e in self.fm_trash_entries() if e[0]==self.fmtrash_id),None)
        if row is None:raise ValueError('Item unavailable')
        entry=root/row[0];target=self.fm_safe(row[1])
        if not target.parent.is_dir():raise ValueError('Create original folder first')
        fm_rename(entry/'item',target)
        (entry/'meta.json').unlink();entry.rmdir()
        self.page='FileTrash';self.fmmsg='Restored'
    def fm_delete(self):
        root=self.fm_trashroot()
        row=next((e for e in self.fm_trash_entries() if e[0]==self.fmtrash_id),None)
        if row is None:raise ValueError('Item unavailable')
        entry=root/row[0];item=entry/'item'
        # Nonempty folders must be restored and emptied individually.
        if item.is_dir():item.rmdir()
        else:item.unlink()
        (entry/'meta.json').unlink();entry.rmdir()
        self.page='FileTrash';self.fmmsg='Permanently deleted';self.fmconfirm=False
    def fm_open(self):
        p=self.fm_safe(self.fmselected)
        if p.is_dir():self.fm_list(p);return
        self.fmpreview=None;self.fmtext=[];self.fmpage=0
        if p.suffix.lower()=='.zip':
            z,total=self.fm_zip(p)
            with z:self.fmtext=[str(len(z.infolist()))+' entries · '+fm_size(total)]+[i.filename for i in z.infolist()]
        elif p.suffix.lower() in FILE_GROUPS['Images']:
            try:
                with Image.open(p) as image:
                    if image.width*image.height>12000000:raise ValueError('Image too large')
                    self.fmpreview=ImageOps.contain(ImageOps.exif_transpose(image).convert('RGB'),(232,209))
            except (OSError,ValueError,Image.DecompressionBombError):raise ValueError('Cannot preview image')
        else:
            with p.open('rb') as f:raw=f.read(16385)
            if b'\0' in raw:raise ValueError('No text preview')
            try:decoded=raw[:16384].decode('utf8')
            except UnicodeDecodeError:raise ValueError('Unsupported preview')
            for line in decoded.splitlines():self.fmtext.extend(textwrap.wrap(line,29,replace_whitespace=False) or [''])
            if len(raw)>16384:self.fmtext.append('[Preview limit]')
            self.fmtext=self.fmtext or ['Empty file']
        self.page='FilePreview'
    def fm_paste(self):
        if not self.fmclip:raise ValueError('Clipboard empty')
        if self.fmclip[0]=='files':return self.fm_batch(self.fmclip[1])
        kind,src=self.fmclip;src=self.fm_safe(src);dest=self.fm_safe(self.fmfolder/src.name)
        if src==dest or src in dest.parents:raise ValueError('Choose another folder')
        if os.path.lexists(dest):raise ValueError('Name already exists')
        if kind=='move':
            fm_rename(src,dest);self.fmclip=None;self.fm_refresh();self.fmmsg='Moved';return
        if not src.is_file():raise ValueError('Copy supports files only')
        total=src.stat().st_size
        if shutil.disk_usage(self.fmfolder).free<total+64*1024*1024:raise ValueError('Insufficient storage')
        a=os.fdopen(os.open(src,os.O_RDONLY|os.O_NOFOLLOW),'rb')
        try:
            st=os.fstat(a.fileno())
            if not stat.S_ISREG(st.st_mode):raise ValueError('Regular files only')
            b=tempfile.NamedTemporaryFile('wb',dir=self.fmfolder,prefix='.pocket-copy-',delete=False)
        except BaseException:a.close();raise
        self.fmjob=dict(a=a,b=b,tmp=Path(b.name),dest=dest,total=st.st_size,done=0,start=time.monotonic(),next=0,display=0,mtime=st.st_mtime_ns,src=src)
        self.page='FileCopy';self.fmmsg=''
    def fm_cancel(self):
        job=self.fmjob
        if job:
            self.fmjob=None
            if 'unpack' in job:
                job['unpack'].close();job['zip'].close();return
            if 'batch' in job:self.fmclip=None
            for k in ('a','b'):
                try:job[k].close()
                except OSError:pass
            try:job['tmp'].unlink(missing_ok=True)
            except OSError:pass
    def tick(self):
        changed=super().tick()
        if self.fmjob and time.monotonic()>=self.fmjob['next']:
            j=self.fmjob;j['next']=time.monotonic()+.025
            try:
                if 'unpack' in j:
                    try:next(j['unpack'])
                    except StopIteration:
                        self.fm_cancel();self.fm_list(j['dest']);self.fmmsg='Extraction completed';return True
                    except Exception:raise ValueError('Cannot extract ZIP')
                    if time.monotonic()>=j['display']:j['display']=time.monotonic()+.25;return True
                    return changed
                data=j['a'].read(512*1024)
                if data:
                    j['b'].write(data);j['done']+=len(data)
                    if j['done']>j['total']:raise ValueError('Source changed during copy')
                else:
                    st=os.fstat(j['a'].fileno())
                    if j['done']!=j['total'] or st.st_mtime_ns!=j['mtime']:raise ValueError('Source changed during copy')
                    j['b'].flush();os.fsync(j['b'].fileno());j['a'].close();j['b'].close()
                    self.fm_safe(j['dest'])
                    fm_rename(j['tmp'],j['dest']);self.fmjob=None
                    if 'batch' in j:
                        paths=j['batch'];idx=j['index']+1;self.fmclip=None
                        if idx<len(paths):
                            self.fmclip=('copy',paths[idx])
                            try:self.fm_paste()
                            finally:self.fmclip=None
                            self.fmjob.update(batch=paths,index=idx);return True
                    self.fm_refresh();self.page='FileList';self.fmmsg='Copy completed'
                if self.fmjob is None or time.monotonic()>=j['display']:
                    changed=True;j['display']=time.monotonic()+.3
            except (OSError,ValueError) as e:
                self.fm_cancel();self.page='FileList';self.fmmsg=str(e)[:80];changed=True
        return changed
    def fm_back(self):
        if self.page=='FileCopy':self.fm_cancel();self.page='FileList';self.fmmsg='Cancelled'
        elif self.page=='FileInput':self.page=self.fmreturn
        elif self.page in ('FileActions','FilePreview'):self.page='FileList';self.fmconfirm=False
        elif self.page=='FileTrashAction':self.page='FileTrash';self.fmconfirm=False
        elif self.page=='FileTrash':self.page='Files'
        elif self.page=='FileList':
            if self.fmcategory or self.fmquery or self.fmfolder==self.fmroot:self.page='Files'
            else:self.fm_list(self.fmfolder.parent)
        else:self.page='Home'
    def gesture(self,a,b):
        self.tick()
        if self.alarm or self.cal_notice or self.page not in self.fm_pages:return super().gesture(a,b)
        p=self.page;dx,dy=b[0]-a[0],b[1]-a[1]
        if max(abs(dx),abs(dy))>=23:
            if abs(dy)>30 and p=='FileList':self.fmoffset=max(0,min(max(0,(len(self.fmitems)-1)//4),self.fmoffset+(1 if dy<0 else -1)))
            elif abs(dy)>30 and p=='FileTrash':self.fmoffset=max(0,min(max(0,(len(self.fm_trash_entries())-1)//4),self.fmoffset+(1 if dy<0 else -1)))
            elif abs(dy)>30 and p=='FilePreview':self.fmpage=max(0,min(max(0,(len(self.fmtext)-1)//10),self.fmpage+(1 if dy<0 else -1)))
            return
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if k is None:return
        try:
            if k=='Back':self.fm_back();return
            if k in ('Home','Recent') and not self.fmjob:self.page=k;return
            if p=='Files':
                if k=='internal':self.fm_list(self.fmroot)
                elif k in FILE_GROUPS or k in ('Recent files','Favorites'):self.fm_list(self.fmroot,category=k)
                elif k=='search':self.fm_input('search')
                elif k=='trash':self.fmoffset=0;self.fmmsg='';self.page='FileTrash'
            elif p=='FileList':
                if k=='up':self.fm_back()
                elif k=='select':
                    self.fmselect=not self.fmselect;self.fmmarked=[];self.fmmsg=''
                elif k=='batch':
                    self.fmclip=('files',list(self.fmmarked));self.fmmarked=[];self.fmselect=False;self.fmmsg='Choose a destination folder'
                elif k=='sort':self.fmsort='date' if self.fmsort=='name' else 'name';self.fmoffset=0;self.fm_refresh()
                elif k=='search':self.fm_input('search',self.fmquery)
                elif k=='folder':self.fm_input('folder')
                elif k=='paste':self.fm_paste()
                elif k=='clearclip':self.fmclip=None;self.fmmsg='Clipboard cleared'
                elif k=='prev':self.fmoffset=max(0,self.fmoffset-1)
                elif k=='next':self.fmoffset=min(max(0,(len(self.fmitems)-1)//4),self.fmoffset+1)
                elif isinstance(k,tuple) and k[0]=='item':
                    self.fmselected=self.fm_safe(Path(k[1]))
                    if self.fmselect and self.fmselected.is_file():
                        self.fmmsg=''
                        if self.fmselected in self.fmmarked:self.fmmarked.remove(self.fmselected)
                        elif len(self.fmmarked)<100:self.fmmarked.append(self.fmselected)
                        else:self.fmmsg='Select up to 100 files'
                    elif self.fmselect and self.fmmarked:raise ValueError('Finish selecting files first')
                    elif self.fmselected.is_dir() and not self.fmselect:self.fm_list(self.fmselected)
                    else:self.page='FileActions';self.fmmsg='';self.fmconfirm=False
            elif p=='FileActions':
                if self.fmconfirm:
                    if k=='confirm':self.fm_to_trash();self.fmconfirm=False
                    elif k=='cancel':self.fmconfirm=False
                    return
                if k=='open':self.fm_open()
                elif k=='star':self.fm_star()
                elif k=='extract':self.fm_unpack()
                elif k=='rename':self.fm_input('rename',self.fmselected.name)
                elif k in ('copy','move'):
                    q=self.fm_safe(self.fmselected)
                    if k=='copy' and not q.is_file():raise ValueError('Copy supports files only')
                    self.fmclip=(k,q);self.fmmsg='Choose a destination folder';self.page='FileList'
                elif k=='delete':self.fmconfirm=True
            elif p=='FileInput':
                if k=='done':self.fm_submit()
                elif k=='clear':self.fminput=''
                elif k=='shift':self.fmshift=not self.fmshift
                elif k=='symbols':self.fmsymbols=not self.fmsymbols
                elif k=='del':self.fminput=self.fminput[:-1]
                elif k=='space':self.fminput=(self.fminput+' ')[:160]
                elif isinstance(k,tuple):self.fminput=(self.fminput+k[1])[:160];self.fmshift=False
            elif p=='FilePreview':
                if k=='prev':self.fmpage=max(0,self.fmpage-1)
                elif k=='next':self.fmpage=min(max(0,(len(self.fmtext)-1)//10),self.fmpage+1)
            elif p=='FileTrash':
                if k=='prev':self.fmoffset=max(0,self.fmoffset-1)
                elif k=='next':self.fmoffset=min(max(0,(len(self.fm_trash_entries())-1)//4),self.fmoffset+1)
                elif isinstance(k,tuple):self.fmtrash_id=k[1];self.page='FileTrashAction';self.fmconfirm=False;self.fmmsg=''
            elif p=='FileTrashAction':
                if self.fmconfirm:
                    if k=='confirm':self.fm_delete()
                    elif k=='cancel':self.fmconfirm=False
                elif k=='restore':self.fm_restore()
                elif k=='delete':self.fmconfirm=True
            elif p=='FileCopy' and k=='cancel':self.fm_back()
        except (OSError,ValueError) as e:self.fmmsg=str(e)[:100]
    def draw(self):
        self.tick()
        if self.alarm or self.cal_notice or self.page not in self.fm_pages:return super().draw()
        p=self.page
        self.buttons=[]
        im=backdrop(self.light,self.accent).copy()
        d=NatureDraw(im,self.colors)
        white=self.colors['ink'];gray=self.colors['sub'];gold=self.colors['accent'];card=self.colors['card'];accent=self.colors['accent']
        def txt(x,y,s,z=14,c=white,a='mm',width=220):
            s=str(s).replace('\n',' ')
            while z>10 and d.textlength(s,font=font(z))>width:z-=1
            if d.textlength(s,font=font(z))>width:
                while s and d.textlength(s+'…',font=font(z))>width:s=s[:-1]
                s+='…'
            d.text((x,y),s,font=font(z),fill=c,anchor=a)
        def btn(x,y,w,h,k,label,col=card,c=white,z=14):
            self.buttons.append((x,y,x+w,y+h,k))
            if col:d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),min(10,h//2),col)
            txt(x+w//2,y+h//2,label,z,c,width=w-5)
        def folder_icon(x,y,isdir):
            if isdir:
                d.rounded_rectangle((x,y+3,x+22,y+19),3,gold);d.rounded_rectangle((x,y,x+10,y+6),2,gold)
            else:
                d.rounded_rectangle((x+2,y,x+18,y+21),3,'#5d83b8');d.line((x+6,y+7,x+14,y+7),white,1);d.line((x+6,y+12,x+14,y+12),white,1)
        def pager(n,y=240):
            btn(5,y,56,34,'prev','‹',card,gold,22)
            txt(120,y+17,f'{self.fmoffset+1} / {max(1,(n+3)//4)}',12,gray)
            btn(179,y,56,34,'next','›',card,gold,22)
        if p=='Files':
            txt(10,18,'My files',23,white,'lm');btn(164,1,72,35,'search','Search',None,gold,13)
            for i,k in enumerate(list(FILE_GROUPS)+['Recent files']):
                x=6+78*(i%3);y=48+58*(i//3)
                d.rounded_rectangle((x,y,x+72,y+52),10,card)
                cx=x+36;cy=y+17;col=([self.colors['good'],'#2156a8','#9d397e',self.colors['accent'],self.colors['hot'],gray] if self.light else [self.colors['good'],'#b8ceff','#e5afd8',self.colors['accent'],gold,'#b8c2d2'])[i]
                if i==0:
                    d.rounded_rectangle((cx-12,cy-11,cx+12,cy+11),4,outline=col,width=2)
                    d.ellipse((cx+2,cy-7,cx+7,cy-2),fill=col)
                    d.line([(cx-10,cy+7),(cx-4,cy-1),(cx+3,cy+6),(cx+8,cy+1)],fill=col,width=2)
                elif i==1:
                    d.rounded_rectangle((cx-9,cy-12,cx+9,cy+12),3,outline=col,width=2)
                    for yy in (-5,0,5):d.line((cx-5,cy+yy,cx+5,cy+yy),fill=col,width=2)
                elif i==2:
                    d.line([(cx-2,cy+7),(cx-2,cy-10),(cx+10,cy-12),(cx+10,cy+4)],fill=col,width=2)
                    d.ellipse((cx-8,cy+4,cx-1,cy+11),fill=col);d.ellipse((cx+4,cy+1,cx+11,cy+8),fill=col)
                elif i==3:
                    d.rounded_rectangle((cx-13,cy-10,cx+13,cy+10),4,outline=col,width=2)
                    d.polygon((cx-3,cy-6,cx-3,cy+6,cx+7,cy),fill=col)
                elif i==4:
                    d.rounded_rectangle((cx-11,cy-10,cx+11,cy+10),3,outline=col,width=2)
                    d.line((cx,cy-9,cx,cy+4),fill=col,width=2);d.rectangle((cx-2,cy+3,cx+2,cy+7),fill=col)
                else:
                    d.ellipse((cx-11,cy-11,cx+11,cy+11),outline=col,width=2)
                    d.line([(cx,cy-7),(cx,cy),(cx+6,cy+3)],fill=col,width=2)
                txt(x+36,y+39,k,11)
                self.buttons.append((x,y,x+74,y+54,k))
            usage=shutil.disk_usage(self.fmroot)
            d.rounded_rectangle((6,167,233,231),10,card)
            txt(16,180,'Internal storage',16,white,'lm')
            txt(16,198,fm_size(usage.free)+' free',12,gray,'lm')
            d.rounded_rectangle((16,211,223,217),3,self.colors['line']);d.rounded_rectangle((16,211,16+int(207*usage.used/usage.total),217),3,gold)
            self.buttons.append((6,167,234,232,'internal'))
            btn(6,239,111,35,'Favorites','Favorites',card,gold,14);btn(122,239,112,35,'trash','Recycle bin',card,gray,14)
        elif p=='FileList':
            name=self.fmcategory or ('Search: '+self.fmquery if self.fmquery else 'Internal storage' if self.fmfolder==self.fmroot else self.fmfolder.name)
            btn(2,1,35,33,'up','‹',None,gold,23);txt(39,18,name,17,white,'lm',158)
            btn(199,1,38,33,'sort','A–Z' if self.fmsort=='name' else 'Date',None,gold,11)
            btn(6,37,72,31,'search','Search',card,gray,12)
            btn(81,37,77,31,'select','Done' if self.fmselect else 'Select',card,gold if self.fmselect else gray,12)
            if not (self.fmcategory or self.fmquery):btn(161,37,73,31,'folder','+ Folder',card,gray,11)
            if not self.fmitems:txt(120,147,'No files',16,gray)
            for i,q in enumerate(self.fmitems[self.fmoffset*4:self.fmoffset*4+4]):
                y=72+i*40
                try:
                    isdir=q.is_dir();desc='Folder' if isdir else fm_size(q.stat().st_size)
                    if self.fmcategory or self.fmquery:desc=str(q.parent.relative_to(self.fmroot))+' · '+desc
                except OSError:isdir=False;desc='Unavailable'
                if self.fmselect and q in self.fmmarked:
                    d.rounded_rectangle((6,y,233,y+38),9,self.colors['selected']);desc='Selected · '+desc
                folder_icon(11,y+9,isdir);txt(42,y+12,q.name,15,white,'lm',188);txt(42,y+29,desc,11,gray,'lm',188)
                d.line((9,y+39,231,y+39),fill=card)
                self.buttons.append((5,y,235,y+39,('item',str(q))))
            if self.fmselect and self.fmmarked:
                btn(6,235,228,39,'batch',f'Copy selected ({len(self.fmmarked)})',gold,self.colors['reverse'],14)
            elif self.fmclip and not (self.fmcategory or self.fmquery):
                btn(6,235,146,39,'paste','Paste '+self.fmclip[0],gold,self.colors['reverse'],14);btn(157,235,78,39,'clearclip','Cancel',card,gray,13)
                # Paging by swiping remains available with clipboard.
            else:
                pager(len(self.fmitems),239)
            if self.fmtruncated and not self.fmmsg:txt(120,236,'First 4,000 entries scanned',10,gray)
        elif p=='FileActions':
            q=self.fmselected
            txt(10,18,q.name if q else 'File',20,white,'lm',220)
            try:
                st=q.stat();desc='Folder' if q.is_dir() else fm_size(st.st_size)
                txt(10,45,desc+' · '+datetime.fromtimestamp(st.st_mtime).strftime('%d %b %Y'),12,gray,'lm')
            except (OSError,AttributeError):pass
            if self.fmconfirm:
                txt(120,115,'Move to recycle bin?',18)
                btn(6,160,110,46,'cancel','Cancel');btn(124,160,110,46,'confirm','Move',gold,self.colors['reverse'])
            else:
                starred=str(q.relative_to(self.fmroot)) in self.fmstars
                archive=q.suffix.lower()=='.zip' and q.is_file()
                btn(6,62,228,40,'open','Preview ZIP' if archive else 'Open',gold,self.colors['reverse'])
                for i,(k,label) in enumerate([('rename','Rename'),('star','Unfavorite' if starred else 'Favorite'),('copy','Copy'),('move','Move'),('delete','Recycle bin'),('extract','Extract ZIP')]):
                    if k=='extract' and not archive:continue
                    if k=='copy' and q.is_dir():continue
                    btn(6+115*(i%2),108+50*(i//2),113,46,k,label,card,gold if k in ('star','extract') else self.colors['danger'] if k=='delete' else white,14)
        elif p=='FilePreview':
            txt(10,18,self.fmselected.name,18,white,'lm')
            if self.fmpreview is not None:im.paste(self.fmpreview,((240-self.fmpreview.width)//2,40+(209-self.fmpreview.height)//2))
            else:
                for i,line in enumerate(self.fmtext[self.fmpage*10:self.fmpage*10+10]):txt(9,41+i*19,line,13,white,'lm',222)
                btn(5,239,58,35,'prev','‹',card,gold,22);btn(177,239,58,35,'next','›',card,gold,22)
                txt(120,256,f'{self.fmpage+1} / {max(1,(len(self.fmtext)+9)//10)}',12,gray)
        elif p=='FileInput':
            txt(10,18,{'search':'Search files','folder':'New folder','rename':'Rename'}[self.fminput_mode],21,white,'lm')
            btn(176,1,60,34,'done','Done',gold,self.colors['reverse'],13)
            txt(230,63,self.fminput+'|',18,white,'rm')
            btn(5,91,230,34,'clear','Clear text',None,gray,12)
            rows=('1234567890','@#$%&*+-=','.,!?()_:') if self.fmsymbols else ('qwertyuiop','asdfghjkl','zxcvbnm')
            keyboard3(self,im,130,rows,self.fmshift,[(55,'symbols','ABC' if self.fmsymbols else '123'),(40,'shift','↑'),(90,'space','Space'),(55,'del','⌫')])
        elif p=='FileTrash':
            txt(10,18,'Recycle bin',21,white,'lm')
            try:entries=self.fm_trash_entries()
            except (OSError,ValueError):entries=[]
            self.fmoffset=min(self.fmoffset,max(0,(len(entries)-1)//4))
            if not entries:txt(120,135,'Bin is empty',16,gray)
            for i,(ident,q,when) in enumerate(entries[self.fmoffset*4:self.fmoffset*4+4]):
                y=47+i*45
                d.rounded_rectangle((6,y,234,y+42),8,card);txt(15,y+12,q.name,15,white,'lm',210);txt(15,y+29,str(q.parent.relative_to(self.fmroot)),11,gray,'lm',210)
                self.buttons.append((6,y,234,y+43,('trash',ident)))
            pager(len(entries))
        elif p=='FileTrashAction':
            txt(10,18,'Deleted item',20,white,'lm')
            try:row=next((q for q in self.fm_trash_entries() if q[0]==self.fmtrash_id),None)
            except (OSError,ValueError):row=None
            if row:txt(120,65,row[1].name,18)
            if self.fmconfirm:
                txt(120,119,'Delete permanently?',17)
                btn(7,165,110,45,'cancel','Cancel');btn(123,165,110,45,'confirm','Delete',self.colors['selected'])
            else:
                btn(8,119,224,45,'restore','Restore',gold,self.colors['reverse']);btn(8,178,224,45,'delete','Delete permanently',card,gray)
        elif p=='FileCopy':
            j=self.fmjob
            if j:
                label='Extracting ZIP' if 'unpack' in j else ('Copy %d of %d'%(j['index']+1,len(j['batch'])) if 'batch' in j else 'Copying file')
                txt(120,27,label,21)
                txt(120,63,j['dest'].name,14,gray)
                total=j['total'];done=j['done'];fraction=done/max(1,total);elapsed=max(.001,time.monotonic()-j['start']);rate=done/elapsed
                txt(120,116,f'{fraction*100:.1f}%',34,gold)
                d.rounded_rectangle((12,142,228,154),6,card);d.rounded_rectangle((12,142,12+int(216*fraction),154),6,gold)
                txt(120,177,fm_size(done)+' / '+fm_size(total),13)
                txt(120,196,fm_size(rate)+'/s  ·  '+('ETA '+str(int((total-done)/rate))+'s' if rate else 'Calculating'),12,gray)
                btn(46,223,148,46,'cancel','Cancel',card,white)
        if self.fmmsg:
            d.rectangle((0,265,239,277),self.colors['bg']);txt(120,277,self.fmmsg,11,self.colors['accent'],a='mb',width=237)
        d.rectangle((0,278,239,319),self.colors['nav'])
        for i,k in enumerate(['Back','Home','Recent']):btn(i*80,278,80,42,k,'',None)
        d.line([(44,292),(36,299),(44,306)],gray,2);d.ellipse((112,291,128,307),outline=gray,width=2);d.rounded_rectangle((193,292,207,306),3,outline=gray,width=2)
        return im

@lru_cache(None)
def term_font():
    try:return ImageFont.truetype('DejaVuSansMono.ttf',11)
    except OSError:return font(11)
TERM_COLS=33
TERM_CELL_W=7
TERM_CELL_H=12
TERM_ORIGIN_X=5
TERM_ORIGIN_Y=30
@lru_cache(maxsize=1024)
def term_glyph_mask(ch,width):
    mask=Image.new('L',(width,TERM_CELL_H),0)
    draw=ImageDraw.Draw(mask)
    if ch=='_':draw.line((0,11,width-1,11),fill=255)
    else:draw.text((0,10),ch,font=term_font(),fill=255,anchor='ls')
    return mask

TERM_COLORS={'black':'#101419','red':'#ee777d','green':'#84dfb0','brown':'#e1c37f','yellow':'#e1c37f','blue':'#91b7ff','magenta':'#d7acee','cyan':'#91e6ef','white':'#ecf0f6','brightblack':'#8795a6','brightred':'#ff9b9e','brightgreen':'#57f08b','brightbrown':'#ffdc91','brightyellow':'#ffdc91','brightblue':'#afcaff','brightmagenta':'#e6c4ff','brightcyan':'#b4f1f5','brightwhite':'#ffffff'}
def term_color(s,default):
    if s=='default':return default
    if re.fullmatch('[0-9a-fA-F]{6}',str(s)):return '#'+s
    return TERM_COLORS.get(s,default)
class TermSession:
    def __init__(self,number,rows):
        self.number=number;self.rows=rows
        self.screen=pyte.HistoryScreen(TERM_COLS,rows,history=250)
        self.stream=pyte.ByteStream(self.screen)
        self.pending=bytearray()
        self.dead=False;self.reaped=False;self.closed=False
        self.pid,self.fd=pty.fork()
        if not self.pid:
            try:
                os.closerange(3,65536)
                fcntl.ioctl(0,termios.TIOCSWINSZ,struct.pack('HHHH',rows,TERM_COLS,0,0))
                import locale
                try:
                    locale.setlocale(locale.LC_ALL,'C.UTF-8')
                    stable_locale='C.UTF-8'
                except locale.Error:stable_locale='C'
                os.environ.update(TERM='xterm',COLORTERM='truecolor',LANG=stable_locale,LC_ALL=stable_locale,
                                  PS1=r'\[\e[92m\]\$\[\e[0m\] ',HISTFILE='/dev/null')
                os.execl('/bin/bash','bash','--norc','-i')
            finally:os._exit(127)
        os.set_blocking(self.fd,False)
    def reap(self):
        if not self.reaped:
            try:self.reaped=bool(os.waitpid(self.pid,os.WNOHANG)[0])
            except ChildProcessError:self.reaped=True
        return self.reaped
    def bottom(self):
        # Return to the live screen before accepting terminal input.
        while self.screen.history.position<self.screen.history.size:
            previous=self.screen.history.position;self.screen.next_page()
            if previous==self.screen.history.position:break
    def resize(self,rows):
        if rows==self.rows:return
        self.bottom()
        self.screen.resize(lines=rows,columns=TERM_COLS);self.rows=rows
        if not self.dead:
            try:fcntl.ioctl(self.fd,termios.TIOCSWINSZ,struct.pack('HHHH',rows,TERM_COLS,0,0))
            except OSError:pass
    def send(self,data):
        if self.dead:return False
        if len(self.pending)+len(data)>8192:return False
        self.bottom();self.pending.extend(data)
        return True
    def poll(self):
        if self.closed:self.reap();return
        if self.dead:self.reap();return
        try:
            if self.pending:
                try:
                    n=os.write(self.fd,self.pending)
                    del self.pending[:n]
                except BlockingIOError:pass
            for _ in range(6):
                try:data=os.read(self.fd,4096)
                except BlockingIOError:break
                if not data:self.dead=True;break
                self.stream.feed(data)
        except OSError:self.dead=True
        if self.dead:
            try:os.close(self.fd)
            except OSError:pass
            self.closed=True;self.reap()
    def close(self):
        if not self.closed:
            self.closed=True;self.dead=True
            try:os.close(self.fd) # PTY hangup signals the foreground shell job
            except OSError:pass
        if not self.reap():
            try:os.kill(self.pid,signal.SIGHUP)
            except ProcessLookupError:pass
    def force_close(self):
        self.close()
        if not self.reap():
            try:os.kill(self.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            try:os.waitpid(self.pid,0)
            except ChildProcessError:pass
            self.reaped=True

class PocketTerminal(PocketFiles):
    term_pages=('Terminal','TermSessions')
    def __init__(self,*args):
        super().__init__(*args)
        self.terms=[];self.term_retired=[];self.term_serial=0;self.term_active=None
        self.term_keys=True;self.term_symbols=0;self.term_shift=False;self.term_ctrl=False
        self.term_confirm=None;self.term_msg=''
    def active_term(self):
        return next((s for s in self.terms if s.number==self.term_active),None)
    def term_rows(self):return 9 if self.term_keys else 18
    def term_new(self):
        if len(self.terms)>=3:self.term_msg='Three-session limit';return
        try:
            self.term_serial+=1
            s=TermSession(self.term_serial,self.term_rows());self.terms.append(s)
            self.term_active=s.number;self.term_msg='';self.page='Terminal'
        except OSError as e:self.term_msg='Cannot start shell: '+str(e)
    def openapp(self,k):
        if k=='Terminal':
            self.recent=([k]+[v for v in self.recent if v!=k])[:4]
            self.page='Terminal';self.term_msg=''
            if not self.terms:self.term_new()
            else:
                if not self.active_term():self.term_active=self.terms[0].number
                self.active_term().resize(self.term_rows())
        else:super().openapp(k)
    def poll(self):
        super().poll()
        for s in self.terms:s.poll()
        kept=[]
        for s,deadline in self.term_retired:
            if not s.reap():
                if time.monotonic()>=deadline:s.force_close()
                else:kept.append((s,deadline))
        self.term_retired=kept
    def term_close(self,num):
        s=next((s for s in self.terms if s.number==num),None)
        if s:
            s.close();self.terms.remove(s);self.term_retired.append((s,time.monotonic()+2))
            if self.term_active==num:self.term_active=self.terms[0].number if self.terms else None
        self.term_confirm=None;self.term_msg=''
    def term_cleanup(self):
        for s in self.terms:s.force_close()
        for s,_ in self.term_retired:s.force_close()
    def term_key(self,k):
        s=self.active_term()
        if k=='shift':self.term_shift=not self.term_shift;return
        if k=='symbols':self.term_symbols=(self.term_symbols+1)%3;return
        if k=='ctrl':self.term_ctrl=not self.term_ctrl;return
        if not s or s.dead:self.term_msg='Open a new session';return
        if k in ('older','newer'):
            if k=='older':s.screen.prev_page()
            else:s.screen.next_page()
            return
        keys={'esc':b'\x1b','tab':b'\t','enter':b'\r','del':b'\x7f','space':b' ','interrupt':b'\x03'}
        arrows={'up':b'A','down':b'B','right':b'C','left':b'D'}
        if k in arrows:data=(b'\x1bO' if 32 in s.screen.mode else b'\x1b[')+arrows[k]
        elif isinstance(k,tuple) and k[0]=='char':data=k[1].encode()
        elif k in keys:data=keys[k]
        else:return
        if self.term_ctrl:
            if len(data)==1 and (65<=data[0]<=90 or 97<=data[0]<=122 or data==b' '):data=bytes([data[0]&31])
            self.term_ctrl=False
        self.term_shift=False
        self.term_msg='' if s.send(data) else 'Input queue full or shell ended'
    def gesture(self,a,b):
        self.tick()
        if self.alarm or self.cal_notice or self.page not in self.term_pages:return super().gesture(a,b)
        dx,dy=b[0]-a[0],b[1]-a[1]
        if max(abs(dx),abs(dy))>=23:
            if self.page=='Terminal' and a[1]<138+(0 if self.term_keys else 108) and abs(dy)>30:
                self.term_key('older' if dy>0 else 'newer')
            return
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if k is None:return
        if k=='Back':
            if self.page=='TermSessions':self.page='Terminal';self.term_confirm=None
            else:self.page='Home'
        elif k in ('Home','Recent'):self.page=k;self.term_confirm=None
        elif self.page=='TermSessions':
            if self.term_confirm is not None:
                if k=='confirm':self.term_close(self.term_confirm)
                elif k=='cancel':self.term_confirm=None
            elif k=='new':self.term_new()
            elif isinstance(k,tuple):
                action,num=k
                if action=='choose':
                    self.term_active=num;self.active_term().resize(self.term_rows());self.page='Terminal';self.term_msg=''
                elif action=='close':self.term_confirm=num
        elif k=='new':self.term_new()
        elif k=='sessions':self.page='TermSessions';self.term_confirm=None
        elif k=='keyboard':
            self.term_keys=not self.term_keys
            if self.active_term():self.active_term().resize(self.term_rows())
        else:self.term_key(k)
    def draw(self):
        self.tick()
        if self.alarm or self.cal_notice or self.page not in self.term_pages:return super().draw()
        self.buttons=[]
        im=Image.new('RGB',(240,320),'#10161d')
        d=NatureDraw(im,self.colors)
        white='#f0f4f9';gray='#9bafc0';mint='#90e5bf';card='#232f3a'
        def txt(x,y,s,z=14,c=white,a='mm',width=230):
            s=str(s)
            while z>10 and d.textlength(s,font=font(z))>width:z-=1
            if d.textlength(s,font=font(z))>width:
                while s and d.textlength(s+'…',font=font(z))>width:s=s[:-1]
                s+='…'
            d.text((x,y),s,font=font(z),fill=c,anchor=a)
        def btn(x,y,w,h,k,label,col=card,c=white,z=14):
            self.buttons.append((x,y,x+w,y+h,k))
            if col:d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),min(8,h//2),col)
            txt(x+w//2,y+h//2,label,z,c,width=w-4)
        if self.page=='TermSessions':
            txt(10,18,'Sessions',22,white,'lm')
            btn(190,2,46,34,'new','+',mint,'#10271e',23)
            if self.term_confirm is not None:
                txt(120,103,'Close session?',19)
                txt(120,133,'Running commands may stop.',12,gray)
                btn(8,173,108,45,'cancel','Cancel');btn(124,173,108,45,'confirm','Close','#85434b')
            else:
                if not self.terms:txt(120,130,'No shell sessions',16,gray)
                for i,s in enumerate(self.terms):
                    y=49+i*63
                    btn(6,y,184,57,('choose',s.number),'Terminal '+str(s.number)+(' · Ended' if s.dead else ' · Active' if s.number==self.term_active else ''),card,mint if s.number==self.term_active else white,14)
                    btn(194,y,40,57,('close',s.number),'×',card,gray,22)
        else:
            s=self.active_term()
            txt(6,14,'Term '+str(s.number) if s else 'Terminal',14,mint,'lm',80)
            btn(91,1,45,27,'new','+',None,mint,19)
            btn(137,1,51,27,'sessions','Tabs',None,gray,13)
            btn(189,1,48,27,'keyboard','Hide' if self.term_keys else 'Keys',None,mint,12)
            rows=self.term_rows()
            d.rectangle((3,29,236,29+rows*12),fill='#080d12')
            if s:
                sc=s.screen
                # Integer coordinates and a shared baseline for every glyph.
                # Paint backgrounds before glyphs so double-width characters remain visible.
                for y in range(min(rows,sc.lines)):
                    for x in range(TERM_COLS):
                        ch=sc.buffer[y][x]
                        fg=term_color(ch.fg,'#e5ecf3');bg=term_color(ch.bg,'#080d12')
                        if ch.reverse:fg,bg=bg,fg
                        xx=TERM_ORIGIN_X+x*TERM_CELL_W;yy=TERM_ORIGIN_Y+y*TERM_CELL_H
                        if bg!='#080d12':d.rectangle((xx,yy,xx+TERM_CELL_W-1,yy+TERM_CELL_H-1),bg)
                from wcwidth import wcswidth
                for y in range(min(rows,sc.lines)):
                    for x in range(TERM_COLS):
                        ch=sc.buffer[y][x]
                        fg=term_color(ch.fg,'#e5ecf3');bg=term_color(ch.bg,'#080d12')
                        if ch.reverse:fg,bg=bg,fg
                        xx=TERM_ORIGIN_X+x*TERM_CELL_W;yy=TERM_ORIGIN_Y+y*TERM_CELL_H
                        if ch.data.strip():
                            w=TERM_CELL_W*min(TERM_COLS-x,max(1,min(2,wcswidth(ch.data))))
                            im.paste(fg,(xx,yy,xx+w,yy+TERM_CELL_H),term_glyph_mask(ch.data,w))
                        if ch.underscore:d.line((xx,yy+TERM_CELL_H-1,xx+TERM_CELL_W-1,yy+TERM_CELL_H-1),fg)
                if not s.dead and not sc.cursor.hidden:
                    x=TERM_ORIGIN_X+min(TERM_COLS-1,sc.cursor.x)*TERM_CELL_W
                    y=TERM_ORIGIN_Y+min(rows-1,sc.cursor.y)*TERM_CELL_H
                    d.rectangle((x,y+TERM_CELL_H-2,x+TERM_CELL_W-2,y+TERM_CELL_H-1),mint)
                if s.dead:txt(120,29+rows*12-7,'Session ended · tap +',12,gray)
            else:txt(120,83,'Tap + for a shell',14,gray)
            if self.term_keys:
                chars=[('qwertyuiop','asdfghjkl','zxcvbnm'),('1234567890','-./_:|~*=','+?!@,()'),('[]"\x27\\`$#%&',';<>^{}?!','_~:|@/=' )][self.term_symbols]
                keyboard3(self,im,167,chars,self.term_shift,[(34,'symbols',('123','#+=','ABC')[self.term_symbols]),(32,'shift','↑'),(34,'ctrl','Ctrl'),(57,'space','Space'),(34,'del','⌫'),(49,'enter','Enter')],self.term_ctrl)
            else:
                for j,(k,l) in enumerate([('older','Pg↑'),('newer','Pg↓'),('interrupt','Ctrl+C'),('keyboard','Keys')]):btn(j*60,247,60,30,k,l,card,mint,12)
        if self.term_msg:
            d.rectangle((0,265,239,277),'#10161d');txt(120,277,self.term_msg,11,'#f4cb79',a='mb',width=238)
        d.rectangle((0,278,239,319),'#080d12')
        for i,k in enumerate(['Back','Home','Recent']):btn(i*80,278,80,42,k,'',None)
        d.line([(44,292),(36,299),(44,306)],gray,2);d.ellipse((112,291,128,307),outline=gray,width=2);d.rounded_rectangle((193,292,207,306),3,outline=gray,width=2)
        return im

class PocketWifi(PocketTerminal):
    wifi_pages=('Wi-Fi','WifiSaved','WifiDetails','WifiNetwork','WifiInput','WifiConfirm','WifiHidden')
    def __init__(self,*args):
        super().__init__(*args)
        self.wifi_info={};self.wifi_pending=False;self.wifi_msg='';self.wifi_index=0
        self.wifi_selected=None;self.wifi_profile=None
        self.wifi_password='';self.wifi_ssid='';self.wifi_kind='wpa-psk';self.wifi_hidden=False
        self.wifi_input='password';self.wifi_shift=False;self.wifi_symbols=0;self.wifi_reveal=False
        self.wifi_confirm=None;self.wifi_return='Wi-Fi';self.wifi_confirm_text=''
    def openapp(self,k):
        if k=='Wi-Fi':
            self.recent=([k]+[v for v in self.recent if v!=k])[:4]
            self.page=k;self.wifi_index=0;self.wifi_request('scan')
        else:super().openapp(k)
    def wifi_request(self,op,**fields):
        if self.wait:
            self.wifi_msg='A request is still running';return False
        try:
            packet=json.dumps(dict(wifi=op,**fields),ensure_ascii=False).encode()
            if len(packet)>4096:raise ValueError()
            self.control.send(packet)
            self.wait=self.wifi_pending=True;self.wifi_msg='Scanning…' if op=='scan' else 'Working…'
            return True
        except (OSError,AttributeError,ValueError):
            self.wifi_msg='Network service unavailable';return False
    def wifi_result(self,result):
        self.wifi_pending=False
        if result.get('wifi') and 'radio' in result:
            self.wifi_info=result
            self.wifi_index=0
        self.wifi_msg=result.get('error') or result.get('message') or ''
    def poll(self):
        had=self.wifi_pending
        super().poll()
        if had and not self.wait and self.wifi_pending:
            self.wifi_pending=False;self.wifi_msg='Network service unavailable'
    def wifi_confirm_action(self,op,message,**kwargs):
        self.wifi_confirm=(op,kwargs);self.wifi_confirm_text=message;self.wifi_return=self.page;self.wifi_password='';self.wifi_reveal=False;self.page='WifiConfirm'
    def wifi_connect_new(self):
        self.wifi_confirm_action('new','Connect to this network?',ssid=self.wifi_ssid,kind=self.wifi_kind,password=self.wifi_password,hidden=self.wifi_hidden)
    def wifi_back(self):
        p=self.page
        if p=='WifiConfirm':
            self.wifi_confirm=None;self.page=self.wifi_return
        elif p=='WifiInput':
            self.wifi_password='';self.wifi_reveal=False
            self.page='WifiHidden' if self.wifi_hidden else 'WifiNetwork'
        else:
            self.wifi_password='';self.wifi_confirm=None;self.page='Home' if p=='Wi-Fi' else 'Wi-Fi';self.wifi_index=0
    def gesture(self,a,b):
        self.tick()
        if self.alarm or self.cal_notice or self.page not in self.wifi_pages:return super().gesture(a,b)
        p=self.page;dx,dy=b[0]-a[0],b[1]-a[1]
        if max(abs(dx),abs(dy))>=23:
            if p in ('Wi-Fi','WifiSaved') and abs(dy)>30:
                n=len(self.wifi_info.get('networks' if p=='Wi-Fi' else 'profiles',[]))
                self.wifi_index=max(0,min(max(0,(n-1)//3),self.wifi_index+(1 if dy<0 else -1)))
            return
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if k is None:return
        if k=='Back':self.wifi_back();return
        if k in ('Home','Recent'):
            self.wifi_password='';self.wifi_confirm=None;self.page=k;return
        if self.wifi_pending:return
        if p=='Wi-Fi':
            if k=='radio':
                if self.wifi_info.get('radio')=='enabled':self.wifi_confirm_action('off','Turn Wi-Fi off?')
                else:self.wifi_request('on')
            elif k=='scan':self.wifi_request('scan')
            elif k=='saved':self.page='WifiSaved';self.wifi_index=0
            elif k=='details':self.page='WifiDetails';self.wifi_request('status')
            elif k=='hidden':
                self.wifi_hidden=True;self.wifi_kind='wpa-psk';self.wifi_ssid='';self.wifi_password='';self.page='WifiHidden'
            elif k in ('prev','next'):
                self.wifi_index=max(0,min(max(0,(len(self.wifi_info.get('networks',[]))-1)//3),self.wifi_index+(1 if k=='next' else -1)))
            elif isinstance(k,tuple) and k[0]=='ap':
                self.wifi_selected=self.wifi_info['networks'][k[1]]
                self.wifi_ssid=self.wifi_selected['ssid'];self.wifi_kind=wifi_security(self.wifi_selected['security']);self.wifi_hidden=False;self.wifi_password='';self.wifi_profile=None
                self.page='WifiDetails' if self.wifi_selected['active'] else 'WifiNetwork'
        elif p=='WifiSaved':
            if k in ('prev','next'):
                self.wifi_index=max(0,min(max(0,(len(self.wifi_info.get('profiles',[]))-1)//3),self.wifi_index+(1 if k=='next' else -1)))
            elif isinstance(k,tuple) and k[0]=='profile':
                self.wifi_profile=self.wifi_info['profiles'][k[1]];self.wifi_selected=None;self.page='WifiNetwork'
        elif p=='WifiDetails':
            if k=='disconnect':self.wifi_confirm_action('disconnect','Disconnect Wi-Fi?')
            elif k=='refresh':self.wifi_request('status')
        elif p=='WifiNetwork':
            if k=='connect_saved' and self.wifi_profile:self.wifi_confirm_action('saved','Switch to saved network?',uuid=self.wifi_profile[0])
            elif k=='forget' and self.wifi_profile:self.wifi_confirm_action('forget','Forget this saved network?',uuid=self.wifi_profile[0])
            elif k=='password':self.wifi_input='password';self.wifi_shift=False;self.wifi_symbols=0;self.wifi_reveal=False;self.page='WifiInput'
            elif k=='connect_open':self.wifi_connect_new()
        elif p=='WifiHidden':
            if k in ('ssid','password'):self.wifi_input=k;self.wifi_shift=False;self.wifi_symbols=0;self.wifi_reveal=False;self.page='WifiInput'
            elif k=='security':self.wifi_kind={'wpa-psk':'sae','sae':'open','open':'wpa-psk'}[self.wifi_kind];self.wifi_password=''
            elif k=='connect':
                if not self.wifi_ssid:self.wifi_msg='Enter network name'
                elif self.wifi_kind!='open' and not self.wifi_password:self.wifi_msg='Enter password'
                else:self.wifi_connect_new()
        elif p=='WifiInput':
            field='wifi_'+self.wifi_input;v=getattr(self,field)
            if k=='reveal':self.wifi_reveal=not self.wifi_reveal
            elif k=='shift':self.wifi_shift=not self.wifi_shift
            elif k=='symbols':self.wifi_symbols=(self.wifi_symbols+1)%3
            elif k=='del':setattr(self,field,v[:-1])
            elif k=='clear':setattr(self,field,'')
            elif k=='done':
                if self.wifi_input=='ssid':self.page='WifiHidden'
                elif self.wifi_hidden:self.page='WifiHidden';self.wifi_reveal=False
                elif not v:self.wifi_msg='Enter password'
                else:self.wifi_connect_new()
            elif k=='space' or isinstance(k,tuple):
                ch=' ' if k=='space' else k[1];candidate=v+ch
                if len(candidate.encode())<=(32 if self.wifi_input=='ssid' else 64):setattr(self,field,candidate)
                self.wifi_shift=False
        elif p=='WifiConfirm':
            if k=='cancel':self.wifi_back()
            elif k=='yes' and self.wifi_confirm:
                op,fields=self.wifi_confirm
                self.wifi_confirm=None;self.wifi_password='';self.page='Wi-Fi';self.wifi_index=0
                self.wifi_request(op,**fields)
    def draw(self):
        self.tick()
        if self.alarm or self.cal_notice or self.page not in self.wifi_pages:return super().draw()
        self.buttons=[]
        im=backdrop(self.light,self.accent).copy()
        d=NatureDraw(im,self.colors)
        white=self.colors['ink'];gray=self.colors['sub'];blue=self.colors['accent'];card=self.colors['card'];active=self.colors['selected']
        def txt(x,y,s,z=14,c=white,a='mm',width=224):
            s=str(s).replace('\n',' ')
            while z>10 and d.textlength(s,font=font(z))>width:z-=1
            if d.textlength(s,font=font(z))>width:
                while s and d.textlength(s+'…',font=font(z))>width:s=s[:-1]
                s+='…'
            d.text((x,y),s,font=font(z),fill=c,anchor=a)
        def btn(x,y,w,h,k,label,col=card,c=white,z=14):
            self.buttons.append((x,y,x+w,y+h,k))
            if col:d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),min(10,h//2),col)
            txt(x+w//2,y+h//2,label,z,c,width=w-6)
        def bars(x,y,level):
            for i in range(4):
                h=3+i*4
                d.rounded_rectangle((x+i*5,y+15-h,x+i*5+3,y+15),1,blue if level>=i*25+1 else self.colors['line'])
        def pager(n,y):
            btn(5,y,55,30,'prev','‹',None,blue,22)
            txt(120,y+15,f'{self.wifi_index+1} / {max(1,(n+2)//3)}',12,gray)
            btn(180,y,55,30,'next','›',None,blue,22)
        p=self.page
        if p=='Wi-Fi':
            txt(10,20,'Wi-Fi',26,white,'lm')
            btn(169,3,65,35,'scan','Scan',None,blue,14)
            on=self.wifi_info.get('radio')=='enabled'
            d.rounded_rectangle((6,46,233,86),12,card)
            txt(17,66,'Wi-Fi '+('on' if on else 'off' if self.wifi_info else 'status'),16,white,'lm')
            d.rounded_rectangle((174,56,221,76),10,self.colors['primary'] if on else '#748298')
            d.ellipse((201,57,220,75) if on else (175,57,194,75),fill='white')
            self.buttons.append((6,46,234,87,'radio'))
            conn=self.wifi_info.get('connection') or 'Not connected'
            btn(6,94,228,35,'details',conn+'  ›',card,blue,14)
            txt(10,144,self.wifi_msg or 'Available networks',12,self.colors['hot'] if self.wifi_msg else gray,'lm')
            nets=self.wifi_info.get('networks',[])
            for i,n in enumerate(nets[self.wifi_index*3:self.wifi_index*3+3]):
                y=155+i*30
                bars(12,y+6,n['signal'])
                txt(39,y+8,n['ssid'],14,white,'lm',140)
                txt(39,y+22,'Connected' if n['active'] else n['security'] if wifi_security(n['security'])!='open' else 'Open',10,blue if n['active'] else gray,'lm',148)
                txt(229,y+13,str(n['signal'])+'%',11,gray,'rm',43)
                self.buttons.append((5,y,235,y+30,('ap',self.wifi_index*3+i)))
            if not nets:txt(120,191,'Scanning…' if self.wifi_pending else 'No networks listed',13,gray)
            # Swipe to see more access points.
            btn(5,247,113,28,'saved','Saved networks',card,blue,12)
            btn(122,247,113,28,'hidden','Add network',card,blue,12)
        elif p=='WifiSaved':
            txt(11,20,'Saved networks',22,white,'lm')
            saved=self.wifi_info.get('profiles',[])
            for i,q in enumerate(saved[self.wifi_index*3:self.wifi_index*3+3]):
                y=49+i*53
                d.rounded_rectangle((6,y,233,y+49),10,card)
                txt(15,y+14,q[1],16,white,'lm',204)
                txt(15,y+35,'Connected' if q[0]==self.wifi_info.get('active') else 'Saved',12,blue,'lm')
                self.buttons.append((6,y,234,y+50,('profile',self.wifi_index*3+i)))
            if not saved:txt(120,132,'No saved networks',14,gray)
            pager(len(saved),239)
        elif p=='WifiDetails':
            txt(10,20,'Connection',22,white,'lm')
            details=self.wifi_info.get('details',{})
            for i,(name,value) in enumerate([('Network',self.wifi_info.get('connection') or 'Disconnected'),('IPv4',details.get('IP4.ADDRESS','—')),('Gateway',details.get('IP4.GATEWAY','—')),('DNS',details.get('IP4.DNS','—')),('MAC',details.get('GENERAL.HWADDR','—'))]):
                y=43+i*35
                txt(10,y,name,11,gray,'lm')
                txt(10,y+15,value,14,white,'lm',220)
            btn(6,229,110,44,'refresh','Refresh',card,blue,13)
            if self.wifi_info.get('active'):btn(122,229,112,44,'disconnect','Disconnect',self.colors['selected'],white,13)
        elif p=='WifiNetwork':
            name=self.wifi_profile[1] if self.wifi_profile else self.wifi_ssid
            txt(10,20,'Network',21,white,'lm');txt(120,76,name,21)
            if self.wifi_profile:
                txt(120,117,'Saved connection',14,gray)
                btn(8,151,224,47,'connect_saved','Connect',active)
                btn(8,210,224,47,'forget','Forget network',card,gray)
            else:
                n=self.wifi_selected or {}
                txt(120,117,n.get('security') or 'Open network',14,gray)
                if self.wifi_kind=='unsupported':txt(120,180,'Security type not supported',14,gray)
                elif self.wifi_kind=='open':
                    txt(120,154,'Unencrypted Wi-Fi',14,self.colors['hot'])
                    btn(8,201,224,49,'connect_open','Connect',active)
                else:btn(8,193,224,49,'password','Enter password',active)
        elif p=='WifiHidden':
            txt(10,20,'Add network',22,white,'lm')
            btn(8,49,224,46,'ssid',self.wifi_ssid or 'Network name (SSID)',card,white,15)
            btn(8,105,224,46,'security',{'wpa-psk':'WPA / WPA2 Personal','sae':'WPA3 Personal','open':'Open network'}[self.wifi_kind],card,blue,14)
            if self.wifi_kind!='open':btn(8,160,224,44,'password','Password set' if self.wifi_password else 'Enter password')
            btn(8,218,224,49,'connect','Connect',active)
        elif p=='WifiInput':
            secret=self.wifi_input=='password';v=getattr(self,'wifi_'+self.wifi_input)
            txt(10,18,'Password' if secret else 'Network name',21,white,'lm',160)
            btn(171,1,65,35,'done','Done',active,white,13)
            d.rounded_rectangle((6,45,233,89),9,card)
            value=v if not secret or self.wifi_reveal else '•'*len(v)
            txt(14,67,value[-28:]+'|' if v else 'Type here',16,white if v else gray,'lm',214)
            btn(5,95,110,32,'clear','Clear',None,gray,12)
            if secret:btn(125,95,110,32,'reveal','Hide' if self.wifi_reveal else 'Show',None,blue,12)
            rows=[('qwertyuiop','asdfghjkl','zxcvbnm'),('1234567890','-./_:|~*=','+?!@,()'),('[]"\x27\\`$#%&',';<>^{}?!','_~:|@/=')][self.wifi_symbols]
            keyboard3(self,im,130,rows,self.wifi_shift,[(55,'symbols',('123','#+=','ABC')[self.wifi_symbols]),(40,'shift','↑'),(90,'space','Space'),(55,'del','⌫')])
        elif p=='WifiConfirm':
            txt(120,74,self.wifi_confirm_text,19)
            txt(120,122,'Your SSH / WinSCP session',13,gray)
            txt(120,142,'may disconnect.',13,gray)
            btn(9,192,108,50,'cancel','Cancel')
            btn(123,192,108,50,'yes','Confirm',active)
        if self.wifi_msg and p not in ('WifiConfirm','Wi-Fi'):
            # Separate status strip above system navigation.
            d.rectangle((0,274,239,277),self.colors['bg'])
            txt(120,278,self.wifi_msg,10,self.colors['hot'],a='mb',width=235)
        d.rectangle((0,278,239,319),self.colors['nav'])
        for i,k in enumerate(['Back','Home','Recent']):btn(i*80,278,80,42,k,'',None)
        d.line([(44,292),(36,299),(44,306)],gray,2);d.ellipse((112,291,128,307),outline=gray,width=2);d.rounded_rectangle((193,292,207,306),3,outline=gray,width=2)
        return im

SET_TIMEOUTS=(0,30,60,120,300)
SET_BRIGHTNESS=(30,45,60,75,100)
def settings_action(req,call):
    if not isinstance(req,dict):raise ValueError('Invalid request')
    op=req.get('settings')
    if op=='zone':
        zone=req.get('zone')
        if zone not in set(CITIES.values()):raise ValueError('Unsupported time zone')
        call('/usr/bin/timedatectl','set-timezone',zone)
        return {'settings':True,'zone':zone,'message':'Time zone updated'}
    if op not in ('bt-status','bt-on','bt-off'):raise ValueError('Unknown setting')
    if op=='bt-on':
        call('/usr/bin/systemctl','start','bluetooth.service')
        call('/usr/bin/bluetoothctl','power','on')
    elif op=='bt-off':call('/usr/bin/bluetoothctl','power','off')
    try:
        report=call('/usr/bin/bluetoothctl','show')
        powered=re.search(r'^\s*Powered:\s*(yes|no)',report,re.M)
        name=re.search(r'^\s*Name:\s*(.+)',report,re.M)
        address=re.search(r'^Controller\s+([0-9A-Fa-f:]{17})',report,re.M)
        return {'settings':True,'bluetooth':powered.group(1) if powered else 'unavailable','name':name.group(1)[:64] if name else '', 'address':address.group(1) if address else ''}
    except (OSError,sp.SubprocessError):return {'settings':True,'bluetooth':'unavailable','message':'No Bluetooth controller'}
def settings_read(path):
    try:return Path(path).read_text(errors='replace').strip()
    except OSError:return ''
def settings_zone():
    try:
        p=Path('/etc/localtime').resolve()
        return str(p).split('/zoneinfo/',1)[1]
    except (OSError,IndexError):return settings_read('/etc/timezone') or 'Local time'
def settings_stats():
    info=settings_read('/proc/meminfo')
    m=re.search(r'^MemAvailable:\s*(\d+)',info,re.M)
    n=re.search(r'^MemTotal:\s*(\d+)',info,re.M)
    avail=int(m.group(1))//1024 if m else None
    total=int(n.group(1))//1024 if n else None
    temp=None
    for zone in Path('/sys/class/thermal').glob('thermal_zone*'):
        if settings_read(zone/'type')=='cpu-thermal':
            try:temp=int(settings_read(zone/'temp'))/1000
            except ValueError:pass
    try:up=int(float(settings_read('/proc/uptime').split()[0]))
    except (ValueError,IndexError):up=0
    try:storage=shutil.disk_usage('/')
    except OSError:storage=None
    return avail,total,temp,up,storage
class SystemMonitor:
    """Read-only Linux telemetry, sampled at most once per second."""
    def __init__(self):
        self.last=-1e9
        self.prev=None
        self.values={}
    @staticmethod
    def cpu_sample():
        try:
            fields=settings_read('/proc/stat').splitlines()[0].split()
            if fields[0]!='cpu':return None
            ticks=list(map(int,fields[1:9]))
            if len(ticks)<4:return None
            return sum(ticks),ticks[3]+(ticks[4] if len(ticks)>4 else 0)
        except (IndexError,ValueError):return None
    def get(self):
        now=time.monotonic()
        if now-self.last<1:return self.values
        self.last=now
        sample=self.cpu_sample()
        cpu=None
        if self.prev and sample:
            dt=sample[0]-self.prev[0];di=sample[1]-self.prev[1]
            if dt>0 and 0<=di<=dt:cpu=round(100*(dt-di)/dt)
        self.prev=sample
        avail,total,temp,up,storage=settings_stats()
        values=dict(cpu=cpu,avail=avail,total=total,temp=temp,uptime=up,storage=storage)
        try:values['load']=os.getloadavg()[0]
        except OSError:values['load']=None
        freq=None
        for f in (Path('/sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq'),Path('/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq')):
            try:
                reading=int(settings_read(f))
                if reading>0:freq=reading/1000;break
            except ValueError:pass
        model=settings_read('/sys/firmware/devicetree/base/model').strip('\0') or 'Unavailable'
        osname=next((l.split('=',1)[1].strip('"') for l in settings_read('/etc/os-release').splitlines() if l.startswith('PRETTY_NAME=')),'Linux')
        values.update(model=model,freq=freq,cores=os.cpu_count(),arch=os.uname().machine,kernel=os.uname().release,osname=osname,
                      governor=settings_read('/sys/devices/system/cpu/cpufreq/policy0/scaling_governor') or 'Unavailable',
                      spi=sum(Path('/dev/spidev1.'+str(i)).exists() for i in (0,1)),
                      wifi=settings_read('/sys/class/net/wlan0/operstate') or 'Unavailable',ip=wifi_address())
        self.values=values
        return values

class ProcessMeter:
    """Only sampled while the manager is visible. CPU per process uses one core as 100%."""
    def __init__(self):
        self.last=None;self.prev={};self.cpu=None;self.history=[];self.rows=[]
        self.hz=os.sysconf('SC_CLK_TCK');self.page_size=os.sysconf('SC_PAGE_SIZE')
    def sample(self):
        now=time.monotonic()
        dt=now-self.last if self.last is not None else None
        if dt is not None and dt<1:return
        if dt and dt>4:self.prev={};self.cpu=None;self.history=[]
        self.last=now
        counters=SystemMonitor.cpu_sample();busy=None
        if counters and self.cpu:
            ticks=counters[0]-self.cpu[0];idle=counters[1]-self.cpu[1]
            if ticks>0 and 0<=idle<=ticks:busy=round(100*(ticks-idle)/ticks)
        self.cpu=counters
        avail,total,temp,_,_=settings_stats()
        used=total-avail if total and avail is not None and 0<=avail<=total else None
        self.used,self.total,self.temp=used,total,temp
        self.history.append((busy,round(100*used/total) if used is not None else None))
        self.history=self.history[-45:]
        rows=[];current={}
        try:names=os.listdir('/proc')
        except OSError:names=[]
        for pid in names:
            if not pid.isdecimal():continue
            try:
                raw=settings_read('/proc/'+pid+'/stat')
                head,fields=raw.rsplit(')',1);fields=fields.split()
                label=''.join(c for c in head.split('(',1)[1] if c.isprintable())[:32] or pid
                ident=(int(pid),int(fields[19]))
                ticks=int(fields[11])+int(fields[12])
                rss=max(0,int(fields[21]))*self.page_size/1048576
                cpu=None
                if ident in self.prev:cpu=max(0,100*(ticks-self.prev[ident])/self.hz/dt)
                current[ident]=ticks
                rows.append((ident,label,rss,cpu))
            except (IndexError,ValueError,OSError):continue
        self.prev=current;self.rows=rows

# Palette keys are shared by the native apps. Photos and guest pixels are never recolored.
# Nature Classic. The artwork is embedded, so the installer remains standalone.
ACCENTS={'Ocean':('#247567','#85dfc2','#cce9dd'),'Mint':('#23794c','#9be3a2','#d4efd8'),
         'Iris':('#6248aa','#c6b4f5','#e8e0fa'),'Rose':('#a23e62','#ffadc9','#f8dce5'),
         'Amber':('#8d550b','#ffcb87','#f3e4c5')}
def palette(light,name):
    solid,pastel,tint=ACCENTS[name]
    if light:
        return dict(bg='#eaf5f0',card='#f9fdf9',ink='#193e43',sub='#355a58',faint='#d2e7de',
                    muted='#c2dcd4',line='#abcac0',nav='#d7eae3',danger='#a02d43',good='#17684a',
                    primary=solid,selected=tint,accent=solid,marked=tint,hot='#8b510b',reverse='#ffffff')
    return dict(bg='#122e38',card='#284c56',ink='#effbf5',sub='#c4ded7',faint='#315962',
                muted='#3a6870',line='#547e80',nav='#10252e',danger='#ffc3c8',good='#9ae8b7',
                primary=solid,selected={'Ocean':'#2b655c','Mint':'#2b6246','Iris':'#554575','Rose':'#773e57','Amber':'#6c4e27'}[name],
                accent=pastel,marked=pastel,hot='#ffd29d',reverse='#113531')

@lru_cache(96)
def nature_gradient(width,height,top,bottom):
    # Scale a two-pixel strip; cache only bounded, display-size surfaces.
    im=Image.new('RGB',(1,2));im.putpixel((0,0),top);im.putpixel((0,1),bottom)
    return im.resize((width,height),Image.Resampling.BILINEAR)

def nature_rgb(color):
    from PIL import ImageColor
    return ImageColor.getrgb(color)[:3]

def nature_mix(a,b,f):
    a=nature_rgb(a) if isinstance(a,str) else a
    b=nature_rgb(b) if isinstance(b,str) else b
    return tuple(round(x*(1-f)+y*f) for x,y in zip(a,b))

@lru_cache(96)
def nature_button_tile(width,height,radius,fill,light):
    # Surface shading is subtle enough to retain contrast with existing labels.
    top=nature_mix(fill,'#ffffff',.18 if light else .12)
    lower=nature_mix(fill,'#416c64' if light else '#081923',.10 if light else .19)
    # The completed tile is already cached; avoid retaining its duplicate gradient.
    im=nature_gradient.__wrapped__(width,height,top,lower)
    mask=Image.new('L',(width,height))
    d=ImageDraw.Draw(mask);d.rounded_rectangle((0,0,width-1,height-1),radius,fill=255)
    border=nature_mix(fill,'#5a8378' if light else '#a1d5c6',.36 if light else .22)
    ImageDraw.Draw(im).rounded_rectangle((0,0,width-1,height-1),radius,outline=border,width=1)
    return im,mask

class NatureDraw(ImageDraw.ImageDraw):
    def __init__(self,im,colors):
        super().__init__(im);self.surface=im;self.nature_colors=colors
    def rounded_rectangle(self,xy,radius=0,fill=None,outline=None,width=1,*,corners=None):
        # Only decorate native theme surfaces, never pictures, video, or guest pixels.
        if self.surface.mode=='RGB' and self.surface.size==(240,320) and outline is None and isinstance(fill,str):
            colors=self.nature_colors
            if fill in (colors['card'],colors['faint'],colors['selected'],colors['muted']):
                try:
                    if len(xy)==2:x0,y0=xy[0];x1,y1=xy[1]
                    else:x0,y0,x1,y1=xy
                    x0,y0,x1,y1=map(int,(x0,y0,x1,y1));w=x1-x0+1;h=y1-y0+1
                    if 24<=w<=240 and 18<=h<=100 and 0<=x0<=x1<240 and 0<=y0<=y1<320 and corners is None:
                        tile,mask=nature_button_tile(w,h,max(0,min(int(radius),7,w//2,h//2)),fill,colors['bg']=='#eaf5f0')
                        self.surface.paste(tile,(x0,y0),mask);return
                except (TypeError,ValueError):pass
        if corners is None:return super().rounded_rectangle(xy,radius,fill,outline,width)
        return super().rounded_rectangle(xy,radius,fill,outline,width,corners=corners)

@lru_cache(2)
def nature_wallpaper(light=True):
    import base64,io
    im=Image.open(io.BytesIO(base64.b64decode(NATURE_WALL))).convert('RGB')
    if light:return im
    # Night version of the same original mountain and lake scene.
    from PIL import ImageEnhance
    im=ImageEnhance.Brightness(im).enhance(.48)
    im=Image.blend(im,Image.new('RGB',im.size,'#0b2440'),.30)
    d=ImageDraw.Draw(im)
    import random
    rng=random.Random(74)
    for i in range(27):
        x=rng.randint(4,235);y=rng.randint(3,87)
        d.point((x,y),fill=rng.choice(('#93becd','#cee9e8','#a7bece')))
    return im

def backdrop(light,name):
    # All accents share the same base gradient. Callers copy or crop before drawing.
    top=nature_rgb('#f6fcf7' if light else '#28535d')
    bot=nature_rgb('#dcece6' if light else '#102b35')
    return nature_gradient(240,320,top,bot)

NATURE_WALL='/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAMCAgMCAgMDAgMDAwMDBAcFBAQEBAkGBwUHCgkLCwoJCgoMDREODAwQDAoKDhQPEBESExMTCw4UFhQSFhESExL/2wBDAQMDAwQEBAgFBQgSDAoMEhISEhISEhISEhISEhISEhISEhISEhISEhISEhISEhISEhISEhISEhISEhISEhISEhL/wAARCAFAAPADASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwBPLo8urXl/Wjy/rX75zn81cpV8ujy6teX9aPL+tHOHKVfLo8urXl/Wjyvr+VHOHKVfLo8urXlfX8qPK+v5Uc4cpV8ujy6teX9aPL+tHOHKVfLo8urXl/Wjy/rRzhylXy6PLq15f1o8v60c4cpV8ujy6teX9aPK+tHOHKVfLFNKelWzFmmmPHpS5xqBV8sUhQelWTHTGAFL2g1TZAy+tN2+1SnimN9aj2ti1SYzH0/KjH0/KlpMil7UfsQ257U7aO4oFOX86arXD2QgWnbBTgKkVAapVSHTZEI8UoQGpxHTvKHt+VPnJ5C75dHl1a8qjyq5ec6eVlXy6PLq15QFNIC9aOcORlfy6QoBTpJAOlQl2Y/KDUSrqJpGhKWw/aPb86UIDUflyn+E/lSZdMbgahYqL6lvCzXQm2UeXRFLk4NWFUMK1VVMydNor+XR5dWvKo8qnzk8rKvl0eXVryqPKo5w5WVfLpDGfSrZippjx0FHOHIVCmO1MZKtMn41A61LqFqmVnGKgbirElV3rGVaxvCjciY1GzU9hmm7Ca5p4pHTDDXI85oz6/rUnlGjyT71i8Yjb6oxitT1NHlmjGOtXDFoiWGJVNTp1qqrAdanjce1dUK6ZzTw7LKjPSpAnpTIyMe9WFWt41TmdI1dn+cUGPirflfT8qZImAcVz85ryGdM+2q6xyTNhQefSrEseZMN0zXS6Dp8DhTJjNcWIxTjsehhsKpbmDY+HprlhlTgn0rqdN8EbgC611FnBaWyg/LxVp9at7cYBUYrzJ4mcnoetTw0ImGPA6bfu/pVDUPA4Ckqv6V06eJ4C2Ny/nV2LVoLleWU596y9rNGvsoPQ8c1Pw/LZuSFPFZ6M0TYcEV7NqOmW96pwFJNcXrXhcJuaMflXbQxrWjOGvgU9UcxGwfFTBKgktntXwe1WYG3AZr1KddSR5FWg4sbs/zijZ/nFW/L46D8qPK+la85jyFMx0xo/wAKuslQulJzKVMoyLjOarSjFXpV61SmGM1jOqbQplKSoWXJqy65NIsW4151bEWPRo0LlYQkmpktCe1XoLTdjitK307d2ryK2NsepRwlzFSxJHA/SlNlgdK6UaZhc4/Sq09meQozXA8w13O2OCv0OclgC1RmyD8vWunOjyznhTzV2y8FyTsN6nHuK0hmPmDy6/Q4UJIeimpFSVf4SK9Tt/AahRvUZ+lTSeBY9vC120sxZz1MtXY8uhmZT82a0beYPjmuk1PwYYlJRP0rm5dNmtXI2mvWoY5Pc8nEYBx2R1vl0jRZFXfLo8uuznPN5TEuLQk5A5ogu5rXhc8VsmAHtUTWSntWE4Ke5vTqShsVTrdwRjLVXkvriXu3NX/sCjt+lPWzUdqzjQimayxMmjKE06nOTVmDV7iAj5mq8bNfSonsFPanKjFihiJItW/imVMBjVs+IlnTD1itpw7ComsGXoTXO8Mjpji+4apLHOSUA59Kr2kRzxVhbEk81citNldFGLgc1eamRLHxzSmPjvVsR4pGjrq5zk5Sk0ePWoJI8VovHVaWPrUuZSgZcy9aozLWpOnWs+UDJrkq1Dro09Sns56VYgt8mlRATWjZwAkV4uKrWuezhqKJ7Gx3Y4roLLTcgZHP0qPTbTJGRXe+CvCsniTWrXT4T5fnHMkhGdiAZZvy6e+K+YxmL5U23oe9hsM5NJIyNG8C6l4kdotHtGm8vHmSE7Uj+rHgfTrXQRfAq9Vx9q1CxVz1VUdgPx4r6NtNFtdJ06Ky0yFYbaFcIi/zPqT1JrG1DTG3blHevk55vVlL3dEfX0Mmowh7+rPDbv4Z3OgQ+ddwxywLjM0J3KPr3H4iqbra2i8bRivbzHNGCuMgjBGM5rw74teHpvDt/FcWSlLG/wAlEHSJx95fpzkfiO1engcy9pLklucOOy5Uoc8NjNutfggJAI4qvF4khc4LDFefahJOxOS1ZD3k8LfeNfU4e8kfNVppHsP2q3u1xlTmsy70G3uTlQOa89tfEs8OAS1a9t4vcAZP616dOMlsefUlFmz5VHlVc8ujy69/2h8xylPyqPKq55dHl0e0DlKflGjyqueXR5dHtA5Sn5VHlVc8ujy6PaBylPyqTyKu+XR5dHOHKUvIpfKq55dHl0c4cpT8qkMVXGjAFVLiUJ0o9oVGm2QyAAc1n3Uqrmp5ZXk4QGmR6TNdtjacGueeJSR00sNKRiXU5OdtZ8sj54Br0C28GPKAWU81M/gUY+7+ledVxZ6lHBHnEcxDDdmtvTZVYiti+8FtGCUU1jHTpbGTlSADXk4itzI9Ojh+U7DSlBxivcPgTAn9rajIR86WihTnoC/P8hXz/o99t2h+MV6x8MPFUXh/xBBPO222mUwznGdqnGG/AgH6Zr5bM4ylTkke9l0owrRcj6OIz1qKS3V+oqVWDAFSCCMgjvRXyB9oUm01CfuivPfjjpMLeBHd0BeK8hKH0JyD+hNen14p8evFMVxJb6HasG+yP510cdHK4RfqAST9RXbl8JSxEbdDhzKpGGGlfrofPuo2qjPFc9d2qknjNdRqDA5rCuBk1+jYNvQ/O8SYxsQTT0sOmKviOrEUQz0r36LVjxat0dt5PtR5PtVvy6PLrq5zh5Sp5PtR5PtVvy6PLo5w5Sp5PtR5PtVvy6PLo5w5Sp5PtR5PtVvy6PLo5w5Sp5PtR5PtVvy6PLo5w5Sp5PtR5PtVvy6PLo5w5ShLHhTWTcIWkwfWuikh3Csy7syGyoqKkm0aUo2lqW9I0eKYAviuotdMtbcAkLXF29/La8DPFTSa9MVwCa86cZM9anOCR2st9bW64+Xiqja3blsZFcDdancS5wTWbJe3CHOTWMqLN414pnqX2m3uV/h5rK1HQ4bnJUD8K4aDxFPAeSa1LbxewIDmuCrSaPQpVYsddaI1o26MHFT6dqL2zhXJ4NSnxBDcx4cjmse7u0MmYz3ry61Js7oyVj23wN8WrvQ7eO1vU+32SDCIX2vEPRW7j2P5ivRY/jH4deMNI19Gx6qbbcR+IOK+XNN1AqOtav8AaHy9TXj1cspzlex30szrU48qd/U9j8VfG+SWB4PDED2pbg3U+C4/3VGQD7kn6V4vqd60zvJK7PJISzMxyWJPJJ9ajnvuvNZdzcliea78HgYUtIo4cXjZ1nebKt7JuzWZIuWNXJmyxqEITX0WGhY8OvO5DHFmrcUHTIp8UHSrsVv04r16bseVU3Ou8r2FHlewq15dHl1fOY8pV8r2FHlewq15dHl0c4cpV8r2FHlewq15dHl0c4cpV8r2FHlewq15dHl0c4cpV8r2FHlewq15dHl0c4cpV8r2FHlewq15dHl0c4cpV8r2FMe2D9QKu+XR5dLnDlMiTTQ3aoH0tew4rdMVMaGlcpXOffTVGflFVLjTlOfl/Sume3yKqTW2e1S2aRucfc6UMnArPl01k6V2U9pnPFUpbPrxXNUgmddObRyvkSocAmpYo3JG4k1tSWY9Kj+z47Vw1KCZ2wxDsNtmMYFWvtBx1qDyz2oKHvXP9XRr7Yc8xPeoHJapfLNOEJbtWtOjYznVKojyelSx25Parcdqc9Ktw2vtXfTjY4qkrleG39qvR2+B0qxFbe1XI7f2rpi7HJJG55VHlVa8ujy6x5y+Uq+VR5VWvLo8ujnDlKvlUeVVry6PLo5w5Sr5VHlVa8ujy6OcOUq+VR5VWvLo8ujnDlKvlUeVUd5q1lp9xHBe3EcUsv3VY9B6n0H1q6qhgCpBBGQQcg0lUTDlK3lUeVVry6PLp84cpV8qmGH1q75dIYsijnDlKDQ57VDJb5PStIxU0wZ7UucfKYr2mc4FVJbP0FdA1tmuc1vxDbaeWhtdtxcDg4Pyofc9z7Cs51VFXZSVitJagEBsAseMnr9Khay9BXPXN3NdzGWeQs/Y9MfT0rW03xBsxHqALp2lHUfX1rmWIjJ2ehcZk5s/ak+x+1bkUCXMayQMsiN0ZeQad9i9q2sjVSMNbP2qZLPHatlbL1FSLZj0qlYlsyo7PnpVyKz46VoR2YHb9KsJa4q1IzaKMdrjtVhIPara2+O1SeTVc5m4mj5dHl1Z8qjyq5uc6OUreXR5dTuEiRnlZURBlmY4AHqTXnPinxy96z2uiO8VuCQ844aX/d7gfqamVZRRMklud/5dHl15vpPj/ULEql9tvoged/D49m/xFdppHi/S9X2ok32adv8AllP8p/A9D+dKNeLBWZqeXR5dWfK9qp6pqNro1q1xqEoijHAHUufRR3NX7RFco4pgEnAAHU1xfiLx0kW+30MiR+jXOMqP90d/r/OsTxJ4wuddYxQ7ray7RA8v7se/06fWsCuaddvRGTfYdJI80jPKzO7nLMxyWPqTWnoviW90RgsD+bb55gk5X8PQ1lUVgpNO6JPVdD8T2OugJE3k3PeCQ8n6Hof5+1bXl14gDggjgg5B9K6vQfH91YFYtWDXkH9/P7xfx/i/Hn3rphieki011PRPLo8umaXqVnrNv52nTLMo+8BwyezDqKueV7Vv7RGiiVTFmqeo3ttpduZr+VYYxwCerH0A7mszxH43tNI3waftu7scHB+SM+57n2H6V5zqOpXOq3Jnv5WlkPTPRR6AdhWU69tEQ2kbOveMbjVN0NiGtbU8HB+dx7nsPYVztFFckpOTuzMKKKKQFvTtUudLl32kmAT8yHlW+oruNE1601jEfENz3iY/e/3T3/nXnlAOCCDgjoa0hUlEpSaPXRZjPSnrbegz+FcZoHjyWz2QayGuIBwJhzIv1/vfzr0Gznt9Qt1nspEmif7rIcj6ex9q6Y1VLY1TTKotvapBCOw/Srvkj0rO1jWrHQot2oTKrlcpEvLv9B/U8VbqJDtYnEPtWJrfiqx0bdGW+0XI/wCWMZ6f7x6D+dcnrnjm81TdFZZs7YjBCtl3Hu3b6CubrGeIf2TJyXQ+g/L9qrahfW2lWr3OoSpDCnVmPU+gHc+1N8Q6/Z+GrMz375dh+6gUjfKfYenqegrxvxD4ju/Ed4Zr1tsaE+TAp+WIe3qfU1k6h0VJqJe8VeMrjxFIYYg1vYKQVhzy5Hdj3+nQVztFFZNtnK227sKOvWiigRsaR4t1TRcLaXBeEf8ALGb50H09Pwqlqeq3WsXTXGoytLIenYKPRR2FVKKd2O7tYKKKKQgooooAKKKZLKkEbSTOsaL95mOAKALVlfXGnXCz2M0kEydHQ4P/ANetvU/HeqapYrbSSJCu3Erwja0v19B7CvN9S8ZxR7k0xPObp5jjC/gOp/Sse28VahBO0kkonVzzG44/DHSrUZWOeWMhF2TO+orH03xRZ6htSRvs0x/gkPB+h6VsVDTRtCcZq8WFFFFBQUUUUAFFFITgZPQUALV7SNbvNDufO06UoT99Dyjj0Yd65fUfFdlZbkiY3Mo/hjPy/i3+GaoWfjdWbbf25QdmiO7H4Gmk90Y/WacZWueu6n8Tru5tUj023SzlK/vZSd5B/wBj0+pya46aaS4laSeR5ZHOWd2LE/UmqNlqlpqAzaTxuf7ucMPwPNW/rQ23ubc/NrcKKKKQFrU9UutYvHutSmeeZ+Nzdh2AHYe1VaKKA3Ciori5itI991IkSertisC/8aQRZWwjadv77fKv+J/Smk2Zzqwh8TOk69KK87vPEV/ePue4eMA5CxHYB+XX8as2ni7ULbAmZLlR2kXn8xVcjOdY2nc7uiues/GlpMQLqOW3Pr99f05/Stu2vbe8UNazRSg/3GBP5VLTR0Qqwnsyaiimu6xqWchVXqScAUjQdTZJEiRnlZURerMcAVgap4wgtgU04C5k6bzkIP8AGuUv9TudSfdeSs+DwvRR9BVKDZy1cXCGi1Z1OpeMoIMppy/aH/vtwg/qa5a/1O61J915Mz4PC9FX6CqtFaKKR59SvOe7CiiiqMQrT03xDeaZhY5PNhH/ACyk5H4dxWZRSauVGUou6Z3emeK7S+2pcH7NKeMOflP0b/GtoHI4wc+leVVo6brt5pZAgl3xd4n5X8PT8Khw7HbTxr2mei013WNSzkKq9STgCuXl8cKbceRakTngh2+Qflya5/UNXutTYm7lLL2QcKPwpKDNp4yCXu6s6zUvF9raArZ/6VJ6g4Qfj3/CuX1DXb3U8rcSkRk/6tBtX/6/41n0VaikcNTEVJ7sKKKKowFBwQRwR0IrTsvEt/ZAKk3mxjokw3fr1/Wsuik0VGUo7M7Oy8aW0uFvYntz/eX51/xrdtryC8XdaTRzD/YbOPwry+nxyvC4eF2Rx0ZTg1LgjrhjZr4lc9Av/EdjYZDyiWQf8s4vmP4noK52/wDGV1cZWyVbZD/F95/z6CueopqKM6mKqS20JJp5Lhy87vI56s5yajooqjmvcKKKKAClVijBlJVh3BwaSigDWtPE+o2mB53nIP4Zhu/Xr+tVdQ1e71Ns3cpZe0Y4UfhVOilZFupNqzegUUUUyAooooAKKKKACiiigAopiTxyEiOSNiOoVwSKkPHWgBKKKKACiiigAooooAKKKSSRYkLysqIOrMcAfjQAtFYl94vsLUEQs1y47Rjj8zWBfeMb65yLbZar/sfM35n+lWqcmS5I7qivUP8AhUNn/wBBK8/79JU9v8IdOKkPdahMw7oFXA+mDS5GdH1eZ5RRXryfCPSomVpm1Jl/utIFB/ELUV58IfD92Nsx1WNTwVjvygP5CmoNj+rzPHrrULaxH+lzxRYGcM3P5dax5/GtnG2LeKecA8sAFGPbNe5p8EfBYUB9KaRgMF3vZSze5O7rVm1+Dfg223eXoFtLuxnzpJJMfTLcVahFbh9WqHi2n6xaanxaygvjmNhtYfgf6Vdr2RPhV4RhdXXw7pispyp8tuD+dVL/AOFWj3AY6bJc2LHoqyeagP0bnH41Modg+rTSPJqK7DVPhbrtjl7KAajBjIaDhsf7p5/LNczLpd7DK8UtndJLH99GgbK/UY4rNqxk4SW6KtFKylGKuCpHUEYIpRG5GVRyD0IUmgkbRSspU4YFSOxGDSUAFFNnlFvC0siyFF67Iy5z6YA61yGteLrku8NlG9oAMM0q4k/I/dqowcthN2Oj1PW7TSl/0qQeZjKxLyzfh2+prj9W8U3eo5SEm2gPBRDyw9z/AIVjNIZSXZi5Y5LE5J/GkHzNheT6Dk1vGmkQ5NgOOnH0q3Bq17bf6i7uEHPHmEj9av6f4L1/VSo07RNVn3Nsyto4GfQkgAfjXSad8DPGN+Az6bFZqwBzd3SIeT6Ak574xV6DUJvZHNweL9SixvkjlA7SRj+mKvweOpFAF1aI3TJjcj9Dmu70/wDZp1KXB1XXNOt+vFvC8x9uTtFdPp37N+gQEHUdR1W9IIJVCkKnjkcAnr71DUOxrGhVfQ8th8a2Mg/ex3MR/wB0N/KrsPiTS5jhb2BT6SNs/nXtGn/BXwbp6jGjpdMAQWu53lJ5z0yBn8K6a08NaRYRmOx0nTIEYklY7OMA5GD2qHCJssNPqzwCO4imXdDLE6jqVcED8qzr7xLp9iSrzebIOqRDcfz6frX0Xd+D9Cv23Xmi6TMxXblrKPOPTp71iXHwc8G3OzdoFrEE6eRJJHn64bmkoLqDw0+jPm+98bXMuVsYo4F/vN87f4CsK5vZ71t13NJMf9ts19K3H7Onha8Q/Y49YgO7JaK6MmPbDKR/XisrUv2XrKNXa21TVrQPxGLi2R1B9z8pPf0rVOKM3hau588UV7Td/sz3qt/oOv2Ui7f+W1q6HPpwTxWPc/s5+LYQn2c6Vdbuuy6K7f8AvpRn8Kq6M3QqLofS6W7XAISNpAOuBmpPsdwOkUo/CmxW/nkBWBbrt2EmnPZsh2gFnxnaImzj8qybPXSIVSSQf8sRj+9Nj+lLHLLCzbG2HoSj5zTzbyjrFKP+AGkMTpgyRyBc9dpFAtSVbu4cMgYyBhyrANxQZJIky9rA2T1Zdv8AKog6q4+zl0kHPzOM4qCTy5HLyYZmPLAZyfwpWQ7ssGdgMQ4iHcABs/mDStdSyNmaR2B4bGBkflikEUZCiCVtvp9nA4/E1IIEYgb2BP8A0xA/9mo0Gkxo+yEETW8svpukAx+QqjPp9tcRSRTwRvHJ95WX731qeWBUdlXJx0JJGf1ojTCgcD8ePzNOyJfY5LU/hXplzHJJpbvbyHsVaRFP48j865q98LeJ/DkTRaNcXN1aYJPkMMj6IeR+FesfZ2H/AC0gA/67D/Go5hKgCedGU6hVIcD8jUcsWZyordaHzlqE7wSO+qySJIv32uWIb053c07R4G8QxSpYWfiV5M/JNZ6OJ4iuM53PIgz6fnX0S+nQXBR7o2UsiEMrSR5Kn2ypwfoafKm3A8xJBjjaSQPzFCgjFYbW7Z8/n4Aa1qt3HMt7dCJ8idr/AMuCRTnjaI3lBGMnBIrpdM/Z60e0mhbUtRu55osFvKfy2LjuGz64xx2r2FXiCgbpTgd4UP8AOmMWfJSNpIkOTiIfrtHFXdmqw1NdDirD4NeG4JPtU+mvqkq9Zr+Qzng8Dnjj6V0llo2n6VGF02xsbNACB5NukeATkjgVcVXuHJghJTPG1GOPxx/WphC4QCSwuQe7N0/LFHMaKnFbIWB4GDC88w5HyspJI/DOKZMkIBNtOF54EwC/15pGt5jjaYxx32n+tRtG6MBIU+gUfzBoKvoXInuChEt6igDgA9fyzTWIdgZrhJMDA3xuf6VSdQzDfGSP73FXF0mUwMVhkUMMqRtAx69c0thpkTSZIIjjGPReD9c0on67ooWBGPuYx+VQC0AwwnU4525J/TFT/aG242wE+vkrTYkLI0DRqPJ3N/ECTj8OarrBFkbl+Xvgc1IZGJy4hPHZNgH5GgsGQgKqt2ZSePwJNAmSiOIjHmsAeoDYqJkSOXMDOwU8Fjn9Mmo9rDo+72OBn8aeN2PmVR6YbNFgbHtPI3Cui4/3F/mKgS4UTMJgJgev7xCp+hHFTR2onbJQH1IUMae1okPGGX6Q4z+tLQd3YVI1WPdLF5gPTEoB/Lk0hRZFJg2Q44O6YZP50+1a4Q5tDhmOBjbk/nzTbgzMc3BGQT/dznvnFHUelivlx1mlH/AqmWdkjVY3lDg5Leaefwp1tCZGLC3iuFXqJBwPryMVauFRUdmtLBdwwv2Z0yv05NDeoJaXKTX80mAxLEdGkiDfqRT4JJXLFktpCBj5gqgD6U22Ut8ptt/fc8oTA/MVPMXSLaI1jXsUn3Y/DNJ9hq5DIyCXi3t0Pc+WrHPrkULaWkjHzLh09zC3P5Go1UucLliew5JqdrPb96UKT0DRsufxIpiTuNVIYnYROjqvCmRGw39R+NJLICCqxwD/AGkB/TJpxtJAcYhPHaZT/WgWrZJk+UY/gIc/kDmjQNRqOoC7Fcy54PykfkRTmuZUJEjRqR1BjUY/Sp20+DywVvYjJtyY2jZCPYk8ZquUWHCyCKTPcPkD8jRdMGpIgLKP44/++xUsMZkOVRHC9QZNuf1pCkDSfLLbY/uiRs5owquAJE2nvywH6ZpklhJbeVSJESFgCAVDY/nVdl2fdkVs9lJ/wp32eBIiVuVL/wB3ymP6k1GMoQY5lPPOYc/zOKS0GwBODhmAHYGpWladCstzeqQOFJyrH/vo01nDowExBxwfJjFR7FC/64liOgQYz+dAIULj+6fqRUkJZgQkCyYP9wk/pUeB/eH5U6OXy84RHz/ez/QimxLcRrcq5fyPKwOSEIApd+P4bf8AGMf4UjyF2yAFz2XOP1NTBPLUmFbjeR0aEEf1oGiPa82AiqWx/wAs4+v4UjJJGuyVVVgeSy7T/jT/AO0JI9qu8agHgtkED2AIqK5ufPIZZC+OMCF8fXJY0tbhZWBQGO1ioB6lulSqYlJWYMwHG6Mj+RFQBgw43D/eXFOjmaPINuknPVj/AIGmxIspbxEHdHftxxtiAprXCQgq8SqV4+dF6++RURmkkRRI7qF+6mThfpSoAW/es+ByNuDz+JpW7jb7DXuFmGB5GR/cQA/pQk7RKdsjIvfa+0Zq0s8KZ3+Y2RwfLQY9+DUTK1wOZU2AkKJHVSB9KAs9ziv+FseFQf8AkKc/9e0v/wATVRvjP4YAJE1+xA6fY25/WvAKK8N5lWfRHkvG1OyPcX+OehlGCWurA44GxBn2+/VM/HmzSPEGmaorehu1Az+FeNUVDzCu+v4E/XKvc9db9oGRkwdGZjjjdfEjP/fNUX+POolCE0nT1YjhvNkOD9O9eYUVLxtf+b8iXiqr6nov/C89e7WulA+oik/+Lr0bwV8a9N17Za6oY9JvXwm2ad2hlP8Assc4+hx9TXzpR9ehohja0Xdu5VPF1YO97n2PIbVn3CGR885QHH86qTTBZMwWyqFIKuznP4jkV86eFviv4g8LRR28N015YxkAW1xIxCKOyMDlR7cj2r0zw38aNC1aVI9UnbQ7ts83bfuSfaUDH/fQWvXw+Kp1VvZ9j0YYuE/JnoQvriVyWSBc+iJ/LFV2fBI2NweymlWN7r97byecjjcrx4ZWB7g9xT/K5O940YHGGJB/lXXoja7ZDuyMon/fXy03y1dwXghyD16kfpU5GxhtZGPXKnj9aeJ3PdB/wAf4UAQLOkRGxolx2yMfrUu9ZxuEsbMB91R/hxRmCVQsiruU5JMHX8c4/SpGNsvMUFuWz/zwK/8As1FwsivCJIZAVdYznlhHyPfrVyW4UcDVMeoMJGfzzUVzC8ZDPEYg3T5SB+tRNFA6/O04OMHbgD+dLcabRLaamsLEy7bhSeMwLj/0Gia4S4LNFCiKx67SCD7dv0qsIyi4iwP97JpyLIzgM8Sg9SwNOyDmdrD45GiOUIzjuoP86ma6Dp+8M5OOQhRQf/Haa1owTcjJIOwQMc/pUTKUOHDA+hGKVkwu0I3lyEcTRjvkqx/CnIY4xhQ0o9ZDgj8qaly6gKqMAT1KKalEct4dsayO4H/LNBn9BTENV1G7ern+6FYD+YNQOz5IFtbyLnIMrkkfkKmvIJdOgM9809tAvWSfEaj8SMVx+qfFbwzpYcHUPtkq5xHZxGXJ9N3Cj86idWEVeTsTKcY/E7HWrtA/1UETeqZ/rQOenOPSvG9U+PeoEsPD1hDZ54Es7+a2P90YH864vXPH3iHxGjR6xq95NCxyYFfZH/3yuB+dcU8xpR0jqc08ZTW2p9Aav418P6DldX1SGKZesMZEj4/3V5z9cVxetfHbTbdtvh/Try8x1e7YQL+AXcf5V4p9O/WiuKpmNWXw6HLLGze2gUU5Iy6uy4OzBI74Jx/h+dMndbUKblli38rvOCeccCvOujkUWxaKzL/XYbGNHCSTCSMSKyjC7T05/A1n6lqupxRlvJjtk37CVw5BwCOenIIIPendGkaM30OiZgoy5CgdSTgVSbWrFJRGbmMsxxkcgfU9K42a4mvJQLiWSVmYAbjnr7Us9rJASdrMhd1RwPvbTyRT0NFh+53wIYAqQQehB60tcbZ3l/pAJAJhQqGRjlfmG4fTj0rodO1y3vwBu8qUj/Vsf5HvSM5UpI0aRlDqVcBgRggjOaO9PeNowhbgOu4fT/IoTM7Gp4W8TX3g+UvpF1qEUWObWOZWifnukiso9tuPrXo/hX9pGxWQ23i7TZNPk7TxL50Z+q43Lx6ZFeTSQPFEJJMKpbbyfyP6H8qrzWovCkPlea0jYUDrwCTj8Aa9HD5i46VNUdFKvVg0kfXGm+I7PxFa/aNEu7G8tmGC9uVcD6nqD9cVYSFi+JEcL6hl/wAa+M7ePVPDt8t14furq3mXDB4JCj4xnJxwwx616P4Z+P2vWqwW2u6Zb6vJcqfs80bi3dzkjDYBXqDngGvXp1qVSN4SO6ni1L4kfRcscEaEiOXPbMqn+VQYWRgEAT/ffj86+erz9pfUpQ40zRNOgDAbGmneUj1yBtB/Ssa6+OvjS/En2WW0tFJDL5FiCVHoC2cj61q7RV2xvFU+h9SYVsbyjMO/2kUxo4gMySvHn+9Fx+eea+TR4w8c67cRxza5qiJJcIDsnEQUsewXBx146cVh3llf3s7i6vp5oxIxQT3LSkZPXrjOOpFc7xNCLs5omWMSV+U+srzxV4c0+Rf7R1bTrcODtH29Rkj3JNY2q/FrwhowHm61bzBlJRbbNwTjsSoIB+uK+Y08NKsxjeQhgxBCqF6deami0O2W3ildXJlyQrNzjjnj8vwrKWY4eOzuYvGStse/y/tAeEEiYwXWoyOB8qGxkQMfTPOPyqCH4+6HJK2+2upYlIw1vJ5jNz/dKrjjnrnjpXiSaRbR2hm8qMZkCICuS2Bkn8Mr+dSQxNM4jhGSQSB04AJP6A1zVM2gl7sfvI+t1eiPdNT+OugQQ50rT9RvZWHAkYQqv1JBP5CuI1X42+IrzemlyRaVE3T7OCz/APfR7/QVwJRgqsQQr52n1xTA6ldwIx0yfriuOpja09L29DOeKqy629C/qut6hrk3m61fXd/J/euJmkx9ATgfhVKigDJA4GT3OK5W+5zttvUKKjupDaxSOy8x9R+OKJp4reJpJpI0jRgrMWHBOcD9D+VK6HytklFZs/iCzhC4aSUuMr5aZyM4/oaoN4pby3aG2JUHhpGxkZ6cfUUXRSpTfQZaeJ7u41O0Wcwwwr+6lXBVWXJzu79+3PApfEamHyoxE7G2XfEzEsUikKspY9yG3J/+sVjSRGactNt/0jOWxgK55/r+taWs6qt1q160Uu+xnkaFSw3MYVZdvPc4RSD7n1rJxTmmj0Iq0bA7SXWmRxrGigGSZzksQoiXAz+GQOnzVb12K8AtF2RtbwRJpgUpt2sqq2HPALb3bDdtmO1Vp7+ZtLllQrHJNHAW2cYRS8eAOmP9Xn1wKU3bXPh63sGk/f297LIxaQ52PEGK+pG6Pr2P1qbO6ZStZlFkm0q5lW8hb7UqIwVh90deff7v+TVmzSaOzN44Mi2iC4jiTp80gUk+gwCDn1FS3d+mp30FxHGmya2jjuooxt+VRmXn1woIPYkegq7d/Y7LRbWOxbzjqEUtsCxwCftDZbkcAYUjud3+ycqc3ZJrUcYq7sytq0IsYtNSwMdyksSuuMssm47Ahz/ENgyB0JrHEFw0+ZopN0UgDjbgg5LdPwNaF/HNZ6ZYxyIVkt5JGWXf0YNkxgegPzBh13Vo+HbVIvECNeFGE1u0r2oCtklS+0Z4UdCp65Kj1oUuWF35icby0Ktrq8tla2BndpxdtITvYfKgfYuD9QxOfauvsLlNRmjMSqwjkCGOTgsJBuQY7ZHQ5/iHpXm007m4XYRKsB2QKRkbQxIUe2SfzrqI9Rj8PjejSF08yOzOdy5ikjcJIO6/M6Z64P4iql0lbdmTpRlrsdLqlyskS26rm3MCiIt99VznB9SGDdu5psMLf2Tb31uoE1pcYMgU5YMFKk/Qgj8aqDVLabUb64hVzZDUf3MknDxoUMhV1/vKflP06Ve0zy9UsZWt2UoLOPbmX5Q5dFySe3X3GazTVkYyhKLdyW4t11CTUoljSFHs5DHluVDAuoB7EMrAD0OKlubNNOTTbqe0jdC8kkEi5UMzFlKg+oKq3sPrVe11GO22i5iMjEANhuq8Y/LJ496uNqiah4bt7KSZc2jzFvNfjgqeO/IwMeucdTWd6kJK223yNE1JO2/6mXfaSlg/+hhGiZgIflALAgcD6E4PuDTn0uQsux02TXCRwkk8q4yrHjpwasy3E9zY6fFGgW4KT7puvyvIQWwTwegH1P1pmp6s8LxukYZIblLmNSNgA2qGXA4H3QePetPaVJuzZHLBakdjbSQXMj+YVUW7udhwWKq2MHscg1Wukj85yF2sAMn+85zuIH0H5mlOsRJY3KCeKNvImO5WB4Ygn9eB/vVUm1bT7jY8F0H8mIg5yzbFPLYHopGfpgdKaTUrsWrhZGqzi6ikuzsDRxlJF75I2q30OefoPUVFO0cmkRNGqCe2m8qRd3JVsEEj6lvzqomuKyzwqjq2nqYpgIuZAzYxg9evB+nfFY2l+JWe5R0iQRwRqZ/NYAFVBwf97IUD1OBQ+66DjTb0aNiadvJjBYlYmAAI4AY8/qQa0tOXYC+F8yNGIV+F2nKMSeowCW+gNcPZeJpopYJbhoiqSgmERAggcnduzxnAx9fxgjW+1WznkllnbY27zHY7cYIIz05YqPqw9auSvvsONJr1O61C8t/suCyxW1jueFmbBlgJVSwHfDg5/wB761lfarNL27tJJTIscElwkkY+U/IHTJPqSo/HFZE+620CKJJLdrywklQBCWfypFzJuXGCAQ3sAwPpWYqXkwtc9Lq3+zIFGS8akgAjr/D1/wBn2qY35XZmvsY8ybNW48VMYv8AR7IjaN26RiCwPsB7Hn6+lTXesXmpWbyzXFrbzTXIigULs3rjYSCc8KQnXoDml8JaXPruv3dukqSq9tcQxyyKSHIQAAA89MDHYGsme0SCyY3jxl4bkxSoCWdS6ZJA+7hSp579KHUTny9RqjGMb2JYo5tbu7m1nlkgulYNGkrnb8oIZSM9c4OfZq1bzwyqeC1vInmWeIhrhCoXCkK2x8dSOWGcYzjHJxyLCScSysQxQAuenUha6LQ9Rlla8bU3lnsruF/tAJzmZ4nRWPf+E9PQcHpTqRkrOL2NIuOzRF4Yu4hKsV7biS2YiGZsgFY2OWwT0bAJHvitHXYbPR7izaOEPYPdTzKfKykqYBiAHoQq5z0Jb0rGhmS41Paryi0vL5GVtgRup2noRwSAe3FWtd1gy6fbWMqGSCCVkjfdyqo2CAD375yR87dc1Lg3VuhKXu6kNki3kKWVxFKs7XW7Eak54ZOR225HOe/epZtNiu9OtUE0n2uKykk8tY85RZ3C89yQTgDj3PSp9QvWuNcs7fS2WR7S3ULg/wCtnBZgXz945KjJ64zVb+3J49FVTE7BIXtopidxUF92M9l44Hc7jnrRaTs1oGiTK0azLDABsSOeGUuCc7VBB6ewVWHfrUGn2E0tzcRR7PMRGiwzY3M3ygD3POPfHrWhcXFnDZRznbcPkxHYxTEqx435xjbhunU4A6cClI01qZTdR7PMISR0PJwCAw57kBvwzWkW7OxLS6lm/iMEFjKoMYjha3nKKQC6sdpYf7Q29eu01cVbSC2s1uGYMttII/Lcgud2Qv1JVfr5map2Gqz3aR2ssYlhDo028bgFRTyBxzjd3PU4xzS6eyulxDd/vIILeW6iOcOHWMfd/wB47OOOg+hzaa0Za2VibxG6HRdBOAPNjllbBwAN+MY7dD/niq2n2dxeXUVnalnvbnMcO+RUUbCW+Yntt2tk+gH0vam6tq9pZXj7v7PjSOZgoChjtLKByCFbr64PrVG3uBp2qQyXUPmSixfnj55HV9sh9vmBOeccYoXw2+f6h1uUPsMyrdyyKYpLF082JlIIJbH6HHHv7GpnvvtdnJb30Z81jLOkxO3DMgxx6Hb+ORThqbXDSlQsD3ESwuqHasrbsh27Ag4P159a3tW0OTVby+SGMxjRYYLa7iU+ZtThAV4wQr7h+I96qc+V+8JRvsXtTt/KfVdJuIYoZbe5EziNfm+zNFHht3cH5foefrgWU8ukWNqZ98I1CKRA+3jYrAhhnr8xZce1SX93cXGr6hFc3DTLa20sc9wyhpJgqhcE9zuwik9AQO1VL29bW721by3meWZ1EAY4VWbIRfTAI9qiEJJWew5NOR1WqakL2azexhECXNvvhaVCW2s5AdgOcMwYDj7qjFYE+p3VtfLGZkELtzJ5W1QSuVznPYqfw9qamtLbSWt4saXUllG0Gxl2bo4yPKc44AG4A4OTtzkVJbsupajeaffyhY74faHmcf6txH5hIxwDyyjtg4oXNBeQnCEmareY9vpMOp3VyklxZyTzLEBkwKwkjXOe6lzwR2HUGsSHTbnV9Zhjuo1zfM/lRoxwdhIJA7AkY/A1oeJ7mztZLRFiuY7kIBIrttIRcqF44Vd/mEYz8pUc4qje2j3d6ZtCnb7K7/Z7dy5V58bmyB/Cx2biowASAOoohe19rhJJSt2EE1vDfXEthA7W98GgiiVfvhcK8RwONy7WDDocZzzWQkr6ZcqBgzQSMJAcHkZUj0I6/nWloshhun8hz5Ng0txKwwCYkwwG7/aZVGB1z36VBeaewa9d4RCIYIZWBUqVdwo247ZJYke1bKydmJ3auiOLWJ7SS4eIR7ru18nfzlAcYYHP3htxk9qtfZYJg1+xRUeQC4hbA2CQMpK+6uCcdcFSO9TeHrFmGpoBG1zb6fI0Cn728oSQB6hQ2fYn8aaQkyajbszsogLIgGf3gdABjPrkVPNHmsgs7XEj0gNJZLDcIzz3b27SFcorrsx9Qdx+uB60/wC0xT3Yj84QwpbbUjCFV3N8zp9QzNgkdVA9DVR2uYYreZHkCROGVgThJAev1+UflUtlZPcwvOhXfATI2SBu4Ynknttzj3qntdsPIka7+x6xNLdrHMrwsjbMositHtz9D1q4HvbfT2knkdbmWISxS+WMxpGXiKZ7Z+XGPfPGag0iw/tqSF7uRkhtXghfLAZU7ycE9OF9+TWro00dzcTWVyzRxq8kkztIB5Lo5dSAeGA2AEd97YGazqNRXpuON2zIsNbl0K7sLm1QF7YvIQzfMXLgnt8pygx17+tW/EFtKt7PLGsbrqEvmeWhAykmHQ+3zbgD7elU9QtRdxR3yMqRzwLI65yRMciRf++kZvow9al0V44rQ31858rTrqJdo5aVXByg+gXI9Mn1FN2+JLUevwss3uhpYJcQMgimYQxfvHG3dhAznnPDs2ew28ZwcZd5JJp7ahp8m4v9oUFidpUxlwRj33H6Yqzq99eatNHeat5jbEC3J2gFAXJDY45IcEcc/SrccI0aSS0mjFxPqcFzGzEFiykjyGA9Sybh67hQm0lfULJt2K1zCYtG0uQYVlt2lhkB+bImYtx6A7efrVN3k1T7U4TJUB1UHoWYbsDqSSc0l3ez3UcUxHkjT4Y7eFAOABuyeepLbifcmtbw5Pa6ff6mbuNjBFZi4jVcHZIrIU4P3h87AjvVP3Yt9Sd5WK7yeVqt+VjAudpmjcYzEDHlxyQMhWJHuo9a0LORpvC16RbxCwcm3toS/wA6yKpfzd2ecdxjknjGAKzbWGCNklmbZssN9wd+7ezkhAAPYoD+uKqapf8A2i4KqIzHGJcFBgEyOzk45xy2Mf7I5NQ4c2iKUlEsaRo099cw28s8Nvbz+TN5kg3KdzbV/HJYH/dOelF/OdWincRiKSzJkmz1cFto+m0bF6d81esfEVtFp1hp8hn8kxTw3RwMHzT8reuELMcDrxXPpuhkkhkkVVc7JXX5wcNnIPpkDp2qoqTk29CZcq2Ne1sZZ9Ja6BMixrFvAO0+WBIrLwONoUnd79+5d20NgbaS0nuvImihdJsbSVLfMGHsyn1yU7jBrOtNSltEljgKhbuAwTBhkYORn6gGliuRbPcwuftAHyQkcruDjBA9MA4+tPkle9w5lYaEuLq7lnkzMQWkmfIxtzgsfbJrc1uHyLKB5IZUubextmkJi+VTIzkLkdPlIPPfI4rDe4e0F5AjKwnUIxxn7pyBn09fpWr4o11Lx3tbZESCMp8yuSAFX7gyOgYsc9csck9aU4tzXb/hhxaUWZNmrQxtdtFHPGrGAq5/jdGwce2CR7gVu6jqNxp2o/aNMDrBLb2810GbiZ9uJAe4G93Ur2PNY6yNZB7G+QxhLlZJGHLKVVhx2PDZB+nanRak8Vk4TEkfn5kikw29W55PXOV6juabjzSvYOayshzQL/ZUNzAzAP5kd0Nx+dgxZc564BjP1Prmo7QvBeW13gi2ju0bzMfKCGUkfqM/UCp579U85FxNamV2WJiOfMAJOR3+7+KmtRLqwk8M2ttYzGK/Ozd5nR5BIxcBemD5iDJ6iLp6S3JLYas9TMviHsA8BQxy3csEDbArSoH3Zb35jA9uKqst3p0txasjo7ArLHjJGMjPHQjnn0z2NQzyoYYUhyu3LMv91jjv9APxq3pmrfYZLyeZfPubiIoHkO775w5Oep2lvxq7NRukTdXHGaXWtUspdTnWSW42RtuUjCKAqZ9iAPwGauaYN7W9tNOkM8eoyBQBlcsqrkKOMZXk9cYxWb9qjjnIhQykKiRu55ZgRz7AjjHpit7WtMgs7vU75ZSbeKdUtyGAb7STzkegCs/pgjHtE+iCPVmZqtnNotlAsTL5es2IklOc9JDuT2wyZ9wRVnxGjQM1upic6hFaXjurHdkxBdje4YsT7n2rOluI7rUjJI2LeNscng9iR9R/KrnifUzfX9jLIySstjF5jIgTJbcxxjgcMAPTp2otLmSY01Yk8MGWDWZLx9jT28LSxhnC7yELADn+6Oh4x1qvbtIZxqGm8yXPmqUOWKsR87Z9MHdz7jtmmWss+l3sF7dQoy3DBldsOmxuowO+3gg9uK6PS9Qsrnw/b/aJ4I76O7JnU/L5kbo0ayHjHVlH0B9BmKjcXzJXvoVBX0bKeuT6cpm021SaI2l7BE+G3pIFRkkwfTd0HoBzxy3w0ZLbTtRRYdrzQCQK4I8xATvAPfKZ47gms6W8ijsNPigkaVneS6m343B2OFBOT82EB/GpbXUJdMsggu5HxFBdCMtlVcnJUfVdoPueemQvZtw5UDl71yGGKNLS7ggIeGaBfnLd925SCOM/IAR25FWdLKTanGf3k4nsleQRn5t4UBlIH+43HcH3rN1rUVvby5+zY+zNcu8WE2/IeFG3sAAOPc1a0jUbWy1CC5iLREyq0kQHy45+X/d3bSec4JHatXCXJ5shyXN5CXksIH2FnETz6i0lxM/JjThRn6Zcn8OlVYrDzbB5EMhxOTkjCeWuF3c9SWdRxyOeOadfXXMhaGLZfQRtwclWViN+fU7W49Gp7ztYRSWt7BIskkiysrMCrAIdoGOMFjuJHXAqkmloGm7Ld4DeWunQQLsa4SH7RJJ0LIioox1KjcOfVyO1WpYVt7q01QQuIlbzoUU5Ij8sFIySedjKy+oAz3FUdR1SKfUBHZofs1vZG0TeoJfAJaTGOCz5b1FV7a7jENrHOcli4Zt33VYBAMdsDJz9Kz5W0v63HzWZY1QvBpun6c0arJHaJcuSMMxkLPgkjP3WQgfX1NaHhsi+0bU7WVk+0QrviiOMzFVAVG9VBQcetc9c6lNe3MUt7slMKomAMZVQABkc4wKsaXOttLeX2FzbofJV+7u2B+S7z7YqpUnyW/q4Ka5rn//Z'

def draw_style(ui,im,d,txt,btn):
    c=ui.colors;mode=ui.light;name=ui.accent
    for i,label in enumerate(('Dark','Light')):
        x=7+i*115;chosen=bool(i)==mode
        dark=i==0;bg='#122e38' if dark else '#f9fdf9'
        d.rounded_rectangle((x,45,x+110,111),14,fill=bg,outline=c['accent'] if chosen else c['line'],width=3 if chosen else 1)
        d.rounded_rectangle((x+12,56,x+98,79),8,fill='#315962' if dark else '#d2e7de')
        d.ellipse((x+19,62,x+30,73),fill=ACCENTS[name][1 if dark else 0])
        d.rounded_rectangle((x+36,64,x+88,69),2,fill='#b4d5d0' if dark else '#496f6c')
        txt(x+55,94,label,14,'#effbf5' if dark else '#193e43')
        ui.buttons.append((x,44,x+111,113,('theme',bool(i))))
    txt(11,130,'Accent color',14,c['ink'],'lm')
    txt(228,130,name,13,c['accent'],'rm')
    for i,(key,values) in enumerate(ACCENTS.items()):
        x=28+i*46;fill=values[0 if mode else 1]
        d.ellipse((x-15,140,x+15,170),fill=fill)
        if name==key:d.line([(x-7,155),(x-2,160),(x+7,150)],'white' if mode else '#142542',3)
        ui.buttons.append((x-22,135,x+22,177,('accent',key)))
    d.rounded_rectangle((6,181,233,225),14,c['card'])
    txt(16,203,'Page transitions',15,c['ink'],'lm')
    on=ui.motion;x=211 if on else 192
    d.rounded_rectangle((180,191,223,215),12,c['primary'] if on else '#73859e')
    d.ellipse((x-9,194,x+9,212),'white')
    ui.buttons.append((5,179,235,227,'motion'))
    btn(7,230,226,36,'reset-style','Restore default style',None,c['accent'],13)

def changed_regions(diff,direction=None):
    """Cover all changed pixels once. Skip unchanged scan lines on sparse frames."""
    box=diff.getbbox()
    if not box:return []
    l,t,r,b=box
    if (b-t)*(r-l)<11000:return [box]
    horizontal=direction in ('left','right')
    start,end=(l,r) if horizontal else (t,b)
    step=30 if horizontal else 40
    pieces=[]
    for a in range(start,end,step):
        z=min(end,a+step)
        x,y,X,Y=(a,t,z,b) if horizontal else (l,a,r,z)
        local=diff.crop((x,y,X,Y)).getbbox()
        if local:
            i,j,k,m=local;pieces.append((x+i,y+j,x+k,y+m))
    if not direction and sum((X-x)*(Y-y) for x,y,X,Y in pieces)>.76*(r-l)*(b-t):return [box]
    if direction in ('left','up'):pieces.reverse()
    return pieces

class PocketSettings(PocketWifi):
    def pm_sessions(self):
        items=[]
        if self.zero.proc is not None and self.zero.proc.poll() is None:
            items.append(('CP0',self.zero.proc))
        for term in self.terms:
            if not term.closed and not term.reaped:items.append(('Terminal '+str(term.number),term))
        return items
    def pm_close(self,target):
        if target is None or not any(obj is target for _,obj in self.pm_sessions()):
            self.settings_error='Session already ended';return
        try:
            if target is self.zero.proc:
                self.zero.stop();self.task_dismiss('Zero')
            else:
                self.term_close(target.number)
                if not self.terms:self.task_dismiss('Terminal')
            self.settings_error='Session closed'
        except (OSError,sp.SubprocessError):self.settings_error='Could not close session'
    def pm_draw(self,d,txt,btn):
        meter=self.meter;meter.sample()
        card=self.colors['card'];blue=self.colors['accent'];mint=self.colors['good'];gray=self.colors['sub'];white=self.colors['ink']
        for i,label in enumerate(('Live','Apps','Processes')):
            btn(5+i*77,41,76,35,('pm-tab',i),label,self.colors['selected'] if self.pm_tab==i else card,white,13)
        if self.pm_tab==0:
            for i,(title,col) in enumerate((('CPU',blue),('RAM',mint))):
                y=82+i*76
                d.rounded_rectangle((6,y,233,y+70),12,fill=card)
                val=meter.history[-1][i]
                txt(16,y+16,title,14,col,'lm')
                if i and meter.used is not None:txt(119,y+16,f'{meter.used} / {meter.total} MiB',11,gray)
                txt(222,y+16,f'{val}%' if val is not None else '—',17,white,'rm')
                for v in (31,47,63):d.line((15,y+v,225,y+v),self.colors['line'])
                last=None
                for j,row in enumerate(meter.history):
                    x=225-round((len(meter.history)-1-j)*210/44)
                    if row[i] is None:last=None;continue
                    point=(x,y+63-round(row[i]*.32))
                    if last:d.line((last,point),col,2)
                    else:d.point(point,col)
                    last=point
            txt(10,251,'CPU temperature',14,gray,'lm')
            txt(230,251,f'{meter.temp:.1f} °C' if meter.temp is not None else 'Unavailable',16,blue,'rm')
        elif self.pm_tab==1:
            items=self.pm_sessions()
            txt(11,92,'PocketPi sessions',13,gray,'lm')
            if not items:
                txt(120,154,'No active sessions',17)
                txt(120,182,'CP0 and Terminal appear here',13,gray)
            for i,(name,obj) in enumerate(items[:4]):
                y=105+i*40
                d.rounded_rectangle((6,y,233,y+37),10,fill=card)
                txt(16,y+11,name,14,white,'lm')
                txt(16,y+26,'PID '+str(obj.pid),11,gray,'lm')
                btn(156,y,78,38,('pm-stop',name,obj),'Stop',self.colors['selected'],self.colors['danger'],13)
        else:
            rows=sorted(meter.rows,key=lambda r:(-(r[2] if self.pm_sort==2 else r[3] if r[3] is not None else -1),r[0]))
            pages=max(1,(len(rows)+4)//5);self.pm_index=max(0,min(self.pm_index,pages-1))
            txt(9,94,'Name / PID',12,gray,'lm')
            for x,k,t in [(116,2,'MiB'),(175,3,'CPU %')]:
                btn(x,79,59,30,('pm-sort',k),t+(' ↓' if self.pm_sort==k else ''),card if self.pm_sort==k else None,blue,11)
            for i,(ident,label,rss,cpu) in enumerate(rows[self.pm_index*5:self.pm_index*5+5]):
                y=122+i*23
                txt(9,y,label,12,white,'lm',74);txt(115,y,str(ident[0]),10,gray,'rm',31)
                txt(166,y,f'{rss:.1f}',12,mint,'rm',49)
                txt(228,y,f'{cpu:.1f}' if cpu is not None else '—',12,blue,'rm',53)
            btn(6,230,58,36,'pm-prev','‹',card,blue,22)
            btn(176,230,58,36,'pm-next','›',card,blue,22)
            txt(120,248,f'{self.pm_index+1} / {pages}',13,gray)

    settings_pages=('Settings','SetConnections','SetBluetooth','BtDevice','SetDisplay','Appearance','SetDate','SetZones','SetCare','SetProcesses','SetApps','AppInfo','SetAbout','SetSystem','SetConfirm','SetSound')
    def __init__(self,*args):
        super().__init__(*args)
        self.system_monitor=SystemMonitor()
        self.system_tab=0
        self.system_return='SetAbout'
        self.meter=ProcessMeter();self.pm_tab=0;self.pm_index=0;self.pm_sort=2
        self.settings_file=self.home/'.pocket-settings.json'
        self.prefs={'brightness':100,'timeout':0,'lock_wake':False,'pinned':[],'hidden':[],'muted':[],
                    'audio_volume':15,'audio_mute':False,'audio_startup':False,'audio_alerts':False,'audio_keys':False,'video_spi_mhz':8,'saver46':False,'auto_apps48':False}
        self.app_choice='Settings'
        self.settings_error=''
        self.settings_load_ok=True
        try:
            if self.settings_file.stat().st_size>8192:raise ValueError('Settings too large')
            v=json.loads(self.settings_file.read_text())
            if not isinstance(v,dict):raise ValueError('Invalid settings')
            if type(v.get('audio_volume')) is int and 0<=v['audio_volume']<=100:self.prefs['audio_volume']=v['audio_volume']
            if type(v.get('video_spi_mhz')) is int and v['video_spi_mhz'] in (4,8):self.prefs['video_spi_mhz']=v['video_spi_mhz']
            for field in ('light','motion','audio_mute','audio_startup','audio_alerts','audio_keys','saver46','auto_apps48'):
                if type(v.get(field)) is bool:self.prefs[field]=v[field]
            if isinstance(v.get('accent'),str) and v['accent'] in ACCENTS:self.prefs['accent']=v['accent']
            for field in ('pinned','hidden','muted'):
                if isinstance(v.get(field),list):
                    self.prefs[field]=[k for k in self.apps if k in v[field] and not (field=='hidden' and k=='Settings')]
            self.prefs['pinned']=[k for k in self.prefs['pinned'] if k not in self.prefs['hidden']]
            if type(v.get('brightness')) is int and v['brightness'] in SET_BRIGHTNESS:self.prefs['brightness']=v['brightness']
            if type(v.get('timeout')) is int and v['timeout'] in SET_TIMEOUTS:self.prefs['timeout']=v['timeout']
            if type(v.get('lock_wake')) is bool:self.prefs['lock_wake']=v['lock_wake']
        except FileNotFoundError:pass
        except (OSError,ValueError):self.settings_load_ok=False;self.settings_error='Settings file unreadable'
        self.light=self.prefs.get('light',True);self.accent=self.prefs.get('accent','Ocean')
        self.motion=self.prefs.get('motion',True);self.colors=palette(self.light,self.accent)
        self.settings_pending=False
        self.bt_info={};self.bt_choice={};self.bt_prompt=None;self.bt_offset=0;self.bt_busy=''
        self.settings_offset=0
        self.settings_confirm=None
        self.settings_confirm_text=''
        self.settings_return='Settings'
        self.screen_blank=False
        self.last_touch=time.monotonic()
    def change_style(self,k):
        light,accent,motion=self.light,self.accent,self.motion
        if k=='motion':motion=not motion
        elif k=='reset-style':light,accent,motion=True,'Ocean',True
        elif isinstance(k,tuple) and k[0]=='theme':light=k[1]
        elif isinstance(k,tuple) and k[0]=='accent' and k[1] in ACCENTS:accent=k[1]
        else:return
        old=self.prefs.copy()
        self.prefs.update(light=light,accent=accent,motion=motion)
        if not self.settings_save():self.prefs=old;return
        self.light,self.accent,self.motion=light,accent,motion
        self.colors=palette(light,accent)
        self.task_images.clear();self.task_stamps.clear();keycap3.cache_clear()
    def settings_save(self):
        if not self.settings_load_ok:self.settings_error='Settings not saved';return False
        temp=None
        try:
            with tempfile.NamedTemporaryFile('w',dir=self.home,delete=False) as f:
                temp=f.name;json.dump(self.prefs,f);f.flush();os.fsync(f.fileno())
            os.replace(temp,self.settings_file);self.settings_error='';return True
        except OSError:
            self.settings_error='Could not save settings'
            if temp:
                try:os.unlink(temp)
                except OSError:pass
            return False
    def display_idle(self):
        now=time.monotonic()
        if self.alarm or self.cal_notice:
            self.last_touch=now
            if self.screen_blank:self.screen_blank=False;return True
        t=self.prefs['timeout']
        # Do not blank while the user is waiting for a confirmed shutdown.
        if t and not self.screen_blank and now-self.last_touch>=t and self.page not in ('Confirm','SetConfirm') and not self.bt_busy:
            self.screen_blank=True
            return True
        return False
    def touch_activity(self):
        self.last_touch=time.monotonic()
        if self.screen_blank:
            self.screen_blank=False
            if self.prefs['lock_wake'] and not (self.alarm or self.cal_notice):
                # Do not disrupt guest sessions or file operations.
                if self.page not in ('FileCopy',):self.page='Lock'
            return True
        return False
    def display_frame(self,im):
        if self.screen_blank:return Image.new('RGB',im.size,'black')
        level=self.prefs['brightness']
        if level==100:return im
        return im.point(brightness_table(level))
    def bt_answer(self,ok):
        req=self.bt_prompt;self.bt_prompt=None
        if req and not req['display']:
            try:self.control.send(json.dumps({'accept' if ok else 'reject':req['bt_prompt']}).encode())
            except OSError:self.settings_error='Pairing response failed'
    def settings_request(self,op,**fields):
        if self.wait:self.settings_error='Another request is running';return
        try:
            packet=json.dumps(dict(settings=op,**fields)).encode()
            self.control.send(packet)
            self.wait=self.settings_pending=True;self.settings_error='Working…'
            self.bt_busy=op if op in BT_OPS else ''
            if op=='bt-scan':self.settings_error='Scanning for 30 seconds…'
            if op=='bt-pair':self.settings_error='Pairing…'
        except (AttributeError,OSError):self.settings_error='Service unavailable'
    def settings_result(self,r):
        self.settings_pending=False
        self.settings_error=r.get('error') or r.get('message') or ''
        self.bt_busy='';self.bt_prompt=None
        if 'bluetooth' in r:
            self.bt_info=r
            if 'devices' in r:
                self.bt_offset=min(self.bt_offset,max(0,(len(r['devices'])-1)//3))
                if self.page=='BtDevice':
                    self.bt_choice=next((v for v in r['devices'] if v['mac']==self.bt_choice.get('mac')),{})
                    if not self.bt_choice:self.page='SetBluetooth'
            else:self.bt_offset=0
        if 'zone' in r:
            os.environ.pop("TZ",None)
            time.tzset()
            self.cal_checked=0
    def poll(self):
        was=self.settings_pending
        super().poll()
        if was and not self.wait and self.settings_pending:
            self.settings_pending=False;self.settings_error='Service unavailable';self.bt_busy='';self.bt_prompt=None
    def openapp(self,k):
        if k=='Settings':
            self.recent=([k]+[v for v in self.recent if v!=k])[:4]
            self.page=k;self.settings_offset=0
        else:super().openapp(k)
    alert_sources={'Clock':('timer',),'Calendar':('calendar',),'Files':('copy','failed','unzip','zipfail'),'Wi-Fi':('online','offline')}
    def drawer_apps(self):
        return sorted((k for k in self.apps if k not in self.prefs['hidden']),key=lambda k:k not in self.prefs['pinned'])
    def manage_app(self,field):
        app=self.app_choice
        if field=='launch':
            self.openapp(app);return
        if field not in ('hidden','pinned','muted'):return
        if field=='hidden' and app=='Settings':return
        if field=='muted' and app not in self.alert_sources:return
        previous=self.prefs.copy()
        current=self.prefs[field]
        if app in current:self.prefs[field]=[k for k in current if k!=app]
        else:
            self.prefs[field]=current+[app]
            other={'hidden':'pinned','pinned':'hidden'}.get(field)
            if other:self.prefs[other]=[k for k in self.prefs[other] if k!=app]
        if not self.settings_save():self.prefs=previous
    def settings_back(self):
        p=self.page
        self.settings_confirm=None
        if p=='BtDevice':
            self.page='SetBluetooth';self.settings_error='';return
        if p=='AppInfo':
            self.page='SetApps';self.settings_offset=self.apps.index(self.app_choice)//5;return
        self.page={'Settings':'Home','Appearance':'SetDisplay','SetBluetooth':'SetConnections','SetProcesses':'SetCare','SetZones':'SetDate','SetSystem':self.system_return,'SetConfirm':self.settings_return}.get(p,'Settings')
        self.settings_offset=0
    def settings_confirm_action(self,action,message,**kw):
        self.settings_confirm=(action,kw)
        self.settings_confirm_text=message;self.settings_return=self.page;self.page='SetConfirm'
    def gesture(self,a,b):
        self.tick()
        if self.alarm or self.cal_notice or self.page not in self.settings_pages:return super().gesture(a,b)
        p=self.page;dx,dy=b[0]-a[0],b[1]-a[1]
        if max(abs(dx),abs(dy))>=23:
            if p=='SetProcesses' and self.pm_tab==2 and abs(dy)>30:self.pm_index+=1 if dy<0 else -1
            if p in ('SetApps','SetZones') and abs(dy)>30:
                n=len(self.apps) if p=='SetApps' else len(CITIES)
                self.settings_offset=max(0,min(max(0,(n-1)//5),self.settings_offset+(1 if dy<0 else -1)))
            return
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if k is None:return
        if p=='BtDevice' and self.bt_busy:
            if self.bt_prompt and k in ('accept','reject','Back'):self.bt_answer(k=='accept')
            return
        if k=='Back':self.settings_back();return
        if k in ('Home','Recent'):self.settings_confirm=None;self.page=k;return
        if k in self.settings_pages:
            if k=='SetProcesses':
                self.meter=ProcessMeter();self.pm_tab=0;self.pm_index=0;self.settings_error=''
            if k=='SetSystem':
                self.system_return=p;self.system_tab=0;self.system_monitor=SystemMonitor()
            self.page=k;self.settings_offset=0
            if k=='SetBluetooth':self.settings_request('bt-status')
            return
        if p=='Appearance':self.change_style(k);return
        if p=='SetProcesses':
            self.settings_error=''
            if k in ('pm-prev','pm-next'):self.pm_index+=1 if k=='pm-next' else -1
            elif isinstance(k,tuple):
                if k[0]=='pm-tab':self.pm_tab=k[1];self.pm_index=0
                elif k[0]=='pm-sort':self.pm_sort=k[1];self.pm_index=0
                elif k[0]=='pm-stop':self.settings_confirm_action('pm-stop','Stop '+k[1]+'?',target=k[2])
        elif p=='SetSystem':
            if isinstance(k,tuple) and k[0]=='system-tab':self.system_tab=k[1]
            return
        if p=='SetDisplay':
            if isinstance(k,tuple) and k[0]=='brightness':self.prefs['brightness']=k[1]
            elif k=='timeout':self.prefs['timeout']=SET_TIMEOUTS[(SET_TIMEOUTS.index(self.prefs['timeout'])+1)%len(SET_TIMEOUTS)]
            elif k=='lock':self.prefs['lock_wake']=not self.prefs['lock_wake']
            elif k=='reset-display':self.prefs.update(brightness=100,timeout=0,lock_wake=False)
            else:return
            self.settings_save();self.last_touch=time.monotonic()
        elif p=='SetBluetooth':
            if self.settings_pending:return
            if k=='refresh':self.settings_request('bt-status')
            elif k in ('bt-scan','bt-list'):self.bt_offset=0;self.settings_request(k)
            elif k in ('prev','next'):self.bt_offset=max(0,min((len(self.bt_info.get('devices',[]))-1)//3,self.bt_offset+(1 if k=='next' else -1)))
            elif isinstance(k,tuple) and k[0]=='device':
                self.bt_choice=k[1];self.page='BtDevice';self.settings_error=''
            elif k=='toggle':
                if self.bt_info.get('bluetooth')=='yes':self.settings_confirm_action('bt-off','Turn Bluetooth off?')
                else:self.settings_request('bt-on')
        elif p=='BtDevice':
            mac=self.bt_choice['mac']
            if k in ('bt-pair','bt-forget'):
                self.settings_confirm_action(k,('Pair with ' if k=='bt-pair' else 'Forget ')+mac+'?',mac=mac)
            elif k in ('bt-connect','bt-disconnect'):self.settings_request(k,mac=mac)
        elif p=='SetZones':
            if k in ('prev','next'):
                self.settings_offset=max(0,min((len(CITIES)-1)//5,self.settings_offset+(1 if k=='next' else -1)))
            elif isinstance(k,tuple) and k[0]=='zone':self.settings_confirm_action('zone','Change local time zone?',zone=k[1])
        elif p=='SetApps':
            if k in ('prev','next'):self.settings_offset=max(0,min((len(self.apps)-1)//5,self.settings_offset+(1 if k=='next' else -1)))
            elif isinstance(k,tuple) and k[0]=='app':
                self.app_choice=k[1];self.page='AppInfo'
        elif p=='AppInfo':self.manage_app(k)
        elif p=='SetConfirm':
            if k=='cancel':self.settings_back()
            elif k=='confirm' and self.settings_confirm:
                op,kw=self.settings_confirm;self.settings_back()
                if op=='exit':self.note_flush();self.exit=True
                elif op=='pm-stop':self.pm_close(kw['target'])
                else:self.settings_request(op,**kw)
        elif k=='exit':self.settings_confirm_action('exit','Exit PocketPi to console?')
        elif k in self.apps:self.openapp(k)
    def draw(self):
        self.tick()
        if self.alarm or self.cal_notice or self.page not in self.settings_pages:return super().draw()
        self.buttons=[]
        im=backdrop(self.light,self.accent).copy()
        d=NatureDraw(im,self.colors)
        white=self.colors['ink'];gray=self.colors['sub'];blue=self.colors['accent'];card=self.colors['card'];active=self.colors['selected'];mint=self.colors['good']
        def txt(x,y,s,z=14,c=white,a='mm',width=225):
            s=str(s)
            while z>10 and d.textlength(s,font=font(z))>width:z-=1
            if d.textlength(s,font=font(z))>width:
                while s and d.textlength(s+'…',font=font(z))>width:s=s[:-1]
                s+='…'
            d.text((x,y),s,font=font(z),fill=c,anchor=a)
        def btn(x,y,w,h,k,label,col=card,c=white,z=14):
            self.buttons.append((x,y,x+w,y+h,k))
            if col:d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),min(10,h//2),col)
            txt(x+w//2,y+h//2,label,z,c,width=w-6)
        def row(y,k,title,subtitle='',color=blue):
            if isinstance(k,str) and k in ('SetConnections','SetDisplay','SetDate','SetCare','SetApps','SetAbout','SetProcesses','Profiles','Updates','Security','Storage','SetSystem','Wi-Fi','SetBluetooth','Terminal','SetZones'):
                d.rounded_rectangle((6,y,233,y+35),12,card)
                pic=badge3(k);im.paste(pic,(12,y+4),pic)
                txt(48,y+10,title,14,white,'lm',159)
                txt(48,y+25,subtitle,11,gray,'lm',162)
            else:
                d.rounded_rectangle((6,y,233,y+35),12,card)
                d.rounded_rectangle((11,y+7,16,y+28),2,color)
                txt(25,y+10,title,14,white,'lm',190)
                txt(25,y+25,subtitle,11,gray,'lm',190)
            txt(224,y+17,'›',17,blue,'rm')
            self.buttons.append((6,y,234,y+36,k))
        def pager(n):
            btn(5,245,60,29,'prev','‹',None,blue,21)
            txt(120,260,f'{self.settings_offset+1} / {max(1,(n+4)//5)}',12,gray)
            btn(175,245,60,29,'next','›',None,blue,21)
        p=self.page
        titles={'Settings':'Settings','SetConnections':'Connections','SetBluetooth':'Bluetooth','BtDevice':'Device details','SetDisplay':'Display','Appearance':'Appearance','SetDate':'Date and time','SetZones':'Time zone','SetCare':'Device care','SetProcesses':'Process manager','SetApps':'Applications','AppInfo':'App info','SetAbout':'About PocketPi','SetSystem':'System information','SetConfirm':'Confirm','SetSound':'Sound'}
        txt(10,21,titles[p],24,white,'lm')
        if p=='Settings':
            d.ellipse((196,3,231,38),fill=card)
            d.ellipse((206,12,218,24),outline=blue,width=2);d.line((216,22,222,28),blue,2)
            self.buttons.append((190,0,236,41,'SetSearch'))
            for i,(k,t,sub,c) in enumerate([('SetConnections','Connections','Wi-Fi, Bluetooth',blue),('SetSound','Sound','Volume, mute and sound effects','#efc77d'),('SetDisplay','Display','Theme and brightness','#b8d6f6'),('SetDate','Date and time','Local time zone','#b9aff2'),('SetCare','Device care','Power, security and storage',mint),('SetApps','Applications','Drawer and notifications','#efc77d'),('SetAbout','About PocketPi','Device and software','#97d1d7')]):
                y=42+32*i
                d.rounded_rectangle((6,y,233,y+30),10,card)
                pic=badge3(k).resize((25,25),Image.Resampling.LANCZOS);im.paste(pic,(10,y+3),pic)
                txt(43,y+9,t,14,white,'lm',174);txt(43,y+22,sub,10,gray,'lm',174)
                txt(224,y+15,'›',17,blue,'rm')
                self.buttons.append((6,y,234,y+31,k))
        elif p=='SetSound':
            m=self.music
            txt(12,50,'Speaker · PocketPi I2S',13,gray,'lm')
            txt(12,75,'Media volume',15,white,'lm')
            txt(228,75,'Muted' if m.muted else f'{m.volume}%',14,blue,'rm')
            d.rounded_rectangle((20,95,220,101),3,self.colors['line'])
            pos=20+round(2*m.volume)
            if pos>20:d.rounded_rectangle((20,95,pos,101),3,blue)
            d.ellipse((pos-5,93,pos+5,103),white)
            self.buttons.append((6,82,234,113,'sound-volume'))
            btn(6,116,112,32,'sound-mute','Unmute' if m.muted else 'Mute',active if m.muted else card)
            btn(122,116,112,32,'sound-test','Test sound',card,blue)
            for i,(key,title) in enumerate((('audio_startup','Startup sound'),('audio_alerts','Notifications'),('audio_keys','Keyboard clicks'))):
                y=154+i*32
                btn(6,y,228,30,key,title+'   ·   '+('On' if self.prefs[key] else 'Off'),active if self.prefs[key] else card,white,13)
            txt(120,256,self.sound_msg or 'Tap Test sound to hear a tone',11,gray)
        elif p=='SetConnections':
            row(50,'Wi-Fi','Wi-Fi',wifi_address())
            row(94,'SetBluetooth','Bluetooth','Scan, pair and manage devices')
            row(138,'Terminal','Terminal','Advanced network controls')
        elif p=='SetBluetooth':
            state=self.bt_info.get('bluetooth','unavailable')
            on=state=='yes'
            btn(155,4,80,34,'toggle','On' if on else 'Off' if state=='no' else 'Enable',active if on else card)
            if on:
                btn(6,44,112,37,'bt-list','Saved & known',card,blue,13)
                btn(122,44,112,37,'bt-scan','Scanning…' if self.bt_busy=='bt-scan' else 'Scan',active)
                rows=self.bt_info.get('devices',[])
                if not rows:
                    txt(120,127,'Tap Scan to find devices',16)
                    txt(120,153,'Put your device in pairing mode',13,gray)
                for i,r in enumerate(rows[self.bt_offset*3:self.bt_offset*3+3]):
                    label='Connected' if r['connected'] else 'Paired' if r['paired'] else 'Known'
                    row(87+43*i,('device',r),r['name'],label+' · '+r['mac'],mint if r['connected'] else blue)
                if len(rows)>3:
                    btn(5,218,60,39,'prev','‹',card,blue,22);btn(175,218,60,39,'next','›',card,blue,22)
                    txt(120,237,f'{self.bt_offset+1} / {(len(rows)+2)//3}',13,gray)
                elif not rows:btn(54,210,132,42,'refresh','Refresh power',card,blue,13)
            else:
                txt(120,109,'Bluetooth is off' if state=='no' else 'Checking adapter…' if self.wait else 'Adapter unavailable',18)
                txt(120,141,self.bt_info.get('name') or 'Check Bluetooth service',13,gray)
                btn(8,186,224,47,'refresh','Refresh',card,blue)
        elif p=='BtDevice':
            r=self.bt_choice
            txt(120,62,r['name'],20);txt(120,88,r['mac'],14,gray)
            if self.bt_prompt:
                req=self.bt_prompt
                txt(120,120,'Enter on other device' if req['display'] else 'Do the codes match?' if req['code'] else 'Allow pairing?',16)
                txt(120,160,req['code'],29,mint)
                if not req['display']:
                    btn(6,203,112,46,'reject','Decline',card,self.colors['danger'])
                    btn(122,203,112,46,'accept','Confirm',active)
            else:
                txt(120,118,'Connected' if r['connected'] else 'Paired' if r['paired'] else 'Not paired',14,mint if r['connected'] else gray)
                if not self.bt_busy:
                    if r['paired'] or r['connected']:
                        btn(8,146,224,46,'bt-disconnect' if r['connected'] else 'bt-connect','Disconnect' if r['connected'] else 'Connect',active)
                    else:btn(8,146,224,46,'bt-pair','Pair',active)
                    if r['paired']:btn(8,200,224,46,'bt-forget','Forget device',card,self.colors['danger'])
        elif p=='Appearance':draw_style(self,im,d,txt,btn)
        elif p=='SetDisplay':
            level=self.prefs['brightness'];timeout=self.prefs['timeout']
            txt(12,50,'Software dimming',15,white,'lm')
            for i,v in enumerate(SET_BRIGHTNESS):btn(6+i*46,64,45,36,('brightness',v),str(v)+'%',active if v==level else card,white,11)
            txt(12,114,'LCD backlight stays powered',11,gray,'lm')
            row(130,'timeout','Screen timeout','Off' if not timeout else f'{timeout} seconds')
            row(170,'lock','Lock on wake','Enabled' if self.prefs['lock_wake'] else 'Disabled')
            row(210,'Appearance','Appearance',('Light' if self.light else 'Dark')+' · '+self.accent+' · Motion '+('on' if self.motion else 'off'))
            btn(153,2,80,36,'reset-display','Reset',None,blue,12)
        elif p=='SetDate':
            txt(12,63,datetime.now().strftime('%H:%M:%S'),36,white,'lm')
            txt(12,105,date.today().strftime('%A, %d %B %Y'),14,gray,'lm')
            row(132,'SetZones','Time zone',settings_zone())
            txt(12,193,'System clock is managed by Linux.',12,gray,'lm')
            btn(8,220,224,45,'Clock','Open clock',card,blue)
        elif p=='SetZones':
            candidates=list(CITIES.items())
            zone=settings_zone()
            for i,(city,z) in enumerate(candidates[self.settings_offset*5:self.settings_offset*5+5]):
                row(43+39*i,('zone',z),city,('Current · ' if z==zone else '')+z)
            pager(len(candidates))
        elif p=='SetCare':
            for i,(k,name,detail) in enumerate([('SetProcesses','Process manager','CPU, RAM and sessions'),('Profiles','Power mode','CPU speed and temperature'),('Updates','Update Center','Local updates and rollback'),('BackupRecovery','Backup & recovery','Local and USB archives'),('Security','Security','Screen PIN and app locks'),('Storage','Storage','Large files and cache'),('SetSystem','System information','Hardware and software')]):
                y=39+33*i
                d.rounded_rectangle((6,y,233,y+30),9,card)
                txt(15,y+9,name,14,white,'lm',200);txt(15,y+22,detail,10,gray,'lm',200)
                txt(224,y+15,'›',17,blue,'rm');self.buttons.append((6,y,234,y+31,k))
        elif p=='SetProcesses':self.pm_draw(d,txt,btn)
        elif p=='SetApps':
            for i,k in enumerate(self.apps[self.settings_offset*5:self.settings_offset*5+5]):
                y=43+39*i
                state='Hidden' if k in self.prefs['hidden'] else 'Pinned' if k in self.prefs['pinned'] else 'Visible'
                color=mint if state=='Pinned' else gray if state=='Hidden' else blue
                d.rounded_rectangle((6,y,233,y+35),10,card)
                pic=icon({'Stopwatch':'Clock','Wi-Fi':'Settings'}.get(k,k)).resize((26,26))
                im.paste(pic,(12,y+5),pic)
                txt(46,y+17,k,15,white,'lm',105)
                txt(207,y+17,state,12,color,'rm',53)
                txt(222,y+17,'›',18,gray)
                self.buttons.append((6,y,234,y+36,('app',k)))
            pager(len(self.apps))
        elif p=='AppInfo':
            k=self.app_choice
            pic=icon({'Stopwatch':'Clock','Wi-Fi':'Settings'}.get(k,k)).resize((43,43))
            im.paste(pic,(10,44),pic)
            txt(63,55,k,19,white,'lm',165)
            kind='CP0 launcher' if k=='Zero' else 'System shortcut' if k in ('Power','Lock','Stopwatch') else 'Built-in app'
            txt(63,77,kind,12,gray,'lm',165)
            btn(6,95,228,39,'launch','Open',active)
            def toggle(y,key,label,on):
                d.rounded_rectangle((6,y,233,y+37),11,card)
                txt(16,y+18,label,14,white,'lm',160)
                d.rounded_rectangle((185,y+9,222,y+28),10,blue if on else '#586679')
                x=212 if on else 195
                d.ellipse((x-7,y+11,x+7,y+25),fill=self.colors['reverse'] if on else white)
                self.buttons.append((6,y,234,y+38,key))
            toggle(139,'pinned','Pin to top of drawer',k in self.prefs['pinned'])
            if k!='Settings':toggle(181,'hidden','Hide in app drawer',k in self.prefs['hidden'])
            else:txt(120,200,'Settings stays visible',13,gray)
            if k in self.alert_sources:toggle(223,'muted','Notification cards',k not in self.prefs['muted'])
            else:txt(120,242,'No notification cards',13,gray)
        elif p=='SetAbout':
            model=settings_read('/sys/firmware/devicetree/base/model').strip('\0') or 'Unknown board'
            osname=next((l.split('=',1)[1].strip('"') for l in settings_read('/etc/os-release').splitlines() if l.startswith('PRETTY_NAME=')),'Linux')
            for i,(label,val) in enumerate([('Device',model),('Software','PocketPi 3.18 Alpha 1'),('Base system',osname),('Kernel',os.uname().release)]):
                y=45+i*34
                txt(10,y,label,11,gray,'lm');txt(10,y+15,val,13,white,'lm',220)
            btn(6,181,228,42,'SetSystem','System information',card,blue)
            btn(6,229,228,38,'exit','Exit launcher',card,'#e9bac0',14)
        elif p=='SetSystem':
            v=self.system_monitor.get()
            tabs=['Overview','Hardware','Software']
            for i,label in enumerate(tabs):
                btn(6+76*i,42,76,34,('system-tab',i),label,active if self.system_tab==i else card,white,12)
            def meter(y,label,value,percent,color):
                d.rounded_rectangle((6,y,233,y+43),9,card)
                txt(14,y+11,label,13,white,'lm',92)
                txt(225,y+11,value,12,gray,'rm',126)
                d.rounded_rectangle((14,y+26,225,y+33),3,self.colors['line'])
                if percent is not None:
                    length=max(0,min(211,round(211*percent/100)))
                    if length:d.rounded_rectangle((14,y+26,14+length,y+33),3,color)
            def info(y,label,value):
                txt(12,y,label,11,gray,'lm')
                txt(12,y+16,value,14,white,'lm',216)
                d.line((12,y+27,227,y+27),fill=self.colors['line'])
            if self.system_tab==0:
                cpu=v.get('cpu')
                a,t=v.get('avail'),v.get('total')
                used=t-a if a is not None and t else None
                storage=v.get('storage');temp=v.get('temp');up=v.get('uptime')
                meter(82,'CPU usage',f'{cpu}%' if cpu is not None else 'Measuring…',cpu,blue)
                meter(130,'RAM used',f'{used} / {t} MiB' if used is not None else 'Unavailable',100*used/t if used is not None else None,'#b9aff2')
                meter(178,'Storage used',f'{fm_size(storage.used)} / {fm_size(storage.total)}' if storage else 'Unavailable',100*storage.used/storage.total if storage and storage.total else None,mint)
                d.rounded_rectangle((6,226,233,263),9,card)
                txt(14,236,'CPU temperature',11,gray,'lm',110)
                txt(14,252,f'{temp:.1f} °C' if temp is not None else 'Unavailable',15,mint,'lm',110)
                txt(225,236,'Uptime',11,gray,'rm',100)
                txt(225,252,f'{up//86400}d {(up//3600)%24}h {(up//60)%60}m' if up is not None else 'Unavailable',13,white,'rm',100)
            elif self.system_tab==1:
                freq=v.get('freq');cores=v.get('cores');load=v.get('load')
                info(91,'Board',v.get('model','Unavailable'))
                info(128,'CPU',f"{cores or '?'} logical cores · {v.get('arch','?')}")
                info(165,'CPU frequency',f'{freq:.0f} MHz · {v.get("governor","")}' if freq is not None else 'Unavailable')
                info(202,'Display', '240 × 320 · SPI')
                info(239,'SPI1 nodes / touch calibration',f'{v.get("spi",0)}/2 · '+('Present' if (self.home/'phone_touch.json').is_file() else 'Not found'))
            else:
                info(91,'Base operating system',v.get('osname','Linux'))
                info(128,'Linux kernel',v.get('kernel','Unavailable'))
                info(165,'Time zone',settings_zone())
                info(202,'Wi-Fi interface',v.get('wifi','Unavailable'))
                info(239,'IPv4 address',v.get('ip','Unavailable'))
        elif p=='SetConfirm':
            txt(120,103,self.settings_confirm_text,18)
            if self.settings_confirm and self.settings_confirm[0]=='pm-stop':txt(120,138,'Unsaved work may be lost',13,self.colors['danger'])
            if self.settings_confirm and self.settings_confirm[0]=='zone':txt(120,136,'Affects clocks and reminders',12,gray)
            btn(8,184,108,48,'cancel','Cancel');btn(124,184,108,48,'confirm','Confirm',active)
        if self.settings_error and p!='SetConfirm':
            d.rectangle((0,265,239,277),self.colors['bg'])
            txt(120,278,self.settings_error,11,self.colors['hot'],a='mb',width=235)
        d.rectangle((0,278,239,319),self.colors['nav'])
        for i,k in enumerate(['Back','Home','Recent']):btn(i*80,278,80,42,k,'',None)
        d.line([(44,292),(36,299),(44,306)],gray,2);d.ellipse((112,291,128,307),outline=gray,width=2);d.rounded_rectangle((193,292,207,306),3,outline=gray,width=2)
        return im

class PocketShellUI(PocketSettings):
    """PocketPi's recent-task switcher, swipe lock and confirmed power controls."""
    private_tasks={'Gallery','Notes','Terminal','Wi-Fi','Zero','Files'}
    def __init__(self,*args):
        super().__init__(*args)
        self.task_order=[]
        self.task_views={}
        self.task_images={}
        self.task_stamps={}
        self.recent_cursor=0
        self.recent_return='Home'
        self.lock_return='Home'
        self.power_return='Home'
        self.power_action=None
        self.power_pending=False
        self.power_msg=''
    def task_app(self,p):
        if p in ('Gallery','Music','Video'):return p
        if p in self.tabs+('Cities',):return 'Clock'
        if p in self.calc_pages:return 'Calculator'
        if p in self.calendar_pages:return 'Calendar'
        if p in self.note_pages:return 'Notes'
        if p in self.fm_pages:return 'Files'
        if p in self.term_pages:return 'Terminal'
        if p in self.wifi_pages:return 'Wi-Fi'
        if p in self.settings_pages:return 'Settings'
        if p=='Zero':return 'Zero'
        return None
    def task_safe_page(self,p):
        return {'WifiInput':'Wi-Fi','WifiConfirm':'Wi-Fi','WifiHidden':'Wi-Fi',
                'SetConfirm':'Settings','FileCopy':'FileList'}.get(p,p)
    def task_capture(self,im):
        p=self.page
        app=self.task_app(p)
        if not app:return
        if app in self.task_order:self.task_order.remove(app)
        self.task_order.insert(0,app)
        self.task_views[app]=self.task_safe_page(p)
        if app in self.private_tasks or p in ('SetConfirm','SetSystem','SetBluetooth','BtDevice','SetProcesses'):
            self.task_images.pop(app,None)
            return
        now=time.monotonic()
        stamp=self.task_stamps.get(app)
        if stamp is None or stamp[0]!=p or now-stamp[1]>=.8:
            self.task_images[app]=im.resize((126,168),Image.Resampling.BILINEAR)
            self.task_stamps[app]=(p,now)
    def task_resume(self,app):
        if app not in self.task_views:return
        p=self.task_views[app]
        if app=='Wi-Fi':
            self.wifi_password='';self.wifi_confirm=None;self.wifi_reveal=False
        elif app=='Calendar':self.cal_delete=False
        elif app=='Calculator':self.clearhistory=False
        elif app=='Terminal':
            self.term_confirm=None
            if not self.terms:
                self.openapp('Terminal');return
        elif app=='Notes':self.note_confirm=False
        elif app=='Files':
            self.fmconfirm=False
            if self.fmjob:p='FileCopy'
        elif app=='Settings':self.settings_confirm=None
        self.page=p
        self.task_order.remove(app);self.task_order.insert(0,app)
    def task_dismiss(self,app):
        # A recent card is navigation history, not a separate Linux task.
        # Never kill a guest/shell, cancel a timer, or delete data by swiping.
        if app=='Notes' and not self.note_flush():return
        if app in self.task_order:self.task_order.remove(app)
        self.task_views.pop(app,None);self.task_images.pop(app,None);self.task_stamps.pop(app,None)
        self.recent=[k for k in self.recent if self.task_app(k)!=app]
        self.recent_cursor=min(self.recent_cursor,max(0,len(self.task_order)-1))
    def task_clear(self):
        for app in list(self.task_order):self.task_dismiss(app)
        self.recent_cursor=0
    def openapp(self,k):
        if k=='Lock':
            self.lock_return=self.task_safe_page(self.page) if self.task_app(self.page) else 'Home'
            self.page='Lock'
        elif k=='Power':
            self.power_return=self.page if self.page!='Lock' else 'Home'
            self.power_msg='';self.power_action=None;self.page='Power'
        elif k=='Recent':
            self.recent_return=self.task_safe_page(self.page) if self.task_app(self.page) else 'Home'
            self.recent_cursor=0;self.page='Recent'
        else:super().openapp(k)
    def touch_activity(self):
        old=self.page
        woke=super().touch_activity()
        if woke and self.page=='Lock' and old!='Lock':
            self.lock_return=self.task_safe_page(old)
            if old in self.wifi_pages:
                self.wifi_password='';self.wifi_confirm=None;self.wifi_reveal=False
        return woke
    def power_result(self,result):
        self.power_pending=False
        self.power_msg=result.get('error') or result.get('message') or 'Request accepted'
    def poll(self):
        pending=self.power_pending
        super().poll()
        if pending and not self.wait and self.power_pending:
            self.power_pending=False
            self.power_msg='Power service unavailable'
    def power_send(self):
        if self.power_action not in ('poweroff','reboot') or self.power_pending:return
        if self.wait:self.power_msg='Another system request is running';return
        if self.fmjob:self.power_msg='Wait for file copy to finish';return
        if not self.note_flush():self.power_msg='Notes could not be saved';return
        try:
            self.control.send(self.power_action.encode())
            self.wait=self.power_pending=True
            self.power_msg='Waiting for system…'
            self.page='Power'
            self.power_action=None
        except (AttributeError,OSError):self.power_msg='Power service unavailable'
    def gesture(self,a,b):
        self.tick()
        if self.alarm or self.cal_notice:return super().gesture(a,b)
        p=self.page;dx,dy=b[0]-a[0],b[1]-a[1]
        if p not in ('Recent','Lock','Power','Confirm'):
            super().gesture(a,b)
            if self.page=='Recent':
                self.recent_cursor=0
                self.recent_return=self.task_safe_page(p) if self.task_app(p) else 'Home'
            return
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        tap=max(abs(dx),abs(dy))<23
        if p=='Lock':
            if (dy<-42 and abs(dy)>abs(dx)) or (tap and k=='unlock'):
                self.page=self.lock_return
                self.lock_return='Home'
            return
        if p=='Recent':
            if abs(dx)>36 and abs(dx)>abs(dy):
                self.recent_cursor=max(0,min(len(self.task_order)-1,self.recent_cursor+(1 if dx<0 else -1)))
            elif dy<-40 and abs(dy)>abs(dx) and self.task_order and isinstance(k,tuple) and k[0]=='resume':
                self.task_dismiss(k[1])
            elif tap:
                if k=='Home':self.page='Home'
                elif k=='Back':
                    app=self.task_app(self.recent_return)
                    if app in self.task_order:self.task_resume(app)
                    else:self.page='Home'
                elif k=='prev':self.recent_cursor=max(0,self.recent_cursor-1)
                elif k=='next':self.recent_cursor=min(max(0,len(self.task_order)-1),self.recent_cursor+1)
                elif k=='clear':self.task_clear()
                elif isinstance(k,tuple) and k[0]=='resume':self.task_resume(k[1])
            return
        if not tap or self.power_pending:return
        if p=='Confirm':
            if k=='confirm-power':self.power_send()
            elif k in ('cancel-power','Back'):self.power_action=None;self.power_msg='';self.page='Power'
            return
        if k=='Back':self.page=self.power_return
        elif k=='Home':self.page='Home'
        elif k=='Recent':self.openapp('Recent')
        elif k=='Lock':
            self.lock_return='Home';self.page='Lock'
        elif k in ('reboot','poweroff'):
            self.power_action=k;self.power_msg='';self.page='Confirm'
    def draw(self):
        self.tick()
        p=self.page
        if self.alarm or self.cal_notice or p not in ('Recent','Lock','Power','Confirm'):
            im=super().draw()
            if not self.alarm and not self.cal_notice:self.task_capture(im)
            return im
        self.buttons=[]
        im=backdrop(self.light,self.accent).copy()
        d=NatureDraw(im,self.colors)
        white=self.colors['ink'];gray=self.colors['sub'];blue=self.colors['accent'];card=self.colors['card'];active=self.colors['selected'];mint=self.colors['good'];red=self.colors['danger']
        def txt(x,y,s,z=14,c=white,a='mm',w=226):
            s=str(s)
            while z>10 and d.textlength(s,font=font(z))>w:z-=1
            if d.textlength(s,font=font(z))>w:
                while s and d.textlength(s+'…',font=font(z))>w:s=s[:-1]
                s+='…'
            d.text((x,y),s,font=font(z),fill=c,anchor=a)
        def rect(x,y,r,b,c,rad=10):
            d.rounded_rectangle((x,y,r,b),rad,fill=c)
        def button(x,y,w,h,k,label,c=card,ink=white,z=14):
            if c:rect(x+1,y+1,x+w-2,y+h-2,c)
            if label:txt(x+w//2,y+h//2,label,z,ink,w=w-8)
            self.buttons.append((x,y,x+w,y+h,k))
        def nav(back_only=False):
            d.rectangle((0,278,239,319),self.colors['nav'])
            for i,k in enumerate(['Back','Home','Recent']):
                if not back_only or k=='Back':button(i*80,278,80,42,k,'',None)
            d.line([(44,292),(36,299),(44,306)],gray,2)
            if not back_only:
                d.ellipse((112,291,128,307),outline=gray,width=2)
                d.rounded_rectangle((193,292,207,306),3,outline=gray,width=2)
        def power_icon(x,y,action,color):
            d.ellipse((x-17,y-17,x+17,y+17),fill=color)
            if action=='reboot':
                d.arc((x-9,y-9,x+9,y+9),-60,250,fill=self.colors['bg'],width=3)
                d.polygon([(x+9,y-10),(x+10,y-1),(x+2,y-3)],fill=self.colors['bg'])
            elif action=='Lock':
                d.arc((x-6,y-11,x+6,y+3),180,360,fill=self.colors['bg'],width=3)
                d.rounded_rectangle((x-8,y-2,x+8,y+9),2,fill=self.colors['bg'])
            else:
                d.arc((x-9,y-8,x+9,y+10),-53,233,fill=self.colors['bg'],width=3)
                d.line((x,y-12,x,y+1),fill=self.colors['bg'],width=3)
        if p=='Recent':
            txt(10,20,'Recent apps',23,white,'lm')
            n=len(self.task_order)
            if n:
                self.recent_cursor=max(0,min(n-1,self.recent_cursor))
                i=self.recent_cursor;app=self.task_order[i]
                txt(229,20,f'{i+1}/{n}',12,gray,'rm',40)
                if i>0:
                    rect(4,54,29,224,self.colors['faint']);button(0,47,34,184,'prev','‹',None,blue,27)
                if i+1<n:
                    rect(210,54,235,224,self.colors['faint']);button(206,47,34,184,'next','›',None,blue,27)
                rect(35,38,204,231,card,14)
                pic=icon('Settings' if app=='Wi-Fi' else app).resize((23,23),Image.Resampling.LANCZOS)
                im.paste(pic,(43,43),pic)
                txt(73,55,{'Zero':'Cardputer Zero','Files':'My Files'}.get(app,app),14,white,'lm',124)
                thumb=self.task_images.get(app)
                if thumb:im.paste(thumb.resize((114,152),Image.Resampling.BILINEAR),(63,73))
                else:
                    rect(45,73,194,222,self.colors['bg'],9)
                    pic=icon('Settings' if app=='Wi-Fi' else app);im.paste(pic,(97,100),pic)
                    txt(120,170,'Preview hidden',12,gray)
                self.buttons.append((35,38,205,232,('resume',app)))
                button(47,239,146,34,'clear','Clear recents',self.colors['faint'],white,14)
            else:
                txt(120,138,'No recent apps',18,white)
                txt(120,167,'Open an app to get started',12,gray)
            nav()
        elif p=='Lock':
            txt(12,17,'PocketPi',12,white,'lm')
            online=settings_read('/sys/class/net/wlan0/operstate')=='up'
            txt(229,17,'Wi-Fi' if online else 'Offline',12,white,'rm')
            power_icon(120,49,'Lock',blue)
            txt(120,106,time.strftime('%H:%M'),55)
            txt(120,151,time.strftime('%a, %d %b'),17)
            if self.deadline is not None:
                remaining=max(0,math.ceil(self.deadline-time.monotonic()))
                h,rest=divmod(remaining,3600);m,s=divmod(rest,60)
                rect(31,180,208,215,self.colors['card'])
                txt(120,197,f'Timer  {h:02}:{m:02}:{s:02}',14,blue)
            d.line([(111,251),(120,242),(129,251)],white,2)
            txt(120,267,'Swipe up to unlock',15)
            self.buttons.append((20,235,220,285,'unlock'))
            d.rounded_rectangle((92,301,148,305),2,fill=white)
        elif p=='Power':
            txt(12,23,'Power menu',24,white,'lm')
            for i,(k,label,sub,color) in enumerate([('poweroff','Power off','Shut down PocketPi',red),('reboot','Restart','Reboot the device',mint),('Lock','Lock screen','Return to swipe lock',blue)]):
                y=47+67*i
                rect(7,y,232,y+59,card,13)
                power_icon(34,y+29,k,color)
                txt(62,y+19,label,17,white,'lm',158)
                txt(62,y+39,sub,12,gray,'lm',158)
                self.buttons.append((7,y,233,y+60,k))
            if self.power_msg:txt(120,261,self.power_msg,12,blue,w=225)
            nav()
        elif p=='Confirm':
            action=self.power_action
            power_icon(120,63,action,red if action=='poweroff' else mint)
            txt(120,111,'Power off?' if action=='poweroff' else 'Restart PocketPi?',23)
            txt(120,145,'Running sessions will end.',14,gray)
            txt(120,167,'Save your work first.',13,gray)
            button(9,204,108,48,'cancel-power','Cancel',card)
            button(123,204,108,48,'confirm-power','Power off' if action=='poweroff' else 'Restart',self.colors['selected'] if action=='poweroff' else active)
            if self.power_msg:txt(120,271,self.power_msg,12,red)
            nav(back_only=True)
        return im

class PocketQuickUI(PocketShellUI):
    def __init__(self,*args):
        super().__init__(*args)
        self.quick_info={}
        self.quick_pending=False
        self.quick_refresh_due=False
        self.quick_next=0.0
        self.quick_msg=''
        self.quick_confirm=None
        self.quick_return='Home'
        self.quick_detail=None
        self.init_alerts()
    alert_types={
        'ready':('PocketPi','Notifications ready'),
        'timer':('Clock','Timer finished'),
        'calendar':('Calendar','Reminder due'),
        'unzip':('My Files','ZIP extracted'),
        'zipfail':('My Files','Extraction failed'),
        'copy':('My Files','Copy completed'),
        'failed':('My Files','Copy failed'),
        'online':('Wi-Fi','Link connected'),
        'offline':('Wi-Fi','Link disconnected'),
        'space':('Storage','Under 1 GiB free')}
    def init_alerts(self):
        self.alert_file=self.home/'.pocket-alerts.json'
        self.alerts=[];self.alert_mode=None;self.alert_offset=0
        self.alert_error=False;self.alert_next=0;self.link_state=None;self.low_space=False
        try:
            with self.alert_file.open('rb') as f:rows=json.loads(f.read(16385))
            if not isinstance(rows,list):raise ValueError()
            for row in rows[:100]:
                if not isinstance(row,list) or len(row)!=3:continue
                key,stamp,active=row
                if isinstance(key,str) and key in self.alert_types and type(stamp)==int and 0<=stamp<4102444800 and type(active)==bool:
                    self.alerts.append(row)
        except FileNotFoundError:self.post_alert('ready')
        except (OSError,ValueError,RecursionError):self.alert_error=True
    def save_alerts(self):
        tmp=None
        try:
            with tempfile.NamedTemporaryFile('w',dir=self.home,delete=False) as f:
                tmp=f.name;json.dump(self.alerts,f)
            os.replace(tmp,self.alert_file);self.alert_error=False
        except OSError:
            self.alert_error=True
            if tmp:
                try:os.unlink(tmp)
                except OSError:pass
    def post_alert(self,key):
        if any(key in self.alert_sources.get(k,()) for k in self.prefs['muted']):return
        self.alerts.insert(0,[key,int(time.time()),True])
        del self.alerts[100:]
        self.save_alerts()
    def tick(self):
        alarm,cal,job=self.alarm,self.cal_notice,self.fmjob
        changed=super().tick()
        if not alarm and self.alarm:self.post_alert('timer')
        if cal is None and self.cal_notice:self.post_alert('calendar')
        if job and self.fmjob is None:
            if 'unpack' in job:self.post_alert('unzip' if self.fmmsg=='Extraction completed' else 'zipfail')
            else:self.post_alert('copy' if self.fmmsg=='Copy completed' else 'failed')
        now=time.monotonic()
        if now>=self.alert_next:
            self.alert_next=now+10
            try:link=Path('/sys/class/net/wlan0/carrier').read_text().strip()
            except OSError:link=''
            if link in ('0','1'):
                if self.link_state is not None and self.link_state!=link:
                    self.post_alert('online' if link=='1' else 'offline');changed=True
                self.link_state=link
            try:
                free=shutil.disk_usage('/').free
                if free<2**30 and not self.low_space:
                    self.low_space=True;self.post_alert('space');changed=True
                elif free>1.2*2**30:self.low_space=False
            except OSError:pass
        return changed
    def alert_rows(self):
        rows=[r for r in self.alerts if r[2]==(self.alert_mode=='active')]
        self.alert_offset=min(max(0,self.alert_offset),max(0,(len(rows)-1)//3*3))
        return rows
    def alert_input(self,k,tap,dx,dy):
        if not tap:
            if abs(dy)>max(35,abs(dx)):self.alert_offset+=3 if dy<0 else -3
            elif dx>45 and dx>abs(dy) and isinstance(k,tuple):k=('dismiss',k[1]);tap=True
            if not tap:return
        if k=='Back':self.alert_mode=None
        elif k in ('active','history'):self.alert_mode=k;self.alert_offset=0
        elif k=='older':self.alert_offset+=3
        elif k=='newer':self.alert_offset-=3
        elif k=='clear':
            for r in self.alerts:r[2]=False
            self.save_alerts()
        elif isinstance(k,tuple) and k[0]=='dismiss':
            k[1][2]=False;self.save_alerts()
    def draw_alerts(self,im,d,txt,btn):
        white=self.colors['ink'];blue=self.colors['accent'];gray=self.colors['sub'];card=self.colors['card']
        btn(5,4,39,39,'Back','‹',card,blue,24)
        txt(53,23,'Notifications',21,white,'lm',174)
        for i,(key,name) in enumerate([('active','Active'),('history','History')]):
            btn(6+115*i,48,113,35,key,name,self.colors['selected'] if self.alert_mode==key else card)
        rows=self.alert_rows();offset=self.alert_offset
        active=self.alert_mode=='active'
        if not rows:txt(120,173,'All caught up' if active else 'No dismissed alerts',16,gray)
        for i,row in enumerate(rows[offset:offset+3]):
            key,stamp,_=row;title,body=self.alert_types[key];y=88+i*55
            color={'failed':self.colors['danger'],'offline':self.colors['hot'],'space':self.colors['hot'],'copy':self.colors['good'],'online':self.colors['good']}.get(key,blue)
            d.rounded_rectangle((6,y,233,y+50),17,fill=card)
            app={'timer':'Clock','calendar':'Calendar','space':'Files','online':'Wi-Fi','offline':'Wi-Fi','ready':'Settings'}.get(key,'Files')
            pic=resized_tile36(app,time.strftime('%d',time.localtime(stamp)).lstrip('0') if app=='Calendar' else '',30)
            im.paste(pic,(14,y+10),pic)
            txt(52,y+15,title,12,color,'lm',80)
            when=time.localtime(stamp)
            stamptext=time.strftime('%H:%M' if when[:3]==time.localtime()[:3] else '%d %b',when)
            txt(189,y+15,stamptext,11,gray,'rm',51)
            txt(52,y+35,body,13,white,'lm',142)
            if active:
                txt(212,y+25,'×',22,gray)
                self.buttons.extend([(191,y,234,y+51,('dismiss',row)),(6,y,191,y+51,('card',row))])
        txt(120,262,'History not saved' if self.alert_error else (f'{offset+1}–{min(offset+3,len(rows))} of {len(rows)}' if rows else ''),12,gray)
        if offset:btn(6,276,52,40,'newer','‹',card,blue,23)
        if active and rows:btn(62,276,116,40,'clear','Clear all',card,blue)
        if offset+3<len(rows):btn(182,276,52,40,'older','›',card,blue,23)
        return im
    def quick_request(self,op):
        if self.wait:return False
        try:
            self.control.send(json.dumps({'quick':op}).encode())
            self.wait=self.quick_pending=True
            self.quick_refresh_due=False
            self.quick_msg='Reading controls…' if op=='status' else 'Changing connection…'
            return True
        except (AttributeError,OSError):
            self.quick_msg='Control service unavailable';self.quick_refresh_due=False
            self.quick_next=time.monotonic()+15
            return False
    def quick_result(self,r):
        self.quick_pending=False
        self.quick_info=r
        self.signals_due=0
        self.quick_msg=r.get('error','')
        self.quick_next=time.monotonic()+15
        if isinstance(r.get('bt_info'),dict):self.bt_info=r['bt_info']
        # The detailed network app refreshes its own profile list on entry.
        if r.get('radio')=='disabled':
            self.wifi_info.update(radio='disabled',connection='',active='',networks=[],details={})
    def poll(self):
        pending=self.quick_pending
        super().poll()
        if pending and not self.wait and self.quick_pending:
            self.quick_pending=False;self.quick_msg='Control service unavailable'
            self.quick_next=time.monotonic()+15
        if self.page=='Quick' and not self.wait and not self.quick_confirm:
            if self.quick_refresh_due or time.monotonic()>=self.quick_next:self.quick_request('status')
    def quick_open(self,p=None):
        self.alert_mode=None
        if p is not None and p!='Quick':
            self.quick_return=self.task_safe_page(p)
        self.quick_detail=None;self.quick_confirm=None
        self.page='Quick'
        self.quick_refresh_due=True
        if not self.wait:self.quick_request('status')
        else:self.quick_msg='Waiting for current request…'
    def quick_close(self):
        self.quick_confirm=None;self.quick_detail=None
        self.page=self.quick_return
        if self.page in self.wifi_pages and not self.wait:self.wifi_request('status')
    def quick_open_detail(self,k):
        if self.wait:
            self.quick_msg='Wait for current request';return
        self.quick_confirm=None
        self.quick_detail=k
        if k in ('Wi-Fi','Settings','Terminal'):self.openapp(k)
        elif k=='SetBluetooth':
            self.page=k;self.settings_request('bt-status')
        elif k=='SetSystem':
            self.page=k;self.system_tab=0;self.system_monitor=SystemMonitor()
        else:self.page=k
    def quick_toggle(self,k):
        if self.wait:self.quick_msg='Wait for current request';return
        if k=='wifi':
            state=self.quick_info.get('radio')
            if state=='enabled':self.quick_confirm='wifi-off'
            elif state=='disabled':self.quick_request('wifi-on')
            else:self.quick_request('status')
        else:
            state=self.quick_info.get('bluetooth')
            if state=='yes':self.quick_confirm='bt-off'
            elif state in ('no','unavailable'):self.quick_request('bt-on')
            else:self.quick_request('status')
    def quick_brightness(self,x):
        values=SET_BRIGHTNESS
        # Equal-sized stops, shared with Settings. Touch anywhere along bar.
        idx=max(0,min(len(values)-1,round((x-21)/(198/(len(values)-1)))))
        if self.prefs['brightness']!=values[idx]:
            self.prefs['brightness']=values[idx]
            self.settings_save()
            if self.settings_error:self.quick_msg=self.settings_error
        self.last_touch=time.monotonic()
    def gesture(self,a,b):
        self.tick()
        if self.alarm or self.cal_notice:return super().gesture(a,b)
        p=self.page;dx,dy=b[0]-a[0],b[1]-a[1]
        tap=max(abs(dx),abs(dy))<23
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if p=='Quick':
            if self.alert_mode:return self.alert_input(k,tap,dx,dy)
            if tap and k=='alerts' and not self.quick_confirm:
                self.alert_mode='active';self.alert_offset=0;return
            if self.quick_confirm:
                if tap:
                    if k=='quick-yes':
                        op=self.quick_confirm;self.quick_confirm=None
                        self.quick_request(op)
                    elif k in ('quick-no','Back'):self.quick_confirm=None
                return
            if k=='brightness' and (tap or abs(dx)>abs(dy)):
                self.quick_brightness(b[0]);return
            if dy<-42 and abs(dy)>abs(dx):self.quick_close();return
            if not tap:return
            if k=='Back':self.quick_close()
            elif k=='Home':self.quick_confirm=None;self.page='Home'
            elif k=='Recent':self.openapp('Recent')
            elif k in ('wifi','bt'):self.quick_toggle(k)
            elif k=='Power':self.openapp('Power')
            elif k=='Lock':
                self.lock_return=self.quick_return;self.page='Lock'
            elif k=='timeout':
                self.prefs['timeout']=SET_TIMEOUTS[(SET_TIMEOUTS.index(self.prefs['timeout'])+1)%len(SET_TIMEOUTS)]
                self.settings_save()
                if self.settings_error:self.quick_msg=self.settings_error
            elif k in ('Wi-Fi','SetBluetooth','Settings','Terminal','SetSystem'):self.quick_open_detail(k)
            return
        # Back from a quick-panel shortcut returns to the panel rather than Home.
        if self.quick_detail==p and tap and k=='Back':
            if self.fmjob or self.power_pending:return
            self.quick_open();return
        # Global top-edge gesture, except when entering credentials, confirming
        # destructive actions or copying files. Do not interfere with swipe lock.
        blocked=('Lock','Power','Confirm','SetConfirm','BtDevice','WifiInput','WifiConfirm','FileCopy')
        if p not in blocked and a[1]<=32 and dy>48 and dy>abs(dx)*1.3:
            if p in self.note_pages:
                if not self.note_flush():return
                self.note_confirm=False
            if p in self.wifi_pages:
                self.wifi_password='';self.wifi_reveal=False;self.wifi_confirm=None
            self.quick_open(p);return
        super().gesture(a,b)
        if self.page=='Quick' and p!='Quick':
            if p=='Power':self.quick_open()
            else:self.quick_open(p)
        elif self.page in ('Home','Recent') and p!=self.page:self.quick_detail=None
    def draw(self):
        self.tick()
        if self.page!='Quick' or self.alarm or self.cal_notice:return super().draw()
        self.buttons=[]
        im=backdrop(self.light,self.accent).copy()
        d=NatureDraw(im,self.colors)
        white=self.colors['ink'];gray=self.colors['sub'];blue=self.colors['accent'];card=self.colors['card'];active=self.colors['marked'];mint=self.colors['good']
        def txt(x,y,s,z=14,c=white,a='mm',w=225):
            s=str(s)
            while z>10 and d.textlength(s,font=font(z))>w:z-=1
            if d.textlength(s,font=font(z))>w:
                while s and d.textlength(s+'…',font=font(z))>w:s=s[:-1]
                s+='…'
            d.text((x,y),s,font=font(z),fill=c,anchor=a)
        def btn(x,y,w,h,k,label,col=card,c=white,z=14):
            if col:d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),min(18,h//2),fill=col)
            if label:txt(x+w//2,y+h//2,label,z,c,w=w-8)
            self.buttons.append((x,y,x+w,y+h,k))
        def symbol(x,y,k,c):
            if k=='wifi':
                for n in (7,11,15):d.arc((x-n,y-n,x+n,y+n),225,315,fill=c,width=2)
                d.ellipse((x-2,y-1,x+2,y+3),fill=c)
            elif k=='bt':
                d.line([(x-5,y-6),(x+5,y+4),(x,y+9),(x,y-10),(x+5,y-5),(x-5,y+5)],fill=c,width=2)
            elif k=='Settings':
                for i,(offset,yoff) in enumerate([(-5,-6),(5,0),(-2,6)]):
                    d.line((x-10,y+yoff,x+10,y+yoff),fill=c,width=2)
                    d.ellipse((x+offset-2,y+yoff-2,x+offset+2,y+yoff+2),fill=c)
            elif k=='Power':
                d.arc((x-9,y-8,x+9,y+10),-53,233,fill=c,width=2);d.line((x,y-11,x,y),fill=c,width=3)
            elif k=='Lock':
                d.arc((x-6,y-10,x+6,y+3),180,360,fill=c,width=2)
                d.rounded_rectangle((x-8,y-1,x+8,y+9),2,outline=c,width=2)
            elif k=='timeout':
                d.ellipse((x-9,y-9,x+9,y+9),outline=c,width=2);d.line((x,y-5,x,y,x+5,y+2),fill=c,width=2)
            elif k=='sun':
                d.ellipse((x-5,y-5,x+5,y+5),outline=c,width=2)
                for i in range(8):
                    a=i*math.pi/4
                    d.line((x+7*math.cos(a),y+7*math.sin(a),x+10*math.cos(a),y+10*math.sin(a)),fill=c,width=1)
        if self.alert_mode:return self.draw_alerts(im,d,txt,btn)
        txt(10,20,time.strftime('%H:%M'),29,white,'lm',95)
        btn(110,9,40,40,'alerts','',card)
        d.arc((122,19,138,35),180,360,blue,2)
        d.line((122,27,122,31,119,35,141,35,138,31,138,27),blue,2)
        d.ellipse((128,37,132,40),fill=blue)
        count=sum(r[2] for r in self.alerts)
        if count:
            d.ellipse((134,6,151,23),fill='#ffc1ad')
            txt(143,14,str(count),11,'#35170d',w=16)
        txt(11,43,time.strftime('%a, %d %b'),12,gray,'lm',94)
        for i,k in enumerate(('Settings','Power')):
            x=153+i*42;btn(x,9,40,40,k,'',card);symbol(x+20,29,k,self.colors['danger'] if k=='Power' else blue)
        media=bool(hasattr(self,'music') and self.music.path)
        def connection_tile(x,k,detail,title,state,enabled):
            y=59;col=active if enabled else card;h=48 if media else 60
            ink='#0e2d52' if enabled else white
            d.rounded_rectangle((x,y,x+111,y+h),15,fill=col)
            symbol(x+18,y+15 if media else y+21,k,ink if enabled else blue)
            txt(x+34,y+14 if media else y+18,title,13,ink,'lm',73)
            txt(x+11,y+h-15,state,12,ink if enabled else gray,'lm',74)
            txt(x+96,y+h-15,'›',20,ink)
            self.buttons.extend([(x,y,x+78,y+h+1,k),(x+78,y,x+112,y+h+1,detail)])
        wifi=self.quick_info.get('radio');bt=self.quick_info.get('bluetooth')
        connection_tile(6,'wifi','Wi-Fi','Wi-Fi',self.quick_info.get('connection') or ('On' if wifi=='enabled' else 'Off' if wifi=='disabled' else 'Unavailable' if wifi else 'Checking…'),wifi=='enabled')
        connection_tile(122,'bt','SetBluetooth','Bluetooth','On' if bt=='yes' else 'Off' if bt=='no' else 'Unavailable' if bt else 'Checking…',bt=='yes')
        timeout=self.prefs['timeout']
        if media:
            btn(6,111,112,29,'Lock','Lock now',card,blue,12)
            btn(122,111,112,29,'timeout','Timeout '+(str(timeout)+'s' if timeout else 'off'),card,blue,11)
        else:
            for x,k,label,subtitle in [(6,'Lock','Lock now','PIN' if getattr(self,'sec',None) else 'Swipe'),(122,'timeout','Timeout',f'{timeout} seconds' if timeout else 'Off')]:
                d.rounded_rectangle((x,124,x+111,171),16,fill=card)
                symbol(x+17,146,k,blue);txt(x+32,137,label,12,white,'lm',79);txt(x+32,155,subtitle,11,gray,'lm',79)
                self.buttons.append((x,124,x+112,172,k))
        level=self.prefs['brightness'];pos=21+round(198*SET_BRIGHTNESS.index(level)/(len(SET_BRIGHTNESS)-1))
        by=144 if media else 177;bh=36 if media else 47;sy=by+(24 if media else 32)
        d.rounded_rectangle((6,by,233,by+bh),13,fill=card)
        txt(15,by+10,'Brightness',12,white,'lm',143)
        txt(225,by+10,f'{level}%',13,blue,'rm',45)
        d.rounded_rectangle((21,sy-4,219,sy+4),4,fill=self.colors['line'])
        if pos>21:d.rounded_rectangle((21,sy-4,pos,sy+4),4,fill=blue)
        d.ellipse((pos-5,sy-6,pos+5,sy+6),fill=white)
        self.buttons.append((6,by+13,234,by+bh+1,'brightness'))
        if hasattr(self,'music'):
            m=self.music;vy=184 if media else 230
            btn(6,vy,48,34,'sound-mute','Muted' if m.muted else 'Mute',active if m.muted else card,white,10)
            btn(185,vy,49,34,'SetSound','Sound',card,blue,11)
            txt(119,vy+7,f'{m.volume}%',11,gray);pos=64+round(1.1*m.volume)
            d.rounded_rectangle((64,vy+20,174,vy+25),3,self.colors['line'])
            if pos>64:d.rounded_rectangle((64,vy+20,pos,vy+25),3,blue)
            d.ellipse((pos-4,vy+18,pos+4,vy+27),white)
            self.buttons.append((56,vy,184,vy+34,'quick-volume'))
            if media:
                d.rounded_rectangle((6,222,234,264),9,card)
                title=self.music_title(m.path)
                txt(13,235,title,12,white,'lm',108)
                txt(13,251,'Paused' if m.paused else 'Playing' if m.proc else 'Ready',10,gray,'lm',108)
                self.buttons.append((6,222,120,265,'quick-track'))
                btn(120,225,32,36,'quick-prev','|‹',card,blue,15)
                btn(153,225,44,36,'quick-play','Ⅱ' if m.proc and not m.paused else '▶',card,blue,15)
                btn(198,225,34,36,'quick-next','›|',card,blue,15)
        else:
            btn(6,230,112,34,'Terminal','Terminal',card,blue,13)
            btn(122,230,112,34,'SetSystem','System info',card,blue,13)
        if self.quick_msg:txt(120,271,self.quick_msg,11,gray,w=229)
        else:
            d.rounded_rectangle((103,270,137,273),1,fill=gray)
        d.rectangle((0,278,239,319),self.colors['nav'])
        for i,k in enumerate(['Back','Home','Recent']):btn(i*80,278,80,42,k,'',None)
        d.line([(44,292),(36,299),(44,306)],gray,2);d.rounded_rectangle((112,291,128,307),6,outline=gray,width=2)
        for x in (194,200,206):d.line((x,293,x,306),gray,2)
        if self.quick_confirm:
            im=Image.blend(im,Image.new('RGB',(240,320),'#06090e'),.72)
            d=NatureDraw(im,self.colors);self.buttons=[]
            d.rounded_rectangle((12,84,227,232),14,fill=card)
            wifi=self.quick_confirm=='wifi-off'
            txt(120,110,'Turn off '+('Wi-Fi' if wifi else 'Bluetooth')+'?',19)
            txt(120,145,'SSH may disconnect.' if wifi else 'Devices may disconnect.',13,gray)
            btn(22,181,94,40,'quick-no','Cancel',self.colors['faint'])
            btn(124,181,94,40,'quick-yes','Turn off',self.colors['selected'])
            self.buttons.append((0,278,80,320,'Back'))
        return im

class Pocket19(PocketQuickUI):
    protected_apps=('Notes','Files','Terminal','Zero','Gallery','Browser')
    extras=('Profiles','Updates','Security','App locks','Storage','Largest files')
    settings_pages=PocketQuickUI.settings_pages+extras
    def __init__(self,*args):
        super().__init__(*args)
        self.pinfile=self.home/'.pocket-pin.json'
        self.sec=None;self.pinmode='';self.digits='';self.firstpin='';self.pinmsg=''
        self.failures=0;self.until=0;self.grant=None;self.pending_open=None
        self.inventory=([],[],0,False);self.action=None;self.offset19=0
        try:
            if self.pinfile.is_symlink():raise ValueError()
            with self.pinfile.open('rb') as f:v=json.loads(f.read(2049))
            if not (isinstance(v,dict) and re.fullmatch('[0-9a-f]{32}',v['salt']) and re.fullmatch('[0-9a-f]{64}',v['digest']) and isinstance(v['apps'],list)):raise ValueError()
            self.sec=v;self.ask_pin('Unlock')
        except FileNotFoundError:pass
        except (KeyError,ValueError,OSError,TypeError,RecursionError):self.ask_pin('PIN file error')
    def save_sec(self,value):
        tmp=None
        try:
            if value is None:self.pinfile.unlink(missing_ok=True)
            else:
                with tempfile.NamedTemporaryFile('w',dir=self.home,delete=False) as f:
                    tmp=f.name;json.dump(value,f);f.flush();os.fsync(f.fileno())
                os.replace(tmp,self.pinfile)
            self.sec=value;return True
        except OSError:
            self.settings_error='PIN settings not saved';return False
        finally:
            if tmp:
                try:Path(tmp).unlink(missing_ok=True)
                except OSError:pass
    def ask_pin(self,mode):
        self.pinmode=mode;self.digits='';self.pinmsg='';self.action=None;self.buttons=[]
        if mode!='Repeat PIN':self.firstpin=''
        if mode=='Unlock':self.pending_open=None;self.grant=None;self.settings_error=''
    def pin_input(self,k):
        mode=self.pinmode
        if mode=='PIN file error':return
        if k=='cancel' and mode!='Unlock':
            if mode=='Open app':self.page='Home'
            self.pending_open=None;self.ask_pin('');return
        if time.monotonic()<self.until:return
        if k=='erase':self.digits=self.digits[:-1];return
        if not isinstance(k,str) or len(k)!=1 or k not in '0123456789':return
        self.digits+=k
        if len(self.digits)!=6:return
        pin=self.digits;self.digits=''
        if mode=='New PIN':
            self.firstpin=pin;self.ask_pin('Repeat PIN');return
        if mode=='Repeat PIN':
            if pin!=self.firstpin:self.ask_pin('New PIN');self.pinmsg='Codes differ. Try again';return
            salt=os.urandom(16).hex()
            self.save_sec(dict(salt=salt,digest=pin_digest(pin,salt),apps=self.sec['apps'] if self.sec else []))
            self.ask_pin('');return
        if not self.sec or not hmac.compare_digest(self.sec['digest'],pin_digest(pin,self.sec['salt'])):
            self.failures+=1;self.pinmsg='Incorrect PIN'
            if self.failures>=5:self.until=time.monotonic()+min(300,30*2**min(self.failures-5,4))
            return
        self.failures=0;self.ask_pin('')
        if mode=='Current PIN':self.ask_pin('New PIN')
        elif mode=='Disable PIN':self.save_sec(None)
        elif mode=='View files':self.page='Largest files'
        elif mode=='Manage locks':self.page='App locks'
        elif mode=='Open app':
            app=self.pending_open;self.pending_open=None
            if app:
                self.grant=app;super().openapp(app)
            else:self.grant=self.task_app(self.page)
        elif mode=='Unlock':
            if self.page=='Lock':self.page=self.lock_return;self.lock_return='Home'
            if self.page=='App locks':self.page='Security'
            self.grant=self.task_app(self.page)
    def guard(self):
        if not self.sec or self.pinmode:return
        if self.page=='Lock':self.ask_pin('Unlock');return
        app=self.task_app(self.page)
        if app!=self.grant:self.grant=None
        if app in self.protected_apps and app in self.sec['apps'] and app!=self.grant:self.ask_pin('Open app')
    def openapp(self,k):
        if getattr(self,'sec',None) and k in self.protected_apps and k in self.sec['apps'] and k!=self.grant:
            self.pending_open=k;self.ask_pin('Open app');return
        super().openapp(k)
    def display_idle(self):
        now=time.monotonic()
        if self.pinmode and self.digits and now-self.last_touch>20:self.digits=''
        if self.sec and self.pinmode!='Unlock' and now-self.last_touch>=min(self.prefs['timeout'] or 60,60):
            self.ask_pin('Unlock')
        return super().display_idle()
    def touch_activity(self):
        if self.pinmode and self.screen_blank:
            self.screen_blank=False;self.last_touch=time.monotonic();return True
        return super().touch_activity()
    def task_safe_page(self,p):
        if p in ('App locks','Largest files'):return 'SetCare'
        return super().task_safe_page(p)
    def settings_back(self):
        if self.page in self.extras:
            self.page={'App locks':'Security','Largest files':'Storage'}.get(self.page,'SetCare')
            self.action=None;self.settings_error='';return
        super().settings_back()
    def task_resume(self,app):
        if self.sec and app in self.protected_apps and app in self.sec['apps'] and app!=self.grant:
            self.pending_open=app;self.ask_pin('Open app');return
        super().task_resume(app)
    def scan19(self):
        self.inventory=storage_scan(self.home);self.offset19=0
    def gesture(self,a,b):
        self.guard()
        if self.pinmode:
            if max(abs(a[0]-b[0]),abs(a[1]-b[1]))<23:
                k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
                self.pin_input(k)
            return
        if self.alarm or self.cal_notice or self.page not in self.extras:
            before=self.page
            super().gesture(a,b)
            if self.page in self.extras and before!=self.page:
                self.settings_error='';self.action=None
                if self.page=='Storage':self.scan19()
            self.guard();return
        if max(abs(a[0]-b[0]),abs(a[1]-b[1]))>=23:return
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if k is None:return
        if self.action:
            action=self.action;self.action=None
            if k!='yes':return
            if action=='clean':
                size,skipped=clean_cache(self.home,self.inventory[1]);self.scan19()
                self.settings_error=f'Cleared {fm_size(size)} · {skipped} skipped'
            elif action in ('rollback','apply'):
                if self.fmjob or not self.note_flush():self.settings_error='Finish file work first';return
                self.settings_request('local-update',action=action)
            elif action=='Performance':self.settings_request('cpu-profile',profile=action)
            return
        if k=='Back':self.settings_back();return
        if k=='Home':self.page='Home';return
        if self.wait:return
        self.settings_error=''
        if k in ('Performance','apply','rollback','clean'):self.action=k
        elif k in ('Balanced','Power saving','Restore'):self.settings_request('cpu-profile',profile=k)
        elif k in ('New PIN','Current PIN','Disable PIN','Manage locks'):self.ask_pin(k)
        elif k=='Lock now':self.openapp('Lock');self.guard()
        elif k in self.protected_apps and self.page=='App locks':
            apps=self.sec['apps']
            self.save_sec(dict(self.sec,apps=[v for v in apps if v!=k] if k in apps else apps+[k]))
            self.task_images.pop(k,None)
        elif k=='scan':self.scan19()
        elif k=='Largest files':
            self.offset19=0
            if self.sec and 'Files' in self.sec['apps']:self.ask_pin('View files')
            else:self.page=k
        elif k=='Files':self.openapp('Files')
        elif k=='prev':self.offset19=max(0,self.offset19-1)
        elif k=='next':self.offset19=min(max(0,(len(self.inventory[0])-1)//4),self.offset19+1)
        elif k=='refresh':self.settings_error='Local versions refreshed'
    def draw(self):
        self.guard()
        if not self.pinmode and (self.page not in self.extras or self.alarm or self.cal_notice):return super().draw()
        self.buttons=[]
        im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors)
        blue=self.colors['accent'];mint=self.colors['good'];gray=self.colors['sub'];white=self.colors['ink'];card=self.colors['card'];red=self.colors['danger']
        def text(x,y,s,size=14,c=white,anchor='mm',width=224):
            s=str(s).replace('\n',' ')[:150];f=font(size)
            if d.textlength(s,font=f)>width:
                while s and d.textlength(s+'…',font=f)>width:s=s[:-1]
                s+='…'
            d.text((x,y),s,font=f,fill=c,anchor=anchor)
        def button(x,y,w,h,k,label,c=blue,bg=card):
            d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),22 if self.pinmode else 11,fill=bg)
            text(x+w//2,y+h//2,label,14,c,width=w-6)
            self.buttons.append((x,y,x+w,y+h,k))
        def row(y,k,label,c=blue):button(7,y,226,41,k,label,c)
        if self.pinmode:
            im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);card=self.colors['card']
            text(120,25,self.pinmode,21)
            if self.pinmode=='PIN file error':
                text(120,88,'Check PIN file in PuTTY',15,red);return im
            text(120,57,'  '.join('●' if i<len(self.digits) else '○' for i in range(6)),19,blue)
            remaining=math.ceil(self.until-time.monotonic())
            text(120,85,f'Try again in {remaining}s' if remaining>0 else self.pinmsg or 'Enter six digits',13,gray)
            for i,key in enumerate('123456789C0D'):
                if key=='C' and self.pinmode=='Unlock':continue
                button(8+i%3*75,102+i//3*53,72,50,{'C':'cancel','D':'erase'}.get(key,key),{'C':'Cancel','D':'Erase'}.get(key,key),white)
            return im
        p=self.page
        text(10,21,{'Profiles':'Power mode','Updates':'Update Center'}.get(p,p),22,white,'lm')
        if self.action:
            prompt={'clean':'Clear old cache files?','Performance':'Enable for 10 minutes?','rollback':'Restore previous build?','apply':'Install staged build?'}[self.action]
            text(120,101,prompt,16);text(120,134,'Cannot be undone' if self.action=='clean' else 'Higher heat and power use' if self.action=='Performance' else 'Launcher restarts. Save work.',13,gray)
            button(6,182,112,47,'no','Cancel');button(122,182,112,47,'yes','Confirm',red)
        elif p=='Profiles':
            governor=settings_read(CPU_POLICY/'scaling_governor') or 'Unavailable'
            temp=settings_stats()[2]
            text(10,54,governor,15,mint,'lm');text(229,54,f'{temp:.1f} °C' if temp is not None else '—',15,gray,'rm')
            for i,(label,choice) in enumerate(profile_options().items()):
                row(70+i*43,label,label+'  ·  '+(choice or 'N/A'),mint if choice==governor else white)
            row(201,'Restore','Restore original mode')
            text(120,251,'Applies to this session',12,gray)
        elif p=='Updates':
            for i,(label,path) in enumerate([('Installed',ACTIVE),('Staged',STAGED),('Backup',BACKUP)]):
                text(12,57+26*i,label,14,gray,'lm');text(228,57+26*i,release_info(path),14,mint,'rm')
            row(126,'apply','Install staged build');row(170,'rollback','Roll back',red);row(214,'refresh','Check local versions')
        elif p=='Security':
            text(120,55,'Touchscreen PIN · '+('On' if self.sec else 'Off'),15,mint)
            if self.sec:
                for i,(k,label) in enumerate([('Manage locks','App locks'),('Current PIN','Change PIN'),('Lock now','Lock now'),('Disable PIN','Disable PIN')]):row(73+43*i,k,label)
                text(120,253,'Auto-lock within 60 seconds',12,gray)
            else:
                row(81,'New PIN','Set a six-digit PIN')
                text(120,161,'Protects the launcher only',14,gray);text(120,184,'SSH and console stay available',13,gray)
        elif p=='App locks':
            for i,k in enumerate(self.protected_apps):
                on=k in self.sec['apps'];button(7,44+36*i,226,34,k,('CP0' if k=='Zero' else k)+'  ·  '+('Locked' if on else 'Off'),mint if on else gray)
        elif p=='Storage':
            large,cache,n,partial=self.inventory
            usage=shutil.disk_usage(self.home)
            text(11,55,fm_size(usage.free)+' free',16,mint,'lm')
            text(228,55,fm_size(usage.total)+' total',12,gray,'rm')
            d.rounded_rectangle((10,72,230,80),4,card);d.rounded_rectangle((10,72,10+int(220*usage.used/max(1,usage.total)),80),4,blue)
            text(120,98,f'{n} files checked'+(' · limited scan' if partial else ''),12,gray)
            row(112,'Largest files','Largest files · 1 MiB and up')
            row(155,'clean','Clear cache · '+fm_size(sum(st.st_blocks*512 for _,st in cache)),red)
            text(120,207,'Thumbnails and pip HTTP · 30+ days',12,gray)
            button(6,219,112,39,'scan','Rescan');button(122,219,112,39,'Files','My Files')
        elif p=='Largest files':
            items=self.inventory[0]
            if not items:text(120,135,'No large files found',15,gray)
            for i,(size,path) in enumerate(items[self.offset19*4:self.offset19*4+4]):
                y=57+i*42;text(10,y,path.name,14,white,'lm',150);text(230,y,fm_size(size),12,mint,'rm',71)
                text(10,y+16,path.parent.relative_to(self.home),11,gray,'lm')
            button(6,220,68,39,'prev','Prev');button(166,220,68,39,'next','Next')
            text(120,239,f'{self.offset19+1} / {max(1,(len(items)+3)//4)}')
        if self.settings_error:text(120,269,self.settings_error,11,red)
        button(6,279,112,40,'Back','Back');button(122,279,112,40,'Home','Home')
        return im

@lru_cache(2)
def horizon(drawer=False):
    # Pre-render the landscape once. No work per animation frame.
    from PIL import ImageColor
    stops=[(0,'#10234d'),(45,'#304e91'),(88,'#a48cd1'),(115,'#ffac9e'),(136,'#ffd59e'),(160,'#816eaa'),(205,'#192753'),(320,'#071028')]
    if drawer:stops=[(0,'#1e3157'),(147,'#121f3b'),(320,'#090f20')]
    im=Image.new('RGB',(480,640));d=ImageDraw.Draw(im)
    for (a,c),(b,e) in zip(stops,stops[1:]):
        start=ImageColor.getrgb(c);end=ImageColor.getrgb(e)
        for y in range(a*2,b*2):
            f=(y/2-a)/(b-a)
            d.line((0,y,479,y),tuple(round(u+(v-u)*f) for u,v in zip(start,end)))
    if not drawer:
        import random
        rng=random.Random(201)
        for i in range(46):
            x,y=rng.randrange(480),rng.randrange(146)
            d.ellipse((x,y,x+1,y+1),fill='#bedcff')
        d.ellipse((320,175,390,245),fill='#fff2c6')
        def ridge(col,points,base):
            d.polygon([(2*x,2*y) for x,y in points+[(240,base),(0,base)]],fill=col)
        ridge('#a278a6',[(0,94),(36,113),(51,105),(108,128),(145,116),(160,121),(193,106),(206,108),(240,90)],139)
        ridge('#605998',[(0,88),(22,99),(43,113),(61,116),(90,131),(117,134),(149,128),(170,120),(186,122),(213,108),(240,105)],140)
        d.rectangle((0,275,479,277),'#f9bea6')
        for i in range(70):
            y=rng.randrange(278,370);x=rng.gauss(342,13+(y-278)*.4)
            d.line((x,y,x+rng.randrange(2,46),y),'#ffca96' if y<306 else '#d8a7bd',rng.randrange(1,4))
        ridge('#28396f',[(0,92),(34,120),(69,128),(91,138),(138,147),(82,149),(44,156),(0,164)],166)
        # Foreground silhouettes.
        ridge('#152858',[(0,114),(32,125),(57,142),(117,155),(0,170)],172)
        ridge('#1b2d59',[(0,190),(240,190),(240,111),(218,124),(205,139),(180,144),(149,151),(205,155),(240,161)],191)
        for side in (0,1):
            for i in range(70):
                a=rng.randrange(138);x=480-a if side else a
                y=(293 if side else 281)+a*.35
                h=rng.randint(14,58)*(1-a/190)
                for j in range(3):
                    w=h*(.10+.035*j)
                    d.polygon([(x,y-h+j*h*.23),(x-w,y-h*.53+j*h*.27),(x+w,y-h*.53+j*h*.27)],fill='#132454')
        ridge('#112049',[(0,138),(40,154),(97,165),(144,161),(186,156),(220,144),(240,134)],201)
        for y in range(396,640):
            f=(y-396)/244
            d.line((0,y,479,y),tuple(round(a*(1-f)+b*f) for a,b in zip((17,32,73),(5,12,30))))
    return im.resize((240,320),Image.Resampling.LANCZOS)

@lru_cache(40)
def tile20(k,day=''):
    if k.startswith('App:'):
        # Independent packages always get a visible icon, even before installation.
        key=k[4:]
        if key=='pocket-counter':top,bot='#43d6a1','#087b67'
        elif key=='quick-quiz':top,bot='#a58aff','#5b3bb6'
        else:
            # Derive a stable color and monogram from the app ID: no firmware
            # or extra download needed to give future apps individual icons.
            colors=(('#67bfff','#3265b9'),('#43d6a1','#087b67'),('#ffad64','#bc542a'),('#a58aff','#5b3bb6'),('#f98aaa','#b33e75'),('#52c5d8','#176d91'))
            top,bot=colors[hashlib.sha256(key.encode('utf-8')).digest()[0]%len(colors)]
        mask=Image.new('L',(100,100))
        ImageDraw.Draw(mask).rounded_rectangle((1,1,98,98),30,255)
        im=ImageOps.colorize(Image.linear_gradient('L').resize((100,100)),top,bot).convert('RGBA')
        im.putalpha(mask);d=ImageDraw.Draw(im)
        if key=='pocket-counter':
            d.rounded_rectangle((18,20,82,65),9,fill='white')
            d.text((50,42),'01',font=font(37),anchor='mm',fill=bot)
            d.line((35,79,65,79),fill='white',width=6)
            d.line((50,69,50,89),fill='white',width=6)
        elif key=='quick-quiz':
            d.rounded_rectangle((24,17,76,83),10,fill='white')
            d.text((50,47),'?',font=font(48),anchor='mm',fill=bot)
            d.line((40,69,60,69),fill=bot,width=5)
        else:
            words=re.findall(r'[a-z0-9]+',key,re.I)
            initials=(''.join(x[0] for x in words[:2]) if len(words)>1 else (words[0][:2] if words else '?')).upper()
            d.text((50,50),initials,font=font(42 if len(initials)>1 else 57),anchor='mm',fill='white',stroke_width=1)
        return im.resize((40,40),Image.Resampling.LANCZOS)
    palette={'Doc Reader':('#78b8f9','#3767bd'),'App Store':('#77d98d','#24875d'),'Converter':('#5bd5ae','#17896a'),'Dictionary':('#f4b65c','#b9632b'),'Tasks':('#74aaff','#3465bf'),'Browser':('#5ecfff','#2459bb'),'Video':('#ffcb85','#c77b3a'),'Music':('#b6a5f6','#6852b6'),'Gallery':('#f9a2be','#c34d79'),'Notes':('#ffdb81','#c98a37'),'Clock':('#82c8f4','#337eab'),'Zero':('#11cfb6','#008878'),
        'Files':('#ffde8a','#cb9338'),'Settings':('#c6dbe0','#668493'),'Terminal':('#3c526a','#16283f'),
        'Calculator':('#7bce90','#278d65'),'Power':('#ff8299','#e52b50'),'Wi-Fi':('#54cfff','#1966f5'),
        'Stopwatch':('#60dbec','#1777d7'),'Calendar':('#fdfdff','#dce6ff'),'Lock':('#c580ff','#7d4ce5')}
    top,bot=palette[k]
    mask=Image.new('L',(100,100));ImageDraw.Draw(mask).rounded_rectangle((1,1,98,98),26,255)
    im=ImageOps.colorize(Image.linear_gradient('L').resize((100,100)),top,bot).convert('RGBA')
    im.putalpha(mask);d=ImageDraw.Draw(im);w='white';dark='#21494d'
    d.rounded_rectangle((2,2,97,97),26,outline=nature_mix(top,'#ffffff',.45)+(240,),width=2)
    def line(coords,fill=w,width=6):d.line(coords,fill,width,joint='curve')
    def circ(x,y,r,fill=w):d.ellipse((x-r,y-r,x+r,y+r),fill)
    def rect(box,r=6,c=w):d.rounded_rectangle(box,r,c)
    if k=='Doc Reader':
        rect((20,13,80,86),8);d.polygon([(56,13),(80,36),(56,36)],fill='#bcd8ff')
        for y in (46,59,72):line((30,y,69,y),'#3767bd',5)
    elif k=='App Store':
        rect((18,31,82,83),10);d.arc((33,12,67,56),180,360,w,7);line((33,60,45,48,67,69),'#24875d',6)
    elif k=='Converter':
        line((20,35,78,35),w,7);line((63,21,79,35,63,49),w,7);line((80,65,22,65),w,7);line((37,51,21,65,37,79),w,7)
    elif k=='Dictionary':
        rect((18,17,81,83),7);line((49,20,49,80),'#c58236',5)
        for y in (34,46,58):line((27,y,41,y),'#c58236',4);line((58,y,72,y),'#c58236',4)
    elif k=='Tasks':
        rect((20,15,81,85),9)
        for y in (34,51,68):line((28,y,34,y+5,43,y-5),'#3969ba',5);line((50,y,72,y),'#3969ba',4)
    elif k=='Browser':
        d.ellipse((17,17,83,83),outline=w,width=6);d.ellipse((34,17,66,83),outline=w,width=5);line((20,50,80,50),w,5)
    elif k=='Music':
        circ(50,50,34,'#f5edff');circ(50,50,25,'#6852b6');circ(50,50,9,'#ecfffa');line((59,30,59,61),w,5);circ(51,63,8,w);line((59,30,76,35),w,5)
    elif k=='Video':
        rect((14,23,86,77),12,w);d.polygon([(43,35),(43,65),(67,50)],fill='#e76b49')
    elif k=='Gallery':
        for i in range(8):
            a=i*math.pi/4
            line((50+13*math.cos(a),50+13*math.sin(a),50+28*math.cos(a),50+28*math.sin(a)),w,12)
            for r in (13,28):circ(50+r*math.cos(a),50+r*math.sin(a),6)
        circ(50,50,10,'#f33963')
    elif k=='Files':
        rect((15,25,49,58),6,'#ffefac');rect((15,32,85,69),7,'#ffefac');rect((15,40,85,76),7)
    elif k=='Clock':
        circ(50,50,35);line((50,23,50,50,69,60),dark,7);line((50,51,31,64),'#fe5b5b',3);circ(50,50,4,dark)
    elif k=='Calendar':
        rect((13,19,87,37),6,'#ed4557');d.rectangle((13,28,87,37),'#ed4557')
        d.text((50,58),day or '1',font=font(44),anchor='mm',fill=dark,stroke_width=1)
    elif k=='Terminal':
        line((21,30,42,50,21,70),'#75ffda',8);line((48,69,78,69),w,7)
    elif k=='Notes':
        rect((25,18,76,81),7)
        for y in (33,47,61):line((35,y,64 if y<60 else 54,y),'#ff7140',4)
        line((54,74,83,38),'#af3619',10);line((54,74,83,38),'#ffce6a',6)
    elif k=='Settings':
        for i in range(8):
            a=i*math.pi/4
            line((50+math.sin(a)*23,50+math.cos(a)*23,50+math.sin(a)*36,50+math.cos(a)*36),w,13)
        circ(50,50,29);circ(50,50,16,'#546589');circ(50,50,8,'#a6bad8')
    elif k=='Zero':
        rect((15,21,85,78),9);rect((22,28,78,55),4,'#084461')
        for x in range(26,78,10):circ(x,66,3,'#068a89')
        line((31,34,39,41,31,48),'#76ffcc',4);line((45,48,61,48),'#76ffcc',3)
    elif k=='Calculator':
        line((20,32,44,32));line((32,20,32,44));line((56,32,80,32))
        line((22,57,42,77));line((22,77,42,57))
        for y in (61,73):line((56,y,80,y))
    elif k=='Wi-Fi':
        for r in (50,35,20):d.arc((50-r,74-r,50+r,74+r),225,315,w,7)
        circ(50,74,5)
    elif k=='Lock':
        d.arc((31,16,69,61),180,360,w,7);rect((23,37,77,79),9);circ(50,54,6,'#7949c5');line((50,54,50,67),'#7949c5')
    elif k=='Power':
        d.arc((21,23,79,81),-60,240,w,8);rect((46,15,54,53),4)
    elif k=='Stopwatch':
        circ(50,56,29);line((50,56,65,38),'#1764a9');circ(50,56,4,dark);rect((39,12,61,19),3);line((50,19,50,28));line((69,35,79,24))
    return im.resize((40,40),Image.Resampling.LANCZOS)

class Pocket20(Pocket19):
    defaults20=['Calendar','Gallery','Music','Settings','Clock','Notes','Wi-Fi','Stopwatch','Files','Browser','App Store','Calculator','Terminal','Video','Lock','Power','Zero']
    def __init__(self,*args):
        super().__init__(*args)
        self.layout_file=self.home/'.pocket-layout20.json'
        self.slots=self.defaults20.copy();self.tools=[]
        self.find20=None;self.pick20=None;self.group20=False;self.edit20=None;self.drawer_page31=0
        self.message20='';self.signals_due=0;self.status20=(False,False)
        try:
            with self.layout_file.open('rb') as f:r=json.loads(f.read(4097))
            old=r['slots']
            if isinstance(old,list) and all(isinstance(k,str) for k in old):
                valid=list(dict.fromkeys(k for k in old if k in self.defaults20))
                self.slots=valid+[k for k in self.defaults20 if k not in valid]
                self.tools=[k for k in self.apps if k in r.get('tools',[])]
        except (OSError,ValueError,TypeError,KeyError,RecursionError):pass
    def store20(self):
        tmp=None
        try:
            with tempfile.NamedTemporaryFile('w',dir=self.home,delete=False) as f:
                tmp=f.name;json.dump(dict(slots=self.slots,tools=self.tools),f);f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.layout_file);self.message20=''
        except OSError:
            self.message20='Layout not saved'
            if tmp:
                try:os.unlink(tmp)
                except OSError:pass
    def close20(self):
        self.find20=self.pick20=self.edit20=None;self.group20=False;self.drawer_page31=0
    def radio20(self):
        if time.monotonic()>=self.signals_due:
            self.signals_due=time.monotonic()+4
            up=settings_read('/sys/class/net/wlan0/operstate')=='up'
            bt=self.bt_info.get('bluetooth')=='yes'
            if not self.bt_info:bt=self.quick_info.get('bluetooth')=='yes'
            self.status20=up,bt
        return self.status20
    def gesture(self,a,b):
        self.tick();self.guard()
        if self.pinmode or self.alarm or self.cal_notice or self.page not in ('Home','Apps'):
            return super().gesture(a,b)
        dx,dy=b[0]-a[0],b[1]-a[1]
        if a[1]<=32 and dy>48 and dy>abs(dx)*1.3:
            self.close20();self.quick_open(self.page);return
        if max(abs(dx),abs(dy))>=23:
            if self.page=='Home':
                if dy<-42 and abs(dy)>abs(dx):self.close20();self.page='Apps'
                elif abs(dx)>36 and abs(dx)>abs(dy):self.index=1-self.index%2
            elif abs(dx)>36 and abs(dx)>abs(dy) and self.find20 is None and not self.edit20:self.drawer_page31=max(0,self.drawer_page31+(-1 if dx>0 else 1))
            elif dy>42 and dy>abs(dx):self.close20();self.page='Home'
            return
        k=next((v for l,t,r,h,v in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if k is None:return
        started=getattr(self,'touch_begin',None)
        held=started is not None and time.monotonic()-started>=.60
        if k=='Home':self.close20();self.page='Home';self.index=0
        elif k=='Back':
            if self.edit20:self.edit20=None
            elif self.find20 is not None:self.find20=None
            elif self.group20:self.group20=False
            else:self.close20();self.page='Home'
        elif k=='Recent':self.close20();self.openapp('Recent')
        elif k=='drawer':self.close20();self.page='Apps'
        elif k=='drawerprev':self.drawer_page31=max(0,self.drawer_page31-1)
        elif k=='drawernext':self.drawer_page31+=1
        elif k=='store-shortcut':self.close20();self.openapp('App Store')
        elif k=='search':self.find20=''
        elif k=='tools':self.group20=True;self.drawer_page31=0
        elif k=='erase':self.find20=self.find20[:-1]
        elif k=='toggle-group':
            name=self.edit20
            if name in self.tools:self.tools.remove(name)
            else:self.tools.append(name)
            self.edit20=None;self.group20=False;self.store20()
        elif k=='notifications':
            self.close20();self.quick_open(self.page);self.alert_mode='active';self.alert_offset=0
        elif isinstance(k,tuple) and k[0]=='char':self.find20=(self.find20+k[1])[:14]
        else:
            if isinstance(k,tuple) and k[0]=='slot':
                if held:self.pick20=k[1];self.page='Apps';return
                k=self.slots[k[1]]
            if k not in self.drawer_apps():return
            if self.pick20 is not None:
                i,j=self.pick20,self.slots.index(k)
                self.slots[i],self.slots[j]=self.slots[j],self.slots[i]
                self.store20();self.close20();self.page='Home';return
            if held and self.page=='Apps' and self.find20 is None:
                self.edit20=k;return
            self.close20();self.openapp(k);self.guard()
    def draw(self):
        self.tick();self.guard()
        if self.pinmode or self.alarm or self.cal_notice or self.page not in ('Home','Apps'):return super().draw()
        home=self.page=='Home';visible=self.drawer_apps();self.buttons=[]
        scenic=home or (self.find20 is None and self.edit20 is None and self.pick20 is None and not self.group20)
        im=(nature_wallpaper(self.light) if scenic else backdrop(self.light,self.accent)).copy()
        if scenic and not home:im=Image.blend(im,Image.new('RGB',(240,320),'#163d42'),.34)
        d=NatureDraw(im,self.colors)
        white='#ffffff' if scenic else self.colors['ink'];soft='#e3f6ee' if scenic else self.colors['sub'];blue=ACCENTS[self.accent][1] if scenic else self.colors['accent']
        def text(x,y,s,z=13,c=white,anchor='mm',w=230):
            while z>10 and d.textlength(s,font=font(z))>w:z-=1
            d.text((x,y),s,font=font(z),anchor=anchor,fill=c,stroke_width=1 if scenic and c==white else 0,stroke_fill='#305e64')
        def hit(x,y,w,h,k):self.buttons.append((x,y,x+w,y+h,k))
        def box(x,y,w,h,c=self.colors['card'],r=12):
            if scenic and c==self.colors['card']:c='#27585c'
            d.rounded_rectangle((x,y,x+w-1,y+h-1),min(r,9),c,outline='#8bb8ad' if scenic else None)
        def label(k):return 'CP0' if k=='Zero' else self.app_label34(k) if hasattr(self,'app_label34') else k
        def tile(k,x,y,key,caption=True,compact=False):
            if k=='tools':
                box(x-20,y-20,40,40,'#52648a',13)
                for i,n in enumerate([v for v in visible if v in self.tools][:4]):
                    pic=resized_tile36(n,'',15)
                    im.paste(pic,(x-16+i%2*17,y-16+i//2*17),pic)
            else:
                pic=tile20(k,time.strftime('%d').lstrip('0') if k=='Calendar' else '')
                if not compact:im.paste(pic,(x-20,y-20),pic)
            if compact:
                patch=im.crop((x-20,y-20,x+20,y+20)).resize((32,32),Image.Resampling.LANCZOS)
                if k!='tools':
                    pic=resized_tile36(k,time.strftime('%d').lstrip('0') if k=='Calendar' else '',32)
                    im.paste(pic,(x-16,y-16),pic)
                else:im.paste(patch,(x-16,y-16))
                text(x,y+23,'Tools' if k=='tools' else label(k),10,w=58);hit(x-29,y-19,58,52,key);return
            if caption:text(x,y+30,'Tools' if k=='tools' else label(k),11,w=58)
            hit(x-29,y-23,58,61 if caption else 46,key)
        text(10,11,'PocketPi' if home else time.strftime('%H:%M'),11 if home else 12,white,'lm')
        count=sum(v[2] for v in self.alerts)
        if count:
            box(61 if home else 53,4,21,15,self.colors['marked'],7);text(71 if home else 63,11,str(count),10,'#112744')
        hit(0,0,92,23,'notifications')
        up,bt=self.radio20()
        if bt:d.line([(190,8),(198,14),(194,17),(194,5),(198,8),(190,14)],blue,1)
        color=white if up else self.colors['sub']
        for r in (6,10):d.arc((219-r,16-r,219+r,16+r),225,315,color,2)
        d.ellipse((218,14,220,16),color)
        if not up:d.line((211,5,225,18),white,2)
        hit(175,0,65,23,'notifications')
        if home:
            self.index%=2
            text(120,53,time.strftime('%H:%M'),43)
            text(120,86,time.strftime('%a, %d %b'),14)
            if 'Clock' in visible:hit(39,24,162,75,'Clock')
            box(14,104,212,37,'#31686b',10)
            text(33,122,'◉',22,'#c2f4d5')
            text(53,115,'Wi-Fi connected' if up else 'Wi-Fi offline',13,white,'lm',164)
            text(53,130,'Tap to open connections' if 'Wi-Fi' in visible else 'Network status',10,'#e3f6ee','lm',164)
            if 'Wi-Fi' in visible:hit(14,104,212,37,'Wi-Fi')
            for n in range(4):
                slot=4*self.index+n;k=self.slots[slot]
                if k in visible:tile(k,30+60*n,174,('slot',slot))
            for i in range(2):
                x=114+i*12;d.ellipse((x-2,218,x+2,222),white if self.index==i else '#637aa4')
            hit(0,212,240,16,'drawer')
            box(5,228,230,51,'#275d54',10)
            for n in range(4):
                k=self.slots[8+n]
                if k in visible:tile(k,35+n*57,253,('slot',8+n),False)
            if self.message20:text(120,148,self.message20,10)
        elif self.edit20:
            n=self.edit20;tile(n,120,84,n)
            box(11,152,218,46);text(120,175,'Remove from Tools' if n in self.tools else 'Move to Tools folder',15)
            hit(11,152,218,46,'toggle-group')
            text(120,231,'Cancel',14,blue);hit(10,208,220,46,'Back')
        elif self.find20 is not None:
            box(8,28,224,36);text(20,45,self.find20 or 'Search apps',15,white if self.find20 else soft,'lm')
            text(211,45,'×',22);hit(188,26,47,40,'Back')
            found=[v for v in visible if self.find20 in (label(v)+' '+v).lower().replace('-','')]
            for i,k in enumerate(found[:4]):tile(k,30+i*60,94,k)
            if not found:text(120,100,'No matching apps',14,soft)
            for i,ch in enumerate('abcdefghijklmnopqrstuvwxyz'):
                x=3+(i%7)*34;y=137+(i//7)*35
                box(x,y,31,32,self.colors['faint'],7);text(x+15,y+15,ch,16);hit(x,y,33,34,('char',ch))
            box(173,242,64,32,self.colors['faint'],8);text(205,258,'Erase',12);hit(173,242,64,34,'erase')
        else:
            if self.pick20 is not None:text(79,45,'Swap with '+label(self.slots[self.pick20]),14,w=145);items=visible
            elif self.group20:text(78,45,'Tools',21);items=[k for k in visible if k in self.tools]
            else:
                box(5,28,106,36,self.colors['card'],15)
                text(59,45,'Search',14,soft);hit(5,28,106,36,'search')
                if 'App Store' in visible:box(114,28,52,36,self.colors['card'],12);text(140,45,'Store',12,blue);hit(114,28,52,36,'store-shortcut')
                items=[k for k in visible if k not in self.tools]
                if len(items)<len(visible):items.append('tools')
            self.drawer_page31=max(0,min(self.drawer_page31,max(0,(len(items)-1)//16)))
            for x,key,ch in ((169,'drawerprev','‹'),(205,'drawernext','›')):
                box(x,28,30,36,self.colors['card'],10);text(x+15,45,ch,20,blue);hit(x,28,30,36,key)
            for i,k in enumerate(items[self.drawer_page31*16:self.drawer_page31*16+16]):
                x=30+i%4*60;y=85+i//4*53;tile(k,x,y,k,compact=True)
                if k in self.prefs['pinned']:d.ellipse((x+13,y-20,x+20,y-13),'#ffe5a1',outline='#112846')
        for i,key in enumerate(('Back','Home','Recent')):hit(i*80,280,80,40,key)
        d.line([(43,293),(36,300),(43,307)],soft,2)
        d.rounded_rectangle((112,292,128,308),6,outline=soft,width=2)
        for x in (194,200,206):d.line((x,293,x,306),soft,2)
        return im

class PocketAlpha2(Pocket20):
    cover=False
    def ask_pin(self,mode):
        super().ask_pin(mode)
        self.cover=mode=='Unlock'
    def display_idle(self):
        prev=self.cover
        if self.pinmode=='Unlock' and not self.cover and time.monotonic()-self.last_touch>=20:
            self.cover=True;self.digits='';self.buttons=[]
        changed=super().display_idle()
        return changed or prev!=self.cover
    def locked_view(self):
        return self.cover or (not self.pinmode and self.page=='Lock' and not self.alarm and not self.cal_notice)
    def gesture(self,a,b):
        self.tick();self.guard()
        if self.locked_view():
            dx=b[0]-a[0];dy=b[1]-a[1]
            if (dy < -42 and abs(dy)>abs(dx)) or (max(abs(dx),abs(dy))<23 and a[1]>=230):
                if self.pinmode=='Unlock':
                    self.cover=False;self.buttons=[];self.last_touch=time.monotonic()
                elif not self.sec:
                    self.page=self.lock_return;self.lock_return='Home';self.guard()
            return
        super().gesture(a,b)
    def draw(self):
        self.tick();self.guard()
        if not self.locked_view():return super().draw()
        im=nature_wallpaper(self.light).copy();d=NatureDraw(im,self.colors)
        self.buttons=[(0,230,240,320,'unlock')]
        def label(x,y,s,size=13,col='white',a='mm'):
            d.text((x,y),s,font=font(size),anchor=a,fill=col,stroke_width=1,stroke_fill='#254f57')
        label(10,14,'PocketPi',11,'#ddecff','lm')
        label(230,14,'Wi-Fi' if self.radio20()[0] else 'Offline',11,'#ddecff','rm')
        d.arc((115,9,125,22),180,360,'white',2)
        d.rounded_rectangle((112,15,128,25),3,fill='white')
        d.line((120,18,120,22),'#294373',2)
        label(120,51,time.strftime('%H:%M'),46)
        label(120,79,time.strftime('%A, %d %b'),14)
        n=sum(r[2] for r in self.alerts)
        d.rounded_rectangle((16,169,223,213),10,'#28585d',outline='#85ada7')
        d.arc((32,182,46,196),180,360,'#adcfff',2)
        d.line((32,189,32,193,30,196,48,196,46,193,46,189),'#adcfff',2)
        d.ellipse((38,198,40,200),'#adcfff')
        label(57,190,(str(n) if n else 'No')+' notification'+('' if n==1 else 's'),15,'white','lm')
        if self.alarm or self.cal_notice:label(120,229,'Timer finished' if self.alarm else 'Reminder due',13,'#ffd39e')
        elif self.deadline is not None:
            h,rest=divmod(max(0,math.ceil(self.deadline-time.monotonic())),3600)
            label(120,229,f'Timer   {h:02}:{rest//60:02}:{rest%60:02}',13,'#c3dfff')
        d.line([(112,261),(120,254),(128,261)],'#d6e9ff',2)
        label(120,279,'Swipe up for PIN' if self.sec else 'Swipe up to unlock',14)
        d.rounded_rectangle((91,306,149,309),2,'#d6e9ff')
        return im

@lru_cache(128)
def keycap3(width,height,label,style,light,accent):
    bg,ink={'plain':('#315962','#f3fbf5'),'command':('#234650','#b4d5d0'),'on':('#85dfc2','#113531'),'go':('#247567','#ffffff')}[style]
    if light:bg,ink=('#f9fdf9','#193e43') if style=='plain' else ('#cce5dc','#285a52')
    if style=='on':bg,ink=ACCENTS[accent][1],'#12233c'
    if style=='go':bg,ink=ACCENTS[accent][0],'white'
    # Choose foreground against the actual shaded key, not a global theme flag.
    def lum(c):
        v=[x/255 for x in nature_rgb(c)]
        return sum(w*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for w,x in zip((.2126,.7152,.0722),v))
    v=lum(bg)
    if (max(v,lum(ink))+.05)/(min(v,lum(ink))+.05)<4.5:
        ink='#101d25' if (v+.05)/(lum('#101d25')+.05) >= 1.05/(v+.05) else '#ffffff'
    key=Image.new('RGB',(width,height),'#d4e8df' if light else '#122e38');d=ImageDraw.Draw(key)
    tile,mask=nature_button_tile(width-2,height-2,min(6,height//4),bg,light);key.paste(tile,(1,1),mask)
    z=16 if len(label)==1 else 13
    while z>10 and d.textlength(label,font=font(z))>width-5:z-=1
    if label=='⌫':
        x=width//2;y=height//2
        d.line([(x-10,y),(x-5,y-6),(x+9,y-6),(x+9,y+6),(x-5,y+6),(x-10,y)],ink,2)
        d.line((x-1,y-3,x+5,y+3),ink,1);d.line((x-1,y+3,x+5,y-3),ink,1)
    else:d.text((width//2,height//2),label,font=font(z),anchor='mm',fill=ink)
    return key

def keyboard3(ui,im,top,rows,shift,commands,ctrl=False,bottom=276):
    def cap(x,y,w,h,key,label,style):
        im.paste(keycap3(w,h,label,style,ui.light,ui.accent),(x,y))
        ui.buttons.append((x,y,x+w,y+h,key))
    if ctrl is not None and ui.page=='Terminal':
        for i,(k,l) in enumerate(zip(('esc','tab','up','down','left','right'),('Esc','Tab','↑','↓','←','→'))):
            cap(i*40,139,40,28,k,l,'command')
    for i,chars in enumerate(rows):
        y=top+(bottom-top)*i//4;h=top+(bottom-top)*(i+1)//4-y
        pad=min(15,(10-len(chars))*5);width=240-2*pad
        im.paste('#d4e8df' if ui.light else '#122e38',(0,y,240,y+h))
        for j,c in enumerate(chars):
            x=pad+j*width//len(chars);end=pad+(j+1)*width//len(chars)
            if shift:c=c.upper()
            cap(x,y,end-x,h,('char',c),c,'plain')
    x=0;y=top+(bottom-top)*3//4
    for w,k,label in commands:
        lit=k=='shift' and shift or k=='ctrl' and ctrl
        style='on' if lit else 'go' if k in ('enter','done') else 'plain' if k=='space' else 'command'
        cap(x,y,w,bottom-y,k,label,style);x+=w

def nav3(im,colors):
    im.paste(nature_gradient(240,42,nature_rgb('#34616a'),nature_rgb('#12343b')),(0,278))
    d=ImageDraw.Draw(im);c='#e7fff2'
    d.line((0,278,239,278),fill='#85aaa0')
    d.line([(44,292),(37,299),(44,306)],c,2)
    d.line([(112,299),(120,291),(128,299)],c,2)
    d.line([(114,298),(114,307),(126,307),(126,298)],c,2)
    d.rounded_rectangle((193,292,207,306),2,outline=c,width=1)
    for y in (296,300,304):d.line((196,y,204,y),c,1)

@lru_cache(32)
def badge3(k):
    if k=='AppPermissions48':k='SetApps'
    if k in ('Diagnostics46','Saver46'):k='SetSystem' if k=='Diagnostics46' else 'Profiles'
    if k in ('SetDisplay','SetCare','SetApps','SetAbout','SetBluetooth','SetProcesses','Updates','Profiles'):
        color={'SetDisplay':'#ff944d','SetCare':'#23b88d','SetApps':'#8466e2','SetAbout':'#478ce8','SetBluetooth':'#3286ee','SetProcesses':'#23b88d','Updates':'#4c92eb','Profiles':'#dc8332'}[k]
        im=Image.new('RGBA',(64,64));d=ImageDraw.Draw(im);w='white'
        d.rounded_rectangle((1,1,62,62),21,fill=color)
        if k=='SetDisplay':
            d.ellipse((21,21,43,43),w)
            for i in range(8):
                a=i*math.pi/4
                d.line([tuple(32+t*f(a) for f in (math.cos,math.sin)) for t in (15,22)],w,4)
        elif k=='SetApps':
            for x in (14,35):
                for y in (14,35):d.rounded_rectangle((x,y,x+14,y+14),4,w)
        elif k=='SetAbout':
            d.ellipse((28,12,36,20),w);d.rounded_rectangle((29,26,35,50),3,w)
        elif k=='SetBluetooth':d.line([(17,20),(43,42),(31,52),(31,12),(43,22),(17,44)],w,4)
        elif k=='Updates':
            d.arc((12,12,52,52),-40,254,w,4);d.line((32,15,32,40),w,4);d.line([(23,32),(32,41),(41,32)],w,4)
        elif k=='Profiles':d.polygon([(38,9),(15,36),(29,36),(24,55),(49,26),(36,26)],w)
        else:d.line([(9,33),(20,33),(26,17),(35,48),(42,27),(46,33),(55,33)],w,5,joint='curve')
    else:
        name={'SetConnections':'Wi-Fi','SetSound':'Music','SetDate':'Clock','SetSystem':'Settings','Storage':'Files','Security':'Lock','SetZones':'Clock'}.get(k,k)
        im=tile20(name if name in Pocket20.defaults20 or name.startswith('App:') else 'Settings')
    return im.resize((28,28),Image.Resampling.LANCZOS)

class PocketAlpha3(PocketAlpha2):
    settings_pages=PocketAlpha2.settings_pages+('SetSearch',)
    query3=''
    results3=0
    entries3=(('SetConnections','Connections','internet network wireless'),('Wi-Fi','Wi-Fi','wifi internet network'),('SetBluetooth','Bluetooth','connect pair devices'),('SetDisplay','Display','brightness dim timeout'),('SetSound','Sound','audio volume mute speaker notification startup keyboard'),('Appearance','Appearance','theme light dark color colour accent animations motion transitions'),('SetDate','Date and time','clock zone'),('SetCare','Device care','system'),('SetProcesses','Process manager','cpu memory ram'),('Profiles','Power mode','performance battery'),('Security','Security','pin lock password'),('Storage','Storage','files cache cleanup'),('Updates','Update Center','firmware restore rollback'),('SetApps','Applications','apps drawer notifications'),('SetSystem','System information','hardware linux'),('SetAbout','About PocketPi','version device'))
    def matches3(self):
        q=self.query3.lower()
        return sorted([entry for entry in self.entries3 if q in ' '.join(entry[1:]).lower()],key=lambda e:not e[1].lower().startswith(q))
    def search3(self):
        self.buttons=[];im=backdrop(self.light,self.accent).copy();d=ImageDraw.Draw(im)
        d.rounded_rectangle((6,5,233,39),16,fill=self.colors['card'])
        d.text((17,22),self.query3+'|' if self.query3 else 'Search settings',font=font(15),anchor='lm',fill=self.colors['ink'])
        d.text((213,22),'×',font=font(23),anchor='mm',fill=self.colors['ink'])
        self.buttons.append((191,1,238,41,'clear'))
        items=self.matches3()
        self.results3=max(0,min(self.results3,(len(items)-1)//2))
        for i,(k,name,_) in enumerate(items[self.results3*2:self.results3*2+2]):
            y=43+i*38;pic=badge3(k);im.paste(pic,(10,y+4),pic)
            d.text((45,y+18),name,font=font(14),fill=self.colors['ink'],anchor='lm')
            self.buttons.append((4,y,197,y+37,k))
        if not items:d.text((120,76),'No matches',font=font(15),anchor='mm',fill=self.colors['sub'])
        if len(items)>2:
            for y,k,label in [(43,'prev','↑'),(81,'next','↓')]:
                d.rounded_rectangle((199,y,235,y+35),11,fill=self.colors['faint'])
                d.text((217,y+17),label,font=font(18),anchor='mm',fill=self.colors['accent'])
                self.buttons.append((198,y,238,y+37,k))
        keyboard3(self,im,122,('qwertyuiop','asdfghjkl','zxcvbnm'),False,[(58,'clear','Clear'),(116,'space','Space'),(66,'del','⌫')])
        self.buttons.extend([(i*80,278,i*80+80,320,key) for i,key in enumerate(('Back','Home','Recent'))])
        nav3(im,self.colors);self.task_capture(im);return im
    def gesture(self,a,b):
        self.guard()
        if not (self.pinmode or self.alarm or self.cal_notice):
            tap=max(abs(a[0]-b[0]),abs(a[1]-b[1]))<23
            k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
            if self.page=='Settings' and tap and k=='SetSearch':
                self.query3='';self.results3=0;self.settings_error=''
            if self.page=='SetSearch':
                if not tap and 40<=a[1]<120 and abs(a[1]-b[1])>30:
                    self.results3+=1 if b[1]<a[1] else -1;return
                if tap:
                    if k in ('prev','next'):self.results3+=1 if k=='next' else -1;return
                    if k in ('clear','del','space') or isinstance(k,tuple):
                        if k=='clear':self.query3=''
                        elif k=='del':self.query3=self.query3[:-1]
                        else:self.query3=(self.query3+(' ' if k=='space' else k[1]))[:16]
                        self.results3=0;return
            if self.page in self.extras and tap and k=='Recent' and not self.action:
                self.openapp('Recent');return
        super().gesture(a,b)
    def draw(self):
        self.tick();self.guard()
        if self.page=='SetSearch' and not (self.pinmode or self.alarm or self.cal_notice):return self.search3()
        im=super().draw()
        if self.pinmode or self.alarm or self.cal_notice or self.page in ('Lock','Zero'):return im
        if self.page in self.extras and not self.action:
            self.buttons=[b for b in self.buttons if b[1]<278]+[(i*80,278,i*80+80,320,key) for i,key in enumerate(('Back','Home','Recent'))]
        if all(any(t>=278 and key==n for _,t,_,_,key in self.buttons) for n in ('Back','Home','Recent')):nav3(im,self.colors)
        return im
    def touch_feedback3(self,x,y,frame):
        if self.pinmode or self.alarm or self.cal_notice or self.page in ('Zero','Lock','WifiInput'):return None
        for l,t,r,b,k in self.buttons:
            if l<=x<r and t<=y<b:
                if not ((t>=278 and k in ('Back','Recent','Home')) or (isinstance(k,tuple) and k[0]=='char')):return None
                feedback=frame.copy()
                ImageDraw.Draw(feedback).rounded_rectangle((l+1,t+1,r-2,b-2),7,outline='#a8dbff',width=2)
                return feedback
        return None

class PocketBeta(PocketAlpha3):
    def may_animate(self):
        return self.motion and not (self.pinmode or self.cover or self.screen_blank or self.alarm or self.cal_notice or self.page in ('Zero','Terminal','Lock','WifiInput','BtDevice','Confirm','SetConfirm','FileCopy'))
    def view_key(self):
        if self.may_animate():return (self.page,self.index if self.page=='Home' else self.alert_mode if self.page=='Quick' else None)
    def transition_from(self,old,a,b):
        new=self.view_key()
        if not old or not new or new==old:return None
        if old[0]==new[0]=='Home':return 'left' if b[0]<a[0] else 'right'
        if new[0]=='Quick' or old[0]=='Apps' and new[0]=='Home':return 'down'
        if old[0]=='Quick' or new[0]=='Apps':return 'up'
        return 'right' if new[0]=='Home' or a[1]>=278 and a[0]<80 else 'left'

@lru_cache(24)
def photo21(entry,small):
    path,stamp,size=entry
    try:
        if size>32*1024**2 or path.is_symlink() or not path.is_file():return
        with Image.open(path,formats=['JPEG','PNG','WEBP','BMP','GIF']) as src:
            if src.width*src.height>20000000:return
            src.draft('RGB',(150,150) if small else (480,480))
            src.thumbnail((240,240) if small else (560,560),Image.Resampling.BILINEAR)
            pic=ImageOps.exif_transpose(src).convert('RGBA')
            bg=Image.new('RGB',pic.size,'#16171c');bg.paste(pic,mask=pic.getchannel('A'))
            return ImageOps.fit(bg,(74,88)) if small else bg
    except Exception:return None


def effect21(pic,tone):
    from PIL import ImageEnhance
    if tone==1:return ImageEnhance.Brightness(pic).enhance(1.25)
    if tone==2:return ImageEnhance.Color(pic).enhance(0)
    if tone==3:
        r,g,b,*alpha=pic.split()
        return Image.merge(pic.mode,(r.point(lambda n:min(255,n*1.13)),g,b.point(lambda n:n*.82),*alpha))
    return pic

class Pocket21(PocketBeta):
    def __init__(self,*args):
        super().__init__(*args)
        self.photos=[];self.album=None;self.view21='Pictures';self.pos21=0;self.zoom21=False
        self.album_pos=0;self.partial21=False
        self.gallery_folders21()
        self.favourites21();self.onlyfav=False;self.saving21=None;self.reset21()
    def favourites21(self):
        self.favfile=self.home/'.pocket-favourites.json'
        self.favs=set();self.faverror=False
        if self.favfile.exists():
            try:
                with self.favfile.open('rb') as f:data=json.loads(f.read(2097153))
                if not isinstance(data,list) or not all(isinstance(s,str) for s in data):raise ValueError()
                self.favs=set(data)
            except Exception:self.faverror=True
    def toggle21(self,path):
        new=self.favs^{str(path)}
        tmp=None
        try:
            if self.faverror:raise ValueError()
            data=json.dumps(sorted(new))
            if len(data)>2097152:raise ValueError()
            with tempfile.NamedTemporaryFile('w',dir=self.home,delete=False) as f:
                tmp=f.name;f.write(data);f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.favfile);self.favs=new
            if self.onlyfav:
                self.onlyfav=False;self.pos21=self.photos.index(next(e for e in self.photos if e[0]==path))
        except (ValueError,OSError):
            self.notice21='Favourites unavailable'
            if tmp:
                try:os.unlink(tmp)
                except OSError:pass
    def reset21(self):
        self.turn21=0;self.crop21=(0,0,1,1);self.tone21=0
        self.box21=None;self.notice21=''
    def write21(self,item,turn,crop,tone):
        tmp=None
        try:
            path,stamp,size=item
            out=self.home/'Pictures'/'Edits'
            if out.parent.is_symlink() or out.is_symlink():raise ValueError('Unsafe folder')
            out.mkdir(exist_ok=True)
            if path.is_symlink() or path.resolve()!=path or size>32*1024**2:raise ValueError('Check file')
            with path.open('rb') as handle:
                st=os.fstat(handle.fileno())
                if (st.st_mtime_ns,st.st_size)!=(stamp,size):raise ValueError('Source changed')
                with Image.open(handle,formats=['JPEG','PNG','WEBP','BMP','GIF']) as src:
                    if src.width*src.height>20000000:raise ValueError('Too large')
                    pic=ImageOps.exif_transpose(src)
            if turn:pic=pic.transpose((Image.Transpose.ROTATE_270,Image.Transpose.ROTATE_180,Image.Transpose.ROTATE_90)[turn-1])
            w,h=pic.size
            if crop!=(0,0,1,1):
                x,y,r,b=crop
                pic=pic.crop((int(x*w),int(y*h),math.ceil(r*w),math.ceil(b*h)))
            pic=pic.convert('RGBA' if 'A' in pic.getbands() or 'transparency' in pic.info else 'RGB')
            pic=effect21(pic,tone);pic.info.clear()
            with tempfile.NamedTemporaryFile(dir=out,prefix='.saving-',delete=False) as f:
                tmp=Path(f.name);pic.save(f,format='PNG',compress_level=1);f.flush();os.fsync(f.fileno())
                if f.tell()>32*1024**2:raise ValueError('Crop to reduce size')
            dest=out/('Edit-'+time.strftime('%Y%m%d-%H%M%S')+'-'+tmp.name[-8:]+'.png')
            os.link(tmp,dest)
            self.result21=dest
        except Exception as exc:
            print('[Gallery] Save failed',exc,flush=True)
            self.result21=str(exc) if isinstance(exc,ValueError) else 'Cannot save copy'
        finally:
            if tmp:
                try:tmp.unlink()
                except OSError:pass
    def editkey21(self,key,a,b):
        if self.saving21:return
        self.notice21=''
        if key=='Back':self.view21='Photo'
        elif key=='reset':self.reset21()
        elif key=='tone':self.tone21=(self.tone21+1)%4
        elif key=='rotate':
            self.turn21=(self.turn21+1)%4
            l,t,r,h=self.crop21;self.crop21=(round(1-h,8),l,round(1-t,8),r)
        elif key=='crop' and self.box21:
            x,y,w,h=self.box21
            l,r=sorted(max(0,min(1,(pt[0]-x)/w)) for pt in (a,b))
            t,bottom=sorted(max(0,min(1,(pt[1]-y)/h)) for pt in (a,b))
            if (r-l)*w>=14 and (bottom-t)*h>=14:self.crop21=(l,t,r,bottom)
            else:self.notice21='Drag a larger box'
        elif key=='save':
            import threading
            self.result21=None
            job=threading.Thread(target=self.write21,args=(self.group21()[self.pos21],self.turn21,self.crop21,self.tone21))
            job.start();self.saving21=job
    def editor21(self,im,d,text,hit,ink,accent,card):
        pic=photo21(self.group21()[self.pos21],False)
        text(120,16,self.notice21 or ('Saving copy…' if self.saving21 else 'Drag on photo to crop'),14)
        if pic:
            pic=effect21(pic.rotate(-90*self.turn21,expand=True),self.tone21)
            pic.thumbnail((232,159),Image.Resampling.LANCZOS)
            w,h=pic.size;x=(240-w)//2;y=32+(159-h)//2
            self.box21=(x,y,w,h);im.paste(pic,(x,y));hit(x,y,x+w,y+h,'crop')
            l,t,r,b=self.crop21
            if (l,t,r,b)!=(0,0,1,1):
                l,t,r,b=int(l*w),int(t*h),math.ceil(r*w),math.ceil(b*h)
                shade=Image.new('RGBA',(w,h),(0,0,0,155));q=ImageDraw.Draw(shade)
                q.rectangle((l,t,r-1,b-1),fill=(0,0,0,0),outline='white',width=2)
                for f in (1/3,2/3):
                    i=l+(r-l)*f;j=t+(b-t)*f
                    q.line((i,t,i,b-1),(255,255,255,120));q.line((l,j,r-1,j),(255,255,255,120))
                im.paste(shade,(x,y),shade)
        if not self.saving21:
            for i,(key,label) in enumerate([('rotate','↻ Rotate'),('tone',['Original','Bright','B&W','Warm'][self.tone21]),('reset','Reset'),('save','Save copy')]):
                x=5+(i%2)*117;y=196+(i//2)*41
                d.rounded_rectangle((x,y,x+112,y+36),16,accent if i==3 else card)
                text(x+56,y+18,label,14,self.colors['nav'] if i==3 else ink);hit(x,y,x+113,y+38,key)
    def gallery_folders21(self):
        roots=[]
        for name in ('Pictures','DCIM','Downloads'):
            folder=self.home/name
            try:
                if folder.is_symlink():
                    print(f'[Gallery] Skipping symbolic link {folder}',flush=True)
                    continue
                folder.mkdir(mode=0o755,exist_ok=True)
                if not folder.is_symlink() and folder.is_dir():roots.append(folder)
            except OSError as exc:
                print(f'[Gallery] Cannot prepare {folder}: {exc}',flush=True)
        return roots
    def scan21(self):
        self.photos=[];self.partial21=False;count=0;self.onlyfav=False;self.notice21=""
        for root in self.gallery_folders21():
            for parent,dirs,files in os.walk(root):
                dirs[:]=[x for x in dirs if not x.startswith('.') and not (Path(parent)/x).is_symlink()]
                count+=len(dirs)+len(files)
                for f in files:
                    path=Path(parent)/f
                    if f.startswith('.') or path.suffix.lower() not in ('.jpg','.jpeg','.png','.bmp','.gif','.webp'):continue
                    try:
                        if path.is_symlink() or not path.is_file():continue
                        st=path.stat();self.photos.append((path,st.st_mtime_ns,st.st_size))
                    except OSError:continue
                    if len(self.photos)>=1000:break
                if count>=5000 or len(self.photos)>=1000:self.partial21=True;break
            if self.partial21:break
        self.photos.sort(key=lambda e:e[1],reverse=True)
        self.album=None;self.view21='Pictures';self.pos21=self.album_pos=0;self.zoom21=False
    def group21(self):
        if self.onlyfav:return [e for e in self.photos if str(e[0]) in self.favs]
        if self.view21=='Albums':return list({a[0].parent:a for a in reversed(self.photos)}.values())[::-1]
        return [e for e in self.photos if self.album is None or e[0].parent==self.album]
    def gesture(self,a,b):
        if self.page!='Gallery':return super().gesture(a,b)
        self.tick();self.guard()
        if self.page!='Gallery' or self.pinmode or self.alarm or self.cal_notice:return super().gesture(a,b)
        dx,dy=b[0]-a[0],b[1]-a[1];items=self.group21();v=self.view21
        if self.saving21:return
        self.notice21=""
        if a[1]<30 and dy>48 and dy>abs(dx):self.quick_open('Gallery');return
        key=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if v=='Edit' and key not in ('Home','Recent'):
            if key=='crop' or max(abs(dx),abs(dy))<23:self.editkey21(key,a,b)
            return
        if max(abs(dx),abs(dy))>=23:
            delta=dx if abs(dx)>abs(dy) else dy
            key='next' if delta<0 else 'prev'
        if key in ('prev','next'):
            n=1 if v=='Photo' else 6
            self.pos21=max(0,min(max(0,(len(items)-1)//n*n),self.pos21//n*n+(n if key=='next' else -n)))
            self.zoom21=False
        elif key=='Home':self.page='Home'
        elif key=='Recent':self.openapp('Recent')
        elif key=='Back':
            if v=='Photo':self.view21='Pictures';self.pos21-=self.pos21%6;self.zoom21=False
            elif self.album:self.album=None;self.view21='Albums';self.pos21=self.album_pos
            else:self.page='Home'
        elif key=='edit':self.reset21();self.view21='Edit';self.zoom21=False
        elif key=='heart':self.toggle21(items[self.pos21][0])
        elif key=='favlist':
            self.onlyfav=not self.onlyfav;self.album=None;self.pos21=0;self.view21='Pictures'
        elif key=='refresh':self.scan21()
        elif key=='zoom':self.zoom21=not self.zoom21
        elif key in ('Albums','Pictures'):self.onlyfav=False;self.album=None;self.view21=key;self.pos21=0
        elif isinstance(key,int) and key<len(items):
            if v=='Albums':
                self.album_pos=self.pos21;self.album=items[key][0].parent;self.view21='Pictures';self.pos21=0
            else:self.pos21=key;self.view21='Photo'
    def draw(self):
        if self.page!='Gallery':return super().draw()
        self.tick();self.guard()
        if self.page!='Gallery' or self.pinmode or self.alarm or self.cal_notice:return super().draw()
        im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[]
        ink,sub,accent,card=[self.colors[k] for k in ('ink','sub','accent','card')]
        def text(x,y,s,z=14,c=ink,w=220):
            s=str(s).encode('utf8','replace').decode()
            if d.textlength(s,font=font(z))>w:
                while s and d.textlength(s+'…',font=font(z))>w:s=s[:-1]
                s+='…'
            d.text((x,y),s,font=font(z),fill=c,anchor='mm')
        def hit(l,t,r,h,k):self.buttons.append((l,t,r,h,k))
        if self.saving21 and not self.saving21.is_alive():
            self.saving21=None
            if isinstance(self.result21,Path):
                dest=self.result21;self.scan21()
                self.notice21='Saved to Pictures/Edits'
                for n,entry in enumerate(self.photos):
                    if entry[0]==dest:self.pos21=n;self.view21='Photo';break
            else:self.notice21=self.result21
        v=self.view21;items=self.group21();j=self.pos21
        if v=='Edit':
            self.editor21(im,d,text,hit,ink,accent,card)
            for i,k in enumerate(('Back','Home','Recent')):hit(i*80,278,i*80+80,320,k)
            nav3(im,self.colors);self.task_capture(im);return im
        if v=='Photo' and items:
            item=items[j];pic=photo21(item,False)
            if self.notice21:text(120,18,self.notice21,14,ink,215)
            else:
                text(102,10,item[0].name,13,ink,190)
                text(102,26,time.strftime('%d %b %Y',time.localtime(item[1]/1e9)),10,sub)
            d.rectangle((0,36,239,233),'black')
            if pic:
                area=(240,198)
                p=(ImageOps.fit if self.zoom21 else ImageOps.contain)(pic,area)
                im.paste(p,((240-p.width)//2,36+(198-p.height)//2))
                hit(0,36,240,234,'zoom')
            else:text(120,132,'Unsupported or too large',14,'white')
            fav=str(item[0]) in self.favs
            text(60,255,'♥' if fav else '♡',24,'#ff5977' if fav else ink);hit(38,234,82,278,'heart')
            text(113,255,f'{j+1}/{len(items)}',12,sub,62)
            if pic:
                d.rounded_rectangle((150,237,199,273),16,card)
                text(175,255,'Edit',14,accent);hit(150,234,200,278,'edit')
        else:
            title='Favourites' if self.onlyfav else self.album.name if self.album else 'Gallery'
            text(86,23,title,17,ink,104);text(142,23,str(len(items))+('+' if self.partial21 else ''),11,sub,31)
            text(176,23,'♥' if self.onlyfav else '♡',23,'#ff5977' if self.onlyfav else ink);hit(158,0,196,46,'favlist')
            text(217,23,'↻',23,accent);hit(196,0,240,46,'refresh')
            if self.album:text(15,22,'‹',26,accent);hit(0,0,30,46,'Back')
            for i,item in enumerate(items[j:j+6]):
                x=5+i%3*78;y=47+i//3*92
                pic=photo21(item,True)
                mask=Image.new('L',(74,88));ImageDraw.Draw(mask).rounded_rectangle((0,0,73,87),9,255)
                im.paste(pic or Image.new('RGB',(74,88),card),(x,y),mask)
                if not pic:text(x+37,y+38,'?',21,sub)
                if v!='Albums' and str(item[0]) in self.favs:
                    d.ellipse((x+48,y+4,x+70,y+26),'#22182c');text(x+59,y+15,'♥',15,'#ff5977')
                if v=='Albums':
                    d.rounded_rectangle((x,y+60,x+73,y+87),7,'#171923')
                    text(x+37,y+74,item[0].parent.name,11,'white',68)
                hit(x,y,x+74,y+88,j+i)
            if not items:
                logo=tile20('Gallery');im.paste(logo,(100,81),logo)
                text(120,145,'No favourites yet' if self.onlyfav else 'No pictures yet',17);text(120,174,'Open a picture and tap ♡' if self.onlyfav else 'Add photos to ~/Pictures',13,sub)
                if not self.onlyfav:text(120,193,'then tap refresh',13,sub)
            for i,k in enumerate(('Pictures','Albums')):
                x=79+i*82
                if k==v:d.rounded_rectangle((x-39,237,x+39,273),18,card)
                text(x,255,k,14,accent if v==k else sub);hit(x-40,234,x+40,278,k)
        for x,k,s in [(18,'prev','‹'),(222,'next','›')]:
            if (j>0 if k=='prev' else j+(1 if v=='Photo' else 6)<len(items)):
                text(x,254,s,26,accent);hit(x-18,234,x+18,278,k)
        for i,k in enumerate(('Back','Home','Recent')):hit(i*80,278,i*80+80,320,k)
        nav3(im,self.colors);self.task_capture(im);return im

class Pocket21Beta(Pocket21):
    def __init__(self,*args):
        super().__init__(*args)
        self.extra21=None;self.return21='Pictures';self.binrows=[];self.binpos=0
        self.selected21=None;self.slide_due=0;self.slide_pause=False;self.extra_msg=''
        self.binroot=self.home/'.pocket-gallery-trash'
    def scan21(self):
        super().scan21()
        self.extra21=None
    def valid21(self,p):
        return p.is_absolute() and p.resolve()==p and any(root in p.parents for root in (self.home/'Pictures',self.home/'DCIM',self.home/'Downloads'))
    def loadbin21(self):
        self.binrows=[]
        try:
            if self.binroot.is_symlink():raise ValueError('Unsafe recycle bin')
            self.binroot.mkdir(mode=0o700,exist_ok=True)
            with os.scandir(self.binroot) as entries:
                for i,e in enumerate(entries):
                    if i>=2000:break
                    if not e.is_dir(follow_symlinks=False):continue
                    folder=Path(e.path); meta=folder/'info.json';data=folder/'photo'
                    try:
                        if meta.is_symlink() or data.is_symlink() or not data.is_file():continue
                        with meta.open('rb') as f:record=json.loads(f.read(16385))
                        p=self.home/record['path']
                        if p.is_absolute() and self.valid21(p):
                            self.binrows.append((folder,p,float(record['time'])))
                    except (OSError,ValueError,TypeError,KeyError):continue
        except (OSError,ValueError):self.extra_msg='Recycle bin unavailable'
        self.binrows.sort(key=lambda r:r[2],reverse=True)
        self.binpos=min(self.binpos,max(0,(len(self.binrows)-1)//4*4))
    def trash21(self,item):
        p,stamp,size=item
        folder=None
        try:
            if not self.valid21(p) or not p.is_file():raise ValueError('Source unavailable')
            st=p.stat()
            if (st.st_mtime_ns,st.st_size)!=(stamp,size):raise ValueError('Source changed')
            if self.binroot.is_symlink():raise ValueError('Unsafe recycle bin')
            self.binroot.mkdir(mode=0o700,exist_ok=True)
            folder=Path(tempfile.mkdtemp(prefix='photo-',dir=self.binroot))
            with (folder/'info.json').open('x') as f:
                json.dump({'path':str(p.relative_to(self.home)),'time':time.time()},f)
                f.flush();os.fsync(f.fileno())
            os.rename(p,folder/'photo')
        except (OSError,ValueError) as exc:
            if folder:
                try:(folder/'info.json').unlink(missing_ok=True);folder.rmdir()
                except OSError:pass
            self.extra_msg='Could not move photo';print('[Gallery]',exc,flush=True);return False
        self.scan21();self.notice21='Moved to recycle bin';return True
    def restore21(self,record):
        folder,p,_=record
        try:
            if folder.parent!=self.binroot or self.binroot.is_symlink() or folder.is_symlink() or not self.valid21(p):raise ValueError('Folder unavailable')
            data=folder/'photo'
            if data.is_symlink() or not data.is_file():raise ValueError('Photo unavailable')
            p.parent.mkdir(parents=True,exist_ok=True)
            if not self.valid21(p):raise ValueError('Folder unavailable')
            # Keep the original filename unless it is already occupied.
            dest=p
            for n in range(1,1001):
                try:os.link(data,dest);break
                except FileExistsError:dest=p.with_name(p.stem+f' (restored {n})'+p.suffix)
            else:raise ValueError('Too many filename conflicts')
            # The new copy exists before removing the trash entry.
            data.unlink();(folder/'info.json').unlink();folder.rmdir()
            self.extra_msg='Restored '+dest.name;self.loadbin21();return True
        except (OSError,ValueError) as exc:
            print('[Gallery] Restore',exc,flush=True);self.extra_msg='Restore unavailable';return False
    def erase21(self,record):
        folder,p,_=record
        try:
            if folder.parent!=self.binroot or folder.is_symlink() or self.binroot.is_symlink() or (folder/'photo').is_symlink():raise ValueError()
            (folder/'photo').unlink();(folder/'info.json').unlink();folder.rmdir()
            self.extra_msg='Deleted permanently';self.loadbin21();return True
        except (OSError,ValueError):self.extra_msg='Delete failed';return False
    def enter21(self,key):
        self.return21=self.view21;self.extra_msg='';self.extra21=key
        if key=='Bin':self.binpos=0;self.loadbin21()
    def gesture(self,a,b):
        if self.page!='Gallery' or self.pinmode or self.alarm or self.cal_notice:return super().gesture(a,b)
        if self.extra21 is None:
            k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
            if max(abs(a[0]-b[0]),abs(a[1]-b[1]))<23 and k in ('menu21','bin21'):
                self.enter21('Menu' if k=='menu21' else 'Bin');return
            return super().gesture(a,b)
        self.tick();self.guard()
        if self.pinmode or self.alarm or self.cal_notice:return super().gesture(a,b)
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        dx,dy=b[0]-a[0],b[1]-a[1]
        if max(abs(dx),abs(dy))>=23:
            if self.extra21 not in ('Bin','Slide'):return
            k='next' if (dx if abs(dx)>abs(dy) else dy)<0 else 'prev'
        if k=='Home':self.extra21=None;self.page='Home';return
        if k=='Recent':self.extra21=None;self.openapp('Recent');return
        if k=='Back':
            self.extra21={'Detail':'Menu','Move':'Menu','BinPhoto':'Bin','Erase':'BinPhoto'}.get(self.extra21)
            return
        if self.extra21=='Menu':
            if k=='details':self.extra21='Detail'
            elif k=='slideshow':self.extra21='Slide';self.slide_due=time.monotonic()+3;self.slide_pause=False
            elif k=='trash':self.extra21='Move'
        elif self.extra21=='Move' and k=='confirm':
            self.trash21(self.group21()[self.pos21])
        elif self.extra21=='Slide':
            if k=='pause':self.slide_pause=not self.slide_pause;self.slide_due=time.monotonic()+3
            elif k in ('prev','next'):self.pos21=(self.pos21+(1 if k=='next' else -1))%len(self.group21());self.slide_due=time.monotonic()+3
        elif self.extra21=='Bin':
            if k in ('prev','next'):self.binpos=max(0,min((max(0,len(self.binrows)-1)//4)*4,self.binpos+(4 if k=='next' else -4)))
            elif isinstance(k,int) and 0<=k<len(self.binrows):self.selected21=self.binrows[k];self.extra21='BinPhoto'
        elif self.extra21=='BinPhoto':
            if k=='restore' and self.restore21(self.selected21):self.extra21='Bin'
            elif k=='erase':self.extra21='Erase'
        elif self.extra21=='Erase' and k=='confirm':
            if self.erase21(self.selected21):self.extra21='Bin'
    def draw(self):
        if self.page!='Gallery' or self.pinmode or self.alarm or self.cal_notice:
            if self.extra21=='Slide':self.extra21=None
            return super().draw()
        self.guard()
        if self.pinmode:return super().draw()
        if not self.extra21:
            im=super().draw()
            if self.page!='Gallery' or self.pinmode or self.alarm or self.cal_notice:return im
            d=NatureDraw(im,self.colors);ink=self.colors['ink'];card=self.colors['card']
            if self.view21=='Photo' and self.group21():
                d.rounded_rectangle((204,2,237,34),9,card);d.text((221,17),'⋮',font=font(20),fill=ink,anchor='mm');self.buttons.append((202,0,240,36,'menu21'))
            elif self.view21 in ('Pictures','Albums') and not self.album:
                d.rounded_rectangle((1,5,29,39),9,card)
                d.rectangle((9,17,21,29),outline=ink,width=2);d.line((7,14,23,14),ink,2);d.line((13,11,17,11),ink,2)
                self.buttons.append((0,0,30,46,'bin21'))
            return im
        im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[]
        ink,sub,accent,card=[self.colors[k] for k in ('ink','sub','accent','card')]
        def text(x,y,s,z=14,c=ink,w=220):
            s=str(s).encode('utf8','replace').decode()
            if d.textlength(s,font=font(z))>w:
                while s and d.textlength(s+'…',font=font(z))>w:s=s[:-1]
                s+='…'
            d.text((x,y),s,font=font(z),fill=c,anchor='mm')
        def button(x,y,w,h,k,label,c=ink):
            d.rounded_rectangle((x,y,x+w-1,y+h-1),12,card);text(x+w//2,y+h//2,label,14,c,w-8)
            self.buttons.append((x,y,x+w,y+h,k))
        def imagebox(pic,y,h):
            if pic:
                p=ImageOps.contain(pic,(236,h));im.paste(p,((240-p.width)//2,y+(h-p.height)//2))
            else:text(120,y+h//2,'Preview unavailable',13,sub)
        v=self.extra21
        if v=='Menu':
            text(120,24,'Photo options',20)
            for i,(key,label) in enumerate((('slideshow','Play slideshow'),('details','Photo details'),('trash','Move to recycle bin'))):button(8,54+i*55,224,48,key,label,'#ff8499' if key=='trash' else ink)
            text(120,242,self.extra_msg,12,sub)
        elif v=='Detail':
            path,stamp,size=self.group21()[self.pos21]
            text(120,23,'Details',21);imagebox(photo21(self.group21()[self.pos21],True),42,83)
            dimensions='Unavailable';fmt=path.suffix.upper().lstrip('.')
            try:
                with Image.open(path,formats=['JPEG','PNG','WEBP','BMP','GIF']) as pic:dimensions=f'{pic.width} × {pic.height}';fmt=pic.format
            except Exception:pass
            for i,(label,value) in enumerate((('Name',path.name),('Format',fmt+' · '+dimensions),('Size',f'{size/1024:.1f} KB'),('Modified',time.strftime('%d %b %Y %H:%M',time.localtime(stamp/1e9))),('Folder',str(path.parent.relative_to(self.home))))):
                y=137+i*27;text(43,y,label,11,sub,75);text(158,y,value,12,ink,151)
        elif v=='Slide':
            items=self.group21()
            if not items:self.extra21=None;return super().draw()
            if not self.slide_pause and time.monotonic()>=self.slide_due:self.pos21=(self.pos21+1)%len(items);self.slide_due=time.monotonic()+3
            text(120,19,f'Slideshow  {self.pos21+1}/{len(items)}',14)
            d.rectangle((0,32,239,231),'black');imagebox(photo21(items[self.pos21],False),32,200)
            button(5,237,51,37,'prev','‹');button(62,237,116,37,'pause','Play' if self.slide_pause else 'Pause');button(184,237,51,37,'next','›')
        elif v=='Move' or v=='Erase':
            text(120,45,'Move to recycle bin?' if v=='Move' else 'Delete permanently?',18)
            text(120,84,'You can restore this photo.' if v=='Move' else 'This cannot be undone.',13,sub)
            text(120,119,self.extra_msg,13,sub)
            button(8,183,106,45,'Back','Cancel');button(126,183,106,45,'confirm','Move' if v=='Move' else 'Delete','#ff8499')
        elif v=='Bin':
            text(120,22,'Recycle bin',22);text(120,43,f'{len(self.binrows)} photos',12,sub)
            for i,(folder,p,stamp) in enumerate(self.binrows[self.binpos:self.binpos+4]):
                y=60+i*43
                button(7,y,226,39,self.binpos+i,p.name)
            if not self.binrows:text(120,137,'Recycle bin is empty',15,sub)
            text(120,238,self.extra_msg or 'Kept until you delete them',11,sub)
            if self.binpos:button(7,248,60,27,'prev','‹')
            if self.binpos+4<len(self.binrows):button(173,248,60,27,'next','›')
        elif v=='BinPhoto':
            folder,p,stamp=self.selected21
            text(120,20,p.name,14)
            try:
                data=folder/'photo';stat=data.stat();pic=photo21((data,stat.st_mtime_ns,stat.st_size),False)
            except OSError:pic=None
            imagebox(pic,40,170);text(120,222,self.extra_msg or 'Restore to original folder',12,sub)
            button(7,238,110,36,'restore','Restore',accent);button(123,238,110,36,'erase','Delete','#ff8499')
        for i,k in enumerate(('Back','Home','Recent')):self.buttons.append((i*80,278,i*80+80,320,k))
        nav3(im,self.colors);self.task_capture(im);return im

class MusicEngine22:
    """Local-file playback. No downloads, streaming, or bundled music."""
    def __init__(self):
        self.proc=None;self.tmp=None;self.sockpath=None;self.path=None
        self.position=0.;self.duration=0.;self.paused=False;self.volume=15
        self.error='';self.next_poll=0;self.muted=False;self.volume_pending=False;self.held=False
    def effective_volume(self):return 0 if self.muted else self.volume
    def stop(self):
        if self.proc:
            try:
                if self.proc.poll() is None:self.proc.terminate();self.proc.wait(timeout=.6)
            except sp.TimeoutExpired:
                self.proc.kill();self.proc.wait(timeout=1)
            except OSError:pass
        self.proc=None
        if self.tmp:self.tmp.cleanup();self.tmp=None
        self.sockpath=None;self.position=0.;self.duration=0.;self.paused=False;self.held=False
    def release_for_test(self):
        if not self.proc or self.proc.poll() is not None:return
        pos,dur=self.position,self.duration
        result=self.ipc(['get_property','time-pos'],['get_property','duration'])
        def number(index,fallback):
            v=result.get(index,{}).get('data')
            return max(0,float(v)) if type(v) in (float,int) and math.isfinite(v) else fallback
        pos,dur=number(1,pos),number(2,dur)
        self.stop()
        self.position=pos;self.duration=dur;self.paused=True;self.held=True
    def start(self,path,start_at=0):
        self.stop();self.error='';self.path=Path(path)
        if not shutil.which('mpv'):self.error='Install mpv in PuTTY';return False
        if not Path('/proc/asound/PocketPiI2S').exists():self.error='I2S audio card missing';return False
        if self.path.is_symlink() or not self.path.is_file():self.error='Track missing';return False
        try:
            self.tmp=tempfile.TemporaryDirectory(prefix='pocket-music-')
            self.sockpath=str(Path(self.tmp.name)/'mpv.sock')
            self.proc=sp.Popen(['mpv','--no-config','--no-video','--audio-display=no','--no-ytdl','--no-load-scripts','--input-terminal=no','--msg-level=all=warn','--ao=alsa','--audio-format=s16','--audio-samplerate=48000','--audio-channels=stereo','--audio-device=alsa/plughw:CARD=PocketPiI2S,DEV=0','--volume='+str(self.effective_volume()),'--volume-max=100','--input-ipc-server='+self.sockpath,'--start='+str(max(0,float(start_at))),'--',str(self.path)],stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=None)
            self.next_poll=time.monotonic()+.35
            return True
        except OSError:
            print('[Music] Cannot start player',flush=True);self.stop();self.error='Cannot start audio player';return False
    def ipc(self,*commands):
        import socket
        if not self.sockpath:return {}
        result={};buf=b''
        try:
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
                sock.settimeout(.08);sock.connect(self.sockpath)
                sock.sendall(b''.join((json.dumps({'command':c,'request_id':i})+'\n').encode() for i,c in enumerate(commands,1)))
                end=time.monotonic()+.1
                while len(result)<len(commands) and time.monotonic()<end:
                    data=sock.recv(8192)
                    if not data:break
                    buf+=data
                    if len(buf)>65536:break
                    while b'\n' in buf:
                        line,buf=buf.split(b'\n',1)
                        obj=json.loads(line)
                        if obj.get('request_id') in range(1,len(commands)+1):result[obj['request_id']]=obj
        except (OSError,ValueError):pass
        return result
    def poll(self):
        if not self.proc:return None
        code=self.proc.poll()
        if code is not None:
            self.stop()
            if code!=0:
                print(f'[Music] mpv exited with {code}',flush=True);self.error='Audio playback failed';return 'failed'
            return 'ended'
        if time.monotonic()<self.next_poll:return None
        self.next_poll=time.monotonic()+.8
        if self.volume_pending:self.apply_volume()
        result=self.ipc(['get_property','time-pos'],['get_property','duration'],['get_property','pause'])
        for i,key in enumerate(('position','duration','paused'),1):
            value=result.get(i,{}).get('data')
            if key=='paused':
                if isinstance(value,bool):self.paused=value
            elif isinstance(value,(int,float)) and math.isfinite(value):setattr(self,key,max(0,float(value)))
        return 'update'
    def pause(self):
        if self.ipc(['set_property','pause',not self.paused]).get(1,{}).get('error')=='success':self.paused=not self.paused
    def seek(self,f):
        if self.duration>0:
            target=max(0,min(.999,f))*self.duration
            if self.held or self.ipc(['seek',target,'absolute+exact']).get(1,{}).get('error')=='success':self.position=target
    def apply_volume(self):
        self.volume_pending=bool(self.proc and self.ipc(['set_property','volume',self.effective_volume()]).get(1,{}).get('error')!='success')
    def setvol(self,v):
        self.volume=max(0,min(100,int(v)))
        self.apply_volume()

def sound_pcm(kind,level):
    # Single short, quiet diagnostic/notification tone, not a music track.
    rate=48000
    hz,seconds={'startup':(660,.12),'alert':(740,.15),'key':(1000,.025),'test':(440,.35)}[kind]
    n=round(rate*seconds);peak=round(900*max(0,min(100,level))/100)
    pcm=bytearray()
    for i in range(n):
        envelope=min(1,i/240,(n-1-i)/240)
        v=round(peak*max(0,envelope)*math.sin(2*math.pi*hz*i/rate))
        pcm.extend(struct.pack('<hh',v,v))
    return bytes(pcm)

class NativeSound:
    def __init__(self):self.proc=None;self.last=0;self.deadline=0
    def stop(self):
        p=self.proc;self.proc=None
        if p:
            try:
                if p.poll() is None:p.terminate();p.wait(timeout=.2)
            except sp.TimeoutExpired:
                p.kill()
                try:p.wait(timeout=.2)
                except sp.TimeoutExpired:pass
            except OSError:pass
    def play(self,kind,level):
        if self.proc and self.proc.poll() is None:return 'Sound busy'
        self.stop()
        if level<=0:return 'Volume is muted or zero'
        if time.monotonic()-self.last<.12:return 'Sound busy'
        if not shutil.which('aplay'):return 'aplay unavailable'
        if not Path('/proc/asound/PocketPiI2S').exists():return 'I2S card unavailable'
        try:
            with tempfile.TemporaryFile() as source:
                source.write(sound_pcm(kind,level));source.seek(0)
                self.proc=sp.Popen(['aplay','-q','-N','-D','plughw:CARD=PocketPiI2S,DEV=0','-t','raw','-f','S16_LE','-r','48000','-c','2'],stdin=source,stdout=sp.DEVNULL,stderr=None)
            self.last=time.monotonic();self.deadline=self.last+3
            return 'Playing test tone' if kind=='test' else ''
        except OSError:return 'Sound unavailable'
    def poll(self):
        if self.proc and self.proc.poll() is not None:
            code=self.proc.returncode;self.proc=None
            return 'Audio output unavailable' if code else 'Test completed'
        if self.proc and time.monotonic()>self.deadline:
            self.stop();return 'Audio device timed out'

def local_music_info(path):
    # Only inspect the user's local files. No lookup, artwork download or network requests.
    import io
    tags={};art=None
    def cover(source):
        try:
            with Image.open(source,formats=['JPEG','PNG','WEBP']) as im:
                if im.width*im.height>8000000:return None
                return ImageOps.fit(im.convert('RGB'),(76,76),Image.Resampling.LANCZOS)
        except (OSError,ValueError,Image.DecompressionBombError):return None
    # Optional embedded tags/art, if python3-mutagen is already installed.
    try:
        if path.stat().st_size<=256*1024**2:
            import mutagen
            obj=mutagen.File(path,easy=True)
            if obj and obj.tags:
                for k in ('title','artist','album'):
                    vals=obj.tags.get(k,[])
                    if vals and isinstance(vals[0],str):tags[k]=vals[0].strip()[:160]
            obj=mutagen.File(path)
            pics=[]
            if obj:
                pics.extend(getattr(obj,'pictures',[]))
                if obj.tags:
                    pics.extend(v for k,v in obj.tags.items() if str(k).startswith('APIC'))
                    pics.extend(obj.tags.get('covr',[]))
            for pic in pics[:4]:
                data=getattr(pic,'data',pic)
                if isinstance(data,bytes) and len(data)<=8*1024**2:
                    art=cover(io.BytesIO(data))
                    if art:break
    except Exception:pass
    if art is None:
        for filename in (path.stem+'.jpg',path.stem+'.png','cover.jpg','cover.png','folder.jpg','folder.png'):
            p=path.parent/filename
            try:
                if not p.is_symlink() and p.is_file() and p.stat().st_size<=8*1024**2:
                    art=cover(p)
                    if art:break
            except OSError:pass
    return tags,art

class Pocket22(Pocket21Beta):
    def __init__(self,*args):
        super().__init__(*args)
        self.music=MusicEngine22();self.music_items=[];self.music_offset=0
        self.music_view='Tracks';self.music_index=0;self.music_repeat=0
        self.music_filter='all';self.music_queue=[];self.music_queue_base=[];self.music_lookup={};self.music_list_offset=0
        self.music_msg='';self.music_writable=True;self.music_lastsaved=time.monotonic()
        self.music_file=self.home/'.pocket-music.json';self.music_addkey='';self.music_delete=''
        self.music_tagpath=None;self.music_tags={};self.music_art=None;self.music_metadata_due=0
        self.music_dir=self.home/'Music';self.music_load();self.music_scan();self.music_restore()
        self.music.volume=self.prefs['audio_volume'];self.music.muted=self.prefs['audio_mute']
        self.sound=NativeSound();self.sound_msg=''
    def sound_change(self,level=None,mute=False):
        if level is not None:self.prefs['audio_volume']=max(0,min(100,round(level)))
        if mute:self.prefs['audio_mute']=not self.prefs['audio_mute']
        self.music.muted=self.prefs['audio_mute']
        self.music.setvol(self.prefs['audio_volume'])
        if self.music.muted or not self.music.volume:self.sound.stop()
        self.settings_save();self.sound_msg=self.settings_error
    def sound_play(self,kind):
        if self.page=='Zero':return 'Sound unavailable in external apps'
        level=self.music.effective_volume()
        if level<=0:return 'Volume is muted or zero'
        if self.music.proc and self.music.proc.poll() is None:
            if kind!='test':return 'Music has audio device'
            self.music.release_for_test()
        return self.sound.play(kind,level)
    def post_alert(self,key):
        blocked=any(key in self.alert_sources.get(k,()) for k in self.prefs['muted'])
        super().post_alert(key)
        if not blocked and key!='ready' and hasattr(self,'sound') and self.prefs['audio_alerts']:
            self.sound_play('alert')
    def music_key(self,path):
        try:
            rel=Path(path).relative_to(self.home)
            if rel.parts and rel.parts[0] in ('Music','Downloads') and '..' not in rel.parts:return rel.as_posix()
        except (TypeError,ValueError):pass
        return ''
    def valid_music_key(self,k):
        if not isinstance(k,str) or not k or len(k)>600 or '\x00' in k:return False
        p=Path(k)
        return not p.is_absolute() and len(p.parts)>=2 and p.parts[0] in ('Music','Downloads') and '..' not in p.parts and p.as_posix()==k
    def music_load(self):
        self.music_state={'fav':[],'lists':{},'repeat':0,'shuffle':False,'last':None}
        try:
            if self.music_file.is_symlink():raise ValueError()
            with self.music_file.open('rb') as f:data=f.read(524289)
            if len(data)>524288:raise ValueError()
            v=json.loads(data)
            if not isinstance(v,dict):raise ValueError()
            def keys(a):
                return list(dict.fromkeys(k for k in a[:1500] if self.valid_music_key(k))) if isinstance(a,list) else []
            self.music_state['fav']=keys(v.get('fav'))
            if isinstance(v.get('lists'),dict):
                for name,items in list(v['lists'].items())[:24]:
                    if isinstance(name,str) and name.strip() and len(name)<=24 and name.isprintable():
                        self.music_state['lists'][name]=keys(items)[:500]
            if type(v.get('repeat')) is int and v['repeat'] in (0,1,2):self.music_state['repeat']=v['repeat']
            self.music_state['shuffle']=v.get('shuffle') is True
            last=v.get('last')
            if isinstance(last,dict) and self.valid_music_key(last.get('key')):
                def number(k):
                    value=last.get(k,0)
                    return max(0,min(86400*7,float(value))) if type(value) in (int,float) and math.isfinite(value) else 0
                self.music_state['last']={'key':last['key'],'pos':number('pos'),'dur':number('dur')}
        except FileNotFoundError:pass
        except (OSError,ValueError,TypeError,RecursionError,OverflowError):self.music_msg='Music settings unreadable';self.music_writable=False
        self.music_repeat=self.music_state['repeat'];self.music_shuffle=self.music_state['shuffle']
    def music_save(self):
        if not self.music_writable:return False
        self.music_lastsaved=time.monotonic()
        tmp=None
        try:
            data=json.dumps(self.music_state,ensure_ascii=True,separators=(',',':'))
            if len(data)>524288:raise ValueError('Music library full')
            with tempfile.NamedTemporaryFile('w',dir=self.home,delete=False) as f:
                tmp=f.name;f.write(data);f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.music_file);self.music_lastsaved=time.monotonic()
            return True
        except (OSError,ValueError):
            self.music_msg='Music settings not saved';return False
        finally:
            if tmp:
                try:os.unlink(tmp)
                except OSError:pass
    def music_checkpoint(self,force=False):
        if not hasattr(self,'music_state'):return
        m=self.music
        if not (m.proc or m.held) or not m.path:return
        if not force and time.monotonic()-self.music_lastsaved<15:return
        key=self.music_key(m.path)
        if key:
            self.music_state['last']={'key':key,'pos':max(0,m.position),'dur':max(0,m.duration)}
            self.music_save()
    def music_restore(self):
        last=self.music_state['last']
        if last and last['key'] in self.music_lookup:
            m=self.music;m.path=self.home/last['key'];self.music_index=self.music_lookup[last['key']]
            m.position=min(last['pos'],last['dur']) if last['dur'] else last['pos']
            m.duration=last['dur'];m.paused=True;m.held=True
            self.music_view='Playing'
    def music_rows(self):
        if self.music_filter=='fav':keys=self.music_state['fav']
        elif self.music_filter.startswith('list:'):keys=self.music_state['lists'].get(self.music_filter[5:],[])
        else:return list(range(len(self.music_items)))
        return [self.music_lookup[k] for k in keys if k in self.music_lookup]
    def music_filter_to(self,kind):
        self.music_filter=kind;self.music_offset=0;self.music_view='Tracks';self.music_msg=''
    def music_favorite(self,i):
        if not 0<=i<len(self.music_items):return
        key=self.music_key(self.music_items[i]);fav=self.music_state['fav']
        if key in fav:fav.remove(key)
        elif len(fav)<1500:fav.append(key)
        else:self.music_msg='Favourites full';return
        self.music_save()
    def music_remove(self,i):
        name=self.music_filter[5:]
        keys=self.music_state['lists'].get(name,[])
        if 0<=i<len(self.music_items):
            key=self.music_key(self.music_items[i])
            if key in keys:keys.remove(key);self.music_save()
    def music_add(self,name):
        if not self.music_addkey or self.music_addkey not in self.music_lookup:return
        keys=self.music_state['lists'].get(name)
        if keys is None:return
        if self.music_addkey in keys:self.music_msg='Already in playlist'
        elif len(keys)>=500:self.music_msg='Playlist full'
        else:
            keys.append(self.music_addkey);self.music_msg='Added to '+name;self.music_save()
        self.music_view='Playing';self.music_addkey=''
    def music_edit_name(self,name='',adding=False):
        self.music_name=name;self.music_rename=name;self.music_adding=adding;self.music_shift=False;self.music_msg='';self.music_view='Name'
    def music_name_done(self):
        name=self.music_name.strip();old=self.music_rename;lists=self.music_state['lists']
        if not name or len(name)>24 or not name.isprintable():self.music_msg='Enter a name';return
        if name!=old and any(n.casefold()==name.casefold() for n in lists if n!=old):self.music_msg='Name already used';return
        if old and old in lists:
            if name!=old:
                lists[name]=lists.pop(old)
                if self.music_filter=='list:'+old:self.music_filter='list:'+name
        elif len(lists)>=24:self.music_msg='Playlist limit reached';return
        else:lists[name]=[]
        self.music_save()
        if self.music_adding:self.music_add(name)
        else:self.music_view='Lists';self.music_list_offset=0
    def music_order(self,ids,selected):
        import random
        keys=list(dict.fromkeys(self.music_key(self.music_items[i]) for i in ids if 0<=i<len(self.music_items)))
        key=self.music_key(self.music_items[selected])
        if key not in keys:keys.append(key)
        self.music_queue_base=keys.copy()
        if self.music_shuffle:
            keys.remove(key);random.shuffle(keys);keys.insert(0,key)
        self.music_queue=keys
    def music_select(self,i):
        if 0<=i<len(self.music_items):
            self.music_order(self.music_rows(),i);self.music_play(i)
    def music_toggle_shuffle(self):
        self.music_shuffle=not self.music_shuffle;self.music_state['shuffle']=self.music_shuffle
        if self.music_items:
            ids=[self.music_lookup[k] for k in self.music_queue_base if k in self.music_lookup] or list(range(len(self.music_items)))
            self.music_order(ids,self.music_index)
        self.music_save()
    def music_cycle_repeat(self):
        self.music_repeat=(self.music_repeat+1)%3;self.music_state['repeat']=self.music_repeat;self.music_save()
    def music_move(self,direction,auto=False):
        if not self.music_items:return
        keys=[k for k in self.music_queue if k in self.music_lookup]
        if not keys:
            self.music_order(list(range(len(self.music_items))),self.music_index);keys=self.music_queue
        current=self.music_key(self.music_items[self.music_index])
        if current not in keys:keys=[current]+keys;self.music_queue=keys
        pos=keys.index(current)
        if auto and self.music_repeat==2:target=pos
        else:target=pos+direction
        view=self.music_view
        if 0<=target<len(keys):self.music_play(self.music_lookup[keys[target]])
        elif self.music_repeat==1:self.music_play(self.music_lookup[keys[target%len(keys)]])
        elif auto:
            self.music_state['last']=None;self.music_save()
        if auto:self.music_view=view
    def music_toggle_play(self):
        if self.music.proc:
            self.music.pause();self.music_checkpoint(True)
        else:self.music_play(self.music_index,resume=True)
    def music_stop(self):
        self.music.stop();self.music_state['last']=None;self.music_save()
    def music_title(self,path):
        if not path:return 'No track selected'
        return self.music_tags.get('title',path.stem) if self.music_tagpath==path else path.stem
    def music_info(self):
        m=self.music;p=m.path or (self.music_items[self.music_index] if self.music_items else None)
        if p!=self.music_tagpath:
            self.music_tags={};self.music_tagpath=p;self.music_art=None
            self.music_metadata_due=0
            if p:
                self.music_tags,self.music_art=local_music_info(p)
        if m.proc and p and time.monotonic()>=self.music_metadata_due:
            self.music_metadata_due=time.monotonic()+4
            result=m.ipc(['get_property','metadata']).get(1,{}).get('data')
            if isinstance(result,dict):
                for k,value in result.items():
                    k=k.lower() if isinstance(k,str) else ''
                    if k in ('title','artist','album') and isinstance(value,str) and value.strip():self.music_tags[k]=value.strip()[:160]
    def music_scan(self):
        try:
            if not self.music_dir.is_symlink():self.music_dir.mkdir(exist_ok=True)
        except OSError:pass
        files=[];seen=0
        for root in (self.music_dir,self.home/'Downloads'):
            if root.is_symlink() or not root.is_dir():continue
            for parent,dirs,names in os.walk(root):
                dirs[:]=[d for d in dirs if not d.startswith('.') and not (Path(parent)/d).is_symlink()]
                for n in names:
                    seen+=1
                    if seen>5000 or len(files)>=1500:break
                    p=Path(parent)/n
                    if not n.startswith('.') and p.suffix.lower() in ('.mp3','.wav','.flac','.ogg','.opus','.m4a','.aac') and not p.is_symlink() and p.is_file():files.append(p)
                if seen>5000 or len(files)>=1500:break
        self.music_items=sorted(files,key=lambda p:(p.stem.casefold(),str(p)))
        self.music_lookup={self.music_key(p):i for i,p in enumerate(self.music_items) if self.music_key(p)}
        if self.music.path in self.music_items:self.music_index=self.music_items.index(self.music.path)
        elif self.music.proc or self.music.held:self.music.stop();self.music_index=0
        else:self.music_index=min(self.music_index,max(0,len(self.music_items)-1))
        self.music_offset=min(self.music_offset,max(0,(len(self.music_rows())-1)//4*4))
    def music_play(self,i,resume=False):
        if 0<=i<len(self.music_items):
            self.music_index=i;self.music_view='Playing';self.music_msg=''
            self.sound.stop()
            m=self.music;path=self.music_items[i]
            if resume and m.held and m.path==path:
                pos,dur=m.position,m.duration
                if not m.start(path,start_at=pos):
                    m.position=pos;m.duration=dur;m.held=True;m.paused=True
                else:m.position=pos;m.duration=dur
            else:m.start(path)
            self.music_checkpoint(True)
            self.music_metadata_due=0
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'music'):return changed
        if hasattr(self,'sound'):
            status=self.sound.poll()
            if status and self.sound_msg=='Playing test tone':self.sound_msg=status;changed=True
        if self.page=='Zero' and self.music.proc:self.music.release_for_test();self.music_checkpoint(True)
        if self.page=='Zero' and hasattr(self,'sound') and self.sound.proc:self.sound.stop()
        result=self.music.poll()
        if result=='ended':
            self.music_move(1,auto=True)
            return True
        if self.page in ('Music','Quick'):self.music_info()
        if result=='update':self.music_checkpoint()
        return changed or bool(result and self.page in ('Music','Quick'))
    def openapp(self,k):
        super().openapp(k)
        if k=='Music':self.music_scan()
    def gesture(self,a,b):
        self.tick();self.guard()
        dx,dy=b[0]-a[0],b[1]-a[1];tap=max(abs(dx),abs(dy))<23
        key=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if not (self.pinmode or self.alarm or self.cal_notice or self.locked_view()):
            if self.page=='SetSound':
                if key=='sound-volume':self.sound_change((b[0]-20)/2);return
                if tap and key=='sound-mute':self.sound_change(mute=True);return
                if tap and key=='sound-test':self.sound_msg=self.sound_play('test');self.music_checkpoint(True);return
                if tap and key in ('audio_startup','audio_alerts','audio_keys'):
                    self.prefs[key]=not self.prefs[key];self.settings_save();self.sound_msg=self.settings_error;return
            if self.page=='Quick' and not (self.alert_mode or self.quick_confirm):
                if key=='quick-volume':self.sound_change((b[0]-64)/1.1);return
                if tap and key=='sound-mute':self.sound_change(mute=True);return
                if tap and key=='SetSound':self.quick_open_detail(key);return
                if tap and key=='quick-play':self.music_toggle_play();return
                if tap and key=='quick-prev':self.music_move(-1);return
                if tap and key=='quick-next':self.music_move(1);return
                if tap and key=='quick-track':self.openapp('Music');self.music_view='Playing';return
            if tap and self.prefs['audio_keys'] and isinstance(key,tuple) and key and key[0]=='char':self.sound_play('key')
        if self.page!='Music' or self.pinmode or self.alarm or self.cal_notice:return super().gesture(a,b)
        self.guard()
        if self.pinmode:return super().gesture(a,b)
        if a[1]<30 and dy>48 and dy>abs(dx):self.quick_open('Music');return
        v=self.music_view
        if v=='Playing' and key=='volume':self.sound_change((b[0]-55)*100/162);return
        if v=='Playing' and key=='seek':self.music.seek((b[0]-15)/210);self.music_checkpoint(True);return
        if abs(dy)>30 and v in ('Tracks','Lists','Add'):
            key='nextpage' if dy<0 else 'prevpage'
        elif abs(dx)>35 and v=='Playing':key='next' if dx<0 else 'prev'
        elif not tap:return
        if key=='Home':self.page='Home';return
        if key=='Recent':self.openapp('Recent');return
        if key=='Back':
            if v=='Name':self.music_view='Add' if self.music_adding else 'Lists'
            elif v in ('Add','Delete'):self.music_view='Playing' if v=='Add' else 'Lists'
            elif v=='Playing':self.music_view='Tracks'
            elif v=='Tracks' and self.music_filter.startswith('list:'):self.music_view='Lists'
            else:self.page='Home'
            return
        if v=='Name':
            if isinstance(key,tuple) and key[0]=='char':self.music_name=(self.music_name+key[1])[:24]
            elif key=='space':self.music_name=(self.music_name+' ')[:24]
            elif key=='del':self.music_name=self.music_name[:-1]
            elif key=='shift':self.music_shift=not self.music_shift
            elif key=='done':self.music_name_done()
            return
        if v=='Delete':
            if key=='confirm-delete':
                self.music_state['lists'].pop(self.music_delete,None);self.music_save()
                if self.music_filter=='list:'+self.music_delete:self.music_filter='all'
                self.music_view='Lists'
            elif key=='cancel':self.music_view='Lists'
            return
        if key=='refresh':self.music_scan()
        elif key=='playing':self.music_view='Playing'
        elif key=='tracks':self.music_view='Tracks'
        elif key=='all':self.music_filter_to('all')
        elif key=='fav':self.music_filter_to('fav')
        elif key=='lists':self.music_view='Lists';self.music_list_offset=0
        elif key=='new':self.music_edit_name(adding=v=='Add')
        elif key=='add':
            if self.music_items:
                self.music_addkey=self.music_key(self.music_items[self.music_index]);self.music_view='Add';self.music_list_offset=0
        elif key in ('prevpage','nextpage'):
            delta=4 if key=='nextpage' else -4
            if v=='Tracks':self.music_offset=max(0,min(max(0,(len(self.music_rows())-1)//4*4),self.music_offset+delta))
            else:self.music_list_offset=max(0,min(max(0,(len(self.music_state['lists'])-1)//4*4),self.music_list_offset+delta))
        elif isinstance(key,int):self.music_select(key)
        elif isinstance(key,tuple):
            action,value=key
            if action=='favorite':self.music_favorite(value)
            elif action=='remove':self.music_remove(value)
            elif action=='open-list':self.music_filter_to('list:'+value)
            elif action=='add-list':self.music_add(value)
            elif action=='rename-list':self.music_edit_name(value)
            elif action=='delete-list':self.music_delete=value;self.music_view='Delete'
        elif key=='pause':self.music_toggle_play()
        elif key=='stop':self.music_stop()
        elif key=='prev':self.music_move(-1)
        elif key=='next':self.music_move(1)
        elif key=='repeat':self.music_cycle_repeat()
        elif key=='shuffle':self.music_toggle_shuffle()
    def draw(self):
        if self.page!='Music' or self.pinmode or self.alarm or self.cal_notice:return super().draw()
        self.tick();self.guard()
        if self.pinmode or self.alarm or self.cal_notice:return super().draw()
        media_light=self.light and not (self.music_view=='Playing');colors=palette(media_light,self.accent);im=backdrop(media_light,self.accent).copy();d=NatureDraw(im,colors);self.buttons=[]
        ink,sub,accent,card=[colors[x] for x in ('ink','sub','accent','card')]
        def text(x,y,s,z=14,c=ink,w=220,anchor='mm'):
            s=str(s).encode('utf8','replace').decode()
            if d.textlength(s,font=font(z))>w:
                while s and d.textlength(s+'…',font=font(z))>w:s=s[:-1]
                s+='…'
            d.text((x,y),s,font=font(z),fill=c,anchor=anchor)
        def hit(x,y,w,h,k):self.buttons.append((x,y,x+w,y+h,k))
        def button(x,y,w,h,k,s,c=ink,z=13,on=False):
            d.rounded_rectangle((x,y,x+w-1,y+h-1),8,colors['selected'] if on else card)
            text(x+w//2,y+h//2,s,z,c,w-6);hit(x,y,w,h,k)
        def bar(x,y,w,f,k):
            f=max(0,min(1,f));d.rounded_rectangle((x,y-2,x+w,y+2),2,sub)
            if f:d.rounded_rectangle((x,y-2,x+int(w*f),y+2),2,accent)
            p=x+int(w*f);d.ellipse((p-5,y-5,p+5,y+5),accent);hit(x-7,y-10,w+14,20,k)
        def clock(n):return f'{int(n)//60}:{int(n)%60:02d}'
        def pager(offset,total,center='playing',label='Now playing'):
            if offset:button(6,238,38,31,'prevpage','‹')
            if offset+4<total:button(196,238,38,31,'nextpage','›')
            button(49,238,142,31,center,label,accent)
        m=self.music;v=self.music_view
        if v=='Tracks':
            label=self.music_filter[5:] if self.music_filter.startswith('list:') else 'Music'
            text(11,19,label,22,ink,175,'lm');button(199,5,35,28,'refresh','↻',accent)
            for i,(key,s) in enumerate((('all','Tracks'),('fav','Favourites'),('lists','Playlists'))):
                button(6+i*77,36,74,28,key,s,accent if key==self.music_filter else ink,11,key==self.music_filter)
            ids=self.music_rows();self.music_offset=min(self.music_offset,max(0,(len(ids)-1)//4*4))
            for j,i in enumerate(ids[self.music_offset:self.music_offset+4]):
                p=self.music_items[i];y=69+j*39;k=self.music_key(p)
                d.rounded_rectangle((6,y,234,y+35),9,card)
                text(13,y+11,p.stem,13,accent if p==m.path and (m.proc or m.held) else ink,176,'lm')
                text(13,y+25,p.suffix.upper().lstrip('.')+' · '+p.parent.name,10,sub,176,'lm')
                hit(6,y,189,35,i)
                if self.music_filter.startswith('list:'):button(198,y,36,35,('remove',i),'−',sub)
                else:button(198,y,36,35,('favorite',i),'♥' if k in self.music_state['fav'] else '♡',accent,19)
            if not ids:
                text(120,132,'No tracks here',18)
                text(120,154,'Copy songs to ~/Music' if self.music_filter=='all' else 'Add songs from Now playing',11,sub)
            text(120,229,self.music_msg or f'{len(ids)} tracks',10,sub)
            pager(self.music_offset,len(ids))
        elif v in ('Lists','Add'):
            text(10,20,'Add to playlist' if v=='Add' else 'Playlists',20,ink,170,'lm')
            button(180,5,54,30,'new','+ New',accent,12)
            names=list(self.music_state['lists']);self.music_list_offset=min(self.music_list_offset,max(0,(len(names)-1)//4*4))
            for j,name in enumerate(names[self.music_list_offset:self.music_list_offset+4]):
                y=47+j*43;count=len(self.music_state['lists'][name])
                button(6,y,228 if v=='Add' else 130,37,('add-list' if v=='Add' else 'open-list',name),name+' · '+str(count),ink,12)
                if v=='Lists':
                    button(139,y,45,37,('rename-list',name),'Edit',accent,11)
                    button(187,y,47,37,('delete-list',name),'Delete',colors['danger'],10)
            if not names:text(120,137,'Create a playlist',17,sub)
            pager(self.music_list_offset,len(names),'playing','Now playing')
        elif v=='Name':
            text(120,22,'Rename playlist' if self.music_rename else 'New playlist',21)
            d.rounded_rectangle((6,45,234,96),9,card);text(14,70,(self.music_name or 'Name')+'|',17,ink,210,'lm')
            text(120,110,self.music_msg or 'Up to 24 characters',12,sub)
            keyboard3(self,im,128,('qwertyuiop','asdfghjkl','zxcvbnm'),self.music_shift,[(45,'shift','↑'),(103,'space','Space'),(42,'del','⌫'),(50,'done','Save')])
        elif v=='Delete':
            text(120,75,'Delete playlist?',21)
            text(120,106,self.music_delete,15)
            text(120,137,'Your music files stay on disk.',12,sub)
            button(10,190,105,40,'cancel','Cancel');button(125,190,105,40,'confirm-delete','Delete',colors['danger'])
        elif v=='Playing':
            button(5,5,58,29,'tracks','Tracks')
            text(142,19,'Now playing',15,ink,150)
            p=self.music_items[self.music_index] if self.music_items else None
            if p and self.music_tagpath!=p and not m.proc and m.path!=p:
                self.music_tags,self.music_art=local_music_info(p);self.music_tagpath=p
            art=self.music_art if self.music_tagpath==p and self.music_art is not None else resized_tile36('Music','',76)
            im.paste(art,(82,36),art if art.mode=='RGBA' else None)
            if p:
                button(6,54,53,35,('favorite',self.music_index),'♥' if self.music_key(p) in self.music_state['fav'] else '♡',accent,20)
                button(181,54,53,35,'add','+ List',accent,12)
            text(120,122,self.music_title(p),15,ink,225)
            info=' · '.join(self.music_tags.get(k,'') for k in ('artist','album') if self.music_tags.get(k)) if self.music_tagpath==p else ''
            text(120,138,info or 'PocketPi I2S',11,sub)
            text(120,152,self.music_msg or m.error or ('Paused' if m.paused else 'Playing' if m.proc else 'Ready'),10,sub)
            bar(15,166,210,m.position/m.duration if m.duration else 0,'seek')
            text(15,181,clock(m.position),10,sub,45,'lm');text(225,181,clock(m.duration),10,sub,45,'rm')
            button(5,191,43,33,'prev','|‹')
            button(52,191,69,33,'pause','Pause' if m.proc and not m.paused else 'Play',accent)
            button(125,191,43,33,'next','›|')
            button(172,191,63,33,'stop','Stop')
            button(6,229,110,25,'shuffle','Shuffle: '+('On' if self.music_shuffle else 'Off'),accent if self.music_shuffle else sub,11)
            button(122,229,112,25,'repeat','Repeat: '+('Off','All','One')[self.music_repeat],accent if self.music_repeat else sub,11)
            text(6,266,'Mute' if m.muted else str(m.volume)+'%',11,sub,43,'lm');bar(55,266,162,m.volume/100,'volume')
        for i,k in enumerate(('Back','Home','Recent')):hit(i*80,278,80,42,k)
        nav3(im,colors);self.task_capture(im);return im

class VideoEngine25:
    """Independent real-time video and buffered audio decoders; bounded frame buffer."""
    WIDTH=320;HEIGHT=240;FPS=15
    def __init__(self):
        self.path=None;self.info=None;self.proc=None;self.audio=None;self.audio_decoder=None;self.worker=None
        self.frame=None;self.frame_raw=None;self.seq=0;self.generation=0;self.shown=0
        self.position=0.;self.offset=0.;self.state='Ready';self.error='';self.notice=''
        self.last_frame=time.monotonic();self.level=0;self.silent=False;self.finish_wait=None;self.audio_mode='none'
    @staticmethod
    def probe(path):
        if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):raise ValueError('Install ffmpeg in PuTTY')
        if path.is_symlink() or not path.is_file():raise ValueError('Video file missing')
        try:
            result=sp.run(['ffprobe','-v','error','-protocol_whitelist','file,pipe','-show_entries','stream=index,codec_type,width,height,sample_aspect_ratio:stream_disposition=attached_pic:stream_side_data=rotation:stream_tags=rotate:format=duration','-of','json',str(path)],capture_output=True,text=True,timeout=4)
            if result.returncode:raise ValueError('Cannot read this video')
            data=json.loads(result.stdout)
            streams=data.get('streams',[])
            video=next((s for s in streams if s.get('codec_type')=='video' and not s.get('disposition',{}).get('attached_pic')),None)
            if not video:raise ValueError('No video stream')
            w,h=int(video.get('width',0)),int(video.get('height',0))
            if min(w,h)<1 or max(w,h)>1280 or min(w,h)>720:raise ValueError('Use 720p or smaller video')
            audio=next((s['index'] for s in streams if s.get('codec_type')=='audio'),None)
            try:duration=float(data.get('format',{}).get('duration',0))
            except (TypeError,ValueError):duration=0
            if not math.isfinite(duration) or duration<0:duration=0
            # FFmpeg autorotates phone recordings from their display matrix.
            # Match the decoder canvas to the actual displayed orientation.
            try:
                sar_w,sar_h=map(int,video.get('sample_aspect_ratio','1:1').split(':'))
                sar=sar_w/sar_h if sar_w>0 and sar_h>0 else 1.
            except (ValueError,TypeError,AttributeError,ZeroDivisionError):sar=1.
            rotation=next((item['rotation'] for item in video.get('side_data_list',[]) if 'rotation' in item),video.get('tags',{}).get('rotate',0))
            try:rotation=float(rotation)
            except (TypeError,ValueError):rotation=0
            ratio=w*sar/h
            if math.isfinite(rotation) and round(rotation/90)%2:ratio=1/ratio
            portrait=ratio<=1
            cw,ch=(240,320) if portrait else (320,240)
            fw=max(2,min(cw,2*round(min(cw,ch*ratio)/2)))
            fh=max(2,min(ch,2*round(min(ch,cw/ratio)/2)))
            return {'video':int(video['index']),'audio':audio,'duration':duration,'width':w,'height':h,
                    'portrait':portrait,'canvas':(cw,ch),'fit':(fw,fh)}
        except sp.TimeoutExpired:raise ValueError('Video scan timed out')
        except (OSError,KeyError,TypeError,json.JSONDecodeError):raise ValueError('Cannot read this video')
    @property
    def duration(self):return self.info['duration'] if self.info else 0.
    @property
    def playing(self):return self.proc is not None
    @staticmethod
    def end_process(p):
        if not p:return
        try:
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=.4)
                except sp.TimeoutExpired:
                    p.kill()
                    try:p.wait(timeout=.4)
                    except sp.TimeoutExpired:pass
        except OSError:pass
    def release(self):
        self.generation+=1
        proc,audio,decoder,worker=self.proc,self.audio,self.audio_decoder,self.worker
        self.proc=self.audio=self.audio_decoder=self.worker=None
        self.end_process(decoder);self.end_process(audio);self.end_process(proc)
        if worker:worker.join(timeout=.4)
        if proc and proc.stdout:
            try:proc.stdout.close()
            except OSError:pass
    def stop(self):
        self.release();self.position=0.;self.offset=0.;self.frame=None;self.frame_raw=None
        self.state='Ready';self.error='';self.notice=''
    def select(self,path):
        self.stop();self.path=Path(path);self.info=None;self.audio_mode='none'
        try:self.info=self.probe(self.path);return True
        except ValueError as exc:self.error=str(exc);self.state='Unavailable';return False
    def collect(self,stdout,generation,canvas):
        count=0;size=canvas[0]*canvas[1]*3
        try:
            while generation==self.generation:
                raw=stdout.read(size)
                if len(raw)!=size:break
                count+=1
                if generation==self.generation:self.frame_raw=(generation,count,raw)
        except (OSError,ValueError):pass
    def start(self,position,level,silent=False,audio_mode='pipe'):
        import threading
        self.release()
        if not self.info or not self.path:return False
        if not self.path.is_file() or self.path.is_symlink():
            self.error='Video file missing';self.state='Unavailable';return False
        self.offset=max(0.,min(float(position),max(0,self.duration-.05))) if self.duration else max(0.,float(position))
        self.position=self.offset;self.level=max(0,min(100,int(level)));self.silent=silent
        self.error='';self.notice='';self.frame_raw=None;self.shown=0;self.last_frame=time.monotonic();self.finish_wait=None;self.audio_mode='none'
        cw,ch=self.info['canvas'];fw,fh=self.info['fit']
        args=['ffmpeg','-hide_banner','-nostdin','-loglevel','error','-protocol_whitelist','file,pipe',
              '-threads','2','-filter_threads','1','-ss',str(self.offset),'-re','-i',str(self.path),
              '-map','0:'+str(self.info['video']),'-an','-sn','-dn',
              '-vf',f'scale={fw}:{fh},setsar=1,pad={cw}:{ch}:(ow-iw)/2:(oh-ih)/2:black,fps={self.FPS}',
              '-pix_fmt','rgb24','-c:v','rawvideo','-threads:v','1','-f','rawvideo','pipe:1']
        rd=wr=None
        try:
            self.proc=sp.Popen(args,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=None)
            self.worker=threading.Thread(target=self.collect,args=(self.proc.stdout,self.generation,(cw,ch)),daemon=True)
            self.worker.start()
            if self.info['audio'] is None:self.notice='No audio track'
            elif not self.level:self.notice='Audio muted or volume zero'
            elif silent:self.notice='Audio failed · check PuTTY'
            elif not Path('/proc/asound/PocketPiI2S').exists():self.notice='I2S card missing'
            elif audio_mode=='pipe' and shutil.which('aplay'):
                rd,wr=os.pipe()
                # Audio has its own decoder and is paced by the ALSA device,
                # not by FFmpeg's real-time video frame delivery. Decode ahead
                # into the bounded kernel pipe and request a larger ALSA buffer.
                self.audio=sp.Popen(['aplay','-q','-B','500000','-D','plughw:CARD=PocketPiI2S,DEV=0','-t','raw','-f','S16_LE','-r','48000','-c','2'],stdin=rd,stdout=sp.DEVNULL,stderr=None)
                os.close(rd);rd=None
                audio_args=['ffmpeg','-hide_banner','-nostdin','-loglevel','error','-protocol_whitelist','file,pipe',
                            '-threads','1','-filter_threads','1','-ss',str(self.offset),'-i',str(self.path),
                            '-map','0:'+str(self.info['audio']),'-vn','-sn','-dn','-af',
                            'aresample=48000:async=1:first_pts=0,volume='+str(self.level/100.0),
                            '-ac','2','-ar','48000','-c:a','pcm_s16le','-f','s16le','pipe:1']
                self.audio_decoder=sp.Popen(audio_args,stdin=sp.DEVNULL,stdout=wr,stderr=None)
                os.close(wr);wr=None
                self.audio_mode='pipe'
            elif shutil.which('mpv'):
                # Recover using the same ALSA path as PocketPi Music.
                self.audio=sp.Popen(['mpv','--no-config','--no-video','--audio-display=no','--no-ytdl','--no-load-scripts','--input-terminal=no','--msg-level=all=warn','--ao=alsa','--audio-format=s16','--audio-samplerate=48000','--audio-channels=stereo','--audio-device=alsa/plughw:CARD=PocketPiI2S,DEV=0','--volume='+str(self.level),'--volume-max=100','--start='+str(self.offset),'--',str(self.path)],stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=None)
                self.audio_mode='mpv';self.notice='Using backup audio'
            else:self.notice='Audio player missing'
            print(f'[Video] Audio: {self.audio_mode}, volume {self.level}%'+(' · '+self.notice if self.notice else ''),flush=True)
            self.state='Playing';return True
        except (OSError,ValueError) as exc:
            self.release();self.error='Cannot start video';self.state='Unavailable'
            print('[Video]',exc,flush=True);return False
        finally:
            for fd in (rd,wr):
                if fd is not None:
                    try:os.close(fd)
                    except OSError:pass
    def pause(self):
        if self.proc:self.release();self.state='Paused'
    def toggle(self,level):
        if self.proc:self.pause()
        else:
            if self.state=='Finished':self.position=0
            self.start(self.position,level,audio_mode='mpv' if self.audio_mode=='mpv' else 'pipe')
    def seek(self,seconds,level):
        if not self.info:return
        target=max(0,min(self.duration,seconds)) if self.duration else max(0,seconds)
        live=self.playing
        self.position=target;self.frame=None
        if live:self.start(target,level,audio_mode='mpv' if self.audio_mode=='mpv' else 'pipe')
        else:self.state='Paused'
    def poll(self):
        if not self.proc:return False
        changed=False;item=self.frame_raw
        if item and item[0]==self.generation and item[1]!=self.shown:
            self.shown=item[1];self.frame=Image.frombytes('RGB',self.info['canvas'],item[2])
            self.position=self.offset+max(0,self.shown-1)/self.FPS
            if self.duration:self.position=min(self.duration,self.position)
            self.last_frame=time.monotonic();changed=True
        audio_code=self.audio.poll() if self.audio else None
        decoder_code=self.audio_decoder.poll() if self.audio_decoder else None
        if audio_code not in (None,0) or decoder_code not in (None,0):
            print(f'[Video] Audio error: player={audio_code}, decoder={decoder_code}',flush=True)
            if self.audio_mode=='pipe' and shutil.which('mpv'):
                self.start(self.position,self.level,audio_mode='mpv')
            else:self.start(self.position,self.level,silent=True)
            return True
        code=self.proc.poll()
        if code is not None and (not self.worker or not self.worker.is_alive()):
            if code==0 and self.audio and self.audio.poll() is None:
                if self.finish_wait is None:self.finish_wait=time.monotonic()
                if time.monotonic()-self.finish_wait<3.0:return changed
            self.release()
            if code==0:
                self.state='Finished'
                if self.duration:self.position=self.duration
            else:self.state='Unavailable';self.error='Video decoding failed'
            return True
        if time.monotonic()-self.last_frame>9:
            self.release();self.state='Paused';self.error='Decoder too slow or stalled'
            return True
        return changed

class Pocket25(Pocket22):
    def __init__(self,*args):
        super().__init__(*args)
        self.video=VideoEngine25();self.video_items=[];self.video_offset=0;self.video_index=0
        self.video_view='List';self.video_full=False;self.video_spi_mhz=self.prefs['video_spi_mhz'];self.video_dir=self.home/'Videos'
        self.video_scan()
    def video_set_speed(self,mhz):
        self.video_spi_mhz=4 if mhz==4 else 8
        self.prefs['video_spi_mhz']=self.video_spi_mhz;self.settings_save()
    def video_scan(self):
        try:
            if not self.video_dir.is_symlink():self.video_dir.mkdir(exist_ok=True)
        except OSError:pass
        files=[];seen=0
        for root in (self.video_dir,self.home/'Downloads',self.home/'DCIM'):
            if root.is_symlink() or not root.is_dir():continue
            for parent,dirs,names in os.walk(root):
                dirs[:]=[d for d in dirs if not d.startswith('.') and not (Path(parent)/d).is_symlink()]
                for n in names:
                    seen+=1
                    if seen>5000 or len(files)>=1000:break
                    p=Path(parent)/n
                    if not n.startswith('.') and p.suffix.lower() in ('.mp4','.mkv','.avi','.mov','.webm','.m4v','.mpg','.mpeg','.3gp') and not p.is_symlink() and p.is_file():files.append(p)
                if seen>5000 or len(files)>=1000:break
        self.video_items=sorted(files,key=lambda p:(p.stem.casefold(),str(p)))
        if self.video.path in self.video_items:self.video_index=self.video_items.index(self.video.path)
        else:self.video_index=min(self.video_index,max(0,len(self.video_items)-1))
        self.video_offset=min(self.video_offset,max(0,(len(self.video_items)-1)//5*5))
    def video_claim_audio(self):
        if self.music.proc:
            self.music.release_for_test();self.music_checkpoint(True)
        self.sound.stop()
    def video_select(self,i):
        if not 0<=i<len(self.video_items):return
        self.video_index=i;self.video_view='Playing';self.video_full=False
        if self.video.select(self.video_items[i]):
            self.video_claim_audio();self.video.start(0,self.music.effective_volume())
    def video_toggle(self):
        v=self.video
        if not v.playing:self.video_claim_audio()
        v.toggle(self.music.effective_volume())
    def sound_change(self,level=None,mute=False):
        super().sound_change(level,mute)
        if hasattr(self,'video') and self.video.playing:
            new=self.music.effective_volume()
            if new!=self.video.level:self.video.start(self.video.position,new,audio_mode='mpv' if self.video.audio_mode=='mpv' else 'pipe')
    def sound_play(self,kind):
        if hasattr(self,'video') and self.video.playing:return 'Pause video for sound test'
        return super().sound_play(kind)
    def openapp(self,k):
        if hasattr(self,'video') and k!='Video' and self.video.playing:self.video.pause()
        super().openapp(k)
        if k=='Video':self.video_scan()
    def display_idle(self):
        if hasattr(self,'video') and self.video.playing and self.page=='Video' and not (self.alarm or self.cal_notice):self.last_touch=time.monotonic()
        return super().display_idle()
    def may_animate(self):
        return False if self.page=='Video' else super().may_animate()
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'video'):return changed
        if self.video.playing and (self.page!='Video' or self.alarm or self.cal_notice or self.pinmode):
            self.video.pause();return True
        return self.video.poll() or changed
    def gesture(self,a,b):
        if self.page!='Video' or self.pinmode or self.alarm or self.cal_notice:
            return super().gesture(a,b)
        self.tick();self.guard()
        if self.pinmode:return super().gesture(a,b)
        dx,dy=b[0]-a[0],b[1]-a[1];tap=max(abs(dx),abs(dy))<23
        if self.video_full:
            if tap:self.video_full=False
            return
        if a[1]<30 and dy>48 and dy>abs(dx):
            self.video.pause();self.quick_open('Video');return
        key=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if self.video_view=='Playing':
            if key=='video-seek' and self.video.duration:
                self.video.seek(max(0,min(1,(b[0]-15)/210))*self.video.duration,self.music.effective_volume());return
            if key=='video-volume':
                level=max(0,min(100,(b[0]-52)*100/168))
                self.sound_change(level,mute=bool(level>0 and self.music.muted));return
        if self.video_view=='List' and abs(dy)>30:key='video-nextpage' if dy<0 else 'video-prevpage'
        elif not tap:return
        if key in ('Home','Recent'):
            self.video.pause();self.openapp(key);return
        if key=='Back':
            self.video.pause()
            if self.video_view=='Playing':self.video_view='List'
            else:self.page='Home'
        elif key=='video-refresh':self.video_scan()
        elif key=='video-prevpage':self.video_offset=max(0,self.video_offset-5)
        elif key=='video-nextpage':self.video_offset=min(max(0,(len(self.video_items)-1)//5*5),self.video_offset+5)
        elif isinstance(key,tuple) and key[0]=='video-file':self.video_select(key[1])
        elif key=='video-play':self.video_toggle()
        elif key=='video-stop':self.video.stop()
        elif key=='video-full':self.video_full=True
        elif key=='video-speed':self.video_set_speed(4 if self.video_spi_mhz==8 else 8)
        elif key=='video-rewind':self.video.seek(self.video.position-10,self.music.effective_volume())
        elif key=='video-forward':self.video.seek(self.video.position+10,self.music.effective_volume())
        elif key=='video-mute':self.sound_change(mute=True)
    def draw(self):
        if self.page!='Video' or self.pinmode or self.alarm or self.cal_notice:return super().draw()
        self.tick();self.guard()
        if self.pinmode or self.alarm or self.cal_notice:return super().draw()
        v=self.video
        if self.video_full:
            self.buttons=[]
            im=Image.new('RGB',(240,320),'black')
            if v.frame is not None:
                # Portrait and square videos stay upright; landscape fills the screen sideways.
                im.paste(v.frame if v.info['portrait'] else v.frame.transpose(Image.Transpose.ROTATE_90),(0,0))
            else:NatureDraw(im,self.colors).text((120,160),'Tap to exit full screen',font=font(14),fill='white',anchor='mm')
            return im
        media_light=self.light and not (self.video_view!='List');colors=palette(media_light,self.accent);im=backdrop(media_light,self.accent).copy();d=NatureDraw(im,colors);self.buttons=[]
        ink,sub,accent,card=[colors[k] for k in ('ink','sub','accent','card')]
        def text(x,y,s,z=14,c=ink,w=220,anchor='mm'):
            s=str(s).encode('utf8','replace').decode()
            if d.textlength(s,font=font(z))>w:
                while s and d.textlength(s+'…',font=font(z))>w:s=s[:-1]
                s+='…'
            d.text((x,y),s,font=font(z),fill=c,anchor=anchor)
        def btn(x,y,w,h,key,title,c=ink,z=13):
            d.rounded_rectangle((x,y,x+w-1,y+h-1),8,card)
            text(x+w//2,y+h//2,title,z,c,w-5)
            self.buttons.append((x,y,x+w,y+h,key))
        def bar(x,y,w,f,key):
            f=max(0,min(1,f));pos=x+round(w*f)
            d.rounded_rectangle((x,y-2,x+w,y+2),2,sub)
            if pos>x:d.rounded_rectangle((x,y-2,pos,y+2),2,accent)
            d.ellipse((pos-5,y-5,pos+5,y+5),accent)
            self.buttons.append((x-7,y-9,x+w+7,y+10,key))
        def clock(n):return f'{int(n)//60}:{int(n)%60:02d}'
        if self.video_view=='List':
            text(10,20,'Videos',23,ink,175,'lm');btn(195,5,39,31,'video-refresh','↻',accent,16)
            text(12,43,f'{len(self.video_items)} '+('video' if len(self.video_items)==1 else 'videos'),11,sub,210,'lm')
            for j,p in enumerate(self.video_items[self.video_offset:self.video_offset+5]):
                y=55+j*35
                d.rounded_rectangle((6,y,234,y+32),8,card)
                icon=tile20('Video').resize((26,26));im.paste(icon,(10,y+3),icon)
                text(44,y+10,p.stem,13,ink,181,'lm');text(44,y+23,p.suffix[1:].upper()+' · '+p.parent.name,10,sub,180,'lm')
                self.buttons.append((6,y,234,y+33,('video-file',self.video_offset+j)))
            if not self.video_items:
                text(120,128,'No videos yet',18);text(120,151,'Copy videos to ~/Videos',13,sub)
            if self.video_offset:btn(6,239,48,30,'video-prevpage','‹',accent)
            if self.video_offset+5<len(self.video_items):btn(186,239,48,30,'video-nextpage','›',accent)
            text(120,254,'15 fps target · 720p max',11,sub)
        else:
            text(8,15,v.path.stem if v.path else 'Video',15,ink,124,'lm')
            btn(137,3,47,26,'video-speed',str(self.video_spi_mhz)+' MHz',accent,10)
            btn(188,3,47,26,'video-full','Full',accent,12)
            d.rectangle((0,31,239,210),fill='black')
            if v.frame is not None:
                preview=ImageOps.contain(v.frame,(240,180),Image.Resampling.BILINEAR)
                im.paste(preview,((240-preview.width)//2,31+(180-preview.height)//2))
            else:
                text(120,94,v.error or ('Loading video…' if v.playing else v.state),15,'white',226)
                if v.info:text(120,120,f"{v.info['width']} × {v.info['height']}",12,'#b5c4d3')
            if v.error or v.notice:text(120,201,v.error or v.notice,10,'white',225)
            bar(15,220,210,v.position/v.duration if v.duration else 0,'video-seek')
            text(15,232,clock(v.position),10,sub,55,'lm');text(225,232,clock(v.duration),10,sub,55,'rm')
            btn(4,240,47,25,'video-rewind','−10s',accent,11)
            btn(54,240,65,25,'video-play','Pause' if v.playing else 'Play',accent,12)
            btn(122,240,47,25,'video-forward','+10s',accent,11)
            btn(172,240,63,25,'video-stop','Stop',ink,12)
            text(6,273,'Mute' if self.music.muted else str(self.music.volume)+'%',10,sub,43,'lm')
            self.buttons.append((0,265,44,278,'video-mute'))
            bar(52,273,168,self.music.volume/100,'video-volume')
            # Keep slider and bottom navigation hit regions distinct.
            l,t,r,b,k=self.buttons[-1];self.buttons[-1]=(l,t,r,min(b,278),k)
        for i,k in enumerate(('Back','Home','Recent')):self.buttons.append((i*80,278,i*80+80,320,k))
        nav3(im,colors);self.task_capture(im);return im

# PocketPi Backup & Recovery: local, explicit, unencrypted archives only.
import zipfile
import threading

class Backup26:
    ROOTS=('Documents','Downloads','Pictures','DCIM','Music','Videos','PocketApps')
    META=('.pocket-settings.json','.pocket-notes.json','.pocket-calendar.json',
          '.pocket-clock-cities.json','.pocket-calc-history.json','.pocket-layout20.json','.pocket-widgets.json',
          '.pocket-music.json','.pocket-favourites.json')
    LIMIT=4*1024**3
    COUNT=5000
    RESERVE=128*1024**2
    def __init__(self,home):
        self.home=Path(home);self.local=self.home/'Backups'/'PocketPi';self.restored=self.home/'Restored'
        self.thread=None;self.busy=False;self.phase='Ready';self.done=0;self.total=1
        self.message='';self.result=None;self.revision=0;self.cancel=False
    @staticmethod
    def private_dir(path):
        # Never follow existing symlink directories.
        if path.is_symlink():raise ValueError('Unsafe folder')
        path.mkdir(mode=0o700,parents=True,exist_ok=True)
        if not path.is_dir():raise ValueError('Folder unavailable')
    def paths(self):
        if (self.home/'Backups').is_symlink():raise ValueError('Unsafe backup folder')
        self.private_dir(self.local)
        if self.local.stat().st_mode&0o077:raise ValueError('Backup folder must be private (0700)')
    def check_space(self,where,size):
        if size>self.LIMIT:raise ValueError('Backup exceeds 4 GB limit')
        if shutil.disk_usage(where).free<size+self.RESERVE:raise ValueError('Not enough free space')
    def report(self,phase,done=0,total=1):
        self.phase=phase;self.done=done;self.total=max(1,total);self.revision+=1
    def check_cancel(self):
        if self.cancel:raise InterruptedError('Cancelled')
    @classmethod
    def permitted(cls,name):
        if not isinstance(name,str) or len(name)>1024 or '\\' in name or '\x00' in name:return False
        parts=name.split('/')
        if any(v in ('','.','..') for v in parts):return False
        if parts==['firmware','pocketpi.py']:return True
        if len(parts)==2 and parts[0]=='settings':return parts[1] in cls.META
        return len(parts)>=3 and parts[0]=='files' and parts[1] in cls.ROOTS and not any(v.startswith('.') for v in parts[2:])
    def collect(self):
        entries=[];total=0;visited=0
        def add(path,name):
            nonlocal total
            self.check_cancel()
            try:
                st=path.lstat()
                if not stat.S_ISREG(st.st_mode) or path.resolve()!=path.absolute():return
            except OSError:return
            if not self.permitted(name):return
            total+=st.st_size
            if total>self.LIMIT or len(entries)>=self.COUNT:raise ValueError('Backup limit: 4 GB / 5000 files')
            entries.append((path,name,st.st_size,st.st_mtime_ns))
        add(Path(__file__).resolve(),'firmware/pocketpi.py')
        for n in self.META:add(self.home/n,'settings/'+n)
        for name in self.ROOTS:
            root=self.home/name
            if root.is_symlink() or not root.is_dir():continue
            for parent,dirs,files in os.walk(root,followlinks=False):
                self.check_cancel();visited+=1
                if visited>10000:raise ValueError('Too many folders')
                dirs[:]=sorted(d for d in dirs if not d.startswith('.') and not (Path(parent)/d).is_symlink() and not os.path.ismount(Path(parent)/d))
                for n in sorted(files):
                    if not n.startswith('.'):
                        path=Path(parent)/n
                        add(path,'files/'+path.relative_to(self.home).as_posix())
        return entries,total
    def unique(self):return time.strftime('PocketPi-%Y%m%d-%H%M%S')+'-'+uuid4().hex[:8]
    def write_backup(self):
        self.paths();self.report('Scanning files')
        entries,total=self.collect();self.check_space(self.local,total+2*1024**2)
        final=self.local/(self.unique()+'.zip');tmp=None;done=0;hashes={}
        try:
            with tempfile.NamedTemporaryFile(dir=self.local,prefix='.backup-',suffix='.part',delete=False) as f:
                tmp=Path(f.name)
                with zipfile.ZipFile(f,'w',zipfile.ZIP_STORED,allowZip64=True) as z:
                    for path,name,size,mtime in entries:
                        self.check_cancel();digest=hashlib.sha256()
                        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
                        with os.fdopen(fd,'rb') as src:
                            st=os.fstat(src.fileno())
                            if not stat.S_ISREG(st.st_mode) or (st.st_size,st.st_mtime_ns)!=(size,mtime):raise ValueError('File changed during backup; retry')
                            with z.open(name,'w',force_zip64=True) as dst:
                                count=0
                                while count<size:
                                    self.check_cancel();chunk=src.read(min(262144,size-count))
                                    if not chunk:raise ValueError('File changed during backup; retry')
                                    dst.write(chunk);digest.update(chunk);count+=len(chunk);done+=len(chunk)
                                    self.report('Backing up',done,total)
                                st2=os.fstat(src.fileno())
                                if (st2.st_size,st2.st_mtime_ns)!=(size,mtime):raise ValueError('File changed during backup; retry')
                        # CRC is stored by ZIP; manifest hashes check content on recovery.
                        hashes[name]=digest.hexdigest()
                    z.writestr('manifest.json',json.dumps({'format':'PocketPi backup 1','version':'3.18 Alpha 1','files':len(entries),'bytes':total,'sha256':hashes}))
                f.flush();os.fsync(f.fileno())
            self.check_cancel();os.replace(tmp,final);tmp=None;return final
        finally:
            if tmp is not None:tmp.unlink(missing_ok=True)
    @staticmethod
    def open_archive(path):
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        f=os.fdopen(fd,'rb')
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):f.close();raise ValueError('Not a regular backup file')
        return f
    def inspect(self,z):
        items=z.infolist()
        if not 1<=len(items)<=self.COUNT+1:raise ValueError('Invalid backup file count')
        names=set();total=0;records=[];manifest=None
        for item in items:
            name=item.filename
            mode=(item.external_attr>>16)&0o170000
            if name in names or item.is_dir() or mode not in (0,stat.S_IFREG) or item.flag_bits&1 or item.compress_type!=zipfile.ZIP_STORED:
                raise ValueError('Unsafe or unsupported archive')
            names.add(name)
            if name=='manifest.json':
                if item.file_size>1024*1024:raise ValueError('Invalid manifest')
                manifest=json.loads(z.read(item))
            else:
                if not self.permitted(name):raise ValueError('Unsafe archive path')
                total+=item.file_size
                if total>self.LIMIT:raise ValueError('Backup too large')
                records.append(item)
        if not isinstance(manifest,dict) or manifest.get('format')!='PocketPi backup 1' or manifest.get('files')!=len(records) or manifest.get('bytes')!=total:
            raise ValueError('Invalid backup manifest')
        hashes=manifest.get('sha256')
        if not isinstance(hashes,dict) or set(hashes)!={r.filename for r in records} or any(not isinstance(v,str) or not re.fullmatch('[0-9a-f]{64}',v) for v in hashes.values()):
            raise ValueError('Missing backup checksums')
        return records,total,hashes
    def recover(self,path,verify=False):
        folder=None;done=0
        try:
            with self.open_archive(path) as f,zipfile.ZipFile(f) as z:
                records,total,hashes=self.inspect(z)
                if not verify:
                    self.private_dir(self.restored)
                    if self.restored.stat().st_mode&0o077:raise ValueError('Restored folder must be private (0700)')
                    self.check_space(self.restored,total)
                    folder=Path(tempfile.mkdtemp(prefix='.recovery-',dir=self.restored))
                for item in records:
                    self.check_cancel()
                    digest=hashlib.sha256()
                    if folder:
                        dest=folder/item.filename;dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
                        out=dest.open('xb')
                    else:out=None
                    try:
                        with z.open(item) as src:
                            count=0
                            while True:
                                self.check_cancel();chunk=src.read(262144)
                                if not chunk:break
                                count+=len(chunk)
                                if count>item.file_size:raise ValueError('Invalid backup size')
                                digest.update(chunk)
                                if out:out.write(chunk)
                                done+=len(chunk);self.report('Verifying' if verify else 'Recovering',done,total)
                        if count!=item.file_size or digest.hexdigest()!=hashes[item.filename]:raise ValueError('Checksum mismatch')
                        if out:out.flush();os.fsync(out.fileno())
                    finally:
                        if out:out.close()
                self.check_cancel()
                if verify:return path
                final=self.restored/self.unique();os.rename(folder,final);folder=None;return final
        finally:
            if folder is not None:shutil.rmtree(folder,ignore_errors=True)
    @staticmethod
    def drives():
        choices=[]
        for base in (Path('/media/orangepi'),Path('/media'),Path('/mnt')):
            try:
                for path in base.iterdir():
                    if not path.is_symlink() and path.is_dir() and os.path.ismount(path) and os.access(path,os.W_OK) and path not in choices:choices.append(path)
            except OSError:pass
        return sorted(choices)
    def archive_list(self,root):
        try:
            return sorted((p for p in root.glob('PocketPi-*.zip') if not p.is_symlink() and p.is_file()),reverse=True)[:100]
        except OSError:return []
    def export(self,path,drive):
        # A mounted target only, never a directory on the system SD card.
        if drive not in self.drives():raise ValueError('Mounted drive unavailable')
        mount_id=drive.stat().st_dev
        self.recover(path,verify=True)
        tmp=None;size=path.stat().st_size;self.check_space(drive,size);done=0
        final=drive/(self.unique()+'.zip')
        try:
            with self.open_archive(path) as src,tempfile.NamedTemporaryFile(dir=drive,prefix='.pocket-',delete=False) as out:
                tmp=Path(out.name)
                while True:
                    self.check_cancel()
                    if not os.path.ismount(drive) or drive.stat().st_dev!=mount_id:raise ValueError('Drive removed')
                    chunk=src.read(262144)
                    if not chunk:break
                    out.write(chunk);done+=len(chunk);self.report('Exporting to drive',done,size)
                out.flush();os.fsync(out.fileno())
            self.check_cancel()
            if done!=size or not os.path.ismount(drive) or drive.stat().st_dev!=mount_id:raise ValueError('Export incomplete')
            self.recover(tmp,verify=True);os.replace(tmp,final);tmp=None;return final
        finally:
            if tmp is not None:
                try:tmp.unlink(missing_ok=True)
                except OSError:pass
    def close(self):
        self.cancel=True
        if self.thread and self.thread.is_alive():self.thread.join(timeout=1.0)
    def launch(self,action,*args):
        if self.busy:return False
        self.busy=True;self.message='';self.result=None;self.cancel=False;self.report('Preparing')
        def work():
            try:
                self.result=action(*args)
                self.message='Complete: '+self.result.name
            except Exception as exc:
                self.message=str(exc)[:125] or type(exc).__name__
                print('[Backup]',self.message,flush=True)
            finally:
                self.busy=False;self.phase='Ready';self.revision+=1
        self.thread=threading.Thread(target=work,daemon=True);self.thread.start();return True

class Pocket26(Pocket25):
    settings_pages=Pocket25.settings_pages+('BackupRecovery',)
    entries3=Pocket25.entries3+(('BackupRecovery','Backup and recovery','restore files export USB archive'),)
    def __init__(self,*args):
        super().__init__(*args)
        self.backup26=Backup26(self.home);self.backup_source='local';self.backup_index=0
        self.backup_confirm=None;self.backup_seen=-1
    def task_safe_page(self,p):
        if p=='BackupRecovery':return 'SetCare'
        return super().task_safe_page(p)
    def settings_back(self):
        if self.page=='BackupRecovery':self.page='SetCare';self.backup_confirm=None;return
        super().settings_back()
    def tick(self):
        changed=super().tick()
        if hasattr(self,'backup26') and self.backup_seen!=self.backup26.revision:
            self.backup_seen=self.backup26.revision;return True
        return changed
    def backup_choices(self):
        drives=self.backup26.drives()
        if self.backup_source=='usb':return self.backup26.archive_list(drives[0]) if len(drives)==1 else []
        return self.backup26.archive_list(self.backup26.local)
    def backup_allowed(self):
        # Protected-app data must not be exported through Settings.
        return not self.pinmode and not (self.sec and self.sec.get('apps'))
    def gesture(self,a,b):
        if self.page!='BackupRecovery' or self.pinmode or self.alarm or self.cal_notice:
            before=self.page;super().gesture(a,b)
            if self.page=='BackupRecovery' and before!=self.page:self.backup_confirm=None;self.backup_index=0
            return
        self.guard()
        if self.pinmode:return
        if max(abs(a[0]-b[0]),abs(a[1]-b[1]))>=23:return
        k=next((key for l,t,r,bo,key in self.buttons if l<=a[0]<r and t<=a[1]<bo),None)
        job=self.backup26
        if job.busy:
            if k=='cancel-job':job.cancel=True
            return
        if k in ('Back','Home','Recent'):
            self.backup_confirm=None;self.page='SetCare' if k=='Back' else k;return
        if not self.backup_allowed():return
        if self.backup_confirm:
            pending=self.backup_confirm;self.backup_confirm=None
            if k!='confirm':return
            action,args=pending
            if action=='create':
                if self.fmjob or not self.note_flush():job.message='Finish file or note work first';return
                self.music_checkpoint(True)
                job.launch(job.write_backup)
            elif action=='restore':job.launch(job.recover,*args)
            elif action=='export':job.launch(job.export,*args)
            return
        if k=='source':self.backup_source='usb' if self.backup_source=='local' else 'local';self.backup_index=0;return
        files=self.backup_choices();self.backup_index=max(0,min(self.backup_index,len(files)-1))
        if k=='prev':self.backup_index=max(0,self.backup_index-1)
        elif k=='next':self.backup_index=min(max(0,len(files)-1),self.backup_index+1)
        elif k=='create':self.backup_confirm=('create',())
        elif files:
            path=files[self.backup_index]
            if k=='verify':job.launch(job.recover,path,True)
            elif k=='restore':self.backup_confirm=('restore',(path,))
            elif k=='export':
                drives=job.drives()
                if len(drives)!=1:job.message='Connect one mounted writable drive'
                else:self.backup_confirm=('export',(path,drives[0]))
    def draw(self):
        if self.page!='BackupRecovery' or self.pinmode or self.alarm or self.cal_notice:return super().draw()
        self.tick();self.guard()
        if self.pinmode or self.alarm or self.cal_notice:return super().draw()
        im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[]
        ink,sub,accent,card=[self.colors[k] for k in ('ink','sub','accent','card')]
        def text(y,s,size=13,c=ink):
            s=str(s).replace('\n',' ')
            while s and d.textlength(s,font=font(size))>226:s=s[:-1]
            d.text((120,y),s,font=font(size),fill=c,anchor='mm')
        def button(x,y,w,h,k,s,c=accent):
            d.rounded_rectangle((x,y,x+w-1,y+h-1),9,card)
            d.text((x+w//2,y+h//2),s,font=font(12),fill=c,anchor='mm')
            self.buttons.append((x,y,x+w,y+h,k))
        text(18,'Backup & recovery',21);job=self.backup26
        if job.busy:
            text(83,job.phase,17);f=min(1,job.done/job.total)
            d.rounded_rectangle((13,111,227,122),5,card)
            if f:d.rounded_rectangle((13,111,13+int(214*f),122),5,accent)
            text(143,f'{f:.0%} · {fm_size(job.done)}',13,sub)
            text(180,'Keep PocketPi powered',12,sub)
            button(49,207,142,42,'cancel-job','Cancel')
        elif not self.backup_allowed():
            text(93,'Backup unavailable',17);text(122,'App locks are active.',13,sub);text(148,'Protected data is not exported.',12,sub)
        elif self.backup_confirm:
            action,args=self.backup_confirm
            text(80,{'create':'Create backup?','restore':'Recover selected backup?','export':'Export to mounted drive?'}[action],16)
            text(108,{'create':'Private ZIP · no encryption','restore':'New folder; nothing overwritten','export':str(args[1]) if action=='export' else ''}[action],12,sub)
            text(136,{'create':'Settings, app data, media, firmware','restore':'No apps or settings auto-applied','export':'Drive copy is not encrypted'}[action],11,sub)
            button(5,180,112,42,'no','Cancel',sub);button(123,180,112,42,'confirm','Confirm')
        else:
            button(7,36,226,34,'create','Create local backup')
            button(7,77,226,29,'source','Source: '+('Mounted drive' if self.backup_source=='usb' else 'Local backups'))
            files=self.backup_choices();self.backup_index=max(0,min(self.backup_index,len(files)-1))
            if files:
                path=files[self.backup_index];text(121,path.name,10,ink)
                try:size=fm_size(path.stat().st_size)
                except OSError:size='Unknown size'
                text(138,f'{self.backup_index+1}/{len(files)} · {size}',11,sub)
                button(6,150,46,29,'prev','‹');button(188,150,46,29,'next','›')
                button(55,150,130,29,'verify','Verify archive')
                button(6,186,112,35,'restore','Recover copy')
                if self.backup_source=='local':button(122,186,112,35,'export','Export to USB')
            else:text(132,'No backups found',15,sub)
            text(237,job.message or 'Keep a copy off the SD card',11,sub)
            if job.result and not job.busy:text(254,'See Backups / Restored folders',10,sub)
        if not job.busy:
            for i,k in enumerate(('Back','Home','Recent')):self.buttons.append((i*80,278,i*80+80,320,k))
            nav3(im,self.colors)
        return im

# Update Center 2.7: discover untrusted files without executing them.
UPDATE_NAME=re.compile(r'pocket[0-9][a-zA-Z0-9_.-]{0,60}\.py',re.I)
def build_details(path):
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,'rb') as f:
            st=os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or not 0<st.st_size<=2**20:return None
            data=f.read(2**20+1)
            if len(data)!=st.st_size:return None
        match=re.search(rb'PocketPi ([0-9]+\.[0-9]+(?: RC[0-9]+| Alpha [0-9]+| Beta)?)',data)
        if not match:return None
        return {'version':match[1].decode(),'sha':hashlib.sha256(data).hexdigest(),'size':len(data)}
    except OSError:return None
def discover_updates(home):
    result=[];seen=set()
    for folder in (home/'Updates',home/'Downloads',home):
        if folder.is_symlink() or not folder.is_dir():continue
        try:
            with os.scandir(folder) as entries:
                names=[]
                for i,e in enumerate(entries):
                    if i>=500:break
                    if UPDATE_NAME.fullmatch(e.name) and e.is_file(follow_symlinks=False):names.append(Path(e.path))
            for path in sorted(names):
                info=build_details(path)
                if info and info['sha'] not in seen:
                    seen.add(info['sha']);result.append((path,info))
                if len(result)>=60:return result
        except OSError:continue
    return result
def status_read():
    try:
        if not protected_build(UPDATE_STATUS):return {}
        with UPDATE_STATUS.open('rb') as f:obj=json.loads(f.read(8193))
        if isinstance(obj,dict) and type(obj.get('percent')) is int and 0<=obj['percent']<=100 and isinstance(obj.get('phase'),str):return obj
    except (OSError,ValueError):pass
    return {}
def update_status(phase,percent,detail=''):
    # Only the root updater writes the persistent status in the protected directory.
    if os.geteuid()!=0:return
    tmp=None
    try:
        with tempfile.NamedTemporaryFile('w',dir=BASE,delete=False) as f:
            tmp=Path(f.name)
            json.dump({'phase':phase,'percent':percent,'detail':str(detail)[:160],'time':time.time()},f)
            f.flush();os.fchmod(f.fileno(),0o644);os.fsync(f.fileno())
        os.replace(tmp,UPDATE_STATUS);tmp=None
        fd=os.open(BASE,os.O_DIRECTORY|os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
        print(f'[Update] {percent}% {phase}: {detail}',flush=True)
    except OSError as exc:print('[Update] status unavailable:',exc,flush=True)
    finally:
        if tmp:tmp.unlink(missing_ok=True)
def staged_candidate(path,home):
    # Explicit sudo command; never import/execute the downloaded build to approve it.
    path=Path(path).absolute();home=Path(home).resolve()
    if path.parent not in (home,home/'Updates',home/'Downloads') or path.parent.resolve()!=path.parent or not UPDATE_NAME.fullmatch(path.name):
        raise ValueError('Use a PocketPi build in home, Updates, or Downloads')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or not 0<st.st_size<=2**20:raise ValueError('Invalid build file')
        data=f.read(2**20+1)
        now=os.fstat(f.fileno())
        if len(data)!=st.st_size or (now.st_size,now.st_mtime_ns)!=(st.st_size,st.st_mtime_ns):
            raise ValueError('Build changed during read')
    if not re.search(rb'PocketPi [0-9]+\.[0-9]+',data):raise ValueError('No PocketPi version found')
    compile(data,str(path),'exec')
    return data

class Pocket27(Pocket26):
    def __init__(self,*args):
        super().__init__(*args)
        self.update_files=[];self.update_index=0;self.update_tab='main';self.update_confirm=None
        self.update_snapshot={};self.update_refreshed=0
        folder=self.home/'Updates'
        try:
            if not folder.is_symlink():folder.mkdir(exist_ok=True)
        except OSError:pass
    def update_scan(self):
        self.update_files=discover_updates(self.home);self.update_index=0
        self.update_snapshot={};self.update_refreshed=0
    def update_details(self):
        now=time.monotonic()
        if now-self.update_refreshed>2 or not self.update_snapshot:
            self.update_snapshot={name:build_details(path) if protected_build(path) else None for name,path in (('active',ACTIVE),('staged',STAGED),('backup',BACKUP))}
            self.update_snapshot['status']=status_read();self.update_refreshed=now
        return self.update_snapshot
    def settings_result(self,r):
        super().settings_result(r)
        if hasattr(self,'update_refreshed'):self.update_refreshed=0
    def gesture(self,a,b):
        if self.page!='Updates' or self.pinmode or self.alarm or self.cal_notice:
            before=self.page;super().gesture(a,b)
            if self.page=='Updates' and before!='Updates':
                self.update_tab='main';self.update_confirm=None;self.update_scan()
            return
        self.guard()
        if self.pinmode or max(abs(a[0]-b[0]),abs(a[1]-b[1]))>=23:return
        k=next((k for l,t,r,bo,k in self.buttons if l<=a[0]<r and t<=a[1]<bo),None)
        if self.update_confirm:
            action,sha=self.update_confirm;self.update_confirm=None
            if k!='confirm':return
            if self.sec and self.sec.get('apps'):
                self.settings_error='Protected app locks active';return
            if self.backup26.busy or self.fmjob or not self.note_flush():
                self.settings_error='Finish backup or file work first';return
            self.update_refreshed=0
            current=self.update_details().get('staged' if action=='apply' else 'backup')
            if not current or current['sha']!=sha:self.settings_error='Approved build changed; recheck';return
            self.music_checkpoint(True);self.music.stop();self.video.pause();self.sound.stop()
            self.settings_request('local-update',action=action,sha=sha)
            return
        if k=='Back':
            if self.update_tab!='main':self.update_tab='main'
            else:self.settings_back()
            return
        if k in ('Home','Recent'):self.page=k;return
        if self.wait or self.settings_pending:return
        if k=='refresh':self.update_scan();self.settings_error='Scan complete';return
        if k=='files':self.update_tab='files';self.update_scan();return
        if k=='prev':self.update_index=max(0,self.update_index-1);return
        if k=='next':self.update_index=min(max(0,len(self.update_files)-1),self.update_index+1);return
        if k in ('apply','rollback'):
            info=self.update_details().get('staged' if k=='apply' else 'backup')
            if not info:self.settings_error='No approved build';return
            if self.sec and self.sec.get('apps'):self.settings_error='Protected app locks active';return
            self.update_confirm=(k,info['sha'])
    def draw(self):
        if self.page!='Updates' or self.pinmode or self.alarm or self.cal_notice:return super().draw()
        self.tick();self.guard()
        if self.pinmode or self.alarm or self.cal_notice:return super().draw()
        im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[]
        ink,sub,accent,card=[self.colors[k] for k in ('ink','sub','accent','card')]
        def txt(x,y,s,z=13,c=ink,anchor='mm',width=224):
            s=str(s).replace('\n',' ')
            while s and d.textlength(s,font=font(z))>width:s=s[:-1]
            d.text((x,y),s,font=font(z),fill=c,anchor=anchor)
        def btn(x,y,w,h,k,s,c=accent):
            d.rounded_rectangle((x,y,x+w-1,y+h-1),9,card)
            txt(x+w//2,y+h//2,s,12,c,width=w-5)
            self.buttons.append((x,y,x+w,y+h,k))
        txt(120,19,'Update Center',22);info=self.update_details()
        if self.update_confirm:
            action,sha=self.update_confirm;target=info.get('staged' if action=='apply' else 'backup')
            txt(120,72,'Install approved build?' if action=='apply' else 'Roll back firmware?',17)
            txt(120,105,target['version'] if target else 'Unavailable',17,accent)
            txt(120,135,'SHA-256 '+sha[:16],11,sub)
            txt(120,158,'Previous launcher is preserved.',12,sub)
            txt(120,179,'PocketPi will restart.',12,sub)
            btn(7,207,110,42,'cancel','Cancel',sub);btn(123,207,110,42,'confirm','Confirm')
        elif self.update_tab=='files':
            files=self.update_files;txt(120,45,'Local update files',15,sub)
            if files:
                self.update_index=max(0,min(self.update_index,len(files)-1));path,detail=files[self.update_index]
                txt(120,70,path.name,13);txt(120,91,detail['version'],18,accent)
                txt(120,113,'SHA-256 '+detail['sha'][:16],11,sub)
                txt(120,132,str(path.parent),10,sub)
                approved=info.get('staged') and info['staged']['sha']==detail['sha']
                txt(120,152,'Approved · ready to install' if approved else 'Not approved · stage in PuTTY',12,accent if approved else sub)
                if approved:btn(49,175,142,34,'apply','Install approved')
                else:txt(120,181,'Use administrator stage command',11,sub)
                btn(7,218,48,34,'prev','‹');btn(185,218,48,34,'next','›')
                txt(120,235,f'{self.update_index+1} / {len(files)}',12)
            else:txt(120,94,'No update files found',16);txt(120,124,'Copy builds to ~/Updates',13,sub);btn(46,174,148,36,'refresh','Rescan')
        else:
            for i,(key,label) in enumerate((('active','Installed'),('staged','Approved'),('backup','Previous'))):
                item=info.get(key);y=47+23*i
                txt(10,y,label,12,sub,'lm');txt(230,y,item['version'] if item else 'None',13,accent,'rm',143)
            status=info.get('status') or {};percent=status.get('percent',0)
            txt(120,112,status.get('phase','No recent updates'),13)
            d.rounded_rectangle((12,126,228,136),5,card)
            if percent:d.rounded_rectangle((12,126,12+int(216*percent/100),136),5,accent)
            txt(120,151,(status.get('detail','') or 'Updates require approval')[:80],11,sub)
            btn(7,166,110,36,'files','Browse builds');btn(123,166,110,36,'refresh','Check versions')
            btn(7,208,110,36,'apply','Install approved',accent if info.get('staged') else sub)
            btn(123,208,110,36,'rollback','Roll back',accent if info.get('backup') else sub)
        if self.settings_error:txt(120,266,self.settings_error,10,sub)
        for i,k in enumerate(('Back','Home','Recent')):self.buttons.append((i*80,278,i*80+80,320,k))
        nav3(im,self.colors);return im

# Bounded, foreground-initiated HTTPS text browser.
from html.parser import HTMLParser
from urllib.parse import urlsplit,urljoin
from urllib.request import build_opener,HTTPRedirectHandler,Request

def web_url28(value):
    value=str(value).strip()
    if not value or len(value)>2048 or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in value):raise ValueError('Enter a valid HTTPS address')
    if '://' not in value:
        if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:',value):raise ValueError('HTTPS only')
        value='https://'+value
    p=urlsplit(value)
    if p.scheme.lower()!='https' or not p.hostname or p.username or p.password or '\\' in value:raise ValueError('HTTPS only; no sign-in URLs')
    _=p.port
    return value

class WebHTML28(HTMLParser):
    blocks={'p','div','li','br','h1','h2','h3','h4','section','article','tr','header','footer','blockquote','pre','hr'}
    hidden={'script','style','noscript','form','iframe','object','svg','template','button','select','textarea'}
    def __init__(self,url):
        super().__init__(convert_charrefs=True)
        self.url=url;self.items=[];self.buf='';self.link=None;self.skip=[];self.head=False;self.in_title=False;self.title='';self.count=0
    def flush(self):
        s=' '.join(self.buf.split());self.buf=''
        if s and len(self.items)<400 and self.count<32000:
            s=s[:min(2000,32000-self.count)];self.count+=len(s);self.items.append((s,self.link))
    def handle_starttag(self,tag,attrs):
        if self.skip:
            if tag in self.hidden:self.skip.append(tag)
            return
        if tag in self.hidden:self.flush();self.skip.append(tag);return
        if tag=='head':self.head=True;return
        if tag=='title':self.in_title=True;return
        if self.head:return
        if tag in self.blocks:self.flush()
        if tag=='a':
            self.flush();self.link=None
            try:self.link=web_url28(urljoin(self.url,dict(attrs).get('href') or '')) if dict(attrs).get('href') else None
            except (ValueError,TypeError):pass
    def handle_endtag(self,tag):
        if self.skip:
            if tag==self.skip[-1]:self.skip.pop()
            return
        if tag=='head':self.head=False
        if tag=='title':self.in_title=False
        if tag=='a':self.flush();self.link=None
        elif tag in self.blocks:self.flush()
    def handle_data(self,s):
        if self.skip:return
        if self.in_title:self.title=(self.title+s)[:120]
        elif not self.head and len(self.buf)<2400:self.buf+=s[:2400-len(self.buf)]
    def result(self):
        self.flush()
        return (' '.join(self.title.split()) or urlsplit(self.url).hostname,self.items or [('No readable text on this page.',None)])

class WebRedirect28(HTTPRedirectHandler):
    max_redirections=5
    max_repeats=2
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if urlsplit(newurl).scheme.lower()!='https':raise ValueError('Non-HTTPS redirect blocked')
        return super().redirect_request(req,fp,code,msg,headers,web_url28(newurl))

def web_fetch28(url):
    url=web_url28(url)
    opener=build_opener(WebRedirect28())
    req=Request(url,headers={'User-Agent':'PocketPi Text Browser/2.8','Accept':'text/html,text/plain','Accept-Encoding':'identity'})
    end=time.monotonic()+15
    with opener.open(req,timeout=6) as r:
        final=web_url28(r.geturl())
        kind=r.headers.get_content_type()
        if kind not in ('text/html','text/plain') or r.headers.get('Content-Disposition','').lower().startswith('attachment'):raise ValueError('Only readable web pages are supported')
        if r.headers.get('Content-Encoding','identity').lower()!='identity':raise ValueError('Unsupported page encoding')
        data=bytearray()
        while len(data)<=524288:
            if time.monotonic()>end:raise TimeoutError('Page took too long')
            chunk=r.read(min(16384,524289-len(data)))
            if not chunk:break
            data.extend(chunk)
        truncated=len(data)>524288
        try:s=bytes(data[:524288]).decode(r.headers.get_content_charset() or 'utf-8',errors='replace')
        except LookupError:s=bytes(data[:524288]).decode('utf-8',errors='replace')
    if kind=='text/html':
        parser=WebHTML28(final);parser.feed(s);parser.close();title,items=parser.result()
    else:title=urlsplit(final).hostname;items=[(s[:32000],None)]
    if truncated:items.append(('Page size limit reached.',None))
    return (final,title,items)

class MiniWeb28:
    start=('', 'PocketPi Browser', [('Enter an HTTPS address to open a page.',None),('Tap blue links to follow them.',None),('Python documentation','https://docs.python.org/3/'),('Wikipedia','https://en.wikipedia.org/wiki/Main_Page'),('Text only. No scripts, forms or downloads.',None)])
    def __init__(self):
        self.history=[self.start];self.index=0;self.scroll=0;self.worker=None;self.result=None;self.error='';self.reload=False;self.cancelled=False
    @property
    def current(self):return self.history[self.index]
    @property
    def busy(self):return self.worker is not None
    def load(self,url,reload=False):
        if self.busy:return
        try:url=web_url28(url)
        except ValueError as e:self.error=str(e);return
        self.error='';self.result=None;self.reload=reload;self.cancelled=False
        def work():
            try:self.result=(web_fetch28(url),None)
            except Exception as e:self.result=(None,str(e)[:160] or 'Unable to load page')
        self.worker=threading.Thread(target=work,daemon=True);self.worker.start()
    def poll(self):
        if self.worker is None or self.worker.is_alive():return False
        self.worker=None
        if self.cancelled:self.result=None;return True
        page,error=self.result or (None,'Unable to load page')
        self.result=None
        if error:self.error=error
        elif page:
            if self.reload:self.history[self.index]=page
            else:
                self.history=(self.history[:self.index+1]+[page])[-12:];self.index=len(self.history)-1
            self.scroll=0
        return True
    def move(self,n):
        if self.busy:self.cancelled=True
        self.index=max(0,min(len(self.history)-1,self.index+n));self.scroll=0;self.error=''
    def home(self):
        if self.busy:self.cancelled=True
        self.history=(self.history[:self.index+1]+[self.start])[-12:];self.index=len(self.history)-1;self.scroll=0;self.error=''

class Pocket28(Pocket27):
    private_tasks=tuple(Pocket27.private_tasks)+('Browser',)
    def __init__(self,*args):
        super().__init__(*args)
        self.web28=MiniWeb28();self.web_edit=False;self.web_address='';self.web_symbols=False;self.web_shift=False;self.web_lines=[];self.web_cache_key=None
    def task_app(self,p):
        return 'Browser' if p=='Browser' else super().task_app(p)
    def task_dismiss(self,app):
        if app=='Browser' and hasattr(self,'web28'):
            self.web28.cancelled=self.web28.busy;self.web28.history=[self.web28.start];self.web28.index=0;self.web28.scroll=0;self.web_edit=False
        return super().task_dismiss(app)
    def tick(self):
        changed=super().tick()
        return (self.web28.poll() if hasattr(self,'web28') else False) or changed
    def gesture(self,a,b):
        if self.page!='Browser' or self.pinmode or self.alarm or self.cal_notice:return super().gesture(a,b)
        self.guard()
        if self.pinmode:return
        web=self.web28;dx,dy=b[0]-a[0],b[1]-a[1]
        if abs(dy)>25 and abs(dy)>abs(dx) and not self.web_edit:
            web.scroll=max(0,min(max(0,len(self.web_lines)-11),web.scroll+(-5 if dy>0 else 5)));return
        if max(abs(dx),abs(dy))>=23:return
        k=next((k for l,t,r,bo,k in self.buttons if l<=a[0]<r and t<=a[1]<bo),None)
        if self.web_edit:
            if isinstance(k,tuple) and k[0]=='char':self.web_address=(self.web_address+k[1])[:512]
            elif k=='symbols':self.web_symbols=not self.web_symbols
            elif k=='shift':self.web_shift=not self.web_shift
            elif k=='del':self.web_address=self.web_address[:-1]
            elif k=='clear':self.web_address=''
            elif k=='done':self.web_edit=False;web.load(self.web_address)
            elif k=='Back':self.web_edit=False
            elif k in ('Home','Recent'):self.web_edit=False;self.openapp(k)
            return
        if k=='address' and not web.busy:self.web_edit=True;self.web_address=web.current[0];self.web_symbols=False;self.web_shift=False
        elif k=='backweb':web.move(-1)
        elif k=='forwardweb':web.move(1)
        elif k=='reloadweb' and web.current[0]:web.load(web.current[0],True)
        elif k=='startweb':web.home()
        elif k=='upweb':web.scroll=max(0,web.scroll-8)
        elif k=='downweb':web.scroll=min(max(0,len(self.web_lines)-11),web.scroll+8)
        elif isinstance(k,tuple) and k[0]=='link':web.load(k[1])
        elif k=='Back':self.page='Home'
        elif k in ('Home','Recent'):self.openapp(k)
    def draw(self):
        if self.page!='Browser' or self.pinmode or self.alarm or self.cal_notice:return super().draw()
        self.tick();self.guard()
        if self.pinmode or self.alarm or self.cal_notice:return super().draw()
        web=self.web28;im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[]
        ink,sub,accent,card=[self.colors[k] for k in ('ink','sub','accent','card')]
        def txt(x,y,s,z=13,c=ink,anchor='lm',width=222,tail=False):
            s=str(s).replace('\n',' ')
            while s and d.textlength(s,font=font(z))>width:s=s[1:] if tail else s[:-1]
            d.text((x,y),s,font=font(z),fill=c,anchor=anchor)
        def btn(x,y,w,h,k,s,c=accent):
            d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),7,card)
            txt(x+w//2,y+h//2,s,12,c,'mm',w-6);self.buttons.append((x,y,x+w,y+h,k))
        url,title,items=web.current
        if self.web_edit:
            txt(8,14,'HTTPS address',15)
            d.rounded_rectangle((5,29,235,77),8,card)
            txt(10,53,self.web_address or 'example.com',14,ink if self.web_address else sub,width=220,tail=True)
            txt(8,90,'Enter address, then Go',12,sub)
            rows=('1234567890','-/:?&=_%#','.+@~!$') if self.web_symbols else ('qwertyuiop','asdfghjkl','zxcvbnm')
            keyboard3(self,im,108,rows,self.web_shift and not self.web_symbols,[(43,'symbols','ABC' if self.web_symbols else '123'),(34,'shift','↑'),(44,'clear','Clear'),(26,('char','.'),'.'),(42,'del','⌫'),(51,'done','Go')],None)
        else:
            btn(4,3,232,34,'address',url or 'Enter HTTPS address',ink)
            for i,(k,s) in enumerate((('backweb','‹ Back'),('forwardweb','Next ›'),('reloadweb','Reload'),('startweb','Start'))):btn(i*60,37,60,29,k,s)
            txt(8,76,'Loading…' if web.busy else title,14,accent)
            if self.web_cache_key is None or self.web_cache_key[0] is not items or self.web_cache_key[1]!=web.error:
                lines=[]
                for s,link in ([('Error: '+web.error,None)] if web.error else items):
                    for line in textwrap.wrap(s,width=34,break_long_words=True,replace_whitespace=True):
                        if len(lines)>=600:break
                        # fit the physical screen, including wide Unicode characters
                        while line:
                            n=len(line)
                            while n>1 and d.textlength(line[:n],font=font(13))>222:n-=1
                            lines.append((line[:n],link));line=line[n:]
                            if len(lines)>=600:break
                    if len(lines)>=600:break
                self.web_lines=lines;self.web_cache_key=(items,web.error)
            lines=self.web_lines
            self.web_lines=lines;web.scroll=max(0,min(web.scroll,max(0,len(lines)-11)))
            for i,(s,link) in enumerate(lines[web.scroll:web.scroll+11]):
                y=91+i*14;txt(8,y+6,s,13,accent if link else ink)
                if link:self.buttons.append((4,y,236,y+14,('link',link)))
            btn(4,248,70,28,'upweb','↑ Page');btn(166,248,70,28,'downweb','↓ Page')
            txt(120,262,f'{min(web.scroll+1,len(lines))}/{len(lines)}',11,sub,'mm',86)
        nav3(im,self.colors)
        for i,k in enumerate(('Back','Home','Recent')):self.buttons.append((80*i,278,80*(i+1),320,k))
        self.task_capture(im);return im


# Chromium renderer: private DevTools pipe, no TCP debug listener, no sandbox bypass.
import queue
import base64
import io
from urllib.parse import quote_plus

def browser_address29(s):
    s=str(s).strip()
    if not s or len(s)>2048 or any(ord(c)<32 or ord(c)==127 for c in s):raise ValueError('Invalid address')
    scheme=urlsplit(s).scheme.lower()
    if scheme in ('http','https'):
        p=urlsplit(s)
    elif '://' in s or re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:',s):
        raise ValueError('Only web addresses are supported')
    elif ' ' in s or ('.' not in s.split('/')[0] and s!='localhost'):
        return 'https://www.google.com/search?q='+quote_plus(s)
    else:p=urlsplit('https://'+s)
    if not p.hostname or p.username or p.password or any(c.isspace() for c in p.netloc) or '\\' in s:raise ValueError('Invalid web address')
    _=p.port
    return p.geturl()

class BrowserPipe29:
    def __init__(self,exe,profile,stop):
        self.proc=None;self.r=None;self.w=None;self.buf=bytearray();self.serial=0;self.stop=stop
        a,b=os.pipe();c,d=os.pipe()
        # Chromium reads fd 3 and writes fd 4. Duplicate originals before remapping.
        launch="import os,sys,fcntl; a=fcntl.fcntl(int(sys.argv[1]),fcntl.F_DUPFD_CLOEXEC,10); b=fcntl.fcntl(int(sys.argv[2]),fcntl.F_DUPFD_CLOEXEC,10); os.dup2(a,3); os.dup2(b,4); os.close(a); os.close(b); [os.close(f) for f in {int(sys.argv[1]),int(sys.argv[2])}-{3,4}]; os.execv(sys.argv[3],sys.argv[3:])"
        args=[exe,'--headless=new','--remote-debugging-pipe','--no-first-run','--no-default-browser-check',
              '--disable-gpu','--renderer-process-limit=2','--window-size=360,330','--user-data-dir='+str(profile),
              'about:blank']
        try:
            if 'PocketPiI2S' in Path('/proc/asound/cards').read_text():args.insert(-1,'--alsa-output-device=plughw:CARD=PocketPiI2S,DEV=0')
        except OSError:pass
        try:self.proc=sp.Popen([sys.executable,'-I','-c',launch,str(a),str(d),*args],
                             pass_fds=(a,d),stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True)
        except BaseException:
            os.close(b);os.close(c);raise
        finally:os.close(a);os.close(d)
        self.r=c;self.w=b;os.set_blocking(self.r,False);os.set_blocking(self.w,False)
    def call(self,method,params=None,session=None,timeout=12):
        self.serial+=1;serial=self.serial
        body={'id':serial,'method':method,'params':params or {}}
        if session:body['sessionId']=session
        payload=memoryview(json.dumps(body,separators=(',',':')).encode()+b'\0')
        until=time.monotonic()+timeout
        while payload:
            if self.stop.is_set():raise InterruptedError()
            if time.monotonic()>until:raise TimeoutError('Browser command timed out')
            if select.select([],[self.w],[],.1)[1]:
                n=os.write(self.w,payload);payload=payload[n:]
        while True:
            if self.stop.is_set():raise InterruptedError()
            if time.monotonic()>until:raise TimeoutError('Browser stopped responding')
            pos=self.buf.find(b'\0')
            if pos>=0:
                raw=bytes(self.buf[:pos]);del self.buf[:pos+1]
                message=json.loads(raw)
                if message.get('id')!=serial:continue
                if 'error' in message:raise RuntimeError(method+': '+message['error'].get('message','Browser command failed'))
                return message.get('result',{})
            if select.select([self.r],[],[],.1)[0]:
                data=os.read(self.r,65536)
                if not data:raise RuntimeError('Chromium closed unexpectedly')
                self.buf.extend(data)
                if len(self.buf)>4*1024*1024:raise RuntimeError('Browser response too large')
    def close(self):
        if self.proc:
            try:os.killpg(self.proc.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:self.proc.wait(timeout=1.2)
            except sp.TimeoutExpired:
                try:os.killpg(self.proc.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                try:self.proc.wait(timeout=1)
                except sp.TimeoutExpired:pass
        for fd in (self.r,self.w):
            if fd is not None:
                try:os.close(fd)
                except OSError:pass

def browser_memory29():
    try:
        for line in Path('/proc/meminfo').read_text().splitlines():
            if line.startswith('MemAvailable:'):return int(line.split()[1])
    except (OSError,ValueError,IndexError):pass
    return None

def inactive_page29(error):
    text=str(error).lower()
    return any(x in text for x in ('not attached to an active page','not attached to a page',
        'session with given id not found','session not found','no target with given id',
        'target closed','target navigated or closed','target is closed','target crashed',
        'no such target','no frame with given id','frame with the given id was not found'))

class BrowserPage29:
    """Own a single explicitly created, activated top-level page session."""
    def __init__(self,pipe,stop):
        self.pipe=pipe;self.stop=stop;self.target=None;self.session=None
        self.height=330
    def active_targets(self):
        return [t for t in self.pipe.call('Target.getTargets',timeout=20).get('targetInfos',[])
                if t.get('type')=='page' and not t.get('subtype') and t.get('targetId')]
    def raw(self,method,params=None):
        return self.pipe.call(method,params,self.session)
    def detach(self):
        previous=self.session;self.session=None
        if previous:
            try:self.pipe.call('Target.detachFromTarget',{'sessionId':previous},timeout=3)
            except (RuntimeError,TimeoutError):pass
    def connect(self,fresh=False):
        last=None
        for attempt in range(6):
            if self.stop.is_set():raise InterruptedError()
            try:
                self.detach()
                valid={t['targetId'] for t in self.active_targets()}
                if fresh or self.target not in valid:
                    self.target=self.pipe.call('Target.createTarget',{'url':'about:blank'},timeout=20)['targetId']
                    fresh=False
                self.pipe.call('Target.activateTarget',{'targetId':self.target})
                self.session=self.pipe.call('Target.attachToTarget',{'targetId':self.target,'flatten':True})['sessionId']
                self.raw('Page.enable')
                self.raw('Emulation.setDeviceMetricsOverride',{'width':360,'height':self.height,'deviceScaleFactor':1,
                    'mobile':False,'screenWidth':360,'screenHeight':self.height})
                self.raw('Page.getNavigationHistory')
                return
            except (RuntimeError,TimeoutError) as exc:
                last=exc
                if attempt==2 and inactive_page29(exc):fresh=True
                if self.stop.wait(.45):raise InterruptedError()
        raise RuntimeError('Could not attach to active browser page: '+str(last))
    def call(self,method,params=None):
        try:return self.raw(method,params)
        except RuntimeError as exc:
            if not inactive_page29(exc):raise
            # Re-activate and establish a new session. Never repeat clicks,
            # key presses, or other operations that could submit a form.
            self.connect()
            if method in ('Page.getNavigationHistory','Page.captureScreenshot','Emulation.setDeviceMetricsOverride'):
                return self.raw(method,params)
            raise RuntimeError('Page reconnected. Please try the action again.') from exc
    def resize(self,height):
        self.height=height
        return self.call('Emulation.setDeviceMetricsOverride',{'width':360,'height':height,
            'deviceScaleFactor':1,'mobile':False,'screenWidth':360,'screenHeight':height})

class Chromium29:
    def __init__(self,home):
        self.home=home;self.exe=shutil.which('chromium') or shutil.which('chromium-browser')
        self.worker=None;self.stop_event=None;self.commands=None
        self.frame=None;self.url='';self.message='';self.revision=0;self.ready=False;self.height=330
        self.last_url='';self.closed=False;self.title30='';self.link30=None;self.link_rev30=0
    @property
    def running(self):return self.worker is not None and self.worker.is_alive()
    def start(self):
        if self.running:return
        if not self.exe:self.message='Chromium not installed';self.revision+=1;return
        if os.geteuid()==0:self.message='Browser must run as normal user';self.revision+=1;return
        available=browser_memory29()
        if available is not None and available<150000:self.message='Not enough free RAM for Chromium';self.revision+=1;return
        self.frame=None;self.url='';self.ready=False;self.height=330;self.message='Starting Chromium…';self.revision+=1
        self.stop_event=threading.Event();self.commands=queue.Queue(maxsize=48)
        self.worker=threading.Thread(target=self._run,args=(self.stop_event,self.commands),daemon=True)
        self.worker.start()
    def send(self,kind,*args):
        if not self.running or not self.ready or self.stop_event.is_set():return False
        try:self.commands.put_nowait((kind,args));return True
        except queue.Full:return False
    def stop(self):
        if self.stop_event:self.stop_event.set()
        self.ready=False;self.frame=None
    def close(self):
        self.stop()
        if self.worker:self.worker.join(3)
    def _run(self,stop,commands):
        pipe=None
        try:
            profile=self.home/'.pocket-browser29'
            if profile.is_symlink():raise RuntimeError('Browser profile must not be a symlink')
            profile.mkdir(mode=0o700,exist_ok=True);profile.chmod(0o700)
            pipe=BrowserPipe29(self.exe,profile,stop)
            page=BrowserPage29(pipe,stop)
            # Do not attach to a startup/restored/prerendered tab.
            page.connect(fresh=True)
            def c(method,params=None):return page.call(method,params)
            def resize(height):return page.resize(height)
            # Disallow unattended downloads. The firmware has no browser download approval UI.
            pipe.call('Browser.setDownloadBehavior',{'behavior':'deny'})
            self.ready=True;self.message='';self.revision+=1
            next_frame=0;next_check=0;low=0;frame_errors=0
            while not stop.is_set():
                now=time.monotonic()
                if now>=next_check:
                    available=browser_memory29()
                    low=low+1 if available is not None and available<90000 else 0
                    if low>=3:raise RuntimeError('Browser closed: low available RAM')
                    # Only keep normal top-level tabs; never close Chromium's
                    # prerendered targets or the page to which we are attached.
                    targets=page.active_targets()
                    if page.target not in {t['targetId'] for t in targets}:
                        page.connect()
                    for t in targets:
                        if t['targetId']!=page.target:
                            try:pipe.call('Target.closeTarget',{'targetId':t['targetId']},timeout=4)
                            except RuntimeError:pass
                    next_check=now+2
                try:kind,args=commands.get(timeout=.05)
                except queue.Empty:kind=None;args=()
                if kind:
                    try:
                        if kind=='navigate':
                            url=browser_address29(args[0])
                            out=c('Page.navigate',{'url':url})
                            if out.get('errorText'):self.message=out['errorText'][:100]
                            else:self.message=''
                        elif kind=='history':
                            h=c('Page.getNavigationHistory');idx=h['currentIndex']+args[0]
                            if 0<=idx<len(h['entries']):c('Page.navigateToHistoryEntry',{'entryId':h['entries'][idx]['id']})
                        elif kind=='reload':c('Page.reload')
                        elif kind=='home':c('Page.navigate',{'url':'about:blank'})
                        elif kind=='resize':resize(args[0]);self.height=args[0]
                        elif kind=='click':
                            x,y=args
                            for event in ('mousePressed','mouseReleased'):
                                c('Input.dispatchMouseEvent',{'type':event,'x':x,'y':y,'button':'left','clickCount':1})
                        elif kind=='scroll':
                            x,y,dx,dy=args;c('Input.dispatchMouseEvent',{'type':'mouseWheel','x':x,'y':y,'deltaX':dx,'deltaY':dy})
                        elif kind=='link30':
                            x,y=map(float,args)
                            script='(()=>{const e=document.elementFromPoint('+str(x)+','+str(y)+');const a=e&&e.closest("a[href]");return a?a.href:null;})()'
                            info=c('Runtime.evaluate',{'expression':script,'returnByValue':True})
                            link=info.get('result',{}).get('value')
                            try:self.link30=web_url28(link) if isinstance(link,str) else None
                            except ValueError:self.link30=None
                            self.link_rev30+=1;self.revision+=1
                        elif kind=='text':c('Input.insertText',{'text':args[0]})
                        elif kind=='key':
                            key,code=args
                            for event in ('keyDown','keyUp'):
                                c('Input.dispatchKeyEvent',{'type':event,'key':key,'code':key,'windowsVirtualKeyCode':code,'nativeVirtualKeyCode':code})
                        next_frame=0
                    except (ValueError,RuntimeError) as e:self.message=str(e)[:100];self.revision+=1
                if time.monotonic()>=next_frame:
                    try:
                        h=c('Page.getNavigationHistory');entries=h.get('entries',[]);idx=h.get('currentIndex',-1)
                        if 0<=idx<len(entries):
                            self.url=entries[idx].get('url','');self.title30=entries[idx].get('title','')
                            if self.url.startswith(('https://','http://')):self.last_url=self.url
                        # Capture only the small viewport, not the full webpage.
                        shot=c('Page.captureScreenshot',{'format':'jpeg','quality':62,'fromSurface':True,'captureBeyondViewport':False})
                        raw=shot.get('data','')
                        if len(raw)>1500000:raise RuntimeError('Browser frame too large')
                        with Image.open(io.BytesIO(base64.b64decode(raw))) as im:
                            if im.width*im.height>1000000:raise RuntimeError('Browser frame too large')
                            self.frame=im.convert('RGB')
                        if self.message=='Waiting for active page…':self.message=''
                        frame_errors=0;self.revision+=1;next_frame=time.monotonic()+.55
                    except RuntimeError as exc:
                        if not inactive_page29(exc):raise
                        frame_errors+=1
                        if frame_errors>=3:raise RuntimeError('Browser page repeatedly disconnected; reopen browser') from exc
                        self.message='Waiting for active page…';self.revision+=1
                        next_frame=time.monotonic()+.8
        except InterruptedError:pass
        except Exception as e:
            if not stop.is_set():self.message=str(e)[:140] or 'Browser unavailable'
        finally:
            if pipe:pipe.close()
            self.ready=False;self.frame=None;self.revision+=1

class Pocket29(Pocket28):
    def __init__(self,*args):
        super().__init__(*args)
        self.chromium29=Chromium29(self.home);self.fullweb=True;self.web29_seen=-1
        self.web29_keys=False;self.web29_edit=False;self.web29_entry='';self.web29_shift=False;self.web29_symbols=False
    def may_animate(self):
        if self.page=='Browser':return False
        return super().may_animate()
    def task_dismiss(self,app):
        if app=='Browser' and hasattr(self,'chromium29'):self.chromium29.stop();self.web29_keys=self.web29_edit=False
        return super().task_dismiss(app)
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'chromium29'):return changed
        w=self.chromium29
        if self.page!='Browser' or self.pinmode or self.alarm or self.cal_notice or self.screen_blank:
            if w.running and w.ready:w.stop()
            elif w.running and w.stop_event and not w.stop_event.is_set():w.stop()
            self.web29_keys=self.web29_edit=False
        if w.revision!=self.web29_seen:self.web29_seen=w.revision;return True
        return changed
    def gesture(self,a,b):
        if self.page!='Browser' or self.pinmode or self.alarm or self.cal_notice:return super().gesture(a,b)
        self.guard()
        if self.pinmode:return
        w=self.chromium29;dx,dy=b[0]-a[0],b[1]-a[1]
        if not self.fullweb:
            if (a[1]<34 and a[0]>=184 and max(abs(dx),abs(dy))<23 and not self.web_edit) or (a[1]<30 and b[1]-a[1]>45):
                self.fullweb=True;return
            return super().gesture(a,b)
        k=next((k for l,t,r,bo,k in self.buttons if l<=a[0]<r and t<=a[1]<bo),None)
        if k in ('Home','Recent','Back') and max(abs(dx),abs(dy))<23:
            if k=='Back' and (self.web29_edit or self.web29_keys):
                self.web29_edit=self.web29_keys=False;w.send('resize',330);return
            w.stop();self.web29_edit=self.web29_keys=False
            if k=='Back':self.page='Home'
            else:self.openapp(k)
            return
        if self.web29_edit or self.web29_keys:
            if max(abs(dx),abs(dy))>=23:return
            if isinstance(k,tuple) and k[0]=='char':
                if self.web29_edit:self.web29_entry=(self.web29_entry+k[1])[:512]
                else:w.send('text',k[1])
            elif k=='shift':self.web29_shift=not self.web29_shift
            elif k=='symbols':self.web29_symbols=not self.web29_symbols
            elif k=='del':
                if self.web29_edit:self.web29_entry=self.web29_entry[:-1]
                else:w.send('key','Backspace',8)
            elif k=='clear':
                if self.web29_edit:self.web29_entry=''
                else:w.send('key','Tab',9)
            elif k=='done':
                if self.web29_edit:
                    try:
                        address=browser_address29(self.web29_entry)
                        if not w.send('navigate',address):w.message='Wait for browser to start'
                        self.web29_edit=False
                    except ValueError as e:w.message=str(e);return
                else:w.send('key','Enter',13)
            elif k=='hidekeys':self.web29_edit=self.web29_keys=False;w.send('resize',330)
            return
        if w.ready and a[1]>=56 and a[1]<276 and w.frame is not None:
            x=max(0,min(359,a[0]*1.5));y=max(0,min(w.height-1,(a[1]-56)*w.height/220))
            if max(abs(dx),abs(dy))>=23:w.send('scroll',x,y,-dx*2.5,-dy*2.5)
            else:w.send('click',x,y)
            return
        if max(abs(dx),abs(dy))>=23:return
        if k=='start':
            self.music_checkpoint(True);self.music.stop();self.video.pause();self.sound.stop();w.start()
        elif k=='textmode':w.stop();self.fullweb=False
        elif k=='address' and w.ready:self.web29_edit=True;self.web29_entry='' if w.url=='about:blank' else w.url;self.web29_shift=self.web29_symbols=False
        elif k=='prev':w.send('history',-1)
        elif k=='next':w.send('history',1)
        elif k=='reload':w.send('reload')
        elif k=='keys' and w.ready:self.web29_keys=True;self.web29_shift=self.web29_symbols=False;w.send('resize',90)
        elif k=='webhome':w.send('home')
    def draw(self):
        if self.page!='Browser' or self.pinmode or self.alarm or self.cal_notice:return super().draw()
        if not self.fullweb:
            im=super().draw()
            if not self.web_edit and not self.pinmode:
                d=NatureDraw(im,self.colors);d.rounded_rectangle((184,4,235,35),7,self.colors['card']);d.text((210,19),'Full',font=font(12),fill=self.colors['accent'],anchor='mm')
            return im
        self.tick();self.guard()
        if self.pinmode or self.alarm or self.cal_notice:return super().draw()
        w=self.chromium29;im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[]
        ink,sub,accent,card=[self.colors[k] for k in ('ink','sub','accent','card')]
        def txt(x,y,s,z=13,c=ink,anchor='mm',width=224,tail=False):
            s=str(s).replace('\n',' ')
            while s and d.textlength(s,font=font(z))>width:s=s[1:] if tail else s[:-1]
            d.text((x,y),s,font=font(z),fill=c,anchor=anchor)
        def btn(x,y,width,height,k,label,c=accent):
            d.rounded_rectangle((x+1,y+1,x+width-2,y+height-2),6,card);txt(x+width//2,y+height//2,label,12,c,width=width-5)
            self.buttons.append((x,y,x+width,y+height,k))
        if self.web29_edit or self.web29_keys:
            if self.web29_edit:
                txt(120,15,'Web address or search',15)
                d.rounded_rectangle((5,31,235,70),8,card);txt(10,50,self.web29_entry or 'Search or URL',14,ink,'lm',220,True)
                if w.message:txt(120,87,w.message,11,sub)
            else:
                txt(120,14,'Website keyboard',14)
                if w.frame is not None:im.paste(w.frame.resize((240,60),Image.Resampling.BILINEAR),(0,29))
            btn(166,91,69,28,'hidekeys','Hide')
            rows=('1234567890','-/:?&=_%#@','.+~!$()*[]') if self.web29_symbols else ('qwertyuiop','asdfghjkl','zxcvbnm')
            keyboard3(self,im,122,rows,self.web29_shift and not self.web29_symbols,
                [(39,'symbols','ABC' if self.web29_symbols else '123'),(31,'shift','↑'),(42,'clear','Clear' if self.web29_edit else 'Tab'),(43,('char',' '),'Space'),(38,'del','⌫'),(47,'done','Go' if self.web29_edit else 'Enter')],None)
        elif not w.ready:
            txt(120,24,'PocketPi Browser',20)
            txt(120,66,'Chromium • Full web',16,accent)
            for i,line in enumerate(textwrap.wrap(w.message or 'Open browser to start',width=30)[:4]):txt(120,100+i*17,line,13,sub)
            if not w.running:btn(20,178,200,39,'start','Open full browser' if w.exe else 'Chromium required')
            btn(20,226,200,37,'textmode','Use lightweight browser')
        else:
            label='Enter address or search'
            if w.url and w.url!='about:blank':
                try:
                    q=urlsplit(w.url);label=(('HTTP! ' if q.scheme=='http' else q.scheme+'://')+q.netloc) if q.scheme in ('http','https') else w.url[:60]
                except ValueError:label='Unknown address'
            btn(3,2,234,28,'address',label,ink)
            for i,(k,label) in enumerate((('prev','‹'),('next','›'),('reload','Reload'),('keys','Keys'),('webhome','Start'))):btn(i*48,30,48,26,k,label)
            if w.frame is not None and w.url!='about:blank':im.paste(w.frame.resize((240,220),Image.Resampling.BILINEAR),(0,56))
            else:
                txt(120,112,'Full web browser',18);txt(120,145,'Tap the address bar',14,sub)
                txt(120,166,'Enter a website or search',13,sub)
            if w.message:
                d.rectangle((0,251,239,275),card);txt(120,263,w.message,11,sub)
        nav3(im,self.colors)
        for i,k in enumerate(('Back','Home','Recent')):self.buttons.append((i*80,278,(i+1)*80,320,k))
        self.task_capture(im);return im


# Browser data and explicit, bounded direct-HTTPS file downloads.
from urllib.parse import unquote

def web_record_url30(url):
    try:
        p=urlsplit(str(url))
        if p.scheme not in ('https','http') or not p.hostname or p.username or p.password or len(str(url))>2048:return None
        if any(ord(c)<32 or ord(c)==127 for c in str(url)) or '\\' in str(url):return None
        return p._replace(fragment='').geturl()
    except ValueError:return None

class WebLibrary30:
    def __init__(self,home):
        self.path=home/'.pocket-browser-library30.json';self.bookmarks=[];self.history=[];self.error=''
        try:
            if self.path.is_symlink():raise OSError('Unsafe browser data path')
            with self.path.open('rb') as f:raw=json.loads(f.read(800001))
            for key,limit in (('bookmarks',100),('history',150)):
                values=[]
                for v in raw.get(key,[])[:limit]:
                    if not isinstance(v,dict):continue
                    url=web_record_url30(v.get('url',''))
                    if url:values.append({'url':url,'title':str(v.get('title',''))[:120],'time':str(v.get('time',''))[:30]})
                setattr(self,key,values)
        except FileNotFoundError:pass
        except (OSError,ValueError,TypeError,AttributeError,RecursionError):self.error='Browser data could not be read'
    def save(self):
        tmp=None
        try:
            if self.path.is_symlink():raise OSError('Unsafe browser data path')
            with tempfile.NamedTemporaryFile('w',dir=self.path.parent,delete=False,encoding='utf-8') as f:
                tmp=f.name;json.dump({'bookmarks':self.bookmarks,'history':self.history},f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.path);self.error='';return True
        except OSError:
            self.error='Could not save browser data'
            if tmp:
                try:os.unlink(tmp)
                except OSError:pass
            return False
    def entry(self,url,title):
        url=web_record_url30(url)
        if not url:return None
        return {'url':url,'title':str(title or urlsplit(url).hostname)[:120],'time':time.strftime('%Y-%m-%d %H:%M')}
    def record(self,url,title):
        v=self.entry(url,title)
        if not v or (self.history and self.history[0]['url']==v['url']):return False
        self.history=([v]+[x for x in self.history if x['url']!=v['url']])[:150];return self.save()
    def bookmark(self,url,title):
        v=self.entry(url,title)
        if not v:return False
        self.bookmarks=([v]+[x for x in self.bookmarks if x['url']!=v['url']])[:100];return self.save()
    def remove(self,key,url):
        if key not in ('bookmarks','history'):return False
        setattr(self,key,[x for x in getattr(self,key) if x['url']!=url]);return self.save()

class Download30:
    MAX=50*1024*1024
    TYPES={'application/pdf':'.pdf','text/plain':'.txt','text/csv':'.csv',
           'image/jpeg':'.jpg','image/png':'.png','image/gif':'.gif','image/webp':'.webp',
           'audio/wav':'.wav','audio/x-wav':'.wav','audio/mpeg':'.mp3','audio/ogg':'.ogg',
           'video/mp4':'.mp4','video/webm':'.webm','application/zip':'.zip'}
    EXT=set(TYPES.values())|{'.jpeg'}
    def __init__(self,home):
        self.home=home;self.folder=home/'Downloads'/'Browser';self.worker=None;self.stop_event=None
        self.status='No downloads yet';self.name='';self.received=0;self.total=0;self.revision=0
    @property
    def busy(self):return self.worker is not None and self.worker.is_alive()
    def start(self,url):
        if self.busy:return False
        try:url=web_url28(url)
        except ValueError:self.status='Direct HTTPS links only';self.revision+=1;return False
        self.stop_event=threading.Event();self.name='';self.received=self.total=0;self.status='Connecting…';self.revision+=1
        self.worker=threading.Thread(target=self.run,args=(url,self.stop_event),daemon=True);self.worker.start();return True
    def cancel(self):
        if self.stop_event:self.stop_event.set()
    def close(self):
        self.cancel()
        if self.worker:self.worker.join(2)
    def run(self,url,stop):
        tmp=None
        try:
            parent=self.folder.parent
            for d in (parent,self.folder):
                if d.is_symlink():raise ValueError('Download folder cannot be a symlink')
                d.mkdir(exist_ok=True)
            if self.folder.resolve()!=self.folder.absolute():raise ValueError('Unsafe download folder')
            if shutil.disk_usage(self.folder).free<150*1024*1024:raise ValueError('Not enough free storage')
            opener=build_opener(WebRedirect28())
            req=Request(url,headers={'User-Agent':'PocketPi File Download/3.0','Accept-Encoding':'identity'})
            with opener.open(req,timeout=8) as r:
                final=web_url28(r.geturl())
                ctype=r.headers.get_content_type();encoding=r.headers.get('Content-Encoding','identity').lower()
                if encoding!='identity':raise ValueError('Unsupported file encoding')
                name=r.headers.get_filename() or unquote(urlsplit(final).path.rsplit('/',1)[-1])
                name=re.sub(r'[^a-zA-Z0-9_. -]','_',name.replace('\\','/').rsplit('/',1)[-1]).strip(' .')[:100]
                ext=Path(name).suffix.lower()
                if not ext and ctype in self.TYPES:name=(name or 'download')+self.TYPES[ctype];ext=Path(name).suffix.lower()
                if ext not in self.EXT or ctype not in self.TYPES and ctype!='application/octet-stream':raise ValueError('Unsupported file type')
                if ctype in self.TYPES and self.TYPES[ctype]!=ext and not (ctype=='image/jpeg' and ext=='.jpeg'):raise ValueError('File type does not match filename')
                self.name=name;length=r.headers.get('Content-Length')
                if length is not None:
                    self.total=int(length)
                    if self.total<0 or self.total>self.MAX:raise ValueError('File exceeds 50 MiB limit')
                self.status='Downloading';self.revision+=1;deadline=time.monotonic()+180
                with tempfile.NamedTemporaryFile(dir=self.folder,prefix='.download-',suffix='.part',delete=False) as f:
                    tmp=f.name
                    while True:
                        if stop.is_set():raise InterruptedError()
                        if time.monotonic()>deadline:raise TimeoutError('Download timed out')
                        block=r.read(65536)
                        if not block:break
                        self.received+=len(block)
                        if self.received>self.MAX:raise ValueError('File exceeds 50 MiB limit')
                        if shutil.disk_usage(self.folder).free<100*1024*1024:raise ValueError('Not enough free storage')
                        f.write(block);self.revision+=1
                    if self.total and self.total!=self.received:raise ValueError('Incomplete download')
                    f.flush();os.fsync(f.fileno())
            if stop.is_set():raise InterruptedError()
            stem=Path(name).stem
            for i in range(100):
                target=self.folder/(name if i==0 else f'{stem} ({i}){ext}')
                try:os.link(tmp,target);break
                except FileExistsError:continue
            else:raise ValueError('Too many files with this name')
            self.name=target.name;self.status='Saved to Downloads/Browser'
        except InterruptedError:self.status='Download cancelled'
        except Exception as e:self.status='Download failed: '+str(e)[:100]
        finally:
            if tmp:
                try:os.unlink(tmp)
                except OSError:pass
            self.revision+=1

class Pocket30(Pocket29):
    def __init__(self,*args):
        super().__init__(*args)
        self.web30=WebLibrary30(self.home);self.download30=Download30(self.home)
        self.web30_panel='';self.web30_offset=0;self.web30_selected=None;self.web30_msg=''
        self.web30_entry='';self.web30_symbols=False;self.web30_shift=False;self.web30_seen=-1;self.web30_last='';self.web30_link_seen=0
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'web30'):return changed
        w=self.chromium29
        if self.page!='Browser' or self.pinmode or self.screen_blank or self.alarm or self.cal_notice:
            self.web30_panel='';self.web30_selected=None;self.web30_last=''
            if self.download30.busy:self.download30.cancel()
        elif w.ready and w.frame is not None:
            url=web_record_url30(w.url)
            if url and url!=self.web30_last:
                self.web30_last=url;self.web30.record(url,getattr(w,'title30',''))
            if w.link_rev30!=self.web30_link_seen:
                self.web30_link_seen=w.link_rev30
                if w.link30:
                    self.web30_entry=w.link30;self.web30_panel='confirm-download';self.web30_msg=''
                else:self.web30_msg='No direct link at that point';self.web30_panel='menu'
                changed=True
        if self.download30.revision!=self.web30_seen:self.web30_seen=self.download30.revision;return True
        return changed
    def browser30_panel(self,panel):
        self.web30_panel=panel;self.web30_offset=0;self.web30_selected=None;self.web30_msg=''
    def gesture(self,a,b):
        if self.page!='Browser' or not self.fullweb or self.pinmode or self.alarm or self.cal_notice:return super().gesture(a,b)
        self.guard()
        if self.pinmode:return
        dx,dy=b[0]-a[0],b[1]-a[1];tap=max(abs(dx),abs(dy))<23
        w=self.chromium29
        k=next((k for l,t,r,bo,k in self.buttons if l<=a[0]<r and t<=a[1]<bo),None)
        if not self.web30_panel:
            if tap and k=='webhome' and w.ready and not self.web29_keys and not self.web29_edit:
                self.browser30_panel('menu');return
            started=getattr(self,'touch_begin',None)
            if tap and w.ready and w.frame and not (self.web29_keys or self.web29_edit) and 56<=a[1]<276 and started is not None and time.monotonic()-started>=.75:
                w.send('link30',max(0,min(359,a[0]*1.5)),max(0,min(w.height-1,(a[1]-56)*w.height/220)));return
            return super().gesture(a,b)
        if not tap:
            if self.web30_panel in ('bookmarks','history') and abs(dy)>25:
                self.web30_offset=max(0,min(max(0,len(getattr(self.web30,self.web30_panel))-4),self.web30_offset+(-3 if dy>0 else 3)))
            return
        p=self.web30_panel
        if k in ('Home','Recent'):
            self.web30_panel='';self.download30.cancel();return super().gesture(a,b)
        if k=='Back':
            if p=='menu':self.web30_panel=''
            elif p=='confirm-download':self.browser30_panel('downloads')
            else:self.browser30_panel('menu')
            return
        if p=='menu':
            if k=='bookmark':
                self.web30_msg='Bookmark saved' if self.web30.bookmark(w.url,getattr(w,'title30','')) else self.web30.error or 'Open a web page first'
            elif k in ('bookmarks','history','downloads'):self.browser30_panel(k)
            elif k=='webstart':self.web30_panel='';w.send('home')
            elif k=='closemenu':self.web30_panel=''
        elif p in ('bookmarks','history'):
            entries=getattr(self.web30,p)
            if k=='prev30':self.web30_offset=max(0,self.web30_offset-4)
            elif k=='next30':self.web30_offset=min(max(0,len(entries)-4),self.web30_offset+4)
            elif isinstance(k,tuple) and k[0]=='record':
                self.web30_selected=k[1]
            elif k=='openrecord' and self.web30_selected is not None and self.web30_selected<len(entries):
                if w.send('navigate',entries[self.web30_selected]['url']):self.web30_panel=''
            elif k=='removerecord' and self.web30_selected is not None and self.web30_selected<len(entries):
                self.web30.remove(p,entries[self.web30_selected]['url']);self.web30_selected=None;self.web30_offset=min(self.web30_offset,max(0,len(entries)-4))
        elif p=='downloads':
            if k=='inputdownload' and not self.download30.busy:
                self.web30_entry='';self.web30_symbols=self.web30_shift=False;self.web30_panel='download-input'
            elif k=='currentdownload' and not self.download30.busy:
                self.web30_entry=w.url;self.web30_panel='confirm-download'
            elif k=='cancel-download':self.download30.cancel()
        elif p=='download-input':
            if isinstance(k,tuple) and k[0]=='char':self.web30_entry=(self.web30_entry+k[1])[:2048]
            elif k=='symbols':self.web30_symbols=not self.web30_symbols
            elif k=='shift':self.web30_shift=not self.web30_shift
            elif k=='clear':self.web30_entry=''
            elif k=='del':self.web30_entry=self.web30_entry[:-1]
            elif k=='done':self.web30_panel='confirm-download'
        elif p=='confirm-download':
            if k=='confirmdownload':
                if self.download30.start(self.web30_entry):self.browser30_panel('downloads')
                else:self.web30_msg=self.download30.status
            elif k=='cancelconfirm':self.browser30_panel('downloads')
    def draw(self):
        if self.page!='Browser' or not self.fullweb or self.pinmode or self.alarm or self.cal_notice:return super().draw()
        self.tick();self.guard()
        if self.pinmode or self.alarm or self.cal_notice:return super().draw()
        if not self.web30_panel:
            im=super().draw()
            if self.chromium29.ready and not self.web29_edit and not self.web29_keys:
                d=NatureDraw(im,self.colors);d.rounded_rectangle((193,31,238,54),6,self.colors['card']);d.text((216,42),'More',font=font(12),fill=self.colors['accent'],anchor='mm')
            return im
        im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[]
        ink,sub,accent,card=[self.colors[k] for k in ('ink','sub','accent','card')]
        def txt(x,y,s,z=13,c=ink,anchor='mm',width=224,tail=False):
            s=str(s).replace('\n',' ')
            while s and d.textlength(s,font=font(z))>width:s=s[1:] if tail else s[:-1]
            d.text((x,y),s,font=font(z),fill=c,anchor=anchor)
        def btn(x,y,w,h,k,label,c=accent):
            d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),7,card);txt(x+w//2,y+h//2,label,13,c,width=w-5);self.buttons.append((x,y,x+w,y+h,k))
        p=self.web30_panel
        if p=='menu':
            txt(120,22,'Browser menu',20)
            for i,(k,label) in enumerate((('bookmark','Bookmark this page'),('bookmarks','Bookmarks'),('history','History'),('downloads','Downloads'),('webstart','Start page'))):
                btn(7,43+i*39,226,35,k,label)
            txt(120,252,self.web30_msg or self.web30.error or 'Hold a download link to save it',11,sub)
        elif p in ('bookmarks','history'):
            entries=getattr(self.web30,p);txt(120,20,p.title(),20)
            if not entries:txt(120,100,'Nothing saved yet',15,sub)
            for i,v in enumerate(entries[self.web30_offset:self.web30_offset+4]):
                idx=i+self.web30_offset;y=41+i*42
                d.rounded_rectangle((6,y,233,y+39),7,card,outline=accent if idx==self.web30_selected else None)
                txt(12,y+12,v['title'],13,ink,'lm',216);txt(12,y+28,urlsplit(v['url']).netloc,11,sub,'lm',216)
                self.buttons.append((6,y,234,y+40,('record',idx)))
            btn(5,211,47,28,'prev30','‹');btn(188,211,47,28,'next30','›');txt(120,225,f'{len(entries)} saved',12,sub)
            if self.web30_selected is not None:
                btn(5,242,113,32,'openrecord','Open');btn(122,242,113,32,'removerecord','Remove',sub)
        elif p=='downloads':
            job=self.download30;txt(120,20,'Downloads',20)
            for i,line in enumerate(textwrap.wrap(job.status,32)[:3]):txt(120,60+i*16,line,13,sub)
            txt(120,116,job.name,13)
            if job.busy:
                txt(120,145,f'{job.received/1048576:.1f} MiB' + (f' / {job.total/1048576:.1f} MiB' if job.total else ''),13)
                d.rounded_rectangle((13,164,227,175),5,card)
                if job.total:d.rounded_rectangle((13,164,13+max(1,min(214,int(214*job.received/job.total))),175),5,accent)
                btn(14,197,212,40,'cancel-download','Cancel download')
            else:
                btn(8,154,224,36,'inputdownload','Enter direct file URL');btn(8,195,224,36,'currentdownload','Download current URL')
                txt(120,252,'Files > Downloads > Browser',11,sub)
        elif p=='download-input':
            txt(120,15,'Direct HTTPS file URL',17)
            d.rounded_rectangle((5,31,235,82),8,card);txt(10,55,self.web30_entry or 'https://…',14,ink,'lm',220,True)
            txt(120,101,'Up to 50 MiB',12,sub)
            rows=('1234567890','-/:?&=_%#@','.+~!$()*[]') if self.web30_symbols else ('qwertyuiop','asdfghjkl','zxcvbnm')
            keyboard3(self,im,122,rows,self.web30_shift and not self.web30_symbols,
                      [(43,'symbols','ABC' if self.web30_symbols else '123'),(34,'shift','↑'),(45,'clear','Clear'),(31,('char','.'),'.'),(39,'del','⌫'),(48,'done','Next')],None)
        elif p=='confirm-download':
            txt(120,25,'Download this file?',19)
            try:
                url=web_url28(self.web30_entry);u=urlsplit(url);host=u.netloc;name=unquote(u.path.rsplit('/',1)[-1]) or 'Direct link'
            except ValueError:host='HTTPS file URL required';name=''
            txt(120,70,host,13,accent);txt(120,100,name,13);txt(120,135,'Save to Downloads/Browser',12,sub);txt(120,153,'50 MiB maximum • no auto-open',11,sub)
            txt(120,183,self.web30_msg,12,sub)
            btn(8,211,108,41,'cancelconfirm','Cancel');btn(124,211,108,41,'confirmdownload','Download')
        nav3(im,self.colors)
        for i,k in enumerate(('Back','Home','Recent')):self.buttons.append((i*80,278,(i+1)*80,320,k))
        self.task_capture(im);return im


# Native PocketPi applications use validated data packages, not executable installers.
NATIVE31={'converter':'Converter','dictionary':'Dictionary','tasks':'Tasks','reader':'Doc Reader'}
CATALOG31={
 'converter':{'id':'converter','version':1,'groups':[
    ['Length',[['m',1,0],['km',1000,0],['cm',.01,0],['mm',.001,0],['in',.0254,0],['ft',.3048,0],['mi',1609.344,0]]],
    ['Mass',[['kg',1,0],['g',.001,0],['lb',.45359237,0],['oz',.028349523125,0]]],
    ['Temperature',[['C',1,0],['F',5/9,-160/9],['K',1,-273.15]]],
    ['Time',[['s',1,0],['min',60,0],['h',3600,0],['day',86400,0]]],
    ['Speed',[['m/s',1,0],['km/h',1/3.6,0],['mph',.44704,0]]]]},
 'dictionary':{'id':'dictionary','version':1,'words':[
    ['algorithm','A sequence of steps used to solve a problem.'],['archive','A collection of records or files kept together.'],
    ['bandwidth','The amount of data a connection can carry per unit of time.'],['binary','A number system using only zero and one.'],
    ['cache','Temporary storage used to speed up repeated access.'],['compile','Translate source code into another form for execution.'],
    ['database','An organized collection of information.'],['debug','Identify and correct errors in software.'],
    ['encryption','Transform information so unauthorized readers cannot understand it.'],['firmware','Software that controls the operation of a device.'],
    ['hardware','The physical components of a computer or device.'],['interface','A point of interaction between systems or people.'],
    ['latency','The delay between a request and its response.'],['memory','Storage used by a computer to hold data and instructions.'],
    ['network','A group of connected devices that exchange information.'],['pixel','A smallest addressable picture element on a display.'],
    ['protocol','A defined set of rules for exchanging information.'],['resolution','The amount of detail a display or image can represent.'],
    ['software','Programs and instructions used by a computer.'],['terminal','An interface for entering commands and reading their output.']]},
 'tasks':{'id':'tasks','version':1},'reader':{'id':'reader','version':1}}
DESC31={'converter':'Length, mass, temperature, time and speed','dictionary':'Offline starter glossary of computing terms','tasks':'Create, complete and organize local tasks','reader':'Read PDF and plain text documents offline'}

def package31(v):
    if isinstance(v,dict) and v.get('kind')=='runtime1':return runtime_package34(v)
    if not isinstance(v,dict) or v.get('id') not in NATIVE31 or type(v.get('version')) is not int or not 1<=v['version']<=100000:raise ValueError('Invalid package identity')
    app=v['id'];out={'id':app,'version':v['version']}
    def words(x,n):
        if not isinstance(x,str) or not x.strip() or len(x)>n or any(ord(c)<32 for c in x):raise ValueError('Invalid package text')
        return x.strip()
    if app=='converter':
        rows=v.get('groups')
        if not isinstance(rows,list) or not 1<=len(rows)<=12:raise ValueError('Invalid conversion groups')
        groups=[]
        for row in rows:
            if not isinstance(row,list) or len(row)!=2 or not isinstance(row[1],list) or not 2<=len(row[1])<=20:raise ValueError('Invalid units')
            units=[]
            for u in row[1]:
                if not isinstance(u,list) or len(u)!=3:raise ValueError('Invalid unit')
                label=words(u[0],18)
                if any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1e15 for x in u[1:]) or u[1]<1e-15:raise ValueError('Invalid conversion factor')
                units.append([label,float(u[1]),float(u[2])])
            if len({u[0] for u in units})!=len(units):raise ValueError('Duplicate units')
            groups.append([words(row[0],24),units])
        out['groups']=groups
    elif app=='dictionary':
        rows=v.get('words')
        if not isinstance(rows,list) or not 1<=len(rows)<=3000:raise ValueError('Invalid glossary')
        items=[]
        for row in rows:
            if not isinstance(row,list) or len(row)!=2:raise ValueError('Invalid definition')
            items.append([words(row[0],48),words(row[1],400)])
        out['words']=sorted(items,key=lambda x:x[0].casefold())
    allowed={'id','version'}|({'groups'} if app=='converter' else {'words'} if app=='dictionary' else set())
    if set(v)!=allowed:raise ValueError('Unexpected package fields')
    return out

def read_package31(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size>512*1024:raise ValueError('Invalid package file')
    with path.open('rb') as f:return package31(json.loads(f.read(512*1024+1)))

def atomic31(path,value):
    if path.is_symlink() or path.parent.is_symlink():raise OSError('Unsafe app data path')
    temp=None
    try:
        with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False,encoding='utf-8') as f:
            temp=f.name;json.dump(value,f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
        os.replace(temp,path)
    finally:
        if temp and os.path.exists(temp):os.unlink(temp)

class NativeStore31:
    def __init__(self,home):
        self.root=home/'PocketApps';self.packages=self.root/'Packages';self.installed_dir=self.root/'Installed';self.data=self.root/'Data'
        self.installed={};self.catalog={k:package31(v) for k,v in CATALOG31.items()};self.error=''
        try:
            for path in (self.root,self.packages,self.installed_dir,self.data):
                if path.is_symlink() or path.resolve()!=path.absolute():raise OSError('Unsafe PocketApps directory')
                path.mkdir(exist_ok=True)
            for path in sorted(self.installed_dir.glob('*.json'))[:100]:
                k=path.stem
                if path.exists():
                    try:
                        v=read_package31(path)
                        if v['id']==k:self.installed[k]=v
                    except (ValueError,OSError,TypeError,OverflowError,RecursionError):self.error='Invalid installed app: '+k
            self.scan()
        except OSError:self.error='App storage unavailable'
    def page_for(self,k):return NATIVE31.get(k,'App:'+k)
    def installed_pages(self):return [self.page_for(k) for k in self.installed]
    def scan(self):
        self.catalog={k:package31(v) for k,v in CATALOG31.items()}
        try:
            if self.packages.is_symlink():raise OSError('Unsafe Packages directory')
            with os.scandir(self.packages) as entries:
                for i,e in enumerate(entries):
                    if i>=200:break
                    if not e.name.endswith('.ppapp') or not e.is_file(follow_symlinks=False):continue
                    try:
                        v=read_package31(Path(e.path));k=v['id']
                        if k not in self.catalog or v['version']>self.catalog[k]['version']:self.catalog[k]=v
                    except (ValueError,OSError,TypeError,OverflowError,RecursionError):pass
        except OSError:self.error='Cannot scan packages'
    def install(self,k):
        try:
            if self.root.resolve()!=self.root.absolute() or self.installed_dir.resolve()!=self.installed_dir.absolute():raise OSError('Unsafe app directory')
            v=package31(self.catalog[k]);old=self.installed.get(k)
            if old and old['version']>=v['version']:return 'Already up to date'
            if shutil.disk_usage(self.root).free<5*1024*1024:raise OSError('Insufficient storage')
            atomic31(self.installed_dir/(k+'.json'),v);self.installed[k]=v
            return 'Updated' if old else 'Installed'
        except (ValueError,OSError,KeyError,TypeError):return 'Installation failed'
    def uninstall(self,k):
        try:
            if k not in self.installed:return 'Not installed'
            (self.installed_dir/(k+'.json')).unlink();self.installed.pop(k);return 'Uninstalled; app data kept'
        except OSError:return 'Uninstall failed'
    def data_read(self,k):
        try:
            path=self.data/(k+'.json')
            if path.is_symlink():return []
            with path.open('rb') as f:v=json.loads(f.read(65537))
            return v if isinstance(v,list) else []
        except (OSError,ValueError,RecursionError):return []
    def task_save(self,items):
        try:atomic31(self.data/'tasks.json',items);return True
        except OSError:return False

class Pocket31(Pocket30):
    private_tasks=tuple(Pocket30.private_tasks)+('Tasks',)
    def __init__(self,*args):
        self.native31=NativeStore31(Path(args[0]))
        self.apps=list(Phone04.apps)+self.native31.installed_pages()
        self.defaults20=list(Pocket20.defaults20)+self.native31.installed_pages()
        super().__init__(*args)
        self.store31_view='catalog';self.store31_app=None;self.store31_message='';self.store31_confirm=False
        self.native31_offset=0;self.native31_input='';self.native31_shift=False;self.native31_edit=False;self.native31_symbols=False
        self.converter31_group=0;self.converter31_from=0;self.converter31_to=1;self.converter31_value='1'
        self.dictionary31_query='';self.dictionary31_word=None
        self.tasks31=[{'text':v['text'][:100],'done':bool(v.get('done'))} for v in self.native31.data_read('tasks')[:100] if isinstance(v,dict) and isinstance(v.get('text'),str)]
    def native_sync31(self):
        self.apps=list(Phone04.apps)+self.native31.installed_pages()
        self.defaults20=list(Pocket20.defaults20)+self.native31.installed_pages()
        self.slots=[x for x in self.slots if x in self.defaults20]+[x for x in self.defaults20 if x not in self.slots]
        self.tools=[x for x in self.tools if x in self.apps]
        for key in ('hidden','pinned','muted'):self.prefs[key]=[x for x in self.prefs[key] if x in self.apps]
        self.store20()
    def task_app(self,p):
        if p=='App Store' or p in NATIVE31.values():return p
        return super().task_app(p)
    def openapp(self,k):
        if k in NATIVE31.values() and k not in self.apps:return
        super().openapp(k)
        if k=='App Store':
            self.native31.scan();self.store31_view='catalog';self.store31_app=None;self.store31_confirm=False;self.store31_message=''
        elif k in NATIVE31.values():
            self.native31_offset=0;self.native31_edit=False;self.dictionary31_word=None;self.store31_message=''
    def native_tasks_save31(self,new):
        if self.native31.task_save(new):self.tasks31=new;self.store31_message=''
        else:self.store31_message='Could not save task'
    def gesture(self,a,b):
        if self.page not in ('App Store',*NATIVE31.values()) or self.pinmode or self.alarm or self.cal_notice:return super().gesture(a,b)
        self.guard()
        if self.pinmode:return
        dx,dy=b[0]-a[0],b[1]-a[1]
        if max(abs(dx),abs(dy))>=23:return
        k=next((k for l,t,r,bo,k in self.buttons if l<=a[0]<r and t<=a[1]<bo),None)
        p=self.page
        if k in ('Home','Recent'):self.native31_edit=False;self.store31_confirm=False;self.openapp(k);return
        if k=='Back':
            if self.native31_edit:self.native31_edit=False
            elif p=='App Store' and (self.store31_app or self.store31_confirm):self.store31_app=None;self.store31_confirm=False;self.store31_message=''
            elif p=='Dictionary' and self.dictionary31_word:self.dictionary31_word=None
            else:self.page='Apps';self.close20()
            return
        if p=='App Store':
            if isinstance(k,tuple) and k[0]=='package':self.store31_app=k[1];self.store31_message='';self.store31_confirm=False
            elif k=='scan':self.native31.scan();self.store31_message='Packages scanned'
            elif k in ('catalog','installed'):self.store31_view=k;self.store31_app=None;self.store31_message=''
            elif k=='install' and self.store31_app:self.store31_message=self.native31.install(self.store31_app);self.native_sync31()
            elif k=='uninstall':self.store31_confirm=True
            elif k=='cancel':self.store31_confirm=False
            elif k=='remove' and self.store31_confirm:
                app=self.store31_app;self.store31_message=self.native31.uninstall(app);self.store31_confirm=False
                self.task_dismiss(self.native31.page_for(app));self.native_sync31()
            elif k=='launch' and self.store31_app in self.native31.installed:self.openapp(self.native31.page_for(self.store31_app))
            return
        if self.native31_edit:
            if isinstance(k,tuple) and k[0]=='char':self.native31_input=(self.native31_input+k[1])[:100]
            elif k=='shift':self.native31_shift=not self.native31_shift
            elif k=='symbols':self.native31_symbols=not self.native31_symbols
            elif k=='del':self.native31_input=self.native31_input[:-1]
            elif k=='clear':self.native31_input=''
            elif k=='done':
                if p=='Dictionary':
                    self.dictionary31_query=self.native31_input;self.native31_offset=0;self.dictionary31_word=None
                elif p=='Tasks' and self.native31_input.strip() and len(self.tasks31)<100:
                    self.native_tasks_save31([{'text':self.native31_input.strip(),'done':False}]+self.tasks31);self.native31_offset=0
                self.native31_edit=False
            return
        if p=='Converter':
            groups=self.native31.installed['converter']['groups'];g=self.converter31_group%len(groups);units=groups[g][1]
            if k=='group':self.converter31_group=(g+1)%len(groups);self.converter31_from=0;self.converter31_to=1
            elif k=='from':self.converter31_from=(self.converter31_from+1)%len(units)
            elif k=='to':self.converter31_to=(self.converter31_to+1)%len(units)
            elif k=='swap':self.converter31_from,self.converter31_to=self.converter31_to,self.converter31_from
            elif k=='clear':self.converter31_value=''
            elif k=='del':self.converter31_value=self.converter31_value[:-1]
            elif isinstance(k,tuple) and k[0]=='number':
                ch=k[1];s=self.converter31_value
                if len(s)<16 and (ch!='.' or '.' not in s) and (ch!='-' or not s):self.converter31_value=s+ch
        elif p=='Dictionary':
            if k=='search':self.native31_input=self.dictionary31_query;self.native31_edit=True;self.native31_symbols=self.native31_shift=False
            elif isinstance(k,tuple) and k[0]=='word':self.dictionary31_word=k[1]
            elif k=='prev':self.native31_offset=max(0,self.native31_offset-4)
            elif k=='next':self.native31_offset+=4
        elif p=='Tasks':
            if k=='add':self.native31_input='';self.native31_edit=True;self.native31_symbols=self.native31_shift=False
            elif k=='prev':self.native31_offset=max(0,self.native31_offset-4)
            elif k=='next':self.native31_offset=min(max(0,len(self.tasks31)-4),self.native31_offset+4)
            elif isinstance(k,tuple) and 0<=k[1]<len(self.tasks31):
                if k[0]=='toggle':
                    new=[dict(x) for x in self.tasks31];new[k[1]]['done']=not new[k[1]]['done'];self.native_tasks_save31(new)
                elif k[0]=='delete' and self.tasks31[k[1]]['done']:
                    self.native_tasks_save31([x for i,x in enumerate(self.tasks31) if i!=k[1]])
                    self.native31_offset=min(self.native31_offset,max(0,len(self.tasks31)-4))
    def draw(self):
        if self.page not in ('App Store',*NATIVE31.values()) or self.pinmode or self.alarm or self.cal_notice:return super().draw()
        self.tick();self.guard()
        if self.pinmode or self.alarm or self.cal_notice:return super().draw()
        p=self.page;im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[]
        ink,sub,accent,card=[self.colors[k] for k in ('ink','sub','accent','card')]
        def txt(x,y,s,z=13,c=ink,anchor='mm',width=224,tail=False):
            s=str(s).replace('\n',' ')
            while s and d.textlength(s,font=font(z))>width:s=s[1:] if tail else s[:-1]
            d.text((x,y),s,font=font(z),fill=c,anchor=anchor)
        def btn(x,y,w,h,key,label,c=accent):
            d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),7,card);txt(x+w//2,y+h//2,label,13,c,width=w-5);self.buttons.append((x,y,x+w,y+h,key))
        txt(120,19,p,20)
        if p=='App Store':
            store=self.native31;app=self.store31_app
            if app:
                v=store.catalog[app];old=store.installed.get(app);pic=tile20(NATIVE31[app]);im.paste(pic,(10,42),pic)
                txt(60,53,NATIVE31[app],18,ink,'lm',170);txt(60,75,'Version '+str(v['version']),12,sub,'lm',170)
                for i,line in enumerate(textwrap.wrap(DESC31[app],32)[:3]):txt(120,105+i*16,line,13,sub)
                txt(120,153,f'{len(json.dumps(v).encode())/1024:.1f} KiB package',12,sub)
                if self.store31_confirm:
                    txt(120,180,'Remove app? Data will be kept.',13)
                    btn(6,200,110,40,'cancel','Cancel');btn(124,200,110,40,'remove','Uninstall')
                elif not old:btn(7,190,226,40,'install','Install')
                else:
                    if old['version']<v['version']:btn(7,173,226,34,'install','Update')
                    btn(7,211,110,38,'launch','Open');btn(123,211,110,38,'uninstall','Uninstall',sub)
                txt(120,264,self.store31_message,11,sub)
            else:
                btn(4,36,76,31,'catalog','All apps',accent if self.store31_view=='catalog' else sub)
                btn(81,36,91,31,'installed','Installed',accent if self.store31_view=='installed' else sub);btn(173,36,63,31,'scan','Scan')
                keys=list(NATIVE31) if self.store31_view=='catalog' else list(store.installed)
                if not keys:txt(120,130,'No installed apps',15,sub)
                for i,key in enumerate(keys):
                    y=73+i*57;d.rounded_rectangle((5,y,234,y+52),8,card);pic=tile20(NATIVE31[key]);im.paste(pic,(10,y+6),pic)
                    txt(58,y+15,NATIVE31[key],15,ink,'lm',173)
                    old=store.installed.get(key);status='Install' if not old else 'Update available' if old['version']<store.catalog[key]['version'] else 'Installed'
                    txt(58,y+35,status,12,accent if status!='Installed' else sub,'lm',165);self.buttons.append((5,y,235,y+53,('package',key)))
                txt(120,252,self.store31_message or store.error or 'Local catalog • '.strip()+'~/PocketApps/Packages',10,sub)
        elif self.native31_edit:
            txt(120,50,'Search glossary' if p=='Dictionary' else 'New task',14,sub)
            d.rounded_rectangle((5,68,235,112),7,card);txt(10,90,self.native31_input or 'Type here',14,ink,'lm',220,True)
            rows=('1234567890','-/:?&=_%#@','.+~!$()*[]') if self.native31_symbols else ('qwertyuiop','asdfghjkl','zxcvbnm')
            keyboard3(self,im,122,rows,self.native31_shift and not self.native31_symbols,[(39,'symbols','ABC' if self.native31_symbols else '123'),(31,'shift','↑'),(42,'clear','Clear'),(43,('char',' '),'Space'),(38,'del','⌫'),(47,'done','Save' if p=='Tasks' else 'Find')],None)
        elif p=='Converter':
            g,units=self.native31.installed['converter']['groups'][self.converter31_group%len(self.native31.installed['converter']['groups'])]
            a=units[self.converter31_from%len(units)];b=units[self.converter31_to%len(units)]
            btn(5,34,230,30,'group',g+'  ›');btn(5,67,96,32,'from',a[0]+' ›');btn(102,67,35,32,'swap','⇄');btn(139,67,96,32,'to',b[0]+' ›')
            txt(12,112,self.converter31_value or '0',17,ink,'lm',216)
            try:result=(float(self.converter31_value or '0')*a[1]+a[2]-b[2])/b[1];out=f'{result:.10g} {b[0]}'
            except (ValueError,OverflowError):out='—'
            txt(12,135,out,19,accent,'lm',216)
            for i,ch in enumerate('789456123-0.'):
                x=3+i%3*58;y=151+i//3*31;btn(x,y,56,29,('number',ch),ch)
            btn(178,151,59,60,'del','⌫');btn(178,213,59,60,'clear','Clear')
        elif p=='Dictionary':
            if self.dictionary31_word:
                word,definition=self.dictionary31_word
                txt(120,59,word,18,accent)
                for i,line in enumerate(textwrap.wrap(definition,29)[:9]):txt(10,95+i*18,line,14,ink,'lm',220)
            else:
                words=[v for v in self.native31.installed['dictionary']['words'] if self.dictionary31_query.casefold() in v[0].casefold()]
                self.native31_offset=min(self.native31_offset,max(0,len(words)-4));btn(5,34,230,32,'search',self.dictionary31_query or 'Search words')
                for i,v in enumerate(words[self.native31_offset:self.native31_offset+4]):
                    btn(8,72+i*42,224,38,('word',v),v[0],ink)
                if not words:txt(120,125,'No matching words',15,sub)
                btn(5,244,60,29,'prev','‹');btn(175,244,60,29,'next','›');txt(120,258,f'{len(words)} words',12,sub)
        elif p=='Tasks':
            btn(5,35,230,32,'add','+ Add task')
            if not self.tasks31:txt(120,130,'No tasks yet',15,sub)
            for i,v in enumerate(self.tasks31[self.native31_offset:self.native31_offset+4]):
                idx=self.native31_offset+i;y=73+i*41;btn(5,y,194,38,('toggle',idx),('✓ ' if v['done'] else '○ ')+v['text'],sub if v['done'] else ink)
                if v['done']:btn(200,y,35,38,('delete',idx),'×',sub)
            btn(5,244,60,29,'prev','‹');btn(175,244,60,29,'next','›');txt(120,257,self.store31_message or f'{sum(x["done"] for x in self.tasks31)}/{len(self.tasks31)} done',11,sub,width=100)
        nav3(im,self.colors)
        for i,k in enumerate(('Back','Home','Recent')):self.buttons.append((i*80,278,(i+1)*80,320,k))
        self.task_capture(im);return im


# The public GitHub catalog supplies data only; remote code is never executed.
def repo_name32(value):
    value=str(value).strip().rstrip('/')
    if value.startswith('https://github.com/'):value=value[len('https://github.com/'):]
    if not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9_.-]{1,100}',value):raise ValueError('Enter owner/repository')
    if value.split('/')[1] in ('.','..'):raise ValueError('Invalid repository name')
    return value

class GitHubRedirect32(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):raise ValueError('Unexpected repository redirect')

def github_fetch32(repo,path,limit,stop,progress=lambda n,t:None):
    repo=repo_name32(repo)
    if path!='catalog.json' and not re.fullmatch(r'(?:packages/[a-z][a-z0-9-]{1,30}-v[0-9]+\.ppapp|screenshots/[a-z][a-z0-9-]{1,30}\.png)',path):raise ValueError('Invalid catalog path')
    url='https://raw.githubusercontent.com/'+repo+'/main/'+path+'?request='+str(time.time_ns())
    request=Request(url,headers={'User-Agent':'PocketPi-Store/3.0','Accept-Encoding':'identity','Cache-Control':'no-cache'})
    data=bytearray();end=time.monotonic()+25
    with build_opener(GitHubRedirect32()).open(request,timeout=8) as response:
        if response.geturl()!=url:raise ValueError('Unexpected repository URL')
        if response.headers.get('Content-Encoding','identity').lower()!='identity':raise ValueError('Unexpected content encoding')
        length=response.headers.get('Content-Length')
        total=int(length) if length is not None else 0
        if total<0 or total>limit:raise ValueError('Repository file too large')
        while True:
            if stop.is_set():raise InterruptedError()
            if time.monotonic()>end:raise TimeoutError('Repository request timed out')
            chunk=response.read(min(16384,limit+1-len(data)))
            if not chunk:break
            data.extend(chunk)
            if len(data)>limit:raise ValueError('Repository file too large')
            progress(len(data),total)
        if total and total!=len(data):raise ValueError('Incomplete repository response')
    return bytes(data)

def catalog32(raw):
    if len(raw)>65536:raise ValueError('Catalog too large')
    v=json.loads(raw)
    if not isinstance(v,dict) or v.get('format')!='PocketPi catalog 1' or not isinstance(v.get('apps'),list) or len(v['apps'])>32:raise ValueError('Invalid catalog')
    out={}
    def filemeta(x,path,cap):
        if not isinstance(x,dict) or x.get('path')!=path or type(x.get('size')) is not int or not 1<=x['size']<=cap or not re.fullmatch('[a-f0-9]{64}',str(x.get('sha256',''))):raise ValueError('Invalid file metadata')
        return {'path':path,'size':x['size'],'sha256':x['sha256']}
    for a in v['apps']:
        if not isinstance(a,dict) or not isinstance(a.get('id'),str):raise ValueError('Invalid app entry')
        key=a['id'];version=a.get('version')
        if key not in NATIVE31 and not (runtime_id34(key) and a.get('runtime')==1):continue
        if key in out or type(version) is not int or not 1<=version<=100000:raise ValueError('Invalid app version')
        desc=a.get('description','')
        if not isinstance(desc,str) or len(desc)>180 or any(ord(c)<32 for c in desc):raise ValueError('Invalid description')
        item={'id':key,'version':version,'description':desc or DESC31.get(key,'Independent app'),'package':filemeta(a.get('package'),f'packages/{key}-v{version}.ppapp',512*1024)}
        if key not in NATIVE31:item['name']=runtime_name34(a.get('name'));item['runtime']=1
        if 'screenshot' in a:item['screenshot']=filemeta(a['screenshot'],f'screenshots/{key}.png',160*1024)
        out[key]=item
    return out

def checked_asset32(repo,meta,stop,progress):
    raw=github_fetch32(repo,meta['path'],meta['size'],stop,progress)
    if len(raw)!=meta['size'] or hashlib.sha256(raw).hexdigest()!=meta['sha256']:raise ValueError('File integrity check failed')
    return raw

DEFAULT_REPO32='Musaiyaf/pocketpi-apps'

class OnlineStore32:
    def __init__(self,root):
        self.root=root;self.config=root/'online.json';self.repo=DEFAULT_REPO32;self.entries={};self.worker=None;self.stop_event=None
        self.status='Ready to refresh';self.job=None;self.result=None;self.received=0;self.total=0;self.rev=0;self.attempted=False
        try:
            if self.config.is_symlink() or self.root.resolve()!=self.root.absolute():raise OSError('Unsafe store config')
            with self.config.open('rb') as f:v=json.loads(f.read(2049))
            if v.get('repo'):self.repo=repo_name32(v['repo']);self.status='Ready to refresh'
            elif v.get('schema')==2 and v.get('repo')=='':self.repo='';self.status='Offline catalog'
        except FileNotFoundError:pass
        except (OSError,AttributeError,ValueError,TypeError):self.status='Using built-in repository'
    @property
    def busy(self):return self.worker is not None and self.worker.is_alive()
    def configure(self,text):
        if self.busy:return False
        try:
            repo=repo_name32(text) if str(text).strip() else ''
            if self.root.resolve()!=self.root.absolute():raise OSError('Unsafe store directory')
            atomic31(self.config,{'repo':repo,'schema':2});self.repo=repo;self.entries={};self.attempted=False
            self.status='Repository saved' if repo else 'Offline catalog';self.rev+=1;return True
        except (OSError,ValueError) as e:self.status=str(e)[:110];self.rev+=1;return False
    def start(self,kind,key=None):
        if self.busy or self.job is not None:return False
        if not self.repo:self.status='Set your GitHub repository';self.rev+=1;return False
        if kind!='refresh' and key not in self.entries:return False
        if kind=='preview' and 'screenshot' not in self.entries[key]:return False
        self.job=(kind,key);self.result=None;self.stop_event=threading.Event();self.received=self.total=0
        self.status={'refresh':'Checking GitHub…','install':'Downloading package…','preview':'Loading preview…'}[kind];self.rev+=1
        if kind=='refresh':self.attempted=True
        repo=self.repo;entry=self.entries.get(key);stop=self.stop_event
        def progress(n,t):self.received=n;self.total=t;self.rev+=1
        def work():
            try:
                if kind=='refresh':value=catalog32(github_fetch32(repo,'catalog.json',65536,stop,progress))
                elif kind=='install':
                    raw=checked_asset32(repo,entry['package'],stop,progress);value=package31(json.loads(raw))
                    if value['id']!=key or value['version']!=entry['version'] or (key not in NATIVE31 and (value.get('kind')!='runtime1' or value.get('name')!=entry.get('name'))):raise ValueError('Package identity mismatch')
                else:
                    raw=checked_asset32(repo,entry['screenshot'],stop,progress)
                    with Image.open(io.BytesIO(raw),formats=['PNG']) as image:
                        if image.width>480 or image.height>640 or image.width*image.height>307200:raise ValueError('Preview too large')
                        value=image.convert('RGB')
                if stop.is_set():raise InterruptedError()
                self.result=(value,None)
            except InterruptedError:self.result=(None,'Cancelled')
            except Exception as e:self.result=(None,'GitHub: '+str(e)[:100])
        self.worker=threading.Thread(target=work,daemon=True);self.worker.start();return True
    def poll(self):
        if self.job is None or self.busy:return None
        kind,key=self.job;self.job=None;self.worker=None
        value,error=self.result or (None,'Request failed');self.result=None;self.rev+=1
        if self.stop_event and self.stop_event.is_set():value,error=None,'Cancelled'
        if error:self.status=error
        elif kind=='refresh':self.entries=value;self.status=f'{len(value)} online apps'
        elif kind=='install':self.status='Package verified'
        else:self.status='Preview ready'
        return kind,key,value,error
    def cancel(self):
        if self.stop_event:self.stop_event.set()
    def close(self):
        self.cancel()
        if self.worker:self.worker.join(2)

class Pocket32(Pocket31):
    def __init__(self,*args):
        super().__init__(*args)
        self.online32=OnlineStore48(self.native31.root);self.online32_seen=-1
        self.repo32_edit=False;self.repo32_entry='';self.repo32_symbols=False;self.repo32_shift=False;self.preview32=None;self.store34_page=0
    def openapp(self,k):
        super().openapp(k)
        if k=='App Store' and hasattr(self,'online32'):
            self.repo32_edit=False;self.preview32=None
            if self.online32.repo and not self.online32.attempted and not self.online32.busy:self.online32.start('refresh')
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'online32'):return changed
        online=self.online32
        result=online.poll()
        if result:
            kind,key,value,error=result
            if not error and kind=='install':
                old=self.native31.installed.get(key)
                try:
                    value=package31(value)
                    if old and old['version']>=value['version']:online.status='Already up to date'
                    elif shutil.disk_usage(self.native31.root).free<5*1024*1024:online.status='Insufficient storage'
                    else:
                        target=self.native31.installed_dir/(key+'.json')
                        if target.parent.resolve()!=target.parent.absolute():raise OSError('Unsafe app storage')
                        atomic31(target,value);self.native31.installed[key]=value;self.native_sync31();online.status='Updated from GitHub' if old else 'Installed from GitHub'
                except (OSError,ValueError,TypeError):online.status='Installation failed'
            elif not error and kind=='preview' and self.page=='App Store' and self.store31_app==key:self.preview32=value
            changed=True
        if online.rev!=self.online32_seen:self.online32_seen=online.rev;return True
        return changed
    def avail32(self,key):
        local=self.native31.catalog.get(key);remote=self.online32.entries.get(key);old=self.native31.installed.get(key)
        lv=local['version'] if local else 0;rv=remote['version'] if remote else 0
        if old and old['version']>max(lv,rv):return old['version'],None,old
        if remote and rv>=lv:return rv,remote,old
        return lv,None,old
    def store_name34(self,key):
        if key in NATIVE31:return NATIVE31[key]
        v=self.online32.entries.get(key) or self.native31.catalog.get(key) or self.native31.installed.get(key) or {}
        return v.get('name',key)
    def store_keys34(self):
        return list(dict.fromkeys([*self.native31.catalog,*self.online32.entries,*self.native31.installed])) if self.store31_view=='catalog' else list(self.native31.installed)
    def gesture(self,a,b):
        if self.page!='App Store' or self.pinmode or self.alarm or self.cal_notice:return super().gesture(a,b)
        self.guard()
        if self.pinmode:return
        if max(abs(b[0]-a[0]),abs(b[1]-a[1]))>=23:return
        k=next((k for l,t,r,bo,k in self.buttons if l<=a[0]<r and t<=a[1]<bo),None)
        online=self.online32
        if k in ('Home','Recent'):self.repo32_edit=False;self.preview32=None;return super().gesture(a,b)
        if online.job is not None:
            if k=='cancelnet':online.cancel()
            elif k=='Back':online.cancel()
            return
        if self.repo32_edit:
            if k=='Back':self.repo32_edit=False;return
            if isinstance(k,tuple) and k[0]=='char':self.repo32_entry=(self.repo32_entry+k[1])[:150]
            elif k=='symbols':self.repo32_symbols=not self.repo32_symbols
            elif k=='shift':self.repo32_shift=not self.repo32_shift
            elif k=='del':self.repo32_entry=self.repo32_entry[:-1]
            elif k=='clear':self.repo32_entry=''
            elif k=='done':
                if online.configure(self.repo32_entry):
                    self.repo32_edit=False
                    if online.repo:online.start('refresh')
            return
        if self.preview32 is not None:
            if k=='Back':self.preview32=None
            return
        if k=='storeprev':self.store34_page=max(0,self.store34_page-1);return
        if k=='storenext':self.store34_page+=1;return
        if k in ('catalog','installed','refresh32'):self.store34_page=0
        if k=='repo32':
            self.repo32_edit=True;self.repo32_entry=online.repo;self.repo32_shift=self.repo32_symbols=False;return
        if k=='refresh32':
            self.native31.scan()
            if online.repo:online.start('refresh')
            else:online.status='Local packages scanned • set Repo'
            return
        if self.store31_app:
            version,remote,old=self.avail32(self.store31_app)
            if k=='install' and remote:
                online.start('install',self.store31_app);self.store31_message='';return
            if k=='preview32' and remote:online.start('preview',self.store31_app);self.store31_message='';return
        return super().gesture(a,b)
    def draw(self):
        if self.page!='App Store' or self.pinmode or self.alarm or self.cal_notice:return super().draw()
        self.tick();self.guard()
        if self.pinmode or self.alarm or self.cal_notice:return super().draw()
        online=self.online32;im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[]
        ink,sub,accent,card=[self.colors[k] for k in ('ink','sub','accent','card')]
        def txt(x,y,s,z=13,c=ink,anchor='mm',width=224,tail=False):
            s=str(s).replace('\n',' ')
            while s and d.textlength(s,font=font(z))>width:s=s[1:] if tail else s[:-1]
            d.text((x,y),s,font=font(z),fill=c,anchor=anchor)
        def btn(x,y,w,h,k,label,c=accent):
            d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),7,card);txt(x+w//2,y+h//2,label,12,c,width=w-5);self.buttons.append((x,y,x+w,y+h,k))
        txt(120,18,'App Store',20)
        if online.job is not None:
            txt(120,81,online.status,15,accent);txt(120,112,online.repo,12,sub)
            txt(120,143,f'{online.received/1024:.1f} KiB'+(f' / {online.total/1024:.1f} KiB' if online.total else ''),13)
            d.rounded_rectangle((12,161,228,174),6,card)
            if online.total:d.rounded_rectangle((12,161,12+max(1,min(216,int(216*online.received/online.total))),174),6,accent)
            btn(30,204,180,40,'cancelnet','Cancel')
        elif self.repo32_edit:
            txt(120,45,'Public GitHub repository',15)
            d.rounded_rectangle((5,63,235,104),7,card);txt(10,83,self.repo32_entry or 'owner/repository',14,ink,'lm',220,True)
            txt(120,119,online.status if 'invalid' in online.status.lower() or 'enter owner' in online.status.lower() else 'Use the main branch',11,sub)
            rows=('1234567890','-/:?&=_%#@','.+~!$()*[]') if self.repo32_symbols else ('qwertyuiop','asdfghjkl','zxcvbnm')
            keyboard3(self,im,136,rows,self.repo32_shift and not self.repo32_symbols,
                [(43,'symbols','ABC' if self.repo32_symbols else '123'),(34,'shift','↑'),(45,'clear','Clear'),(31,('char','/'),'/'),(39,'del','⌫'),(48,'done','Save')],None)
        elif self.preview32 is not None:
            pic=self.preview32.copy();pic.thumbnail((218,238));im.paste(pic,((240-pic.width)//2,34));txt(120,266,'Back to app',11,sub)
        elif self.store31_app:
            key=self.store31_app;version,remote,old=self.avail32(key)
            pic=tile20(self.native31.page_for(key));im.paste(pic,(10,39),pic);txt(59,48,self.store_name34(key),17,ink,'lm',171)
            txt(59,70,f'v{version} • '+('GitHub' if remote else 'Local'),12,sub,'lm',172)
            for i,line in enumerate(textwrap.wrap(remote['description'] if remote else DESC31.get(key,(self.native31.catalog.get(key) or self.native31.installed.get(key) or {}).get('description','Independent app')),32)[:3]):txt(120,94+i*16,line,13,sub)
            size=remote['package']['size'] if remote else len(json.dumps(self.native31.catalog.get(key) or old or {}).encode())
            txt(120,144,f'{size/1024:.1f} KiB package',12,sub)
            if self.store31_confirm:
                txt(120,175,'Uninstall? Keep app data.',13)
                btn(6,200,110,40,'cancel','Cancel');btn(124,200,110,40,'remove','Uninstall')
            else:
                if remote and 'screenshot' in remote:btn(8,157,224,31,'preview32','View screenshot')
                if not old:btn(7,200,226,43,'install','Download & install' if remote else 'Install')
                else:
                    if old['version']<version:btn(7,190,226,30,'install','Update')
                    btn(7,222,110,30,'launch','Open');btn(123,222,110,30,'uninstall','Uninstall',sub)
            txt(120,268,self.store31_message or online.status,11,sub)
        else:
            for x,w,k,label in ((4,59,'catalog','All apps'),(64,63,'installed','Installed'),(128,51,'repo32','Repo'),(180,56,'refresh32','Refresh')):btn(x,34,w,31,k,label)
            keys=self.store_keys34();self.store34_page=max(0,min(self.store34_page,max(0,(len(keys)-1)//4)))
            if not keys:txt(120,130,'No installed apps',15,sub)
            for i,key in enumerate(keys[self.store34_page*4:self.store34_page*4+4]):
                y=69+i*44;version,remote,old=self.avail32(key);d.rounded_rectangle((5,y,234,y+42),8,card)
                pic=tile20(self.native31.page_for(key));im.paste(pic,(10,y+1),pic);txt(58,y+12,self.store_name34(key),15,ink,'lm',173)
                status='Install' if not old else 'Update available' if old['version']<version else 'Installed'
                txt(58,y+29,status+' • '+('GitHub' if remote else 'Local'),11,accent if status!='Installed' else sub,'lm',172)
                self.buttons.append((5,y,235,y+43,('package',key)))
            if len(keys)>4:
                btn(4,245,42,29,'storeprev','‹');btn(194,245,42,29,'storenext','›');txt(120,253,f'{self.store34_page+1}/{(len(keys)+3)//4}',11,sub);txt(120,267,self.store31_message or online.status,10,sub,width=140)
            else:
                txt(120,250,online.repo or 'Offline mode',11,sub);txt(120,266,self.store31_message or online.status,11,sub)
        nav3(im,self.colors)
        for i,k in enumerate(('Back','Home','Recent')):self.buttons.append((i*80,278,(i+1)*80,320,k))
        self.task_capture(im);return im


# Document Reader: local files, bounded page rendering, no embedded PDF actions.
DOC33_NAME='Doc Reader'
DOC33_EXT={'.pdf','.txt','.md','.csv','.log'}
def docs_scan33(home):
    found=[];visited=0
    for label in ('Documents','Downloads'):
        root=home/label
        try:
            if root.is_symlink():continue
            root.mkdir(exist_ok=True)
        except OSError:continue
        stack=[(root,0)]
        while stack and visited<2000 and len(found)<300:
            folder,depth=stack.pop()
            try:
                with os.scandir(folder) as entries:
                    for e in entries:
                        visited+=1
                        if visited>=2000 or len(found)>=300:break
                        if e.name.startswith('.'):continue
                        if e.is_dir(follow_symlinks=False) and depth<5:stack.append((Path(e.path),depth+1))
                        elif e.is_file(follow_symlinks=False):
                            path=Path(e.path)
                            if path.suffix.lower() in DOC33_EXT:
                                st=e.stat(follow_symlinks=False);found.append((path,str(path.relative_to(home)),st.st_size))
            except OSError:pass
    return sorted(found,key=lambda v:(v[0].name.casefold(),v[1]))

def doc_path33(home,path):
    path=Path(path)
    if not path.is_absolute() or path.is_symlink() or path.resolve()!=path or not path.is_file() or path.suffix.lower() not in DOC33_EXT:raise ValueError('Invalid document')
    if not any(root in path.parents for root in (home/'Documents',home/'Downloads')):raise ValueError('Copy file to Documents or Downloads')
    limit=50*1024*1024 if path.suffix.lower()=='.pdf' else 1024*1024
    if path.stat().st_size>limit:raise ValueError('Document exceeds size limit')
    return path

class DocumentEngine33:
    def __init__(self,home):
        self.home=home;self.worker=None;self.stop_event=None;self.result=None;self.proc=None;self.revision=0
        self.path=None;self.page=1;self.pages=0;self.image=None;self.lines=[];self.error='';self.kind='';self.pending=None
    @property
    def busy(self):return self.worker is not None and self.worker.is_alive()
    def run_cmd(self,args,stop,timeout):
        proc=sp.Popen(args,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE,env=dict(os.environ,LC_ALL='C'))
        self.proc=proc;end=time.monotonic()+timeout
        try:
            while True:
                if stop.is_set():raise InterruptedError()
                if time.monotonic()>end:raise TimeoutError('PDF render timed out')
                try:out,err=proc.communicate(timeout=.2);break
                except sp.TimeoutExpired:continue
            if proc.returncode!=0:raise ValueError('Cannot read PDF (damaged or password protected)')
            return out
        finally:
            if proc.poll() is None:
                proc.kill()
                try:proc.communicate(timeout=2)
                except sp.TimeoutExpired:pass
            self.proc=None
    def load(self,path,num=1,known=None):
        if self.busy or self.pending is not None:return False
        self.path=Path(path);self.image=None;self.lines=[]
        if known is None:self.page=1;self.pages=0
        try:path=doc_path33(self.home,path)
        except (OSError,ValueError) as e:self.error=str(e);self.revision+=1;return False
        self.path=path;self.kind='pdf' if path.suffix.lower()=='.pdf' else 'text'
        self.error='';self.image=None;self.lines=[];self.stop_event=threading.Event();self.result=None;self.pending=(path,num)
        self.revision+=1;stop=self.stop_event
        def work():
            try:
                if self.kind=='pdf':
                    if not shutil.which('pdfinfo') or not shutil.which('pdftoppm'):raise ValueError('Install poppler-utils for PDF support')
                    pages=known
                    if pages is None:
                        raw=self.run_cmd(['pdfinfo',str(path)],stop,8)
                        m=re.search(rb'^Pages:\s*(\d+)\s*$',raw,re.M)
                        if not m:raise ValueError('PDF page count unavailable')
                        pages=int(m.group(1))
                    if not 1<=pages<=10000:raise ValueError('PDF page count exceeds limit')
                    page=max(1,min(pages,num))
                    raw=self.run_cmd(['pdftoppm','-f',str(page),'-l',str(page),'-scale-to','1000','-png','-singlefile',str(path)],stop,18)
                    if len(raw)>5*1024*1024:raise ValueError('PDF image too large')
                    with Image.open(io.BytesIO(raw),formats=['PNG']) as pic:
                        if pic.width>1000 or pic.height>1000:raise ValueError('PDF image too large')
                        value=pic.convert('RGB')
                    result=(page,pages,value,[])
                else:
                    with path.open('rb') as f:raw=f.read(1024*1024+1)
                    if len(raw)>1024*1024:raise ValueError('Text file exceeds 1 MiB')
                    body=raw.decode('utf-8-sig',errors='replace')
                    if '\0' in body:raise ValueError('Not a plain text file')
                    lines=[]
                    for line in body.splitlines():
                        line=''.join(c if c.isprintable() or c=='\t' else ' ' for c in line).expandtabs(4)
                        lines.extend(textwrap.wrap(line,width=32,replace_whitespace=False,break_long_words=True) or [''])
                        if len(lines)>=22000:lines=lines[:22000]+['[Text display limit reached]'];break
                    result=(1,1,None,lines or ['(Empty document)'])
                if stop.is_set():raise InterruptedError()
                self.result=(result,None)
            except InterruptedError:self.result=(None,'Cancelled')
            except Exception as e:self.result=(None,str(e)[:130] or 'Cannot open document')
        self.worker=threading.Thread(target=work,daemon=True);self.worker.start();return True
    def poll(self):
        if self.pending is None or self.busy:return False
        self.pending=None;self.worker=None
        result,error=self.result or (None,'Cannot open document');self.result=None
        if self.stop_event and self.stop_event.is_set():result,error=None,'Cancelled'
        self.error=error or ''
        if result:self.page,self.pages,self.image,self.lines=result
        self.revision+=1;return True
    def cancel(self):
        if self.stop_event:self.stop_event.set()
    def close(self):
        self.cancel()
        if self.worker:self.worker.join(2)

class Pocket33(Pocket32):
    private_tasks=tuple(Pocket32.private_tasks)+(DOC33_NAME,)
    def __init__(self,*args):
        super().__init__(*args)
        self.doc33=DocumentEngine33(self.home);self.doc33_files=[];self.doc33_view='list';self.doc33_index=0
        self.doc33_scroll=0;self.doc33_zoom=1;self.doc33_pan=(0,0);self.doc33_seen=-1;self.doc33_cache=None
    def openapp(self,k):
        super().openapp(k)
        if k==DOC33_NAME and hasattr(self,'doc33') and k in self.apps:
            self.doc33.cancel();self.doc33_view='list';self.doc33_files=docs_scan33(self.home);self.doc33_index=0
    def guard(self):
        super().guard()
        # The reader must respect the existing Files app lock.
        if self.page==DOC33_NAME and getattr(self,'sec',None) and 'Files' in self.sec.get('apps',[]) and not self.pinmode and self.grant!=DOC33_NAME:
            self.ask_pin('Open app')
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'doc33'):return changed
        if self.page!=DOC33_NAME or self.pinmode or self.alarm or self.cal_notice or self.screen_blank:
            if self.doc33.busy:self.doc33.cancel()
        if self.doc33.poll():self.doc33_cache=None;changed=True
        if self.doc33.revision!=self.doc33_seen:self.doc33_seen=self.doc33.revision;return True
        return changed
    def doc33_move(self,n):
        w=self.doc33
        if w.pending is not None:return
        if w.kind=='pdf' and w.pages and w.path:
            page=max(1,min(w.pages,w.page+n))
            if page!=w.page:
                self.doc33_zoom=1;self.doc33_pan=(0,0);w.load(w.path,page,w.pages)
        elif w.kind=='text':
            self.doc33_scroll=max(0,min(max(0,len(w.lines)-11),self.doc33_scroll+n*10))
    def gesture(self,a,b):
        if self.page!=DOC33_NAME or self.pinmode or self.alarm or self.cal_notice:return super().gesture(a,b)
        self.guard()
        if self.pinmode:return
        w=self.doc33;dx,dy=b[0]-a[0],b[1]-a[1]
        if max(abs(dx),abs(dy))>=23:
            if self.doc33_view=='list' and abs(dy)>abs(dx):self.doc33_index=max(0,min(max(0,len(self.doc33_files)-4),self.doc33_index+(-3 if dy>0 else 3)))
            elif self.doc33_view=='read' and not w.busy:
                if w.kind=='pdf' and self.doc33_zoom>1 and 37<=a[1]<238:
                    x,y=self.doc33_pan;self.doc33_pan=(x-dx,y-dy)
                elif abs(dy)>abs(dx) and w.kind=='text':self.doc33_move(-1 if dy>0 else 1)
                elif abs(dx)>abs(dy) and w.kind=='pdf':self.doc33_move(-1 if dx>0 else 1)
            return
        k=next((k for l,t,r,bo,k in self.buttons if l<=a[0]<r and t<=a[1]<bo),None)
        if k in ('Home','Recent'):w.cancel();self.openapp(k);return
        if k=='Back':
            if self.doc33_view=='read':w.cancel();self.doc33_view='list';self.doc33_cache=None
            else:self.page='Apps';self.close20()
            return
        if self.doc33_view=='list':
            if k=='refresh':self.doc33_files=docs_scan33(self.home);self.doc33_index=0
            elif k=='prev':self.doc33_index=max(0,self.doc33_index-4)
            elif k=='next':self.doc33_index=min(max(0,len(self.doc33_files)-4),self.doc33_index+4)
            elif isinstance(k,tuple) and k[0]=='file' and w.pending is None:
                self.doc33_scroll=0;self.doc33_zoom=1;self.doc33_pan=(0,0);self.doc33_cache=None;self.doc33_view='read'
                w.load(self.doc33_files[k[1]][0])
        elif k=='prev':self.doc33_move(-1)
        elif k=='next':self.doc33_move(1)
        elif k=='zoom' and w.image is not None:
            self.doc33_zoom={1:2,2:3,3:1}[self.doc33_zoom];self.doc33_pan=(0,0);self.doc33_cache=None
        elif k=='retry' and w.path and w.pending is None:w.load(w.path,w.page,w.pages or None)
    def draw(self):
        if self.page!=DOC33_NAME or self.pinmode or self.alarm or self.cal_notice:return super().draw()
        self.tick();self.guard()
        if self.pinmode or self.alarm or self.cal_notice:return super().draw()
        w=self.doc33;im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[]
        ink,sub,accent,card=[self.colors[k] for k in ('ink','sub','accent','card')]
        def txt(x,y,s,z=13,c=ink,anchor='mm',width=224):
            s=str(s).replace('\n',' ')
            while s and d.textlength(s,font=font(z))>width:s=s[:-1]
            d.text((x,y),s,font=font(z),fill=c,anchor=anchor)
        def btn(x,y,wid,h,k,label,c=accent):
            d.rounded_rectangle((x+1,y+1,x+wid-2,y+h-2),7,card);txt(x+wid//2,y+h//2,label,12,c,width=wid-6)
            self.buttons.append((x,y,x+wid,y+h,k))
        if self.doc33_view=='list':
            txt(120,18,'Document Reader',20);btn(5,35,230,30,'refresh','Refresh Documents / Downloads')
            if not self.doc33_files:txt(120,119,'No documents found',16,sub);txt(120,146,'Copy PDF or text files to Documents',11,sub)
            if w.pending is not None:txt(120,259,'Closing previous document…',11,sub)
            for i,(path,rel,size) in enumerate(self.doc33_files[self.doc33_index:self.doc33_index+4]):
                y=70+i*42;d.rounded_rectangle((5,y,234,y+39),7,card)
                txt(11,y+12,path.name,13,ink,'lm',216);txt(11,y+28,rel+' · '+str(round(size/1024,1))+' KiB',10,sub,'lm',215)
                self.buttons.append((5,y,235,y+40,('file',self.doc33_index+i)))
            btn(5,244,48,29,'prev','‹');btn(187,244,48,29,'next','›')
            if w.pending is None:txt(120,258,f'{len(self.doc33_files)} files',12,sub)
        else:
            txt(120,17,w.path.name if w.path else 'Document',14,ink)
            if w.pending is not None:
                txt(120,117,'Rendering document…',16,accent);txt(120,145,'Back cancels',12,sub)
            elif w.error:
                for i,line in enumerate(textwrap.wrap(w.error,29)[:5]):txt(120,85+i*21,line,13,sub)
                btn(45,207,150,34,'retry','Retry')
            elif w.kind=='pdf' and w.image is not None:
                key=(w.revision,self.doc33_zoom)
                if self.doc33_cache is None or self.doc33_cache[0]!=key:
                    scale=min(240/w.image.width,201/w.image.height)*self.doc33_zoom
                    dim=(max(1,round(w.image.width*scale)),max(1,round(w.image.height*scale)))
                    shown=w.image.resize(dim,Image.Resampling.LANCZOS);self.doc33_cache=(key,shown)
                shown=self.doc33_cache[1];x,y=self.doc33_pan
                x=max(0,min(x,max(0,shown.width-240)));y=max(0,min(y,max(0,shown.height-201)));self.doc33_pan=(x,y)
                crop=shown.crop((x,y,min(shown.width,x+240),min(shown.height,y+201)))
                im.paste(crop,((240-crop.width)//2,37+(201-crop.height)//2))
            elif w.kind=='text':
                for i,line in enumerate(w.lines[self.doc33_scroll:self.doc33_scroll+11]):txt(6,43+i*17,line,13,ink,'lm',229)
            if w.pending is None and not w.error:
                btn(4,244,48,29,'prev','‹');btn(188,244,48,29,'next','›')
                if w.kind=='pdf':
                    btn(57,244,55,29,'zoom',f'{self.doc33_zoom}×');txt(150,258,f'{w.page}/{w.pages}',12,sub,width=72)
                else:txt(120,258,f'{min(len(w.lines),self.doc33_scroll+1)}/{len(w.lines)}',12,sub)
        nav3(im,self.colors)
        for i,k in enumerate(('Back','Home','Recent')):self.buttons.append((i*80,278,(i+1)*80,320,k))
        self.task_capture(im);return im


# Runtime 1: restricted, interpreted Python-like syntax, no imports or host calls.
RUNTIME34_WORKER=r"""
import ast,json,sys,math,resource
resource.setrlimit(resource.RLIMIT_CPU,(2,2))
resource.setrlimit(resource.RLIMIT_AS,(160*1024*1024,160*1024*1024))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
def fail(s):raise ValueError(s)
def bounded(v,depth=0):
 if depth>12:fail('Value nesting limit')
 if v is None or type(v) is bool:return v
 if type(v) is int:
  if abs(v)>10**15:fail('Number limit')
 elif type(v) is float:
  if not math.isfinite(v) or abs(v)>10**15:fail('Number limit')
 elif type(v) is str:
  if len(v)>8192:fail('Text limit')
 elif type(v) is list:
  if len(v)>512:fail('List limit')
  for x in v:bounded(x,depth+1)
 elif type(v) is dict:
  if len(v)>128 or any(type(k) is not str or len(k)>100 for k in v):fail('Object limit')
  for x in v.values():bounded(x,depth+1)
 else:fail('Unsupported value')
 return v
class VM:
 def __init__(self,env):self.e=env;self.steps=0
 def step(self):
  self.steps+=1
  if self.steps>12000:fail('App operation limit')
 def expr(self,n):
  self.step()
  if isinstance(n,ast.Constant):return bounded(n.value)
  if isinstance(n,ast.Name):
   if n.id not in self.e:fail('Unknown variable: '+n.id)
   return self.e[n.id]
  if isinstance(n,ast.List):return bounded([self.expr(x) for x in n.elts])
  if isinstance(n,ast.Dict):return bounded({self.expr(k):self.expr(v) for k,v in zip(n.keys,n.values)})
  if isinstance(n,ast.Subscript):return bounded(self.expr(n.value)[self.expr(n.slice)])
  if isinstance(n,ast.IfExp):return self.expr(n.body if self.expr(n.test) else n.orelse)
  if isinstance(n,ast.UnaryOp):
   v=self.expr(n.operand)
   if isinstance(n.op,ast.Not):return not v
   if type(v) not in (int,float):fail('Numeric operand required')
   if isinstance(n.op,ast.USub):return bounded(-v)
   if isinstance(n.op,ast.UAdd):return v
  if isinstance(n,ast.BinOp):
   a,b=self.expr(n.left),self.expr(n.right)
   if isinstance(n.op,ast.Add):return bounded(a+b)
   if isinstance(n.op,ast.Mult):
    if type(a) in (str,list) or type(b) in (str,list):
     if type(a) is int:a,b=b,a
     if type(b) is not int or b<0 or len(a)*b>8192:fail('Repetition limit')
    return bounded(a*b)
   if type(a) not in (int,float) or type(b) not in (int,float):fail('Numeric operands required')
   if isinstance(n.op,ast.Sub):return bounded(a-b)
   if isinstance(n.op,ast.Div):return bounded(a/b)
   if isinstance(n.op,ast.FloorDiv):return bounded(a//b)
   if isinstance(n.op,ast.Mod):return bounded(a%b)
  if isinstance(n,ast.BoolOp):
   if isinstance(n.op,ast.And):
    for x in n.values:
     v=self.expr(x)
     if not v:return v
    return v
   if isinstance(n.op,ast.Or):
    for x in n.values:
     v=self.expr(x)
     if v:return v
    return v
  if isinstance(n,ast.Compare):
   a=self.expr(n.left)
   for op,right in zip(n.ops,n.comparators):
    b=self.expr(right)
    if isinstance(op,ast.Eq):ok=a==b
    elif isinstance(op,ast.NotEq):ok=a!=b
    elif isinstance(op,ast.Lt):ok=a<b
    elif isinstance(op,ast.LtE):ok=a<=b
    elif isinstance(op,ast.Gt):ok=a>b
    elif isinstance(op,ast.GtE):ok=a>=b
    elif isinstance(op,ast.In):ok=a in b
    elif isinstance(op,ast.NotIn):ok=a not in b
    else:fail('Unsupported comparison')
    if not ok:return False
    a=b
   return True
  if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and not n.keywords:
   args=[self.expr(x) for x in n.args];name=n.func.id
   if name=='get' and len(args) in (2,3) and type(args[0]) is dict:return bounded(args[0].get(*args[1:]))
   if name=='range':
    r=range(*args)
    if len(r)>512:fail('Range limit')
    return list(r)
   f={'len':len,'str':str,'int':int,'float':float,'round':round,'min':min,'max':max,'sum':sum,'abs':abs,'bool':bool}.get(name)
   if f:return bounded(f(*args))
  fail('Unsupported expression: '+type(n).__name__)
 def assign(self,target,value):
  bounded(value)
  if isinstance(target,ast.Name) and len(target.id)<=64 and not target.id.startswith('_'):
   self.e[target.id]=value;return
  if isinstance(target,ast.Subscript):
   base=self.expr(target.value);key=self.expr(target.slice)
   if type(base) not in (list,dict) or base is value:fail('Invalid assignment')
   base[key]=value;bounded(base);return
  fail('Invalid assignment')
 def block(self,body):
  for n in body:
   self.step()
   if isinstance(n,ast.Assign) and len(n.targets)==1:self.assign(n.targets[0],self.expr(n.value))
   elif isinstance(n,ast.If):
    found,value=self.block(n.body if self.expr(n.test) else n.orelse)
    if found:return found,value
   elif isinstance(n,ast.For) and not n.orelse:
    seq=self.expr(n.iter)
    if type(seq) not in (list,str) or len(seq)>512:fail('Loop limit')
    for v in seq:
     self.assign(n.target,v);found,value=self.block(n.body)
     if found:return found,value
   elif isinstance(n,ast.Return):return True,self.expr(n.value)
   elif isinstance(n,ast.Pass):pass
   else:fail('Unsupported statement: '+type(n).__name__)
  return False,None
try:
 p=json.loads(sys.stdin.buffer.read(65537));source=p['script']
 tree=ast.parse(source)
 if len(list(ast.walk(tree)))>2000:fail('Script is too large')
 if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef):fail('Expected one app(state,event) function')
 fn=tree.body[0]
 if fn.name!='app' or [a.arg for a in fn.args.args]!=['state','event'] or fn.decorator_list or fn.args.defaults or fn.args.kwonlyargs or fn.args.posonlyargs or fn.args.vararg or fn.args.kwarg:fail('Expected app(state,event)')
 result=VM({'state':bounded(p['state']),'event':bounded(p['event'])}).block(fn.body)
 if not result[0]:fail('App returned no screen')
 out=json.dumps(bounded(result[1]),ensure_ascii=False,allow_nan=False)
 if len(out.encode())>32768:fail('App screen too large')
 print(json.dumps({'result':json.loads(out)},ensure_ascii=False))
except Exception as e:print(json.dumps({'error':str(e)[:160]}))
"""

def runtime_id34(k):
    return isinstance(k,str) and bool(re.fullmatch(r'[a-z][a-z0-9-]{1,30}',k)) and k not in NATIVE31

def runtime_name34(s):
    if not isinstance(s,str) or not 1<=len(s.strip())<=32 or any(ord(c)<32 for c in s):raise ValueError('Invalid app name')
    return s.strip()

def runtime_package34(v):
    if not isinstance(v,dict) or set(v)!={'id','version','kind','name','description','script'} or not runtime_id34(v.get('id')) or v.get('kind')!='runtime1':raise ValueError('Invalid runtime package')
    if type(v.get('version')) is not int or not 1<=v['version']<=100000:raise ValueError('Invalid app version')
    name=runtime_name34(v['name']);desc=v['description'];script=v['script']
    if not isinstance(desc,str) or len(desc)>180 or any(ord(c)<32 for c in desc):raise ValueError('Invalid app description')
    if not isinstance(script,str) or not 1<=len(script.encode())<=16384:raise ValueError('Script size limit')
    import ast
    try:tree=ast.parse(script)
    except SyntaxError as e:raise ValueError("Invalid app script") from e
    if len(list(ast.walk(tree)))>2000:raise ValueError('Script too large')
    forbidden=(ast.Import,ast.ImportFrom,ast.Attribute,ast.ClassDef,ast.While,ast.Lambda,ast.With,ast.Try,ast.Global,ast.Nonlocal)
    if any(isinstance(n,forbidden) for n in ast.walk(tree)):raise ValueError('Unsupported runtime operation')
    return dict(v,name=name)

def runtime_screen34(v):
    if not isinstance(v,dict) or set(v)-{'title','text','buttons','input','state'}:raise ValueError('Invalid app screen')
    title=runtime_name34(v.get('title','App'));lines=v.get('text',[]);buttons=v.get('buttons',[]);state=v.get('state',{})
    if not isinstance(lines,list) or len(lines)>30 or any(not isinstance(x,str) or len(x)>300 for x in lines):raise ValueError('Invalid app text')
    if not isinstance(buttons,list) or len(buttons)>8:raise ValueError('Invalid app buttons')
    for b in buttons:
        if not isinstance(b,dict) or set(b)!={'id','label'} or not isinstance(b['id'],str) or len(b['id'])>48 or not isinstance(b['label'],str) or len(b['label'])>40:raise ValueError('Invalid app button')
    if not isinstance(state,dict) or len(json.dumps(state,allow_nan=False).encode())>16000:raise ValueError('Invalid app state')
    field=v.get('input')
    if field is not None and (not isinstance(field,dict) or set(field)!={'label','value'} or not isinstance(field['label'],str) or not isinstance(field['value'],str) or len(field['label'])>40 or len(field['value'])>100):raise ValueError('Invalid app input')
    return {'title':title,'text':lines,'buttons':buttons,'state':state,'input':field}

def runtime_execute34(app,state,event):
    data=json.dumps({'script':app['script'],'state':state,'event':event},allow_nan=False).encode()
    if len(data)>65536:raise ValueError('App input limit')
    proc=sp.run([sys.executable,'-I','-c',RUNTIME34_WORKER],input=data,stdout=sp.PIPE,stderr=sp.DEVNULL,timeout=4,
                env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'})
    if proc.returncode!=0 or len(proc.stdout)>40000:raise ValueError('App process stopped')
    v=json.loads(proc.stdout)
    if 'error' in v:raise ValueError(v['error'])
    return runtime_screen34(v['result'])

class Runtime34:
    def __init__(self,home):
        self.home=home;self.app=None;self.screen=None;self.state={};self.worker=None;self.result=None;self.error='';self.rev=0;self.generation=0;self.persist48=True
    @property
    def busy(self):return self.worker is not None and self.worker.is_alive()
    def open(self,app):
        self.generation+=1;self.app=app;self.screen=None;self.state={};self.error=''
        path=self.home/'PocketApps'/'Data'/('runtime-'+app['id']+'.json')
        try:
            if self.persist48 and not path.is_symlink() and path.parent.resolve()==path.parent.absolute():
                with path.open('rb') as f:v=json.loads(f.read(16001))
                if isinstance(v,dict):self.state=v
        except (OSError,ValueError,RecursionError):pass
        return self.send({'type':'start'})
    def send(self,event):
        if self.busy:return False
        app=self.app;state=self.state;gen=self.generation;self.result=None;self.error='';self.rev+=1
        def work():
            try:self.result=(gen,runtime_execute34(app,state,event),None)
            except Exception as e:self.result=(gen,None,str(e)[:150])
        self.worker=threading.Thread(target=work,daemon=True);self.worker.start();return True
    def poll(self):
        if self.worker is None or self.busy:return False
        self.worker=None
        gen,value,error=self.result or (-1,None,'App error');self.result=None
        if gen!=self.generation:return False
        if error:self.error=error
        else:
            self.screen=value;self.state=value['state']
            if self.persist48:
                try:atomic31(self.home/'PocketApps'/'Data'/('runtime-'+self.app['id']+'.json'),self.state)
                except OSError:self.error='Could not save app state'
        self.rev+=1;return True
    def close(self):
        self.generation+=1
        if self.worker:self.worker.join(1)

class Pocket34(Pocket33):
    def __init__(self,*args):
        super().__init__(*args)
        self.runtime34=Runtime34(self.home);self.runtime34_seen=-1;self.runtime34_page=None
        self.runtime34_edit=False;self.runtime34_input='';self.runtime34_shift=False;self.runtime34_symbols=False;self.runtime34_scroll=0
    def app_label34(self,k):
        if k.startswith('App:'):
            return self.native31.installed.get(k[4:],{}).get('name',k[4:])
        return k
    def task_app(self,p):
        if isinstance(p,str) and p.startswith('App:') and p[4:] in self.native31.installed:return p
        return super().task_app(p)
    def task_capture(self,im):
        if isinstance(self.page,str) and self.page.startswith('App:') and self.page not in self.private_tasks:
            self.private_tasks=tuple(self.private_tasks)+(self.page,)
        return super().task_capture(im)
    def openapp(self,k):
        if isinstance(k,str) and k.startswith('App:') and k[4:] not in self.native31.installed:return
        super().openapp(k)
        if hasattr(self,'runtime34') and isinstance(k,str) and k.startswith('App:'):
            self.runtime34_page=None;self.runtime34_edit=False;self.runtime34_scroll=0
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'runtime34'):return changed
        rt=self.runtime34
        if rt.poll():changed=True
        if self.page.startswith('App:') and not (self.pinmode or self.alarm or self.cal_notice or self.screen_blank):
            key=self.page[4:]
            if key not in self.native31.installed:self.page='Apps';self.runtime34_page=None;return True
            if self.runtime34_page!=self.page and not rt.busy:
                self.runtime34_page=self.page;self.runtime34_edit=False;self.runtime34_scroll=0
                rt.persist48=self.runtime48_persist(key) if hasattr(self,'runtime48_persist') else True
                rt.open(self.native31.installed[key]);changed=True
        elif self.runtime34_page is not None:
            self.runtime34_page=None;self.runtime34_edit=False;rt.generation+=1
        if rt.rev!=self.runtime34_seen:self.runtime34_seen=rt.rev;return True
        return changed
    def gesture(self,a,b):
        if not self.page.startswith('App:') or self.pinmode or self.alarm or self.cal_notice:return super().gesture(a,b)
        self.guard()
        if self.pinmode:return
        rt=self.runtime34
        dx,dy=b[0]-a[0],b[1]-a[1]
        if max(abs(dx),abs(dy))>=23:
            if abs(dy)>abs(dx):self.runtime34_scroll=max(0,self.runtime34_scroll+(-4 if dy>0 else 4))
            return
        k=next((k for l,t,r,bo,k in self.buttons if l<=a[0]<r and t<=a[1]<bo),None)
        if k in ('Home','Recent'):self.runtime34_edit=False;self.openapp(k);return
        if k=='Back':
            if self.runtime34_edit:self.runtime34_edit=False
            else:self.page='Apps';self.close20()
            return
        if rt.busy:return
        if self.runtime34_edit:
            if isinstance(k,tuple) and k[0]=='char':self.runtime34_input=(self.runtime34_input+k[1])[:100]
            elif k=='shift':self.runtime34_shift=not self.runtime34_shift
            elif k=='symbols':self.runtime34_symbols=not self.runtime34_symbols
            elif k=='del':self.runtime34_input=self.runtime34_input[:-1]
            elif k=='clear':self.runtime34_input=''
            elif k=='done':self.runtime34_edit=False;rt.send({'type':'input','value':self.runtime34_input});self.runtime34_scroll=0
            return
        if k=='input' and rt.screen and rt.screen['input']:
            self.runtime34_input=rt.screen['input']['value'];self.runtime34_edit=True;self.runtime34_shift=self.runtime34_symbols=False
        elif isinstance(k,tuple) and k[0]=='action':rt.send({'type':'button','id':k[1]});self.runtime34_scroll=0
        elif k=='retry':self.runtime34_page=None
    def draw(self):
        if not self.page.startswith('App:') or self.pinmode or self.alarm or self.cal_notice:return super().draw()
        self.tick();self.guard()
        if not self.page.startswith('App:') or self.pinmode or self.alarm or self.cal_notice:return super().draw()
        rt=self.runtime34;im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[]
        ink,sub,accent,card=[self.colors[k] for k in ('ink','sub','accent','card')]
        def txt(x,y,s,z=13,c=ink,anchor='mm',width=224):
            s=str(s).replace('\n',' ')
            while s and d.textlength(s,font=font(z))>width:s=s[:-1]
            d.text((x,y),s,font=font(z),fill=c,anchor=anchor)
        def btn(x,y,w,h,k,label):
            d.rounded_rectangle((x+1,y+1,x+w-2,y+h-2),7,card);txt(x+w//2,y+h//2,label,13,accent,width=w-5);self.buttons.append((x,y,x+w,y+h,k))
        screen=rt.screen
        txt(120,18,screen['title'] if screen else self.app_label34(self.page),19)
        if rt.busy:txt(120,130,'Running app…',16,sub)
        elif rt.error:
            for i,line in enumerate(textwrap.wrap(rt.error,30)[:5]):txt(120,78+i*19,line,13,sub)
            btn(40,207,160,37,'retry','Retry')
        elif self.runtime34_edit:
            txt(120,51,screen['input']['label'],14,sub);d.rounded_rectangle((5,68,235,111),7,card);txt(10,90,self.runtime34_input,14,ink,'lm',219)
            rows=('1234567890','-/:?&=_%#@','.+~!$()*[]') if self.runtime34_symbols else ('qwertyuiop','asdfghjkl','zxcvbnm')
            keyboard3(self,im,122,rows,self.runtime34_shift and not self.runtime34_symbols,[(39,'symbols','ABC' if self.runtime34_symbols else '123'),(31,'shift','↑'),(42,'clear','Clear'),(43,('char',' '),'Space'),(38,'del','⌫'),(47,'done','Done')],None)
        elif screen:
            rows=[line for block in screen['text'] for line in (textwrap.wrap(block,31) or [''])]
            buttons=screen['buttons'];field=screen['input'];control_h=((len(buttons)+1)//2)*34+(34 if field else 0)
            count=max(2,(234-control_h)//16);self.runtime34_scroll=min(self.runtime34_scroll,max(0,len(rows)-count))
            for i,line in enumerate(rows[self.runtime34_scroll:self.runtime34_scroll+count]):txt(8,45+i*16,line,13,ink,'lm',224)
            y=274-control_h
            if field:btn(5,y,230,32,'input',field['label']+' • '+field['value']);y+=34
            for i,b in enumerate(buttons):btn(5+(i%2)*116,y+(i//2)*34,114,32,('action',b['id']),b['label'])
        nav3(im,self.colors)
        for i,k in enumerate(('Back','Home','Recent')):self.buttons.append((i*80,278,(i+1)*80,320,k))
        self.task_capture(im);return im


# PocketPi Classic Compact: original retro handheld shell at 240 x 320.
# Every ordinary native app has the same status strip and physical navigation.
# The legacy app's content coordinates are translated at the input boundary;
# video, guest framebuffer, and sensitive confirmation/PIN screens stay native.
@lru_cache(128)
def classic_icon35(name,day=''):
    colors={'Calendar':'#bd5a55','Clock':'#36778e','Notes':'#b48b36','Files':'#b68139','Wi-Fi':'#2b718e',
            'Stopwatch':'#368da0','Lock':'#7a659c','Power':'#a44d50','Zero':'#237e78','Calculator':'#3c956f',
            'Terminal':'#38535b','Settings':'#6b7b88','Gallery':'#a35384','Music':'#6755a0','Video':'#b67442',
            'Browser':'#397fa9','App Store':'#418e71','Converter':'#438e78','Dictionary':'#c29441',
            'Tasks':'#397d8e','Doc Reader':'#4d77ab'}
    c=colors.get(name)
    if c is None:
        c={'App:pocket-counter':'#388b68','App:quick-quiz':'#7656ad'}.get(name)
    if c is None:c=('#387da1','#6b66a1','#a16e41','#468d78')[hashlib.sha256(name.encode()).digest()[0]%4]
    # Unique badge silhouette: shallow chamfered corners, beveled rim, brushed lower half.
    mask=Image.new('L',(80,80));m=ImageDraw.Draw(mask)
    shape=[(12,2),(68,2),(78,12),(78,68),(68,78),(12,78),(2,68),(2,12)]
    m.polygon(shape,fill=255)
    im=nature_gradient(80,80,nature_mix(c,'#f4fff9',.40),nature_mix(c,'#101e2a',.27)).convert('RGBA')
    im.putalpha(mask);d=ImageDraw.Draw(im)
    d.line(shape+[shape[0]],fill=nature_mix(c,'#0d2635',.34)+(255,),width=3)
    d.line([(12,5),(68,5),(75,12)],fill='#e2f6f2',width=2)
    w='#f9fffb';ink=nature_mix(c,'#152931',.32)
    def rr(box,rad=5,col=w):d.rounded_rectangle(box,rad,fill=col)
    def ln(points,col=w,width=5):d.line(points,col,width,joint='curve')
    def txt(g,z=43,col=w):d.text((40,40),g,font=font(z),fill=col,anchor='mm',stroke_width=0)
    if name=='Files':
        rr((12,24,44,57),4,'#f7d4a0');rr((12,31,68,62),5);ln((18,42,61,42),ink,3)
    elif name=='Notes':
        rr((19,13,61,68),4);ln((29,23,51,23),ink,3);ln((29,34,51,34),ink,3);ln((29,45,51,45),ink,3);ln((29,56,46,56),ink,3)
    elif name=='Calendar':
        rr((13,19,67,67));rr((13,15,67,30),4,'#f3d9cd')
        for x in (27,53):ln((x,11,x,24),w,4)
        d.text((40,47),day or '30',font=font(28),fill=ink,anchor='mm')
    elif name in ('Clock','Stopwatch'):
        if name=='Stopwatch':rr((31,9,49,17),2)
        d.ellipse((13,16,67,70),fill=w);d.ellipse((20,23,60,63),outline=ink,width=2)
        ln([(40,29),(40,43),(51,51)],ink,4);d.ellipse((37,40,43,46),ink)
    elif name=='Calculator':
        rr((17,11,63,69),6);rr((23,18,57,31),2,ink)
        for x in (26,40,54):
            for y in (40,51,62):d.ellipse((x-3,y-3,x+3,y+3),fill=ink)
    elif name=='Settings':
        for a in range(0,360,45):
            rad=math.radians(a);x,y=40+24*math.cos(rad),40+24*math.sin(rad)
            d.ellipse((x-6,y-6,x+6,y+6),w)
        d.ellipse((18,18,62,62),w);d.ellipse((31,31,49,49),ink)
    elif name=='Music':
        ln([(43,18),(43,53)],w,6);ln([(43,18),(63,24),(63,34),(43,28)],w,5)
        d.ellipse((21,46,45,62),w)
    elif name=='Video':
        rr((12,19,68,61),7);d.polygon([(33,28),(33,52),(52,40)],fill=ink)
    elif name=='Gallery':
        rr((13,15,67,65));d.ellipse((45,23,57,35),ink);d.polygon([(18,57),(35,34),(45,46),(55,39),(62,57)],fill=ink)
    elif name=='Browser':
        d.ellipse((13,13,67,67),outline=w,width=5);d.ellipse((28,13,52,67),outline=w,width=3);ln((15,40,65,40),w,4)
        ln((21,27,59,27),w,3);ln((21,53,59,53),w,3)
    elif name=='Wi-Fi':
        for z in (26,17,8):d.arc((40-z,49-z,40+z,49+z),224,316,fill=w,width=5)
        d.ellipse((36,49,44,57),w)
    elif name=='App Store':
        rr((13,28,67,66),4);d.arc((25,11,55,40),180,360,fill=w,width=5)
        ln((40,35,40,55),ink,5);ln([(29,46),(40,57),(51,46)],ink,4)
    elif name=='Terminal':
        rr((10,17,70,63),4,ink);ln([(20,30),(31,40),(20,50)],'#adf1d3',4);ln((38,50,56,50),'#adf1d3',4)
    elif name=='Power':
        d.arc((15,15,65,65),-45,225,fill=w,width=7);ln((40,10,40,38),w,7)
    elif name=='Lock':
        d.arc((24,10,56,48),180,360,w,6);rr((19,34,61,65),5);d.ellipse((36,42,44,50),ink);ln((40,49,40,57),ink,3)
    elif name in ('Tasks','Doc Reader','Dictionary'):
        rr((18,13,62,68),4)
        if name=='Dictionary':d.text((40,40),'Aa',font=font(26),anchor='mm',fill=ink)
        else:
            for y in (28,41,54):
                if name=='Tasks':ln([(25,y),(29,y+4),(35,y-4)],ink,3)
                ln((39 if name=='Tasks' else 25,y,55,y),ink,3)
    elif name=='Converter':
        ln((17,29,61,29),w,5);ln([(51,19),(62,29),(51,39)],w,5);ln((63,51,19,51),w,5);ln([(29,41),(18,51),(29,61)],w,5)
    elif name=='App:pocket-counter':
        rr((13,18,67,53),6);d.text((40,35),'01',font=font(26),fill=ink,anchor='mm');ln((30,63,50,63),w,4);ln((40,55,40,71),w,4)
    elif name=='App:quick-quiz':
        rr((19,12,61,68),8);d.text((40,40),'?',font=font(43),anchor='mm',fill=ink)
    elif name=='Zero':txt('Z',44)
    else:
        parts=re.findall('[a-z0-9]+',name[4:] if name.startswith('App:') else name,re.I)
        txt((''.join(q[0] for q in parts[:2]) if len(parts)>1 else (parts[0][:2] if parts else '?')).upper(),32)
    return im.resize((40,40),Image.Resampling.LANCZOS)

# The original app engines use tile20 for icons throughout their content.
tile20=classic_icon35
icon.cache_clear()
badge3.cache_clear()

@lru_cache(512)
def measure36(size, text):
    return font(size).getlength(text)

@lru_cache(256)
def glyph36(size, text, anchor, mode):
    # L/1 glyph masks are independent of foreground colour. Keep the original
    # Pillow offsets and antialiasing; cache only compact single-line labels.
    return font(size).getmask2(text, mode, anchor=anchor)

@lru_cache(64)
def resized_tile36(key, day, size):
    return tile20(key, day).resize((size,size),Image.Resampling.LANCZOS)

def draw_label36(d,x,y,text,size,colour,anchor,shadow):
    if (not shadow and len(text)<=64 and size<=36
            and x==int(x) and y==int(y)
            and d.mode=='RGB' and d.fontmode in ('L','1')
            and isinstance(font(size),ImageFont.FreeTypeFont)):
        try:
            mask,offset=glyph36(size,text,anchor,d.fontmode)
            ink,fill=d._getink(colour)
            d.draw.draw_bitmap((int(x)+offset[0],int(y)+offset[1]),mask,ink if ink is not None else fill)
            return
        except (AttributeError,TypeError,ValueError,NotImplementedError):
            pass
    d.text((x,y),text,font=font(size),fill=colour,anchor=anchor,
           stroke_width=1 if shadow else 0,stroke_fill='#214951')

class Pocket35(Pocket34):
    BAR35=18
    NAV35=288
    def __init__(self,*args):
        super().__init__(*args)
        self.map35=None;self.raw35=[];self.physical35=[]
    def text35(self,d,x,y,s,size=12,col=None,anchor='mm',maxw=228,shadow=False):
        s=str(s).replace('\n',' ')
        def width(value,sz):
            f=font(sz)
            if len(value)<=96 and isinstance(f,ImageFont.FreeTypeFont):
                return measure36(sz,value)
            return d.textlength(value,font=f)
        while size>9 and width(s,size)>maxw:size-=1
        if width(s,size)>maxw:
            while s and width(s+'…',size)>maxw:s=s[:-1]
            s+='…'
        draw_label36(d,x,y,s,size,col or self.colors['ink'],anchor,shadow)
    def hit35(self,x,y,w,h,key):self.buttons.append((x,y,x+w,y+h,key))
    def panel35(self,im,d,x,y,w,h,key,label,active=False):
        c=self.colors
        d.rounded_rectangle((x,y,x+w-1,y+h-1),5,fill=c['selected'] if active else c['card'])
        self.text35(d,x+w//2,y+h//2,label,12,c['ink'],maxw=w-5)
        self.hit35(x,y,w,h,key)
    def status35(self,im,action=True):
        d=ImageDraw.Draw(im);im.paste(nature_gradient(240,18,nature_rgb('#416675'),nature_rgb('#172f39')),(0,0))
        d.line((0,17,239,17),fill='#86a9a3')
        count=sum(1 for a in self.alerts if a[2])
        # Notification envelope and count are real; omit unsupported battery readings.
        d.rectangle((5,5,17,13),outline='#d8f9ed')
        d.line([(5,5),(11,10),(17,5)],'#d8f9ed',1)
        self.text35(d,22,9,str(count) if count else 'PocketPi',10,'#e4f8f0','lm',62)
        up,bt=self.radio20()
        if bt:
            d.line([(155,5),(163,11),(159,15),(159,2),(163,6),(154,13)],'#bfead9',1)
        for r in (4,7,10):d.arc((177-r,12-r,177+r,12+r),225,315,fill='#d5f5e5' if up else '#74918d',width=1)
        d.ellipse((176,12,178,14),'#d5f5e5')
        if not up:d.line((170,4,184,15),'#ffbead',1)
        self.text35(d,235,9,time.strftime('%H:%M'),11,'#f2fff8','rm',48)
    def nav35(self,im,launcher=False,add=True):
        d=ImageDraw.Draw(im);im.paste(nature_gradient(240,32,nature_rgb('#375e68'),nature_rgb('#162f37')),(0,288))
        d.line((0,288,239,288),fill='#91aaa4')
        items=[('Back','Back'),('Home','Home'),('drawer' if launcher else 'Recent','Apps' if launcher else 'Recent')]
        for i,(key,label) in enumerate(items):
            x=i*80
            if i:d.line((x,293,x,314),fill='#68848a')
            self.text35(d,x+40,304,label,12,'#e7faf2')
            if add:self.hit35(x,288,80,32,key)
    def label35(self,k):return 'CP0' if k=='Zero' else self.app_label34(k)
    def app35(self,im,d,k,x,y,key,cap=True,sz=38):
        if k=='tools':
            d.rounded_rectangle((x-sz//2,y,x+sz//2-1,y+sz-1),5,fill='#406b75',outline='#9dc3bc')
            for j,q in enumerate([v for v in self.drawer_apps() if v in self.tools][:4]):
                pic=resized_tile36(q,'',15)
                im.paste(pic,(x-16+j%2*17,y+3+j//2*17),pic)
        else:
            pic=resized_tile36(k,time.strftime('%d').lstrip('0') if k=='Calendar' else '',sz)
            im.paste(pic,(x-sz//2,y),pic)
        if cap:self.text35(d,x,y+sz+7,'Tools' if k=='tools' else self.label35(k),10,'#f8fff9',maxw=76,shadow=True)
        self.hit35(x-38,y-1,76,sz+16 if cap else sz+3,key)
    def launcher35(self):
        home=self.page=='Home';visible=self.drawer_apps();self.buttons=[]
        im=nature_wallpaper(self.light).copy()
        if not home:im=Image.blend(im,Image.new('RGB',(240,320),'#153b46'),.53)
        d=ImageDraw.Draw(im)
        self.status35(im)
        if home:
            self.index%=2
            # Horizontal date/time card plus a separate live connection shortcut.
            d.rounded_rectangle((7,25,232,89),7,fill='#254f5a',outline='#a1c8bf')
            self.text35(d,14,45,time.strftime('%H:%M'),32,'#ffffff','lm',125)
            self.text35(d,225,41,time.strftime('%a'),14,'#e7faf2','rm',80)
            self.text35(d,225,61,time.strftime('%d %b'),14,'#e7faf2','rm',90)
            self.hit35(7,25,226,65,'Clock') if 'Clock' in visible else None
            d.rounded_rectangle((7,95,232,122),5,fill='#2d6669',outline='#9cc5b7')
            self.text35(d,14,109,'Wi-Fi '+('connected' if self.radio20()[0] else 'offline'),12,'white','lm',175)
            self.text35(d,221,109,'›',17,'#d2f5e6','rm')
            if 'Wi-Fi' in visible:self.hit35(7,95,226,28,'Wi-Fi')
            for i in range(4):
                slot=4*self.index+i;k=self.slots[slot]
                if k in visible:self.app35(im,d,k,60+(i%2)*120,129+(i//2)*51,('slot',slot),True,34)
            for i in range(2):
                x=111+18*i;d.ellipse((x-3,237,x+3,243),fill='white' if i==self.index else '#91aaa2')
            self.hit35(0,232,240,13,'drawer')
            d.rounded_rectangle((5,247,234,285),5,fill='#234f50',outline='#90b5af')
            for i in range(4):
                k=self.slots[8+i]
                if k in visible:
                    x=30+60*i;pic=resized_tile36(k,time.strftime('%d').lstrip('0') if k=='Calendar' else '',32)
                    im.paste(pic,(x-16,250),pic);self.hit35(i*60,247,60,39,('slot',8+i))
            if self.message20:self.text35(d,120,230,self.message20,10,'#ffeed1',shadow=True)
            self.nav35(im,True)
        else:
            d.rounded_rectangle((5,23,234,49),5,fill='#234e58',outline='#abcac4')
            if self.pick20 is not None:
                self.text35(d,12,36,'Choose replacement',12,'white','lm',185);items=visible
            elif self.group20:
                self.text35(d,12,36,'Tools folder',13,'white','lm',185);items=[v for v in visible if v in self.tools]
            else:
                self.text35(d,12,36,'Applications',13,'white','lm',124)
                self.text35(d,158,36,'Find',12,'#d7f4ec');self.hit35(133,23,50,27,'search')
                self.text35(d,207,36,'Store',12,'#d7f4ec')
                if 'App Store' in visible:self.hit35(183,23,52,27,'store-shortcut')
                items=[k for k in visible if k not in self.tools]
                if len(items)<len(visible):items.append('tools')
            pages=max(1,(len(items)+11)//12);self.drawer_page31=max(0,min(self.drawer_page31,pages-1))
            for i,k in enumerate(items[self.drawer_page31*12:self.drawer_page31*12+12]):
                self.app35(im,d,k,40+(i%3)*80,54+(i//3)*47,k,True,30)
            self.panel35(im,NatureDraw(im,self.colors),5,251,55,29,'drawerprev','‹')
            self.panel35(im,NatureDraw(im,self.colors),180,251,55,29,'drawernext','›')
            self.text35(d,120,264,f'{self.drawer_page31+1} / {pages}',12,'white',shadow=True)
            self.nav35(im,False)
        return im
    def lock35(self):
        self.buttons=[(0,230,240,320,'unlock')]
        im=nature_wallpaper(self.light).copy();d=ImageDraw.Draw(im);self.status35(im)
        d.rounded_rectangle((8,32,231,119),7,fill='#25515d',outline='#a1c9c1')
        self.text35(d,120,66,time.strftime('%H:%M'),42,'white',shadow=True)
        self.text35(d,120,103,time.strftime('%A, %d %b'),13,'#e9fff5')
        count=sum(a[2] for a in self.alerts)
        d.rounded_rectangle((15,164,224,205),6,fill='#2e6467',outline='#a1c6bc')
        self.text35(d,120,184,f'{count} notification'+('' if count==1 else 's'),14,'#ecfff9')
        if self.deadline is not None:
            sec=max(0,int(self.deadline-time.monotonic()))
            self.text35(d,120,220,f'Timer {sec//60:02}:{sec%60:02}',12,'#fff3c5',shadow=True)
        d.rounded_rectangle((16,238,223,291),9,fill='#254e53',outline='#8cbeb2')
        self.text35(d,120,251,'↑',19,'#eafff4')
        self.text35(d,120,275,'Swipe up for PIN' if self.sec else 'Swipe up to unlock',13,'white')
        return im
    def quick35(self):
        im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[]
        self.status35(im)
        self.text35(d,8,35,time.strftime('%a, %d %b'),13,anchor='lm',maxw=135)
        self.panel35(im,d,150,23,84,25,'Settings','Settings')
        wifi=self.quick_info.get('radio');bt=self.quick_info.get('bluetooth');timeout=self.prefs['timeout']
        items=[('wifi','Wi-Fi','On' if wifi=='enabled' else 'Off' if wifi=='disabled' else 'Check',wifi=='enabled','Wi-Fi'),
               ('bt','Bluetooth','On' if bt=='yes' else 'Off' if bt=='no' else 'Check',bt=='yes','SetBluetooth'),
               ('sound-mute','Audio','Muted' if self.music.muted else 'On',not self.music.muted,'SetSound'),
               ('theme35','Theme','Light' if self.light else 'Dark',not self.light,None),
               ('Lock','Lock','Now',False,None),('timeout','Timeout',str(timeout)+'s' if timeout else 'Off',bool(timeout),None)]
        for i,(key,label,sub,on,detail) in enumerate(items):
            x=5+i%3*77;y=54+i//3*46
            d.rounded_rectangle((x,y,x+73,y+41),5,fill=self.colors['selected'] if on else self.colors['card'])
            self.text35(d,x+36,y+12,label,11,self.colors['ink'],maxw=69)
            self.text35(d,x+36,y+27,sub,11,self.colors['accent'])
            if detail:
                self.text35(d,x+68,y+26,'›',13,self.colors['sub'])
                self.hit35(x,y,58,42,key);self.hit35(x+58,y,16,42,detail)
            else:self.hit35(x,y,74,42,key)
        def slider(y,label,value,key,start,end):
            self.text35(d,8,y,label,11,anchor='lm')
            self.text35(d,232,y,f'{value}%',11,self.colors['accent'],'rm')
            d.rounded_rectangle((start,y+13,end,y+18),3,self.colors['line'])
            frac=value/100
            if key=='brightness':frac=SET_BRIGHTNESS.index(value)/(len(SET_BRIGHTNESS)-1)
            px=start+round(frac*(end-start));d.rounded_rectangle((start,y+13,px,y+18),3,self.colors['accent'])
            d.ellipse((px-4,y+11,px+4,y+20),self.colors['ink'])
            self.hit35(5,y+5,230,22,key)
        slider(151,'Brightness',self.prefs['brightness'],'brightness',21,219)
        slider(181,'Volume',self.music.volume,'quick-volume',64,174)
        # A media strip or active notification preview; controls remain real actions.
        if self.music.path:
            d.rounded_rectangle((5,209,234,242),5,fill=self.colors['card'])
            self.text35(d,10,225,self.music_title(self.music.path),11,anchor='lm',maxw=110)
            self.hit35(5,209,117,34,'quick-track')
            self.panel35(im,d,125,212,32,28,'quick-prev','‹')
            self.panel35(im,d,159,212,38,28,'quick-play','Ⅱ' if self.music.proc and not self.music.paused else '▶')
            self.panel35(im,d,199,212,32,28,'quick-next','›')
        else:
            active=[r for r in self.alerts if r[2]]
            d.rounded_rectangle((5,209,234,242),5,fill=self.colors['card'])
            title,body=self.alert_types[active[0][0]] if active else ('Notifications','All caught up')
            self.text35(d,10,218,title,10,self.colors['accent'],'lm',220)
            self.text35(d,10,232,body,11,anchor='lm',maxw=220)
            self.hit35(5,209,230,34,'alerts')
        self.panel35(im,d,5,247,153,28,'alerts','Notifications')
        self.panel35(im,d,161,247,73,28,'Power','Power')
        self.text35(d,120,282,self.quick_msg or 'Swipe up to close',9,self.colors['sub'],maxw=230)
        self.nav35(im)
        return im
    def settings35(self):
        im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[];self.status35(im)
        self.text35(d,8,34,'Settings',18,anchor='lm')
        self.panel35(im,d,176,22,58,25,'SetSearch','Find')
        rows=[('SetConnections','Connections','Wi-Fi','Wi-Fi & Bluetooth'),('SetSound','Sound','Music','Volume & effects'),
              ('SetDisplay','Display','Settings','Appearance & brightness'),('SetDate','Date & time','Clock','Clock and time zone'),
              ('SetCare','Device care','Power','Power, storage, security'),('SetApps','Applications','App Store','Apps & alerts'),('SetAbout','About','Doc Reader','Device information')]
        for i,(key,title,app,sub) in enumerate(rows):
            y=50+i*33
            d.rounded_rectangle((4,y,235,y+30),4,fill=self.colors['card'])
            pic=resized_tile36(app,'',26);im.paste(pic,(9,y+2),pic)
            self.text35(d,42,y+9,title,13,anchor='lm',maxw=182)
            self.text35(d,42,y+23,sub,10,self.colors['sub'],'lm',175)
            self.text35(d,227,y+15,'›',16,self.colors['accent'])
            self.hit35(4,y,232,32,key)
        self.nav35(im);self.task_capture(im);return im
    def store35(self):
        im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[];self.status35(im)
        self.text35(d,8,33,'App Store',18,anchor='lm')
        self.panel35(im,d,179,22,55,24,'refresh32','Refresh')
        for x,w,k,label in [(5,80,'catalog','All apps'),(88,84,'installed','Installed'),(175,60,'repo32','Repo')]:
            self.panel35(im,d,x,48,w,26,k,label,k==self.store31_view)
        keys=self.store_keys34();count=len(keys);pages=max(1,(count+2)//3)
        self.store34_page=max(0,min(self.store34_page,pages-1))
        for i,k in enumerate(keys[self.store34_page*3:self.store34_page*3+3]):
            y=79+i*52;version,remote,old=self.avail32(k)
            d.rounded_rectangle((5,y,234,y+49),5,fill=self.colors['card'])
            pic=resized_tile36(self.native31.page_for(k),'',40);im.paste(pic,(10,y+4),pic)
            self.text35(d,56,y+11,self.store_name34(k),14,anchor='lm',maxw=172)
            status='Install' if not old else 'Update available' if old['version']<version else 'Installed'
            self.text35(d,56,y+28,status,11,self.colors['accent'],'lm',170)
            self.text35(d,56,y+41,('GitHub' if remote else 'Local')+' · v'+str(version),10,self.colors['sub'],'lm',170)
            self.hit35(5,y,230,50,('package',k))
        if not keys:self.text35(d,120,150,'No installed apps',15,self.colors['sub'])
        self.panel35(im,d,5,239,48,26,'storeprev','‹')
        self.panel35(im,d,187,239,48,26,'storenext','›')
        self.text35(d,120,252,f'{self.store34_page+1} / {pages}',12)
        self.text35(d,120,277,self.store31_message or self.online32.status,10,self.colors['sub'],maxw=230)
        self.nav35(im);self.task_capture(im);return im
    def calculator35(self):
        im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[];self.status35(im)
        c=self.colors
        self.text35(d,8,32,'Calculator',17,anchor='lm')
        d.rounded_rectangle((5,46,234,92),5,fill='#cfe1d3' if self.light else '#203d39',outline='#719e90')
        self.text35(d,226,60,calc_pretty(self.expression or '0'),21,c['ink'],'rm',215)
        result=self.calc_info
        if not result and not self.calcdone:
            try:result='= '+self.evaluate_calc()[1]
            except CalcError:pass
        self.text35(d,225,81,result,13,c['sub'],'rm',215)
        for i,(key,label) in enumerate([('history','History'),('units','Units'),('science','123' if self.science else 'ƒx'),('angle','DEG' if self.deg else 'RAD')]):
            self.panel35(im,d,5+i*58,97,55,24,key,label)
        # A new arrangement: numeric pad and operator column, with advanced keys in a bottom row.
        rows=[['7','8','9','/'],['4','5','6','*'],['1','2','3','-'],['sign','0','.','+'],['AC','(',')','DEL'],['%','^','inv','=']]
        if self.science:rows=[['sin','cos','tan','DEL'],['asin','acos','atan','angle'],['ln','log','sqrt','^'],['pi','e','square','inv'],['(',')','!','%'],['AC','sign','science','=']]
        labels={'DEL':'⌫','sign':'±','square':'x²','inv':'1/x','sqrt':'√','pi':'π','^':'xʸ','/':'÷','*':'×','-':'−','science':'123','angle':'DEG' if self.deg else 'RAD'}
        for i,row in enumerate(rows):
            for j,key in enumerate(row):
                x=5+j*58;y=125+i*26;label=labels.get(key,key)
                fill=c['primary'] if key=='=' else c['faint'] if j==3 or key in ('AC','DEL','%','^','inv') else c['card']
                d.rounded_rectangle((x,y,x+54,y+23),4,fill=fill)
                self.text35(d,x+27,y+12,label,15 if len(label)<4 else 11,'#ffffff' if key=='=' else c['ink'],maxw=51)
                self.hit35(x,y,55,24,key)
        self.nav35(im);self.task_capture(im);return im
    def nowplaying35(self):
        colors=palette(False,self.accent);im=backdrop(False,self.accent).copy();d=NatureDraw(im,colors);self.buttons=[];self.status35(im)
        m=self.music
        def text(x,y,s,z=12,c=None,a='mm',w=225):self.text35(d,x,y,s,z,c or colors['ink'],a,w)
        def button(x,y,w,h,key,label):
            d.rounded_rectangle((x,y,x+w-1,y+h-1),5,fill=colors['card'])
            text(x+w//2,y+h//2,label,11,colors['accent'],w=w-5);self.hit35(x,y,w,h,key)
        def bar(x,y,w,ratio,key):
            ratio=max(0,min(1,ratio));px=x+round(w*ratio)
            d.rounded_rectangle((x,y-3,x+w,y+3),3,colors['line'])
            if px>x:d.rounded_rectangle((x,y-3,px,y+3),3,colors['accent'])
            d.ellipse((px-4,y-5,px+4,y+5),colors['ink'])
            self.hit35(x-6,y-9,w+12,19,key)
        def clock(n):return f'{int(n)//60}:{int(n)%60:02d}'
        text(8,32,'Now playing',17,a='lm',w=158)
        button(178,22,56,25,'tracks','Tracks')
        p=self.music_items[self.music_index] if self.music_items else None
        if p and self.music_tagpath!=p and not m.proc and m.path!=p:
            self.music_tags,self.music_art=local_music_info(p);self.music_tagpath=p
        art=self.music_art if self.music_tagpath==p and self.music_art is not None else resized_tile36('Music','',70)
        art=ImageOps.contain(art,(70,70),Image.Resampling.LANCZOS)
        d.rounded_rectangle((5,51,234,128),7,fill=colors['card'])
        im.paste(art,(10+(70-art.width)//2,54+(70-art.height)//2),art if art.mode=='RGBA' else None)
        text(88,68,self.music_title(p),13,a='lm',w=140)
        tags=' · '.join(self.music_tags.get(k,'') for k in ('artist','album') if self.music_tags.get(k)) if self.music_tagpath==p else ''
        text(88,86,tags or 'PocketPi I2S',10,colors['sub'],'lm',138)
        text(88,104,self.music_msg or m.error or ('Paused' if m.paused else 'Playing' if m.proc else 'Ready'),10,colors['accent'],'lm',138)
        if p:
            button(5,133,111,25,('favorite',self.music_index),'★ Favourite' if self.music_key(p) in self.music_state['fav'] else '+ Favourite')
            button(121,133,113,25,'add','Add to list')
        bar(15,177,210,m.position/m.duration if m.duration else 0,'seek')
        text(15,190,clock(m.position),10,colors['sub'],'lm',50);text(225,190,clock(m.duration),10,colors['sub'],'rm',50)
        for x,w,key,label in [(5,47,'prev','‹ Prev'),(56,71,'pause','Pause' if m.proc and not m.paused else 'Play'),(131,48,'next','Next ›'),(183,51,'stop','Stop')]:button(x,201,w,32,key,label)
        button(5,237,111,24,'shuffle','Shuffle '+('on' if self.music_shuffle else 'off'))
        button(121,237,113,24,'repeat','Repeat '+('off','all','one')[self.music_repeat])
        text(8,274,'Mute' if m.muted else f'{m.volume}%',11,colors['sub'],'lm',43);bar(55,274,162,m.volume/100,'volume')
        self.nav35(im);self.task_capture(im);return im
    def frame35(self,raw):
        # Transform native content and corresponding hit regions together. The new
        # chrome has a dedicated status strip and a smaller, labeled navigation bar.
        old=list(self.buttons)
        nav=all(any(t>=278 and k==n for l,t,r,b,k in old) for n in ('Back','Home','Recent'))
        end=278 if nav else 320;bottom=288 if nav else 320
        im=Image.new('RGB',(240,320),self.colors['bg'])
        im.paste(raw.crop((0,0,240,end)).resize((240,bottom-18),Image.Resampling.BILINEAR),(0,18))
        self.status35(im)
        if nav:self.nav35(im,False,False)
        def f(y):
            if nav and y>=278:return 288+round((y-278)*32/42)
            return 18+round(y*(bottom-18)/end)
        self.raw35=old;self.map35=(end,bottom)
        self.buttons=[(l,f(t),r,f(b),k) for l,t,r,b,k in old]
        return im
    def protected35(self):
        return bool(self.pinmode or self.alarm or self.cal_notice or self.screen_blank or self.page in ('Zero','WifiInput','BtDevice','SetConfirm','Confirm','FileCopy') or self.page=='Video' and (self.video_view!='List' or self.video_full))
    def draw(self):
        self.map35=None;self.raw35=[]
        self.tick();self.guard()
        if self.locked_view():return self.lock35()
        if self.protected35():return super().draw()
        if self.page in ('Home','Apps') and self.find20 is None and self.edit20 is None:return self.launcher35()
        if self.page=='Quick' and not self.alert_mode and not self.quick_confirm:return self.quick35()
        if self.page=='Settings':return self.settings35()
        if self.page=='SetConnections' and hasattr(self,'connections41'):return self.connections41()
        if self.page=='SetBluetooth' and hasattr(self,'bt_draw42'):return self.bt_draw42()
        if self.page=='BtShare41' and hasattr(self,'share_draw41'):return self.share_draw41()
        if self.page=='WifiShare43' and hasattr(self,'wifi_draw43'):return self.wifi_draw43()
        if self.page=='SetSearch' and hasattr(self,'search_native40'):return self.search_native40()
        if self.page=='Calculator':return self.calculator35()
        if self.page=='Music' and self.music_view=='Playing':return self.nowplaying35()
        if self.page=='App Store' and not (self.online32.job or self.repo32_edit or self.preview32 is not None or self.store31_app):return self.store35()
        raw=super().draw()
        if self.protected35() or self.locked_view():return raw
        return self.frame35(raw)
    def gesture(self,a,b):
        if self.locked_view() or self.protected35():return super().gesture(a,b)
        dx,dy=b[0]-a[0],b[1]-a[1];tap=max(abs(dx),abs(dy))<23
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        # Pull down on any safe native screen, with the usual unsaved-note check.
        if self.page!='Quick' and a[1]<18 and (tap or dy>40 and dy>abs(dx)):
            if self.page in self.note_pages and not self.note_flush():return
            if self.page in self.wifi_pages:self.wifi_password='';self.wifi_reveal=False;self.wifi_confirm=None
            self.close20();self.quick_open(self.page);return
        if self.page=='Quick' and not self.alert_mode and not self.quick_confirm and tap and k=='theme35':
            self.change_style(('theme',not self.light));return
        if self.map35 is not None:
            end,bottom=self.map35;physical=list(self.buttons)
            def inverse(pt):
                x,y=pt
                if end==278 and y>=288:return (x,min(319,278+int((y-288)*42/32)))
                return (x,max(0,min(end-1,int((y-18)*end/(bottom-18)))))
            self.buttons=self.raw35
            try:return super().gesture(inverse(a),inverse(b))
            finally:self.buttons=physical
        return super().gesture(a,b)


# User-configurable home widgets and local, explicit screenshot capture.
WIDGETS36=('Clock','Calendar','Music','Wi-Fi','System','None')
WIDGET_DEFAULT36=(('Clock','Wi-Fi'),('Clock','Wi-Fi'))
class Pocket36(Pocket35):
    alert_types=dict(Pocket35.alert_types,screenshot=('Gallery','Screenshot saved'))
    def __init__(self,*args):
        super().__init__(*args)
        self.widget_file36=self.home/'.pocket-widgets.json'
        self.widgets36=[list(v) for v in WIDGET_DEFAULT36]
        self.widget_load_ok36=True;self.widget_msg36=''
        self.widget_page36=0;self.widget_slot36=0
        self.widget_stats36=None;self.widget_due36=0.
        self.snapshot36=None;self.last36=None;self.toast36='';self.toast_until36=0.
        self.screenshot_dir36=self.home/'Pictures'/'Screenshots'
        try:
            if self.widget_file36.is_symlink():raise ValueError('Unsafe widget settings')
            with self.widget_file36.open('rb') as f:data=json.loads(f.read(4097))
            rows=data.get('pages') if isinstance(data,dict) and data.get('format')==1 else None
            if not isinstance(rows,list) or len(rows)!=2 or any(not isinstance(row,list) or len(row)!=2 or any(not isinstance(v,str) or v not in WIDGETS36 for v in row) for row in rows):raise ValueError('Invalid widget settings')
            self.widgets36=rows
        except FileNotFoundError:pass
        except (OSError,ValueError,TypeError,RecursionError):
            self.widget_load_ok36=False;self.widget_msg36='Widget settings unreadable'
        try:self.prepare_screenshots36()
        except (OSError,ValueError):pass
    def prepare_screenshots36(self):
        pictures=self.home/'Pictures';dest=self.screenshot_dir36
        for p in (pictures,dest):
            if p.is_symlink() or p.resolve()!=p.absolute():raise ValueError('Unsafe Pictures folder')
            p.mkdir(mode=0o700,exist_ok=True)
            if not p.is_dir():raise ValueError('Pictures unavailable')
        return dest
    def widget_save36(self,rows):
        if not self.widget_load_ok36:self.widget_msg36='Widget settings not overwritten';return False
        try:
            atomic31(self.widget_file36,{'format':1,'pages':rows})
            self.widgets36=rows;self.widget_msg36='Saved';return True
        except (OSError,ValueError):
            self.widget_msg36='Could not save widgets';return False
    def widgets_open36(self,slot=0):
        self.widget_page36=self.index%2;self.widget_slot36=slot;self.widget_msg36=''
        self.page='Widgets36';self.close20()
    def widget_data36(self,kind):
        if kind=='Clock':return time.strftime('%H:%M'),time.strftime('%a, %d %b')
        if kind=='Calendar':
            n=sum(1 for e in self.events if e['date']==date.today().isoformat())
            return date.today().strftime('%d %b'),f'{n} event'+('' if n==1 else 's')+' today'
        if kind=='Music':
            m=self.music
            return self.music_title(m.path) if m.path else 'No track selected',('Paused' if m.paused else 'Playing' if m.proc else 'Ready') if m.path else 'Open music player'
        if kind=='Wi-Fi':
            return 'Wi-Fi '+('connected' if self.radio20()[0] else 'offline'),'Network settings'
        if kind=='System':
            now=time.monotonic()
            if self.widget_stats36 is None or now>=self.widget_due36:
                self.widget_stats36=settings_stats();self.widget_due36=now+15
            avail,total,temp,up,storage=self.widget_stats36
            a=f'{avail} MiB free RAM' if avail is not None else 'RAM unavailable'
            b=f'CPU {temp:.0f}°C' if temp is not None and math.isfinite(temp) else (f'{storage.free/1024**3:.1f} GiB free storage' if storage else 'Sensor unavailable')
            return a,b
        return '', ''
    def widget_draw36(self,im,d,kind,slot):
        y,h=(25,65) if slot==0 else (95,28)
        if kind=='None':return
        d.rounded_rectangle((7,y,232,y+h-1),6 if slot==0 else 5,fill='#254f5a' if slot==0 else '#2d6669',outline='#a1c8bf')
        main,sub=self.widget_data36(kind)
        if slot==0:
            if kind=='Clock':
                self.text35(d,14,y+25,main,31,'#ffffff','lm',129)
                self.text35(d,224,y+21,time.strftime('%a'),13,'#e7faf2','rm',84)
                self.text35(d,224,y+45,time.strftime('%d %b'),14,'#e7faf2','rm',84)
            else:
                pic=resized_tile36({'Calendar':'Calendar','Music':'Music','Wi-Fi':'Wi-Fi','System':'Settings'}[kind],'',34)
                im.paste(pic,(15,y+15),pic)
                self.text35(d,57,y+20,main,17,'white','lm',168)
                self.text35(d,57,y+43,sub,11,'#d8f5e9','lm',166)
        else:
            self.text35(d,14,y+14,main+(' · '+sub if kind in ('Clock','Calendar','System') else ''),11,'white','lm',205)
            self.text35(d,221,y+14,'›',14,'#d2f5e6','rm')
        self.hit35(7,y,226,h,('widget36-open',slot,kind))
    def launcher35(self):
        im=super().launcher35()
        if self.page!='Home':return im
        page=self.index%2
        # Replace the two fixed cards with configurable slots, retaining all app hit targets.
        im.paste(nature_wallpaper(self.light).crop((0,20,240,125)),(0,20))
        self.buttons=[b for b in self.buttons if not (20<=b[1]<125 or b[1]==232 and b[-1]=='drawer')]
        d=ImageDraw.Draw(im)
        for slot,kind in enumerate(self.widgets36[page]):self.widget_draw36(im,d,kind,slot)
        d.rounded_rectangle((5,232,72,245),3,fill='#254d54',outline='#a1c8bf')
        self.text35(d,38,238,'Widgets',9,'white')
        self.hit35(4,231,69,16,'widgets36')
        self.hit35(77,232,163,14,'drawer')
        return im
    def manager36(self):
        im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[]
        self.status35(im);self.text35(d,8,34,'Home widgets',18,anchor='lm')
        for i,label in enumerate(('Home 1','Home 2')):self.panel35(im,d,5+i*116,48,114,29,('widget36-page',i),label,self.widget_page36==i)
        rows=self.widgets36[self.widget_page36]
        for i,label in enumerate(('Large','Small')):
            self.panel35(im,d,5+i*116,81,114,30,('widget36-slot',i),label+' · '+rows[i],self.widget_slot36==i)
        self.text35(d,8,122,'Choose widget',11,self.colors['sub'],'lm')
        for i,kind in enumerate(WIDGETS36):
            x=5+i%2*116;y=134+i//2*36
            active=rows[self.widget_slot36]==kind
            d.rounded_rectangle((x,y,x+113,y+32),5,fill=self.colors['selected'] if active else self.colors['card'])
            if kind!='None':
                pic=resized_tile36('Settings' if kind=='System' else kind,'',23);im.paste(pic,(x+5,y+5),pic)
            else:self.text35(d,x+16,y+16,'—',17,self.colors['sub'])
            self.text35(d,x+34,y+16,kind,12,self.colors['ink'],'lm',65)
            if active:self.text35(d,x+103,y+16,'✓',13,self.colors['accent'])
            self.hit35(x,y,114,33,('widget36-choose',kind))
        self.panel35(im,d,5,245,110,28,'widget36-reset','Reset page')
        self.panel35(im,d,121,245,114,28,'widget36-done','Done')
        self.text35(d,120,281,self.widget_msg36 or 'Changes save automatically',10,self.colors['sub'],maxw=228)
        self.nav35(im);return im
    def widget_action36(self,kind):
        if kind=='None':return
        if kind=='System':
            self.openapp('Settings')
            if self.page=='Settings':self.page='SetSystem';self.system_monitor=SystemMonitor();self.system_tab=0
        elif kind in self.drawer_apps():
            self.openapp(kind)
            if kind=='Music' and self.page=='Music' and self.music.path:self.music_view='Playing'
    def capture_allowed36(self):
        # Never retain lock/PIN, pairing, credentials, confirmed-action or guest screens.
        return not (self.locked_view() or self.pinmode or self.alarm or self.cal_notice or self.screen_blank or self.protected35() or self.page in ('Lock','Quick','Power','Security','App locks','WifiHidden','WifiConfirm'))
    def task_safe_page(self,p):
        if p=='Widgets36':return p
        return super().task_safe_page(p)
    def quick_open(self,p=None):
        if p is not None and p!='Quick':
            last=getattr(self,'last36',None)
            self.snapshot36=last[1].copy() if last is not None and last[0]==p and last[2] else None
        return super().quick_open(p)
    def quick_close(self):
        self.snapshot36=None
        return super().quick_close()
    def quick35(self):
        im=super().quick35();d=NatureDraw(im,self.colors)
        # Replace the bottom row, leaving all wireless, media and theme controls intact.
        self.buttons=[b for b in self.buttons if not (b[1]==247 and b[-1] in ('alerts','Power'))]
        im.paste(backdrop(self.light,self.accent).crop((0,246,240,276)),(0,246))
        self.panel35(im,d,5,247,61,28,'alerts','Alerts')
        self.panel35(im,d,70,247,103,28,'screenshot36','Screenshot')
        self.panel35(im,d,177,247,58,28,'Power','Power')
        return im
    def screenshot36(self):
        if self.page!='Quick' or self.snapshot36 is None or self.locked_view() or self.pinmode or self.alert_mode or self.quick_confirm:
            self.quick_msg='Screenshot unavailable on this screen';return False
        return self.save_screenshot36(self.snapshot36,True)
    def save_screenshot36(self,image,close_panel=False):
        fd=None;temp=None;created=False
        try:
            dest=self.prepare_screenshots36()
            fd=os.open(dest,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            if shutil.disk_usage(dest).free<1024*1024:raise OSError('Storage full')
            tail=uuid4().hex[:8];temp='.capture-'+tail
            name='Screenshot-'+time.strftime('%Y%m%d-%H%M%S')+'-'+tail+'.png'
            opened=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd)
            created=True
            with os.fdopen(opened,'wb') as f:
                image.save(f,format='PNG',compress_level=1);f.flush();os.fsync(f.fileno())
            os.link(temp,name,src_dir_fd=fd,dst_dir_fd=fd,follow_symlinks=False)
            if close_panel:self.quick_close()
            self.toast36='Screenshot saved';self.toast_until36=time.monotonic()+2.6
            try:self.post_alert('screenshot')
            except OSError:pass
            return True
        except (OSError,ValueError):
            if close_panel:self.quick_msg='Could not save screenshot'
            else:self.toast36='Save failed';self.toast_until36=time.monotonic()+2.6
            return False
        finally:
            if fd is not None:
                if created:
                    try:os.unlink(temp,dir_fd=fd)
                    except OSError:pass
                os.close(fd)
    def draw(self):
        if self.page=='Widgets36' and not self.protected35() and not self.locked_view():
            self.map35=None;self.raw35=[];self.tick();self.guard()
            im=self.manager36() if self.page=='Widgets36' and not self.protected35() and not self.locked_view() else super().draw()
        else:im=super().draw()
        # Cache only the foreground screen, not an older task thumbnail.
        if self.page!='Quick':
            safe=self.capture_allowed36()
            self.last36=(self.page,im,safe) if safe else None
            if not safe:self.snapshot36=None
        if self.toast36 and time.monotonic()<self.toast_until36 and not self.locked_view() and not self.protected35():
            im=im.copy();d=ImageDraw.Draw(im)
            d.rounded_rectangle((40,257,199,282),5,fill='#173b43',outline='#a5c9be')
            self.text35(d,120,269,self.toast36,11,'white',maxw=150)
        elif time.monotonic()>=self.toast_until36:self.toast36=''
        return im
    def gesture(self,a,b):
        if self.locked_view() or self.protected35():return super().gesture(a,b)
        dx,dy=b[0]-a[0],b[1]-a[1];tap=max(abs(dx),abs(dy))<23
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if self.page=='Quick' and not (self.alert_mode or self.quick_confirm) and tap and k=='screenshot36':
            self.screenshot36();return
        if self.page=='Home' and tap:
            if k=='widgets36':self.widgets_open36();return
            if isinstance(k,tuple) and k[0]=='widget36-open':
                started=getattr(self,'touch_begin',None)
                if started is not None and time.monotonic()-started>=.6:self.widgets_open36(k[1])
                else:self.widget_action36(k[2])
                return
        if self.page=='Widgets36':
            if a[1]<18:return super().gesture(a,b)
            if not tap:return
            if k in ('Back','Home','widget36-done'):
                self.index=self.widget_page36;self.page='Home';return
            if k=='Recent':self.openapp('Recent');return
            if k=='widget36-reset':
                rows=[v.copy() for v in self.widgets36];rows[self.widget_page36]=list(WIDGET_DEFAULT36[self.widget_page36]);self.widget_save36(rows);return
            if isinstance(k,tuple):
                action,value=k
                if action=='widget36-page':self.widget_page36=value;self.widget_msg36=''
                elif action=='widget36-slot':self.widget_slot36=value;self.widget_msg36=''
                elif action=='widget36-choose' and value in WIDGETS36:
                    rows=[v.copy() for v in self.widgets36];rows[self.widget_page36][self.widget_slot36]=value;self.widget_save36(rows)
            return
        return super().gesture(a,b)


# Status-bar camera: captures the visible page, including Quick Panel.
class Pocket37(Pocket36):
    def __init__(self,*args):
        super().__init__(*args)
        self.status_capture37=None;self.status_visible37=False
    def google_login37(self):
        try:return self.page=='Browser' and urlsplit(self.chromium29.url).hostname=='accounts.google.com'
        except (ValueError,AttributeError):return False
    def status_allowed37(self):
        if self.google_login37() or self.protected35() or self.locked_view():return False
        # The normal Quick Panel and notification list may be captured, but not
        # when a sensitive confirmation or lock screen is present.
        if self.page=='Quick':return not (self.quick_confirm or self.pinmode or self.screen_blank)
        return self.capture_allowed36() and not (self.page=='Browser' and (self.web29_keys or self.web29_edit))
    def capture_allowed36(self):
        return super().capture_allowed36() and not self.google_login37() and not (self.page=='Browser' and (self.web29_keys or self.web29_edit))
    def status35(self,im,action=True):
        super().status35(im,action)
        if not self.status_allowed37():return
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((99,2,141,15),3,fill='#294a55',outline='#88aaa2')
        d.rectangle((112,5,128,13),outline='#e6fff4')
        d.rectangle((116,3,121,5),fill='#e6fff4')
        d.ellipse((117,6,123,12),outline='#e6fff4')
        self.status_visible37=True
    def draw(self):
        self.status_visible37=False
        im=super().draw()
        # Show guidance on Google sign-in only, without modifying web contents,
        # credentials, browser identity or the security checks.
        if self.google_login37() and not (self.web29_edit or self.web29_keys or self.web30_panel or self.locked_view() or self.protected35()):
            im=im.copy();d=ImageDraw.Draw(im)
            d.rectangle((0,261,239,287),fill=self.colors['card'])
            self.text35(d,120,268,'Google may block embedded browsers',10,self.colors['ink'],maxw=232)
            self.text35(d,120,280,'Use a regular supported browser',10,self.colors['sub'],maxw=232)
        self.status_capture37=(self.page,im.copy()) if self.status_visible37 and self.status_allowed37() else None
        return im
    def gesture(self,a,b):
        # A tap on the camera takes a screenshot in place. A downward swipe
        # still opens the quick panel, even if the swipe starts over the camera.
        dx,dy=b[0]-a[0],b[1]-a[1]
        if 92<=a[0]<148 and 0<=a[1]<18 and max(abs(dx),abs(dy))<20 and self.status_visible37 and self.status_allowed37():
            capture=self.status_capture37
            if capture is not None and capture[0]==self.page:
                self.save_screenshot36(capture[1])
            return
        return super().gesture(a,b)

# A separate, ordinary graphical Chrome session. No browser automation API,
# modified user-agent, disabled sandbox or sign-in workaround is used.
CHROME_W38=480
CHROME_H38=540
CHROME_INPUT38=r"""
import os,sys,json,select,time
from Xlib import X,XK,display
from Xlib.ext import xtest
d=display.Display()
root=d.screen().root
w,h=root.get_geometry().width,root.get_geometry().height
if (w,h)!=(480,540) or d.screen().root_depth!=24:raise RuntimeError('Unexpected display format')
if not d.has_extension('XTEST'):raise RuntimeError('XTEST unavailable')
if sys.byteorder!='little':raise RuntimeError('Unsupported display byte order')
def key(name):
    sym=ord(name) if len(name)==1 else XK.string_to_keysym(name)
    if not sym:return None
    for code,index in d.keysym_to_keycodes(sym):
        if index in (0,1):return code,index
    return None
def press(name,mod=None):
    k=key(name)
    if not k:return
    code,shift=k;mods=[]
    requested=('Control_L','Shift_L') if mod=='ControlShift' else (mod,) if mod else ()
    for m in dict.fromkeys(requested+(('Shift_L',) if shift else ())):
        info=key(m)
        if info:mods.append(info[0])
    for n in mods:xtest.fake_input(d,X.KeyPress,n)
    xtest.fake_input(d,X.KeyPress,code);xtest.fake_input(d,X.KeyRelease,code)
    for n in reversed(mods):xtest.fake_input(d,X.KeyRelease,n)
def event(e):
    if not isinstance(e,list) or not e:return
    kind=e[0]
    if kind in ('tap','scroll','context') and len(e)>=3:
        x=max(0,min(w-1,int(e[1])));y=max(0,min(h-1,int(e[2])))
        xtest.fake_input(d,X.MotionNotify,x=x,y=y)
        if kind=='scroll':
            n=max(-10,min(10,int(e[3])))
            for _ in range(abs(n)):
                b=5 if n>0 else 4
                xtest.fake_input(d,X.ButtonPress,b);xtest.fake_input(d,X.ButtonRelease,b)
        else:
            b=3 if kind=='context' else 1
            xtest.fake_input(d,X.ButtonPress,b);xtest.fake_input(d,X.ButtonRelease,b)
    elif kind=='key' and len(e)==2:press(e[1])
    elif kind=='shortcut' and len(e)==3 and e[1] in ('Control_L','Alt_L','ControlShift'):press(e[2],e[1])
    elif kind=='clear-clipboard' and len(e)==1:
        # Revoke both private X session selections without retrieving any data.
        win=root.create_window(-1,-1,1,1,0,0,X.InputOnly,X.CopyFromParent)
        for selection in ('CLIPBOARD','PRIMARY'):
            win.set_selection_owner(d.intern_atom(selection),X.CurrentTime)
        d.sync()
        win.destroy()
    d.sync()
buf=b'';due=0
while True:
    if select.select([0],[],[],max(0,min(.1,due-time.monotonic())))[0]:
        data=os.read(0,4096)
        if not data:break
        buf+=data
        if len(buf)>8192:raise RuntimeError('Input buffer overflow')
        while b'\n' in buf:
            raw,buf=buf.split(b'\n',1);event(json.loads(raw))
        due=0
    if time.monotonic()>=due:
        image=root.get_image(0,0,w,h,X.ZPixmap,0xffffffff)
        if image is None or len(image.data)!=w*h*4:raise RuntimeError('Unsupported X image format')
        sys.stdout.buffer.write(image.data);sys.stdout.buffer.flush()
        due=time.monotonic()+.30
"""
def chrome_deps38():
    exe=shutil.which('google-chrome-stable') or shutil.which('google-chrome')
    missing=[]
    if not exe:missing.append('Google Chrome ARM64')
    for tool in ('Xvfb','matchbox-window-manager'):
        if not shutil.which(tool):missing.append(tool)
    try:
        import importlib.util
        if importlib.util.find_spec('Xlib') is None:missing.append('python3-xlib')
    except (ImportError,ValueError):missing.append('python3-xlib')
    return exe,missing

def xauthority38(path,number):
    # Xauthority record: local hostname plus a narrowly scoped wildcard for
    # this display number. Keep the 128-bit cookie in a private runtime file.
    cookie=os.urandom(16)
    def rec(family,host):
        fields=(host,str(number).encode(),b'MIT-MAGIC-COOKIE-1',cookie)
        return struct.pack('!H',family)+b''.join(struct.pack('!H',len(v))+v for v in fields)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(rec(256,socket.gethostname().encode())+rec(65535,b''))

def chrome_kill38(proc,grace=1):
    if proc is None:return
    # Give the browser's main process time to flush cookies and profile state.
    if proc.poll() is None:
        try:proc.terminate();proc.wait(timeout=grace)
        except (OSError,sp.TimeoutExpired):pass
    # The newly created process group contains only processes of this session.
    try:os.killpg(proc.pid,signal.SIGTERM)
    except ProcessLookupError:pass
    try:proc.wait(timeout=.5)
    except sp.TimeoutExpired:pass
    try:os.killpg(proc.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    try:proc.wait(timeout=.5)
    except sp.TimeoutExpired:pass

class Chrome38:
    def __init__(self,home):
        self.home=Path(home);self.profile=self.home/'.pocket-chrome38'
        self.worker=None;self.stop_event=None;self.commands=None
        self.frame=None;self.ready=False;self.message='';self.revision=0
    @property
    def running(self):return self.worker is not None and self.worker.is_alive()
    def start(self,legacy=None):
        if self.running:return
        exe,missing=chrome_deps38()
        if missing:self.message='Missing: '+', '.join(missing);self.revision+=1;return
        if os.geteuid()==0:self.message='Chrome must run as normal user';self.revision+=1;return
        mem=browser_memory29()
        if mem is not None and mem<240000:self.message='Not enough available RAM (need about 240 MiB to start)';self.revision+=1;return
        self.frame=None;self.ready=False;self.message='Starting graphical Chrome…';self.revision+=1
        self.stop_event=threading.Event();self.commands=queue.Queue(maxsize=32)
        self.worker=threading.Thread(target=self._run,args=(exe,self.stop_event,self.commands,legacy),daemon=True);self.worker.start()
    def send(self,*event):
        if not self.ready or not self.running or self.stop_event.is_set():return False
        try:self.commands.put_nowait(event);return True
        except queue.Full:return False
    def stop(self):
        if self.stop_event:self.stop_event.set()
        self.ready=False;self.frame=None
    def close(self):
        self.stop()
        if self.worker:self.worker.join(9)
    def _run(self,exe,stop,commands,legacy):
        server=wm=browser=client=None;lock=None
        try:
            # Never run the two browser engines concurrently on the 1 GB board.
            if legacy is not None:
                legacy.stop()
                end=time.monotonic()+6
                while legacy.running and not stop.wait(.1) and time.monotonic()<end:pass
                if legacy.running:raise RuntimeError('Previous browser is still closing')
            if stop.is_set():return
            if self.profile.is_symlink() or self.profile.resolve()!=self.profile.absolute():raise RuntimeError('Unsafe Chrome profile')
            self.profile.mkdir(mode=0o700,exist_ok=True);self.profile.chmod(0o700)
            lock=os.open(self.profile/'.pocket-session-lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with tempfile.TemporaryDirectory(prefix='pocket-chrome-') as tmp:
                auth=Path(tmp)/'authority';log=Path(tmp)/'errors'
                number=next((n for n in range(80,180) if not Path(f'/tmp/.X{n}-lock').exists() and not Path(f'/tmp/.X11-unix/X{n}').exists()),None)
                if number is None:raise RuntimeError('No private display available')
                xauthority38(auth,number)
                env=dict(os.environ,DISPLAY=f':{number}',XAUTHORITY=str(auth))
                env.pop('WAYLAND_DISPLAY',None);env.pop('CHROME_REMOTE_DESKTOP_SESSION',None)
                # No public X11 connection and no DevTools or remote-debugging port.
                with log.open('wb') as err:
                    def launch(argv,**kw):return sp.Popen(argv,env=env,stdout=sp.DEVNULL,stderr=err,stdin=sp.DEVNULL,start_new_session=True,**kw)
                    try:
                        server=launch([shutil.which('Xvfb'),f':{number}','-screen','0',f'{CHROME_W38}x{CHROME_H38}x24','-nolisten','tcp','-auth',str(auth),'-noreset'])
                        sock=Path(f'/tmp/.X11-unix/X{number}')
                        end=time.monotonic()+8
                        while not sock.exists():
                            if stop.wait(.08):return
                            if server.poll() is not None or time.monotonic()>end:raise RuntimeError('Private display failed to start')
                        wm=launch([shutil.which('matchbox-window-manager'),'-use_titlebar','no'])
                        if stop.wait(.3):return
                        args=[exe,'--ozone-platform=x11','--start-maximized','--window-size=480,540','--force-device-scale-factor=1.25',
                              '--no-first-run','--no-default-browser-check','--disable-background-mode','--user-data-dir='+str(self.profile),'about:blank']
                        # Use normal ALSA routing; the Chrome sandbox stays enabled.
                        try:
                            if 'PocketPiI2S' in Path('/proc/asound/cards').read_text():args.insert(-1,'--alsa-output-device=plughw:CARD=PocketPiI2S,DEV=0')
                        except OSError:pass
                        browser=launch(args)
                        client=sp.Popen([sys.executable,'-I','-u','-c',CHROME_INPUT38],env=env,stdin=sp.PIPE,stdout=sp.PIPE,stderr=err,start_new_session=True,bufsize=0)
                        os.set_blocking(client.stdout.fileno(),False)
                        frame_size=CHROME_W38*CHROME_H38*4;buf=bytearray();due=time.monotonic()+20
                        next_mem=0.;low=0;started=time.monotonic();last=None
                        while not stop.is_set():
                            for label,proc in (('X display',server),('Window manager',wm),('Google Chrome',browser),('Input/display bridge',client)):
                                code=proc.poll()
                                if code is not None:raise RuntimeError(f'{label} exited ({code}). Check packages and RAM.')
                            now=time.monotonic()
                            if now>=next_mem:
                                mem=browser_memory29();low=low+1 if mem is not None and mem<85000 else 0;next_mem=now+2
                                if low>=3:raise RuntimeError('Closed Chrome to protect available memory')
                            for _ in range(8):
                                try:event=commands.get_nowait()
                                except queue.Empty:break
                                client.stdin.write(json.dumps(event,separators=(',',':')).encode()+b'\n')
                            if select.select([client.stdout],[],[],.08)[0]:
                                data=os.read(client.stdout.fileno(),min(262144,frame_size-len(buf)))
                                if not data:raise RuntimeError('Display connection ended')
                                buf.extend(data)
                                if len(buf)==frame_size:
                                    raw=bytes(buf);buf.clear();due=time.monotonic()+10
                                    if raw!=last:
                                        last=raw;self.frame=Image.frombytes('RGB',(CHROME_W38,CHROME_H38),raw,'raw','BGRX').resize((240,CHROME_H38//2),Image.Resampling.BILINEAR);self.revision+=1
                                    if not self.ready and time.monotonic()-started>1:
                                        self.ready=True;self.message='';self.revision+=1
                            if time.monotonic()>due:raise RuntimeError('Graphical display stopped responding')
                    finally:
                        # Close browser first, while its private display still exists.
                        chrome_kill38(browser,4);chrome_kill38(client);chrome_kill38(wm);chrome_kill38(server)
        except (OSError,RuntimeError,ValueError,sp.SubprocessError) as exc:
            if not stop.is_set():self.message=str(exc)[:160] or 'Chrome unavailable'
        finally:
            if lock is not None:os.close(lock)
            self.ready=False;self.frame=None;self.revision+=1
            if stop.is_set():self.message=''

class Pocket38(Pocket37):
    def __init__(self,*args):
        super().__init__(*args);self.chrome38=Chrome38(self.home);self.chrome_seen38=-1
        self.chrome_keys38=False;self.chrome_shift38=False;self.chrome_symbols38=0;self.chrome_menu38=False
    def openapp(self,k):
        super().openapp(k)
        if k=='Browser' and self.page=='Browser' and not self.pinmode:
            self.page='Chrome38';self.chrome_keys38=False;self.chrome_menu38=False
    def task_app(self,p):
        return 'Browser' if p=='Chrome38' else super().task_app(p)
    def task_dismiss(self,app):
        if app=='Browser' and hasattr(self,'chrome38'):self.chrome38.stop()
        return super().task_dismiss(app)
    def capture_allowed36(self):
        return self.page!='Chrome38' and super().capture_allowed36()
    def status_allowed37(self):
        return self.page!='Chrome38' and super().status_allowed37()
    def may_animate(self):
        return False if self.page=='Chrome38' else super().may_animate()
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'chrome38'):return changed
        w=self.chrome38
        visible=self.page=='Chrome38' or self.page=='Quick' and self.quick_return=='Chrome38'
        if not visible or self.pinmode or self.alarm or self.cal_notice or self.screen_blank or self.locked_view():
            if w.running and w.stop_event and not w.stop_event.is_set():w.stop()
            self.chrome_keys38=self.chrome_menu38=False
        if w.revision!=self.chrome_seen38:self.chrome_seen38=w.revision;return True
        return changed
    def chrome_draw38(self):
        w=self.chrome38;im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[]
        self.status35(im)
        if not w.ready:
            self.text35(d,120,43,'PocketPi Internet',20,maxw=232)
            self.text35(d,120,73,'Google Chrome · graphical',12,self.colors['sub'],maxw=232)
            for i,line in enumerate(textwrap.wrap(w.message or 'Open Chrome to browse and sign in.',width=31)[:5]):
                self.text35(d,120,99+i*17,line,12,maxw=225)
            if not w.running:self.panel35(im,d,8,190,224,35,'chrome38-start','Open Google Chrome')
            else:self.panel35(im,d,8,190,224,35,'chrome38-stop','Cancel startup')
            self.panel35(im,d,8,235,224,35,'chrome38-legacy','Existing browser')
        elif self.chrome_menu38:
            self.text35(d,120,36,'Browser controls',18)
            actions=[('chrome38-address','Address bar'),('chrome38-new','New tab'),('chrome38-close-tab','Close tab'),('chrome38-zoom-in','Zoom in'),('chrome38-zoom-out','Zoom out'),('chrome38-zoom-reset','Reset zoom'),('chrome38-legacy','Existing browser'),('chrome38-hide','Back to Chrome')]
            for i,(k,label) in enumerate(actions):self.panel35(im,d,5+i%2*116,55+i//2*53,114,47,k,label)
        elif self.chrome_keys38:
            if w.frame is not None:im.paste(w.frame.crop((0,0,240,108)),(0,18))
            self.panel35(im,d,3,128,75,28,'chrome38-hide','Hide keys')
            self.panel35(im,d,82,128,76,28,'chrome38-address','Address')
            self.panel35(im,d,162,128,75,28,'chrome38-tab','Tab')
            rows=(('qwertyuiop','asdfghjkl','zxcvbnm'),('1234567890','-/:;()$&@','.,?!\'"+=_'),('~`!@#$%^&*','[]{}<>|\\','-+_=:;/?'))[self.chrome_symbols38]
            keyboard3(self,im,158,rows,self.chrome_shift38 and not self.chrome_symbols38,
                [(39,'chrome38-symbols','ABC' if self.chrome_symbols38 else '123'),(34,'chrome38-shift','↑'),(80,('char',' '),'Space'),(40,'chrome38-delete','⌫'),(47,'chrome38-enter','Enter')],None)
        else:
            if w.frame is not None:im.paste(w.frame,(0,18))
            self.panel35(im,d,3,261,54,25,'chrome38-back','‹ Web')
            self.panel35(im,d,60,261,103,25,'chrome38-keys','Keyboard')
            self.panel35(im,d,166,261,71,25,'chrome38-menu','More')
        self.nav35(im);self.task_capture(im);return im
    def draw(self):
        if self.page!='Chrome38':return super().draw()
        self.tick();self.guard()
        if self.page!='Chrome38' or self.protected35() or self.locked_view():return super().draw()
        self.map35=None;self.raw35=[];self.status_visible37=False;self.status_capture37=None;self.last36=None;self.snapshot36=None
        return self.chrome_draw38()
    def gesture(self,a,b):
        if self.page=='Browser' and self.chrome38.running and not self.locked_view() and not self.protected35():
            k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
            if k=='start':
                self.chromium29.message='Wait for graphical Chrome to close';return
        if self.page!='Chrome38' or self.locked_view() or self.protected35():return super().gesture(a,b)
        self.guard()
        if self.pinmode:return
        w=self.chrome38;dx,dy=b[0]-a[0],b[1]-a[1];tap=max(abs(dx),abs(dy))<23
        if a[1]<18 and (tap or dy>40):
            self.quick_open('Chrome38');return
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if tap:
            if k=='Home':self.openapp('Home');return
            if k=='Recent':self.openapp('Recent');return
            if k=='Back':
                if self.chrome_keys38 or self.chrome_menu38:self.chrome_keys38=self.chrome_menu38=False
                else:self.openapp('Home')
                return
            if k=='chrome38-start':w.start(self.chromium29);return
            if k=='chrome38-stop':w.stop();return
            if k=='chrome38-legacy':
                w.stop();self.chrome_keys38=self.chrome_menu38=False;self.page='Browser';return
            if not w.ready:return
            if k=='chrome38-menu':self.chrome_menu38=True;return
            if k=='chrome38-hide':self.chrome_keys38=self.chrome_menu38=False;return
            if k=='chrome38-keys':self.chrome_keys38=True;self.chrome_menu38=False;return
            if k=='chrome38-shift':self.chrome_shift38=not self.chrome_shift38;return
            if k=='chrome38-symbols':self.chrome_symbols38=(self.chrome_symbols38+1)%3;return
            if isinstance(k,tuple) and k[0]=='char':
                w.send('key',k[1]);self.chrome_shift38=False;return
            if k=='chrome38-address':
                w.send('shortcut','Control_L','l');self.chrome_menu38=False;self.chrome_keys38=True;return
            shortcuts={'chrome38-back':('Alt_L','Left'),'chrome38-new':('Control_L','t'),'chrome38-close-tab':('Control_L','w'),
                       'chrome38-zoom-in':('Control_L','plus'),'chrome38-zoom-out':('Control_L','minus'),'chrome38-zoom-reset':('Control_L','0')}
            if k in shortcuts:
                w.send('shortcut',*shortcuts[k]);self.chrome_menu38=False;return
            if k in ('chrome38-delete','chrome38-enter','chrome38-tab'):
                w.send('key',{'chrome38-delete':'BackSpace','chrome38-enter':'Return','chrome38-tab':'Tab'}[k]);return
        if not w.ready or self.chrome_menu38:return
        end=126 if self.chrome_keys38 else 260
        if 18<=a[1]<end:
            x,y=a[0]*2,(a[1]-18)*2
            if tap:
                held=getattr(self,'touch_begin',None)
                w.send('context' if held is not None and time.monotonic()-held>.65 else 'tap',x,y)
            elif abs(dy)>abs(dx):w.send('scroll',x,y,max(-10,min(10,round(-dy/15))))


# Portrait Chrome layout, native history and ephemeral X clipboard controls.
class Pocket39(Pocket38):
    def __init__(self,*args):
        super().__init__(*args)
        self.chrome_bar39=True;self.chrome_full39=False
        self.chrome_pan39=0;self.chrome_focus39=0
        self.chrome_region39=None
    def openapp(self,k):
        super().openapp(k)
        if k=='Browser' and self.page=='Chrome38' and not self.pinmode:
            self.chrome_bar39=True;self.chrome_full39=False
            self.chrome_pan39=0;self.chrome_focus39=0
    def chrome_layout39(self):
        if self.chrome_keys38:return (0,18,240,112)
        if self.chrome_full39:return (0,18,240,320)
        if not self.chrome_bar39:return (0,18,240,288)
        return (0,18,240,260)
    def chrome_pointer39(self,a):
        # Translate against the actual rendered region, not an old fixed scale.
        r=self.chrome_region39
        if r is None:return None
        l,t,bw,bh=r
        if not (l<=a[0]<bw and t<=a[1]<bh):return None
        x=max(0,min(CHROME_W38-1,round((a[0]-l)*CHROME_W38/(bw-l))))
        if self.chrome_keys38:
            y=max(0,min(CHROME_H38-1,2*(a[1]-t+self.chrome_pan39)))
        else:
            y=max(0,min(CHROME_H38-1,round((a[1]-t)*CHROME_H38/(bh-t))))
        return x,y
    def chrome_keyboard39(self,at=None):
        self.chrome_keys38=True;self.chrome_menu38=False
        if at is None:at=self.chrome_focus39
        self.chrome_pan39=max(0,min(CHROME_H38//2-94,round(at/2)-47))
    def chrome_draw38(self):
        w=self.chrome38
        self.chrome_region39=None
        if not w.ready:return super().chrome_draw38()
        im=backdrop(self.light,self.accent).copy();d=NatureDraw(im,self.colors);self.buttons=[]
        self.status35(im)
        # The center status button always reveals controls without covering a webpage.
        d.rounded_rectangle((91,2,149,15),3,fill='#294c57',outline='#8caba5')
        self.text35(d,120,9,'Controls',9,'#eafff6')
        if self.chrome_menu38:
            self.text35(d,120,32,'Browser controls',16)
            actions=[('chrome38-address','Address bar'),('chrome38-new','New tab'),('chrome39-history','History'),('chrome39-bookmarks','Bookmarks'),
                     ('chrome39-add-bookmark','Add bookmark'),('chrome38-close-tab','Close tab'),('chrome38-zoom-in','Zoom +'),('chrome38-zoom-out','Zoom −'),
                     ('chrome38-zoom-reset','Reset zoom'),('chrome39-full','Exit full screen' if self.chrome_full39 else 'Full screen'),
                     ('chrome39-clear-data','Clear browsing data'),('chrome38-legacy','Existing browser'),('chrome39-bar','Hide toolbar' if self.chrome_bar39 else 'Show toolbar'),('chrome38-hide','Back to page')]
            for i,(k,label) in enumerate(actions):
                self.panel35(im,d,5+i%2*116,45+i//2*34,114,30,k,label)
            self.nav35(im)
        elif self.chrome_keys38:
            self.chrome_region39=self.chrome_layout39()
            if w.frame is not None:
                frame=w.frame.resize((240,CHROME_H38//2),Image.Resampling.BILINEAR)
                im.paste(frame.crop((0,self.chrome_pan39,240,self.chrome_pan39+94)),(0,18))
            controls=[(3,33,'chrome39-pan-up','▲'),(39,33,'chrome39-pan-down','▼'),(75,66,'chrome38-hide','Hide keys'),(144,53,'chrome38-address','Addr'),(200,37,'chrome38-tab','Tab')]
            for x,width,k,label in controls:self.panel35(im,d,x,114,width,23,k,label)
            clip=[(3,41,'chrome39-select','All'),(47,39,'chrome39-cut','Cut'),(89,44,'chrome39-copy','Copy'),(136,45,'chrome39-paste','Paste'),(184,53,'chrome39-clip-clear','Clr clip')]
            for x,width,k,label in clip:self.panel35(im,d,x,140,width,22,k,label)
            rows=(('qwertyuiop','asdfghjkl','zxcvbnm'),('1234567890','-/:;()$&@','.,?!\'"+=_'),('~`!@#$%^&*','[]{}<>|\\','-+_=:;/?'))[self.chrome_symbols38]
            keyboard3(self,im,164,rows,self.chrome_shift38 and not self.chrome_symbols38,
                [(39,'chrome38-symbols','ABC' if self.chrome_symbols38 else '123'),(34,'chrome38-shift','↑'),(80,('char',' '),'Space'),(40,'chrome38-delete','⌫'),(47,'chrome38-enter','Enter')],None,bottom=286)
            self.nav35(im)
        else:
            self.chrome_region39=self.chrome_layout39()
            l,t,r,b=self.chrome_region39
            # Fit the ENTIRE native screen into reserved content space. No overlay
            # is drawn on the frame, and geometry is mirrored by touch mapping.
            if w.frame is not None:im.paste(w.frame.resize((r-l,b-t),Image.Resampling.BILINEAR),(l,t))
            if not self.chrome_full39:
                if self.chrome_bar39:
                    self.panel35(im,d,3,261,54,25,'chrome38-back','‹ Web')
                    self.panel35(im,d,60,261,103,25,'chrome38-keys','Keyboard')
                    self.panel35(im,d,166,261,71,25,'chrome38-menu','More')
                self.nav35(im)
        self.task_capture(im);return im
    def gesture(self,a,b):
        if self.page!='Chrome38' or self.locked_view() or self.protected35() or not self.chrome38.ready:
            return super().gesture(a,b)
        self.guard()
        if self.pinmode:return
        w=self.chrome38;dx,dy=b[0]-a[0],b[1]-a[1];tap=max(abs(dx),abs(dy))<23
        if a[1]<18 and (tap or dy>40):
            if tap and 86<=a[0]<155:
                if self.chrome_full39 and not (self.chrome_keys38 or self.chrome_menu38):
                    self.chrome_full39=False;self.chrome_bar39=True
                elif not self.chrome_bar39 and not (self.chrome_keys38 or self.chrome_menu38):self.chrome_bar39=True
                elif self.chrome_keys38:self.chrome_keys38=False
                else:self.chrome_menu38=not self.chrome_menu38
            else:self.quick_open('Chrome38')
            return
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if tap:
            if k=='Home':self.openapp('Home');return
            if k=='Recent':self.openapp('Recent');return
            if k=='Back':
                if self.chrome_keys38 or self.chrome_menu38:self.chrome_keys38=self.chrome_menu38=False
                else:self.openapp('Home')
                return
            if k=='chrome38-legacy':
                w.stop();self.chrome_keys38=self.chrome_menu38=False;self.page='Browser';return
            if k=='chrome38-menu':self.chrome_menu38=True;return
            if k=='chrome38-hide':self.chrome_keys38=self.chrome_menu38=False;return
            if k=='chrome38-keys':self.chrome_keyboard39();return
            if k=='chrome38-shift':self.chrome_shift38=not self.chrome_shift38;return
            if k=='chrome38-symbols':self.chrome_symbols38=(self.chrome_symbols38+1)%3;return
            if k in ('chrome39-pan-up','chrome39-pan-down'):
                self.chrome_pan39=max(0,min(CHROME_H38//2-94,self.chrome_pan39+(-65 if k.endswith('up') else 65)));return
            if isinstance(k,tuple) and k[0]=='char':
                w.send('key',k[1]);self.chrome_shift38=False;return
            if k=='chrome38-address':
                w.send('shortcut','Control_L','l');self.chrome_focus39=0;self.chrome_keyboard39(0);return
            if k=='chrome39-full':
                self.chrome_full39=not self.chrome_full39;self.chrome_menu38=self.chrome_keys38=False
                if not self.chrome_full39:self.chrome_bar39=True
                return
            if k=='chrome39-bar':
                self.chrome_bar39=not self.chrome_bar39;self.chrome_full39=False;self.chrome_menu38=False;return
            clipkeys={'chrome39-select':'a','chrome39-cut':'x','chrome39-copy':'c','chrome39-paste':'v'}
            if k in clipkeys:w.send('shortcut','Control_L',clipkeys[k]);return
            if k=='chrome39-clip-clear':w.send('clear-clipboard');return
            shortcuts={'chrome38-back':('Alt_L','Left'),'chrome38-new':('Control_L','t'),'chrome38-close-tab':('Control_L','w'),
                       'chrome38-zoom-in':('Control_L','plus'),'chrome38-zoom-out':('Control_L','minus'),'chrome38-zoom-reset':('Control_L','0'),
                       'chrome39-history':('Control_L','h'),'chrome39-bookmarks':('ControlShift','o'),
                       'chrome39-add-bookmark':('Control_L','d'),'chrome39-clear-data':('ControlShift','Delete')}
            if k in shortcuts:
                w.send('shortcut',*shortcuts[k]);self.chrome_menu38=False;return
            if k in ('chrome38-delete','chrome38-enter','chrome38-tab'):
                w.send('key',{'chrome38-delete':'BackSpace','chrome38-enter':'Return','chrome38-tab':'Tab'}[k]);return
        if self.chrome_menu38:return
        pt=self.chrome_pointer39(a)
        if pt is None:return
        x,y=pt
        if tap:
            held=getattr(self,'touch_begin',None)
            self.chrome_focus39=y
            w.send('context' if held is not None and time.monotonic()-held>.65 else 'tap',x,y)
        elif abs(dy)>abs(dx):
            w.send('scroll',x,y,max(-10,min(10,round(-dy/15))))
            if not self.chrome_keys38 and not self.chrome_full39:self.chrome_bar39=False


# Theme polish: native pixel-aligned settings/search and quick controls.
class Pocket40(Pocket39):
    def page40(self):
        im=backdrop(self.light,self.accent).copy()
        self.buttons=[]
        self.status35(im)
        return im,NatureDraw(im,self.colors)
    def settings35(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'Settings',18,anchor='lm',maxw=150)
        self.panel35(im,d,176,22,59,24,'SetSearch','Find')
        d.line((5,47,234,47),fill=c['line'])
        rows=[('SetConnections','Connections','Wi-Fi','Wi-Fi & Bluetooth'),('SetSound','Sound','Music','Volume & effects'),
              ('SetDisplay','Display','Settings','Appearance & brightness'),('SetDate','Date & time','Clock','Clock and time zone'),
              ('SetCare','Device care','Power','Power, storage, security'),('SetApps','Applications','App Store','Apps & alerts'),('SetAbout','About','Doc Reader','Device information')]
        for i,(key,title,app,sub) in enumerate(rows):
            y=50+i*33
            d.rounded_rectangle((5,y,234,y+30),5,fill=c['card'])
            pic=resized_tile36(app,'',26);im.paste(pic,(10,y+2),pic)
            self.text35(d,43,y+9,title,13,c['ink'],'lm',173)
            self.text35(d,43,y+23,sub,10,c['sub'],'lm',173)
            self.text35(d,226,y+15,'›',16,c['ink'])
            self.hit35(5,y,230,31,key)
        self.nav35(im);self.task_capture(im);return im
    def search_native40(self):
        im,d=self.page40();c=self.colors
        d.rounded_rectangle((5,22,193,49),5,fill=c['card'])
        query=self.query3+'|' if self.query3 else 'Search settings'
        if self.query3:
            while len(query)>1 and d.textlength(query,font=font(14))>174:
                query=query[1:] if not query.startswith('…') else query[2:]
                query='…'+query
        self.text35(d,13,36,query,14,c['ink'],'lm',174)
        self.panel35(im,d,197,22,38,28,'clear','×')
        items=self.matches3();pages=max(1,(len(items)+1)//2)
        self.results3=max(0,min(self.results3,pages-1))
        for i,(k,name,_) in enumerate(items[self.results3*2:self.results3*2+2]):
            y=54+i*38
            d.rounded_rectangle((5,y,193,y+34),5,fill=c['card'])
            pic=badge3(k).convert('RGBA');pic.thumbnail((28,28),Image.Resampling.LANCZOS)
            im.paste(pic,(10,y+(35-pic.height)//2),pic)
            self.text35(d,44,y+17,name,13,c['ink'],'lm',143)
            self.hit35(5,y,189,35,k)
        if not items:self.text35(d,120,91,'No matches',15,c['ink'])
        if pages>1:
            self.panel35(im,d,197,54,38,35,'prev','↑')
            self.panel35(im,d,197,92,38,35,'next','↓')
        keyboard3(self,im,132,('qwertyuiop','asdfghjkl','zxcvbnm'),False,[(58,'clear','Clear'),(116,'space','Space'),(66,'del','⌫')],None,bottom=286)
        self.nav35(im);self.task_capture(im);return im
    def quick35(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,time.strftime('%a, %d %b'),13,c['ink'],'lm',137)
        self.panel35(im,d,150,22,85,25,'Settings','Settings')
        d.line((5,47,234,47),fill=c['line'])
        wifi=self.quick_info.get('radio');bt=self.quick_info.get('bluetooth');timeout=self.prefs['timeout']
        items=[('wifi','Wi-Fi','On' if wifi=='enabled' else 'Off' if wifi=='disabled' else 'Check',wifi=='enabled','Wi-Fi'),
               ('bt','Bluetooth','On' if bt=='yes' else 'Off' if bt in ('no','unavailable') else 'Check',bt=='yes','SetBluetooth'),
               ('sound-mute','Audio','Muted' if self.music.muted else 'On',not self.music.muted,'SetSound'),
               ('theme35','Theme','Light' if self.light else 'Dark',not self.light,None),
               ('Lock','Lock','Now',False,None),('timeout','Timeout',str(timeout)+'s' if timeout else 'Off',bool(timeout),None)]
        for i,(key,label,sub,on,detail) in enumerate(items):
            x=5+i%3*78;y=52+i//3*45
            d.rounded_rectangle((x,y,x+73,y+40),5,fill=c['selected'] if on else c['card'])
            cx=x+(29 if detail else 37)
            self.text35(d,cx,y+12,label,11,c['ink'],maxw=55 if detail else 68)
            self.text35(d,cx,y+28,sub,11,c['ink'] if on else c['sub'],maxw=55 if detail else 68)
            if detail:
                d.line((x+57,y+8,x+57,y+32),fill=c['line'])
                self.text35(d,x+66,y+20,'›',14,c['ink'])
                self.hit35(x,y,58,41,key);self.hit35(x+58,y,16,41,detail)
            else:self.hit35(x,y,74,41,key)
        # Both controls use identical geometry and matching touch coordinates.
        for y,label,value,key in ((148,'Brightness',self.prefs['brightness'],'brightness'),(177,'Volume',self.music.volume,'quick-volume')):
            self.text35(d,8,y,label,11,c['ink'],'lm')
            self.text35(d,232,y,f'{value}%',11,c['ink'],'rm')
            frac=value/100 if key=='quick-volume' else SET_BRIGHTNESS.index(value)/(len(SET_BRIGHTNESS)-1)
            px=21+round(198*max(0,min(1,frac)))
            d.rounded_rectangle((21,y+11,219,y+16),3,fill=c['line'])
            if px>21:d.rounded_rectangle((21,y+11,px,y+16),3,fill=c['primary'])
            d.ellipse((px-4,y+9,px+4,y+18),fill=c['ink'])
            self.hit35(5,y+5,230,19,key)
        if self.music.path:
            d.rounded_rectangle((5,203,234,245),5,fill=c['card'])
            self.text35(d,120,212,self.music_title(self.music.path),11,c['ink'],maxw=220)
            self.hit35(5,203,230,17,'quick-track')
            for i,(key,label) in enumerate((('quick-prev','‹ Previous'),('quick-play','Ⅱ Pause' if self.music.proc and not self.music.paused else '▶ Play'),('quick-next','Next ›'))):
                self.panel35(im,d,7+i*76,221,74,22,key,label)
        else:
            active=[r for r in self.alerts if r[2]]
            d.rounded_rectangle((5,203,234,245),5,fill=c['card'])
            title,body=self.alert_types[active[0][0]] if active else ('Notifications','All caught up')
            self.text35(d,11,215,title,10,c['sub'],'lm',218)
            self.text35(d,11,232,body,12,c['ink'],'lm',218)
            self.hit35(5,203,230,43,'alerts')
        self.panel35(im,d,5,249,72,26,'alerts','Alerts')
        self.panel35(im,d,81,249,78,26,'screenshot36','Screenshot')
        self.panel35(im,d,163,249,72,26,'Power','Power')
        self.text35(d,120,282,self.quick_msg or 'Swipe up to close',9,c['sub'],maxw=230)
        self.nav35(im);return im
    def gesture(self,a,b):
        if not self.locked_view() and not self.protected35():
            if self.page=='Quick' and not (self.alert_mode or self.quick_confirm):
                k=next((key for l,t,r,h,key in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
                if k=='quick-volume':
                    self.sound_change((b[0]-21)*100/198);return
            if self.page=='SetSearch' and 54<=a[1]<132 and abs(a[1]-b[1])>30 and abs(a[1]-b[1])>abs(a[0]-b[0]):
                self.results3+=1 if b[1]<a[1] else -1;return
        return super().gesture(a,b)


SHARE_HELPER41='import os,sys,json,time,stat,re,shutil,tempfile,subprocess,select,signal\nfrom pathlib import Path\nfrom gi.repository import Gio,GLib\nMODE,HOME,MAC,SOURCE=sys.argv[1:5]\nHOME=Path(HOME).resolve()\nMAX=256*1024*1024\nSERVICE=\'org.bluez.obex\'\nTRANSFER=SERVICE+\'.Transfer1\'\nSESSION=SERVICE+\'.Session1\'\nROOT=\'/org/bluez/obex\'\ndef emit(state,**kw):\n    print(json.dumps(dict(state=state,**kw),ensure_ascii=True),flush=True)\ndef clean(s):\n    s=\'\'.join(c for c in str(s) if c.isprintable() and c not in \'/\\\\\').strip(\' .\')[:120]\n    return s or \'received-file\'\ndef safe_dir(parent,name):\n    p=parent/name\n    p.mkdir(mode=0o700,exist_ok=True)\n    if p.is_symlink() or not p.is_dir() or p.resolve()!=p:raise ValueError(\'Unsafe download directory\')\n    return p\ndef save_file(src,dest,name,size):\n    st=src.lstat()\n    if not stat.S_ISREG(st.st_mode) or st.st_size!=size:raise ValueError(\'Incomplete received file\')\n    name=clean(name)\n    for i in range(1000):\n        p=dest/(name if not i else str(i)+\'-\'+name)\n        try:os.link(src,p,follow_symlinks=False);src.unlink();return p\n        except FileExistsError:continue\n    raise ValueError(\'Too many duplicate filenames\')\ndef main():\n    daemon=next((str(p) for p in (Path(\'/usr/libexec/bluetooth/obexd\'),Path(\'/usr/lib/bluetooth/obexd\'),Path(\'/usr/libexec/obexd\')) if p.is_file()),shutil.which(\'obexd\'))\n    if not daemon:raise ValueError(\'Install bluez-obexd first\')\n    if os.getuid()==0:raise ValueError(\'Do not run transfer as root\')\n    out=safe_dir(safe_dir(HOME,\'Downloads\'),\'Bluetooth\')\n    stage=Path(tempfile.mkdtemp(prefix=\'.incoming-\',dir=out))\n    proc=None\n    try:\n        bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)\n        system=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)\n        def call(path,iface,method,args=None,ms=5000):\n            return bus.call_sync(SERVICE,path,iface,method,args,None,0,ms,None).unpack()\n        def props(path,iface):\n            return call(path,\'org.freedesktop.DBus.Properties\',\'GetAll\',GLib.Variant(\'(s)\',(iface,)))[0]\n        def paired(mac):\n            data=system.call_sync(\'org.bluez\',\'/\',\'org.freedesktop.DBus.ObjectManager\',\'GetManagedObjects\',None,None,0,5000,None).unpack()[0]\n            for obj in data.values():\n                row=obj.get(\'org.bluez.Device1\',{})\n                if row.get(\'Address\',\'\').upper()==mac.upper() and row.get(\'Paired\'):\n                    return str(row.get(\'Alias\') or row.get(\'Name\') or mac)[:80]\n            return None\n        proc=subprocess.Popen([daemon,\'-n\',\'--noplugin=ftp,pbap,map,mas,mns,irmc,pcsuite\',\'--root=\'+str(stage)],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)\n        owner=\'\'\n        for i in range(50):\n            if proc.poll() is not None:raise ValueError(\'Bluetooth transfer service did not start\')\n            try:\n                owner=bus.call_sync(\'org.freedesktop.DBus\',\'/org/freedesktop/DBus\',\'org.freedesktop.DBus\',\'GetNameOwner\',GLib.Variant(\'(s)\',(SERVICE,)),None,0,1000,None).unpack()[0];break\n            except GLib.Error:time.sleep(.1)\n        if not owner:raise ValueError(\'Bluetooth transfer service unavailable\')\n        loop=GLib.MainLoop()\n        state={\'path\':None,\'pending\':None,\'session\':None,\'size\':0,\'name\':\'\',\'done\':False,\'start\':time.monotonic(),\'last\':time.monotonic(),\'bytes\':0}\n        def finish(status,msg):\n            if state[\'done\']:return\n            state[\'done\']=True;emit(status,message=msg,name=state[\'name\'])\n            loop.quit()\n        def reject(reason=\'Declined\'):\n            p=state[\'pending\'];state[\'pending\']=None\n            if p:p.return_dbus_error(SERVICE+\'.Error.Rejected\',reason)\n        def cancel():\n            reject()\n            if state[\'path\']:\n                try:call(state[\'path\'],TRANSFER,\'Cancel\',ms=1500)\n                except Exception:pass\n            finish(\'cancelled\',\'Transfer cancelled\')\n        def progress(p):\n            if state[\'done\'] or not state[\'path\']:return\n            n=int(p.get(\'Transferred\',state[\'bytes\']))\n            total=state[\'size\']\n            if n>MAX or n>total:\n                cancel();return\n            if n>state[\'bytes\']:state[\'last\']=time.monotonic()\n            state[\'bytes\']=n\n            status=p.get(\'Status\')\n            if status==\'error\':finish(\'error\',\'Bluetooth transfer failed\');return\n            if status==\'complete\':\n                if MODE==\'receive\':\n                    try:\n                        dest=save_file(stage/\'payload\',out,state[\'name\'],total)\n                        finish(\'complete\',\'Saved: \'+dest.name)\n                    except Exception as exc:finish(\'error\',str(exc))\n                else:finish(\'complete\',\'File sent\')\n                return\n            emit(\'active\',name=state[\'name\'],total=total,bytes=n,speed=int(n/max(0.1,time.monotonic()-state[\'start\'])))\n        def changed(conn,sender,path,iface,member,args,*rest):\n            if sender==owner and path==state[\'path\']:\n                name,values,_=args.unpack()\n                if name==TRANSFER:progress(values)\n        bus.signal_subscribe(owner,\'org.freedesktop.DBus.Properties\',\'PropertiesChanged\',None,None,0,changed,None)\n        xml=\'<node><interface name="org.bluez.obex.Agent1"><method name="AuthorizePush"><arg type="o" direction="in"/><arg type="s" direction="out"/></method><method name="Cancel"/><method name="Release"/></interface></node>\'\n        def agent(conn,sender,path,iface,method,args,inv):\n            if sender!=owner:\n                inv.return_dbus_error(SERVICE+\'.Error.Rejected\',\'Invalid sender\');return\n            if method in (\'Cancel\',\'Release\'):\n                reject(\'Request withdrawn\');inv.return_value(None);finish(\'cancelled\',\'Request withdrawn\');return\n            if MODE!=\'receive\' or state[\'path\'] or state[\'pending\']:\n                inv.return_dbus_error(SERVICE+\'.Error.Rejected\',\'Busy\');return\n            try:\n                path=args.unpack()[0];p=props(path,TRANSFER)\n                sess=props(p[\'Session\'],SESSION);mac=sess.get(\'Destination\',\'\')\n                label=paired(mac)\n                if not label:raise ValueError(\'Only paired devices allowed\')\n                size=int(p.get(\'Size\',-1))\n                if not 0<=size<=MAX or size+16*1024*1024>shutil.disk_usage(out).free:raise ValueError(\'File too large or insufficient storage\')\n                state.update(pending=inv,path=path,name=clean(p.get(\'Name\',\'\')),size=size,last=time.monotonic())\n                emit(\'approval\',name=state[\'name\'],total=size,device=label)\n            except Exception as exc:\n                inv.return_dbus_error(SERVICE+\'.Error.Rejected\',str(exc)[:150])\n                finish(\'error\',str(exc))\n        if MODE==\'receive\':\n            node=Gio.DBusNodeInfo.new_for_xml(xml)\n            bus.register_object(\'/org/pocketpi/Receive\',node.interfaces[0],agent,None,None)\n            call(ROOT,SERVICE+\'.AgentManager1\',\'RegisterAgent\',GLib.Variant(\'(o)\',(\'/org/pocketpi/Receive\',)))\n            emit(\'waiting\',message=\'Waiting for a paired phone\')\n        else:\n            if not paired(MAC):raise ValueError(\'Pair the target device first\')\n            path=Path(SOURCE)\n            if not path.is_absolute() or path.resolve()!=path or not path.is_relative_to(HOME) or path.parts[len(HOME.parts)] not in (\'Downloads\',\'Documents\',\'Pictures\',\'Music\',\'Videos\') or any(v.startswith(\'.\') for v in path.relative_to(HOME).parts):raise ValueError(\'Invalid file location\')\n            st=path.lstat()\n            if not stat.S_ISREG(st.st_mode) or st.st_size>MAX:raise ValueError(\'Only files up to 256 MiB\')\n            state.update(name=path.name,size=st.st_size)\n            emit(\'connecting\',message=\'Connecting to phone\',name=path.name)\n            sess=call(ROOT,SERVICE+\'.Client1\',\'CreateSession\',GLib.Variant(\'(sa{sv})\',(MAC,{\'Target\':GLib.Variant(\'s\',\'opp\')})),20000)[0]\n            state[\'session\']=sess\n            p,details=call(sess,SERVICE+\'.ObjectPush1\',\'SendFile\',GLib.Variant(\'(s)\',(str(path),)),20000)\n            state.update(path=p,start=time.monotonic(),last=time.monotonic())\n            progress(details)\n        command_buffer=b\'\'\n        os.set_blocking(0,False)\n        def tick():\n            nonlocal command_buffer\n            if state[\'done\']:return False\n            try:\n                if select.select([0],[],[],0)[0]:\n                    data=os.read(0,1024)\n                    if not data:cancel();return False\n                    command_buffer+=data\n                    while b\'\\n\' in command_buffer:\n                        command,command_buffer=command_buffer.split(b\'\\n\',1)\n                        if command==b\'cancel\':cancel();return False\n                        if command==b\'reject\' and state[\'pending\']:\n                            reject();finish(\'cancelled\',\'File declined\');return False\n                        if command==b\'accept\' and state[\'pending\']:\n                            p=state[\'pending\'];state[\'pending\']=None\n                            state.update(start=time.monotonic(),last=time.monotonic())\n                            p.return_value(GLib.Variant(\'(s)\',(str(stage/\'payload\'),)))\n                            emit(\'active\',name=state[\'name\'],total=state[\'size\'],bytes=0,speed=0)\n                    if len(command_buffer)>1024:cancel();return False\n                if state[\'pending\'] and time.monotonic()-state[\'last\']>30:\n                    reject(\'Approval timed out\');finish(\'cancelled\',\'Approval timed out\');return False\n                if time.monotonic()-state[\'last\']>120:\n                    cancel();return False\n                if state[\'path\'] and not state[\'pending\']:\n                    progress(props(state[\'path\'],TRANSFER))\n                if proc.poll() is not None:finish(\'error\',\'Bluetooth service stopped\')\n            except Exception as exc:\n                finish(\'error\',str(exc))\n            return not state[\'done\']\n        if not state[\'done\']:\n            GLib.timeout_add(450,tick);loop.run()\n        if state[\'session\']:\n            try:call(ROOT,SERVICE+\'.Client1\',\'RemoveSession\',GLib.Variant(\'(o)\',(state[\'session\'],)),1500)\n            except Exception:pass\n    finally:\n        if proc:\n            proc.terminate()\n            try:proc.wait(timeout=2)\n            except subprocess.TimeoutExpired:proc.kill();proc.wait()\n        shutil.rmtree(stage,ignore_errors=True)\nif __name__==\'__main__\':\n    try:main()\n    except Exception as exc:emit(\'error\',message=str(exc)[:180])\n'

# Bluetooth Object Push. All transfers run as the unprivileged UI user in
# a private session bus, without altering the system Bluetooth pairing.
class Share41:
    def __init__(self,home):
        self.home=home;self.proc=None;self.data={'state':'idle'};self.rev=0;self.thread=None;self.lock=threading.Lock()
    def start(self,mode,mac='',path=''):
        if self.proc is not None:return False
        try:
            if not shutil.which('dbus-run-session'):raise ValueError('Install dbus-daemon')
            p=sp.Popen(['dbus-run-session','--','/usr/bin/python3','-I','-u','-c',SHARE_HELPER41,mode,str(self.home),mac,str(path)],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.DEVNULL,start_new_session=True)
        except (OSError,ValueError) as e:
            self.data={'state':'error','message':str(e)};self.rev+=1;return False
        self.proc=p;self.data={'state':'connecting','message':'Starting Bluetooth sharing'};self.rev+=1
        def read():
            try:
                for line in p.stdout:
                    if len(line)>8192:continue
                    try:r=json.loads(line)
                    except ValueError:continue
                    if not isinstance(r,dict) or r.get('state') not in ('connecting','waiting','approval','active','complete','cancelled','error'):continue
                    with self.lock:
                        if self.proc is p:self.data=r;self.rev+=1
            finally:
                p.wait()
                with self.lock:
                    if self.proc is p:
                        if self.data.get('state') not in ('complete','cancelled','error'):
                            self.data={'state':'error','message':'Transfer service closed'}
                        self.proc=None;self.rev+=1
                p.stdout.close();p.stdin.close()
        self.thread=threading.Thread(target=read,daemon=True);self.thread.start();return True
    def command(self,c):
        with self.lock:
            p=self.proc
            if p and c in ('accept','reject','cancel'):
                try:p.stdin.write((c+'\n').encode());p.stdin.flush()
                except OSError:pass
    def close(self):
        p=self.proc
        if not p:return
        self.command('cancel')
        def finish():
            try:p.wait(timeout=3)
            except sp.TimeoutExpired:
                try:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=2)
                except sp.TimeoutExpired:
                    try:os.killpg(p.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                except ProcessLookupError:pass
        threading.Thread(target=finish,daemon=True).start()
    def shutdown(self):
        self.close()
        if self.thread:self.thread.join(timeout=6)


class Pocket41(Pocket40):
    def __init__(self,*args):
        super().__init__(*args)
        self.share41=Share41(self.home);self.share_rev41=-1;self.share_view41='menu';self.share_dir41=self.home;self.share_offset41=0;self.share_file41=None;self.share_cancel41=False
    def task_app(self,p):
        return 'Files' if p=='BtShare41' else super().task_app(p)
    def task_safe_page(self,p):
        return 'FileList' if p=='BtShare41' else super().task_safe_page(p)
    def capture_allowed36(self):
        return self.page!='BtShare41' and super().capture_allowed36()
    def status_allowed37(self):
        return self.page!='BtShare41' and super().status_allowed37()
    def share_open41(self):
        self.page='BtShare41';self.share_view41='menu';self.share_file41=None;self.share_offset41=0
        self.guard()
        if not self.wait:self.settings_request('bt-list')
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'share41'):return changed
        w=self.share41
        visible=self.page=='BtShare41' and not (self.pinmode or self.screen_blank or self.locked_view() or self.alarm or self.cal_notice)
        if not visible:
            if w.proc and not self.share_cancel41:w.close();self.share_cancel41=True
            if self.share_view41!='menu':self.share_view41='menu';self.share_file41=None
        if not w.proc:self.share_cancel41=False
        if self.share_rev41!=w.rev:self.share_rev41=w.rev;return True
        return changed
    def connections41(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,35,'Connections',18,anchor='lm')
        for i,(label,desc,key) in enumerate((('Wi-Fi','Wireless network','Wi-Fi'),('Bluetooth','Pair and manage devices','SetBluetooth'),('File sharing','Send and receive via Bluetooth','share41'),('Terminal','Advanced network controls','Terminal'))):
            y=52+i*49
            d.rounded_rectangle((5,y,234,y+44),5,fill=c['card'])
            self.text35(d,12,y+13,label,14,c['ink'],'lm',205)
            self.text35(d,12,y+31,desc,10,c['sub'],'lm',205)
            self.text35(d,225,y+21,'›',16,c['ink'])
            self.hit35(5,y,230,45,key)
        self.nav35(im);return im
    def share_items41(self):
        dirs=('Downloads','Documents','Pictures','Music','Videos')
        p=self.share_dir41
        if p==self.home:return [(self.home/name,True) for name in dirs if (self.home/name).is_dir() and not (self.home/name).is_symlink()]
        try:
            if p.resolve()!=p or not p.is_relative_to(self.home):return []
            items=[]
            for v in p.iterdir():
                if v.name.startswith('.') or v.is_symlink():continue
                try:
                    st=v.lstat()
                    if stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode) and st.st_size<=256*1024*1024:items.append((v,stat.S_ISDIR(st.st_mode)))
                except OSError:pass
                if len(items)>=2000:break
            return sorted(items,key=lambda v:(not v[1],v[0].name.casefold()))
        except OSError:return []
    def share_draw41(self):
        im,d=self.page40();c=self.colors;w=self.share41;view=self.share_view41
        self.text35(d,8,34,'Bluetooth sharing',18,anchor='lm')
        d.line((5,48,234,48),fill=c['line'])
        def txt(y,s,z=12):self.text35(d,120,y,s,z,maxw=225)
        def btn(y,k,s):self.panel35(im,d,6,y,228,37,k,s)
        def rows(items,kind):
            total=max(1,(len(items)+3)//4);self.share_offset41=max(0,min(self.share_offset41,total-1))
            for i,(label,key) in enumerate(items[self.share_offset41*4:self.share_offset41*4+4]):
                self.panel35(im,d,6,79+i*38,228,34,key,label)
            if not items:txt(126,'No '+kind+' found')
            self.panel35(im,d,6,233,55,32,'sh-prev','‹')
            self.panel35(im,d,179,233,55,32,'sh-next','›')
            txt(249,f'{self.share_offset41+1} / {total}')
        if view=='menu':
            txt(66,'Pair your phone in Bluetooth first.',11)
            txt(84,'One file at a time · up to 256 MiB',10)
            btn(103,'sh-send','Send a file')
            btn(149,'sh-receive','Receive a file')
            btn(195,'SetBluetooth','Manage Bluetooth')
            txt(254,'Received files: Downloads/Bluetooth',10)
        elif view=='files':
            txt(64,self.share_dir41.name if self.share_dir41!=self.home else 'Choose a folder')
            rows([(('▸ ' if directory else '')+p.name,('sh-file',p,directory)) for p,directory in self.share_items41()],'files')
        elif view=='devices':
            txt(64,'Select a paired device')
            rows([(r['name'],('sh-device',r['mac'],r['name'])) for r in self.bt_info.get('devices',[]) if r.get('paired')],'paired devices')
            if not self.bt_info.get('devices'):txt(178,'Pair in Bluetooth settings first.',11)
        elif view=='confirm':
            txt(71,'Send this file?',14);txt(103,self.share_file41.name if self.share_file41 else '')
            txt(128,'To: '+getattr(self,'share_device41',''))
            btn(172,'sh-go','Send');btn(217,'sh-back','Cancel')
        else:
            r=w.data.copy();state=r.get('state','idle')
            title={'connecting':'Connecting…','waiting':'Ready to receive','approval':'Incoming file','active':'Transferring…','complete':'Transfer complete','cancelled':'Cancelled','error':'Transfer failed'}.get(state,'Bluetooth sharing')
            txt(75,title,17)
            if state=='approval':
                txt(104,'From: '+r.get('device',''));txt(127,r.get('name',''));txt(149,f"{r.get('total',0)/1048576:.2f} MiB")
                self.panel35(im,d,6,180,112,42,'sh-accept','Accept',True);self.panel35(im,d,122,180,112,42,'sh-reject','Decline')
                txt(248,'Approval expires after 30 seconds',10)
            elif state=='active':
                txt(104,r.get('name',''));total=max(1,r.get('total',0));done=r.get('bytes',0);pct=min(1,max(0,done/total))
                d.rounded_rectangle((12,132,227,146),6,fill=c['line'])
                if pct>0:d.rounded_rectangle((12,132,12+round(215*pct),146),6,fill=c['primary'])
                txt(169,f'{pct*100:.0f}%  ·  {r.get("speed",0)/1024:.1f} KiB/s')
                btn(220,'sh-cancel','Cancel transfer')
            else:
                msg=r.get('message','')
                for i,line in enumerate(textwrap.wrap(msg,width=32)[:4]):txt(111+18*i,line,11)
                if state=='waiting':txt(195,'Use Share > Bluetooth on your phone',10)
                btn(220,'sh-back' if state in ('complete','cancelled','error') else 'sh-cancel','Done' if state in ('complete','cancelled','error') else 'Cancel')
        self.nav35(im);return im
    def gesture(self,a,b):
        self.guard()
        if self.locked_view() or self.protected35():return super().gesture(a,b)
        if self.page not in ('BtShare41','SetConnections'):return super().gesture(a,b)
        if max(abs(a[0]-b[0]),abs(a[1]-b[1]))>=23:return super().gesture(a,b)
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if self.page=='SetConnections':
            if k=='share41':self.share_open41();return
            return super().gesture(a,b)
        if k in ('Home','Recent'):
            self.share41.close();self.openapp(k);return
        if k=='SetBluetooth':
            self.share41.close();self.page='SetBluetooth'
            if not self.wait:self.settings_request('bt-list')
            return
        if k in ('Back','sh-back'):
            if self.share_view41=='files' and self.share_dir41!=self.home:self.share_dir41=self.share_dir41.parent;self.share_offset41=0
            elif self.share_view41=='menu':self.share41.close();self.page='SetConnections'
            else:self.share41.close();self.share_view41='menu'
            return
        if k=='sh-send':
            if self.share41.proc:return
            self.share_view41='files';self.share_dir41=self.home;self.share_offset41=0;return
        if k=='sh-receive':
            if self.share41.proc:return
            self.share_view41='transfer';self.share41.start('receive');return
        if k=='sh-prev':self.share_offset41=max(0,self.share_offset41-1);return
        if k=='sh-next':self.share_offset41+=1;return
        if isinstance(k,tuple) and k[0]=='sh-file':
            p,directory=k[1:]
            if directory:self.share_dir41=p
            else:
                self.share_file41=p;self.share_view41='devices'
                if not self.wait:self.settings_request('bt-list')
            self.share_offset41=0;return
        if isinstance(k,tuple) and k[0]=='sh-device':
            self.share_mac41,self.share_device41=k[1:];self.share_view41='confirm';return
        if k=='sh-go' and self.share_file41:
            self.share_view41='transfer';self.share41.start('send',self.share_mac41,self.share_file41);return
        if k=='sh-accept':self.share41.command('accept');return
        if k=='sh-reject':self.share41.command('reject');return
        if k=='sh-cancel':self.share41.close();return
        if a[1]<18:
            self.share41.close();self.quick_open('BtShare41');return



class Pocket42(Pocket41):
    def __init__(self,*args):
        super().__init__(*args)
        self.bt_session42='';self.bt_seconds42=0;self.bt_accepted42=False;self.bt_stop_sent42=False
        self.bt_select42=None;self.bt_adapter42='Orange Pi'
    def settings_request(self,op,**fields):
        if op in ('bt-scan','bt-incoming') and not self.wait:
            self.bt_session42=os.urandom(12).hex()
            self.bt_seconds42=30 if op=='bt-scan' else 60
            self.bt_accepted42=False;self.bt_stop_sent42=False;self.bt_select42=None;self.bt_offset=0
            super().settings_request(op,session=self.bt_session42,**fields)
            if not self.wait:self.bt_session42=''
        else:super().settings_request(op,**fields)
    def bt_update42(self,r):
        if not self.bt_session42 or r.get('session')!=self.bt_session42:return
        if self.bt_busy not in ('bt-scan','bt-incoming'):return
        rows=r.get('devices',[])
        if isinstance(rows,list):
            self.bt_info=dict(self.bt_info,bluetooth='yes',devices=rows)
            self.bt_offset=max(0,min(self.bt_offset,max(0,(len(rows)-1)//3)))
        self.bt_seconds42=max(0,int(r.get('seconds',0)))
        self.bt_adapter42=str(r.get('adapter_name',self.bt_adapter42))
        self.bt_accepted42=bool(r.get('accepted',False))
        if self.bt_busy=='bt-incoming' and not r.get('prompt_active'):self.bt_prompt=None
    def bt_prompt42(self,r):
        self.bt_prompt=r
        if not (self.bt_busy=='bt-incoming' and self.bt_session42 and r.get('session')==self.bt_session42 and self.page=='SetBluetooth' and not self.bt_stop_sent42 and not (self.pinmode or self.screen_blank or self.locked_view() or self.alarm or self.cal_notice)):
            self.bt_answer(False)
    def bt_stop42(self):
        if not self.bt_session42 or self.bt_stop_sent42:return
        if self.bt_prompt:self.bt_answer(False)
        try:self.control.send(json.dumps({'bt-stop':self.bt_session42}).encode())
        except (OSError,AttributeError):pass
        self.bt_stop_sent42=True
    def settings_result(self,r):
        prev=self.bt_busy
        selected=self.bt_select42 if hasattr(self,'bt_select42') else None
        super().settings_result(r)
        if not hasattr(self,'bt_session42'):return
        if prev in ('bt-scan','bt-incoming'):
            self.bt_session42='';self.bt_stop_sent42=False;self.bt_accepted42=False;self.bt_select42=None
            if selected and self.page=='SetBluetooth' and not (self.pinmode or self.screen_blank or self.locked_view() or self.alarm or self.cal_notice):
                row=next((v for v in self.bt_info.get('devices',[]) if v.get('mac')==selected),None)
                if row:self.bt_choice=row;self.page='BtDevice';self.settings_error=''
        elif self.page=='SetBluetooth' and r.get('bluetooth')=='yes' and 'devices' not in r and not self.wait:
            self.settings_request('bt-list')
    def capture_allowed36(self):
        return not (self.page=='SetBluetooth' and self.bt_busy=='bt-incoming') and super().capture_allowed36()
    def status_allowed37(self):
        return not (self.page=='SetBluetooth' and self.bt_busy=='bt-incoming') and super().status_allowed37()
    def tick(self):
        changed=super().tick()
        if hasattr(self,'bt_session42') and self.bt_session42 and (self.page!='SetBluetooth' or self.pinmode or self.screen_blank or self.locked_view() or self.alarm or self.cal_notice):
            self.bt_stop42();self.bt_select42=None
        return changed
    def bt_draw42(self):
        im,d=self.page40();c=self.colors;state=self.bt_info.get('bluetooth','unavailable')
        busy=self.bt_busy
        def txt(y,s,z=12,col=None):self.text35(d,120,y,s,z,col or c['ink'],maxw=228)
        def btn(x,y,w,h,k,label,active=False):self.panel35(im,d,x,y,w,h,k,label,active)
        self.text35(d,9,34,'Bluetooth',18,anchor='lm',maxw=145)
        if busy not in ('bt-incoming','bt-scan'):btn(167,22,68,25,'toggle','On' if state=='yes' else 'Off' if state=='no' else 'Enable',state=='yes')
        d.line((5,49,234,49),fill=c['line'])
        if busy=='bt-incoming':
            if self.bt_prompt and not self.bt_stop_sent42:
                r=self.bt_prompt
                txt(69,'Pairing request',16);txt(96,r.get('name',r.get('mac','')),14)
                txt(117,r.get('mac',''),10,c['sub'])
                txt(143,'Do both codes match?' if r.get('code') else 'Allow this device to pair?',13)
                txt(171,r.get('code') or 'Confirm only if expected',27 if r.get('code') else 12,c['primary'])
                btn(6,202,112,41,'bt42-reject','Decline');btn(122,202,112,41,'bt42-accept','Confirm',True)
                txt(260,'Compare the code on your phone.',10,c['sub'])
            else:
                txt(79,'Pair from your phone',17)
                txt(111,'Open Bluetooth settings on phone',11)
                txt(132,'Select: '+self.bt_adapter42,13)
                txt(158,'Confirm matching codes here',12)
                txt(193,'Closing…' if self.bt_stop_sent42 else 'Confirming…' if self.bt_accepted42 else f'Visible for {self.bt_seconds42}s',15,c['primary'])
                btn(6,230,228,38,'bt42-stop','Cancel')
        elif state=='yes':
            if busy=='bt-scan':
                self.text35(d,8,72,'Live discovery',13,c['ink'],'lm',108)
                btn(122,54,112,34,'bt42-stop',f'Stop · {self.bt_seconds42}s',True)
                txt(110,'Tap a device to stop and select it',11,c['sub'])
            else:
                btn(6,54,112,34,'bt-list','Saved & known')
                btn(122,54,112,34,'bt-scan','Scan 30s',True)
                btn(6,93,228,33,'bt-incoming','Pair from phone')
            rows=self.bt_info.get('devices',[])
            start=self.bt_offset*3
            for i,row in enumerate(rows[start:start+3]):
                y=132+39*i
                d.rounded_rectangle((6,y,234,y+34),5,fill=c['card'])
                self.text35(d,12,y+10,row['name'],13,c['ink'],'lm',205)
                label='Connected' if row['connected'] else 'Paired' if row['paired'] else 'Available'
                self.text35(d,12,y+25,label+' · '+row['mac'],10,c['sub'],'lm',205)
                self.hit35(6,y,229,35,('device',row))
            if not rows:txt(157,'Scanning for devices…' if busy=='bt-scan' else 'No devices listed',13)
            if not rows:txt(178,'Keep Bluetooth open on your phone',10,c['sub'])
            if len(rows)>3:
                btn(6,251,40,30,'prev','‹');btn(194,251,40,30,'next','›')
                txt(265,f'{self.bt_offset+1}/{(len(rows)+2)//3}',10,c['sub'])
            else:
                txt(265,'Stopping scan…' if self.bt_stop_sent42 else self.settings_error or ('Select a device' if rows else 'Tap Scan or Pair from phone'),10,c['sub'])
        else:
            txt(100,'Bluetooth is off' if state=='no' else 'Checking adapter…' if self.wait else 'Adapter unavailable',16)
            txt(135,self.settings_error or 'Turn Bluetooth on to start',11,c['sub'])
            btn(6,190,228,40,'refresh','Refresh')
        self.nav35(im);self.task_capture(im);return im
    def gesture(self,a,b):
        if self.page!='SetBluetooth' or self.locked_view() or self.protected35():return super().gesture(a,b)
        self.guard()
        if self.pinmode:return
        tap=max(abs(a[0]-b[0]),abs(a[1]-b[1]))<23
        if not tap:return
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if self.bt_busy=='bt-incoming':
            if k=='bt42-accept' and self.bt_prompt and not self.bt_stop_sent42:
                self.bt_answer(True);self.bt_accepted42=True
            elif k=='bt42-reject' and self.bt_prompt:self.bt_answer(False)
            elif k in ('bt42-stop','Back','Home','Recent'):self.bt_stop42()
            return
        if self.bt_busy=='bt-scan':
            if k=='bt42-stop':self.bt_stop42()
            elif isinstance(k,tuple) and k[0]=='device' and not self.bt_stop_sent42:
                self.bt_select42=k[1]['mac'];self.bt_stop42()
            elif k in ('prev','next'):
                self.bt_offset=max(0,min(max(0,(len(self.bt_info.get('devices',[]))-1)//3),self.bt_offset+(1 if k=='next' else -1)))
            elif k in ('Back','Home','Recent'):self.bt_stop42()
            return
        if self.wait:return
        if k in ('bt-list','bt-scan','bt-incoming'):self.bt_offset=0;self.settings_request(k);return
        if k in ('prev','next'):
            self.bt_offset=max(0,min(max(0,(len(self.bt_info.get('devices',[]))-1)//3),self.bt_offset+(1 if k=='next' else -1)));return
        if isinstance(k,tuple) and k[0]=='device':
            self.bt_choice=k[1];self.page='BtDevice';self.settings_error='';return
        if k=='toggle':
            if self.bt_info.get('bluetooth')=='yes':self.settings_confirm_action('bt-off','Turn Bluetooth off?')
            else:self.settings_request('bt-on')
            return
        if k=='refresh':self.settings_request('bt-status');return
        if k=='Back':self.settings_back();return
        if k in ('Home','Recent'):self.page=k;return
        return super().gesture(a,b)




# Local, foreground-only Wi-Fi sharing. Browser endpoints expose only the
# chosen file or a single explicitly approved upload, not a filesystem.
import http.server as http43
import ipaddress as ip43
import secrets as secrets43
import html as html43
from urllib.parse import quote as quote43

WIFI_MAX43=512*1024*1024
WIFI_DIRS43=('Downloads','Documents','Pictures','Music','Videos')
WIFI_PRIVATE43=tuple(ip43.IPv4Network(s) for s in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))

def wifi_address43():
    # Inspect only directly connected physical network interfaces; do not
    # contact a remote host, start an access point, or open a firewall.
    try:
        reply=sp.check_output(['ip','-j','-4','address','show','up'],text=True,stderr=sp.DEVNULL,timeout=3)
        rows=json.loads(reply)
    except (OSError,ValueError,sp.SubprocessError):
        raise ValueError('Cannot check Wi-Fi address')
    choices=[]
    for row in rows:
        iface=str(row.get('ifname',''))
        if not re.fullmatch(r'(wlan[0-9]+|wlp[0-9A-Za-z]+|eth[0-9]+|en[a-z0-9]+)',iface):continue
        for item in row.get('addr_info',[]):
            if item.get('family')!='inet' or item.get('scope')!='global':continue
            try:
                ip=ip43.IPv4Address(item['local']);net=ip43.IPv4Network((ip,int(item['prefixlen'])),strict=False)
            except (KeyError,TypeError,ValueError):continue
            if 8<=net.prefixlen<=30 and any(net.subnet_of(p) for p in WIFI_PRIVATE43):
                choices.append((not iface.startswith('wl'),iface,str(ip),net))
    if not choices:raise ValueError('Connect PocketPi to a private Wi-Fi network first')
    _,_,ip,net=min(choices,key=lambda x:(x[0],x[1]))
    return ip,net

def wifi_clean_name43(value):
    if not isinstance(value,str):return 'received-file'
    name=''.join(c for c in value if c.isprintable() and c not in '/\\:').strip(' .')
    # Limit encoded byte length while retaining readable Unicode.
    while len(name.encode('utf-8','ignore'))>180:name=name[:-1]
    return name or 'received-file'

def wifi_safe_dir43(home):
    p=home
    for name in ('Downloads','WiFi'):
        p=p/name;p.mkdir(mode=0o700,exist_ok=True)
        if p.is_symlink() or not p.is_dir() or p.resolve()!=p:raise ValueError('Unsafe Downloads/WiFi folder')
    return p

def wifi_source43(home,path):
    p=Path(path)
    if not p.is_absolute() or p.resolve()!=p or not p.is_relative_to(home):raise ValueError('Invalid file location')
    parts=p.relative_to(home).parts
    if len(parts)<2 or parts[0] not in WIFI_DIRS43 or any(x.startswith('.') for x in parts):raise ValueError('Select a visible file in a media or document folder')
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or not 0<=st.st_size<=WIFI_MAX43:raise ValueError('Choose a regular file up to 512 MiB')
        return fd,st.st_size,p.name
    except BaseException:os.close(fd);raise

def wifi_commit43(temp,dest,name):
    name=wifi_clean_name43(name)
    for i in range(1000):
        final=dest/(name if not i else str(i)+'-'+name)
        try:os.link(temp,final,follow_symlinks=False);temp.unlink();return final
        except FileExistsError:continue
    raise ValueError('Too many files with the same name')

WIFI_PAGE43=r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>PocketPi file sharing</title><style>
:root{color-scheme:light dark;font-family:system-ui,sans-serif}*{box-sizing:border-box}body{background:#10272c;color:#edfafa;margin:0;min-height:100vh;display:grid;place-items:center;padding:20px}.panel{max-width:460px;width:100%;background:#193a40;border:1px solid #496c70;border-radius:18px;padding:24px}h1{font-size:24px;margin:0 0 8px}p{line-height:1.45;color:#d3e9e6}label{display:block;margin:16px 0 8px}input{width:100%;margin:8px 0 16px}button,a.action{background:#a9e1d5;color:#17342f;font-size:16px;font-weight:650;padding:13px 16px;border:0;border-radius:9px;display:block;text-align:center;text-decoration:none;width:100%;cursor:pointer}button:disabled{opacity:.5;cursor:default}progress{width:100%;height:12px;margin:10px 0}#status{min-height:44px;white-space:pre-wrap;overflow-wrap:anywhere}.file{overflow-wrap:anywhere;background:#10282c;padding:12px;border-radius:8px}.foot{font-size:12px;color:#b7d3cc}
</style></head><body><main class="panel"><h1>PocketPi</h1>@@BODY@@<p class="foot">Local HTTP connection. Only use on a trusted Wi-Fi network. Close the sharing screen on PocketPi to stop.</p></main>@@SCRIPT@@</body></html>"""
WIFI_UPLOAD_SCRIPT43=r"""<script>
const $=id=>document.getElementById(id), base=location.pathname.replace(/\/$/,'');
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
let busy=false;
$('go').addEventListener('click',async()=>{
 if(busy)return;const file=$('file').files[0];if(!file){$('status').textContent='Choose a file first.';return}
 if(file.size>536870912){$('status').textContent='Choose a file up to 512 MiB.';return}
 busy=true;$('go').disabled=true;$('file').disabled=true;$('progress').value=0;
 try{
  $('status').textContent='Requesting approval on PocketPi…';
  const res=await fetch(base+'/request',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:file.name,size:file.size}),cache:'no-store'});
  const data=await res.json();if(!res.ok)throw Error(data.message||'Request rejected.');
  for(let i=0;i<90;i++){
   await pause(500);
   const poll=await fetch(base+'/status/'+data.id,{cache:'no-store'});const status=await poll.json();
   if(!poll.ok)throw Error(status.message||'Session ended.');
   if(status.state==='approved'){
    $('status').textContent='Uploading…';
    await new Promise((ok,fail)=>{
     const x=new XMLHttpRequest();x.open('POST',base+'/upload/'+data.id);x.setRequestHeader('Content-Type','application/octet-stream');
     x.upload.onprogress=e=>{if(e.lengthComputable){$('progress').value=100*e.loaded/Math.max(1,e.total);$('status').textContent='Uploading '+Math.round($('progress').value)+'%';}};
     x.onload=()=>{let r={};try{r=JSON.parse(x.responseText)}catch(e){};if(x.status===200){$('progress').value=100;$('status').textContent=r.message||'File received.';ok();}else fail(Error(r.message||'Upload unsuccessful.'));};
     x.onerror=x.onabort=()=>fail(Error('Connection closed. Check PocketPi.'));
     x.send(file);
    });return;
   }
   if(status.state!=='approval')throw Error(status.message||'Transfer declined or expired.');
  }
  throw Error('Approval timed out.');
 }catch(e){$('status').textContent=e.message||'Connection closed. Check PocketPi.';}
 finally{busy=false;$('go').disabled=false;$('file').disabled=false;}
});
</script>"""

class WifiHTTP43(http43.ThreadingHTTPServer):
    daemon_threads=True
    block_on_close=False
    allow_reuse_address=False
    def __init__(self,address,session):
        self.session=session;self.slots=threading.BoundedSemaphore(4);self.client_lock=threading.Lock();self.clients=set()
        super().__init__(address,WifiHandler43)
    def process_request(self,request,client_address):
        if self.session.closed.is_set() or not self.session.peer_allowed(client_address[0]) or not self.slots.acquire(False):
            request.close();return
        with self.client_lock:self.clients.add(request)
        try:super().process_request(request,client_address)
        except BaseException:
            with self.client_lock:self.clients.discard(request)
            self.slots.release();request.close();raise
    def process_request_thread(self,request,client_address):
        try:super().process_request_thread(request,client_address)
        finally:
            with self.client_lock:self.clients.discard(request)
            self.slots.release()
    def handle_error(self,request,client_address):
        # A browser may disconnect before reading a denial or completion.
        if not isinstance(sys.exc_info()[1],OSError):print('Wi-Fi sharing request failed:',type(sys.exc_info()[1]).__name__,flush=True)
    def close_clients(self):
        with self.client_lock:clients=list(self.clients)
        for client in clients:
            try:client.shutdown(socket.SHUT_RDWR)
            except OSError:pass

class WifiSession43:
    def __init__(self,home,mode,path=None,address_provider=wifi_address43):
        self.home=home.resolve();self.mode=mode;self.lock=threading.RLock()
        self.token=secrets43.token_urlsafe(12);self.ticket='';self.peer='';self.closed=threading.Event()
        self.server=None;self.thread=None;self.closer=None;self.fd=None;self.rev=0
        self.deadline=time.monotonic()+180;self.finished_at=None;self.progress_at=0.;self.start_at=0.
        self.data=dict(state='waiting',message='',name='',total=0,bytes=0,speed=0)
        self.url='';self.origin='';self.net=None;self.dest=None
        if mode not in ('send','receive'):raise ValueError('Invalid transfer mode')
        if os.geteuid()==0:raise ValueError('Wi-Fi sharing requires the normal PocketPi user')
        try:
            ip,self.net=address_provider()
            if mode=='send':
                self.fd,n,name=wifi_source43(self.home,path)
                self.data.update(name=name,total=n)
            else:self.dest=wifi_safe_dir43(self.home)
            try:self.server=WifiHTTP43((ip,8765),self)
            except OSError:self.server=WifiHTTP43((ip,0),self)
            self.origin='http://'+ip+':'+str(self.server.server_address[1]);self.url=self.origin+'/'+self.token
            self.thread=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':.2},daemon=True)
            self.thread.start()
        except BaseException:
            if self.fd is not None:os.close(self.fd);self.fd=None
            if self.server:self.server.server_close()
            raise
    def peer_allowed(self,host):
        try:return ip43.IPv4Address(host) in self.net
        except (ValueError,TypeError):return False
    def snapshot(self):
        with self.lock:
            data=self.data.copy()
            data['seconds']=max(0,math.ceil(self.deadline-time.monotonic()))
            return data
    def update(self,**values):
        with self.lock:self.data.update(values);self.rev+=1
    def request(self,name,total,peer):
        with self.lock:
            if self.closed.is_set() or self.mode!='receive' or self.data['state']!='waiting' or time.monotonic()>=self.deadline:raise ValueError('Sharing is busy or closed')
            if type(total) is not int or not 0<=total<=WIFI_MAX43:raise ValueError('File exceeds the 512 MiB limit')
            if total+32*1024*1024>shutil.disk_usage(self.dest).free:raise ValueError('Not enough free storage')
            self.ticket=secrets43.token_urlsafe(12);self.peer=peer;self.deadline=time.monotonic()+35
            self.update(state='approval',name=wifi_clean_name43(name),total=total,peer=peer,bytes=0,speed=0)
            return self.ticket
    def status(self,ticket,peer):
        with self.lock:
            if not self.ticket or not hmac.compare_digest(ticket,self.ticket) or peer!=self.peer:raise ValueError('Invalid transfer request')
            return {k:self.data.get(k) for k in ('state','message')}
    def answer(self,accept):
        with self.lock:
            if self.data['state']!='approval' or self.closed.is_set():return
            if time.monotonic()>=self.deadline:self.finish('cancelled','Approval expired');return
            if accept:
                self.deadline=time.monotonic()+35;self.update(state='approved',message='Waiting for upload')
            else:self.finish('cancelled','File declined')
    def begin(self,ticket='',peer='',length=None):
        with self.lock:
            if self.closed.is_set() or time.monotonic()>=self.deadline:raise ValueError('Transfer session closed')
            if self.mode=='receive':
                if not self.ticket or not hmac.compare_digest(ticket,self.ticket) or peer!=self.peer or self.data['state']!='approved':raise ValueError('Upload not approved')
                if length!=self.data['total']:raise ValueError('File length changed')
                if self.dest.resolve()!=self.dest or self.dest.is_symlink():raise ValueError('Unsafe download directory')
                if length+32*1024*1024>shutil.disk_usage(self.dest).free:raise ValueError('Not enough free storage')
            else:
                if self.data['state']!='waiting' or self.fd is None:raise ValueError('Download already used')
                if os.fstat(self.fd).st_size!=self.data['total']:raise ValueError('Selected file changed')
            self.start_at=time.monotonic();self.deadline=self.start_at+20
            self.update(state='active',bytes=0,speed=0)
            return self.data.copy()
    def progress(self,done):
        with self.lock:
            if self.closed.is_set() or self.data['state']!='active':raise OSError('Transfer cancelled')
            now=time.monotonic();self.deadline=now+20
            self.data.update(bytes=done,speed=int(done/max(.1,now-self.start_at)))
            if now>=self.progress_at:self.rev+=1;self.progress_at=now+.25
    def finish(self,state,message):
        with self.lock:
            if self.data['state'] in ('complete','error','cancelled'):return
            self.finished_at=time.monotonic()
            self.update(state=state,message=message)
    def expire(self):
        with self.lock:
            now=time.monotonic()
            if self.finished_at is not None:
                if now-self.finished_at>=3:self.close(False)
            elif not self.closed.is_set() and now>=self.deadline:
                self.finish('cancelled','Sharing timed out')
                # Active sockets are closed immediately on a stalled session.
                self.close(False)
    def close(self,mark=True):
        with self.lock:
            if self.closed.is_set():return
            if mark:self.finish('cancelled','Sharing stopped')
            self.closed.set()
            server=self.server
            fd=self.fd;self.fd=None
            if fd is not None:
                try:os.close(fd)
                except OSError:pass
            if not server:return
            def stop():
                server.close_clients()
                server.shutdown()
                server.server_close()
            self.closer=threading.Thread(target=stop,daemon=True);self.closer.start()
    def shutdown(self):
        self.close()
        if self.closer:self.closer.join(timeout=3)
        if self.thread:self.thread.join(timeout=3)

class WifiHandler43(http43.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.0'
    server_version='PocketPi'
    sys_version=''
    def setup(self):
        self.request.settimeout(10)
        super().setup()
    def log_message(self,*args):pass
    def log_error(self,*args):pass
    @property
    def session(self):return self.server.session
    def auth(self):
        s=self.session
        if s.closed.is_set() or not s.peer_allowed(self.client_address[0]):return False
        if self.headers.get('Host','')!=s.origin.removeprefix('http://'):return False
        origin=self.headers.get('Origin')
        if origin and origin!=s.origin:return False
        return self.path=='/'+s.token or self.path.startswith('/'+s.token+'/')
    def headers43(self,status,content_type,n):
        self.send_response(status);self.send_header('Content-Type',content_type);self.send_header('Content-Length',str(n))
        self.send_header('Cache-Control','no-store');self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
    def reply(self,status,data,typ='application/json; charset=utf-8'):
        if not isinstance(data,bytes):data=json.dumps(data,ensure_ascii=True).encode()
        self.headers43(status,typ,len(data));self.end_headers();self.wfile.write(data)
    def deny(self,msg='Not found',code=404):
        self.reply(code,dict(message=msg))
    def length43(self):
        if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1:raise ValueError('Content length required')
        val=self.headers['Content-Length']
        if not re.fullmatch('[0-9]{1,10}',val):raise ValueError('Invalid content length')
        n=int(val)
        if n>WIFI_MAX43:raise ValueError('File exceeds the 512 MiB limit')
        return n
    def do_GET(self):
        if not self.auth():return self.deny()
        s=self.session;root='/'+s.token
        if self.path in (root,root+'/'):
            if s.mode=='receive':
                body='<p>Send a file to PocketPi.</p><label for="file">Choose a file</label><input type="file" id="file"><button id="go">Request transfer</button><progress id="progress" max="100" value="0"></progress><p id="status" role="status">The transfer starts after approval on PocketPi.</p>'
                script=WIFI_UPLOAD_SCRIPT43
            else:
                d=s.snapshot()
                body='<p>Receive a file from PocketPi.</p><p class="file">'+html43.escape(d['name'])+'<br>'+f"{d['total']/1048576:.2f} MiB"+'</p><a class="action" href="'+root+'/download">Download file</a><p>One download per session.</p>'
                script=''
            page=WIFI_PAGE43.replace('@@BODY@@',body).replace('@@SCRIPT@@',script).encode()
            return self.reply(200,page,'text/html; charset=utf-8')
        if self.path.startswith(root+'/status/') and s.mode=='receive':
            try:return self.reply(200,s.status(self.path[len(root+'/status/'):],self.client_address[0]))
            except ValueError as e:return self.deny(str(e),403)
        if self.path==root+'/download' and s.mode=='send':return self.download43()
        self.deny()
    def do_POST(self):
        if not self.auth():return self.deny()
        s=self.session;root='/'+s.token
        if s.mode!='receive':return self.deny()
        if self.path==root+'/request':
            try:
                n=self.length43()
                if n>2048 or self.headers.get_content_type()!='application/json':raise ValueError('Invalid file information')
                data=self.rfile.read(n)
                if len(data)!=n:raise ValueError('Request incomplete')
                meta=json.loads(data)
                if not isinstance(meta,dict) or not isinstance(meta.get('name'),str):raise ValueError('Invalid file information')
                ticket=s.request(meta['name'],meta.get('size'),self.client_address[0])
                return self.reply(200,dict(id=ticket))
            except (ValueError,OSError,TypeError) as e:return self.deny(str(e)[:150],400)
        if self.path.startswith(root+'/upload/'):
            return self.upload43(self.path[len(root+'/upload/'):])
        self.deny()
    def upload43(self,ticket):
        s=self.session;temp=None
        try:
            n=self.length43()
            if self.headers.get_content_type()!='application/octet-stream':raise ValueError('Invalid upload type')
            data=s.begin(ticket,self.client_address[0],n)
        except (ValueError,OSError) as e:return self.deny(str(e)[:150],403)
        try:
            fd,name=tempfile.mkstemp(prefix='.upload-',dir=s.dest);temp=Path(name)
            with os.fdopen(fd,'wb') as f:
                done=0
                while done<n:
                    if s.closed.is_set():raise OSError('Transfer cancelled')
                    chunk=self.rfile.read(min(65536,n-done))
                    if not chunk:raise OSError('Upload incomplete')
                    f.write(chunk);done+=len(chunk);s.progress(done)
                f.flush();os.fsync(f.fileno())
            with s.lock:
                if s.closed.is_set() or s.data['state']!='active':raise OSError('Transfer cancelled')
                if s.dest.resolve()!=s.dest or s.dest.is_symlink():raise OSError('Unsafe download directory')
                out=wifi_commit43(temp,s.dest,data['name']);temp=None
                s.finish('complete','Saved: '+out.name)
            self.reply(200,dict(message='Received: '+out.name))
        except (OSError,ValueError) as e:
            s.finish('error','Upload interrupted')
            try:self.deny('Upload interrupted',400)
            except OSError:pass
        finally:
            if temp:
                try:temp.unlink(missing_ok=True)
                except OSError:pass
    def download43(self):
        s=self.session;fd=None
        try:
            with s.lock:
                data=s.begin()
                fd=os.dup(s.fd)
        except (OSError,ValueError) as e:return self.deny(str(e)[:150],403)
        try:
            n=data['total']
            self.headers43(200,'application/octet-stream',n)
            self.send_header('Content-Disposition',"attachment; filename=\"PocketPi-file\"; filename*=UTF-8''"+quote43(wifi_clean_name43(data['name']),safe=''))
            self.end_headers()
            done=0
            while done<n:
                if s.closed.is_set():raise OSError('Transfer cancelled')
                chunk=os.pread(fd,min(65536,n-done),done)
                if not chunk:raise OSError('File changed during download')
                self.wfile.write(chunk);done+=len(chunk);s.progress(done)
            s.finish('complete','File sent')
        except (OSError,ValueError):s.finish('error','Download interrupted')
        finally:
            if fd is not None:os.close(fd)

class WifiShare43:
    def __init__(self,home):
        self.home=home;self.session=None;self.error='';self.address_provider=wifi_address43
    def start(self,mode,path=None):
        if self.session and not self.session.closed.is_set():return False
        self.error=''
        try:self.session=WifiSession43(self.home,mode,path,self.address_provider);return True
        except (OSError,ValueError,RuntimeError) as e:self.session=None;self.error=str(e)[:180];return False
    def stop(self):
        if self.session:self.session.close()
    def shutdown(self):
        if self.session:self.session.shutdown()




class Pocket43(Pocket42):
    def __init__(self,*args):
        super().__init__(*args)
        self.wifi43=WifiShare43(self.home);self.wifi_view43='menu';self.wifi_dir43=self.home;self.wifi_offset43=0
        self.wifi_file43=None;self.wifi_seen43=None;self.wifi_qr43=None;self.wifi_qr_url43=''
    def task_app(self,p):
        return 'Files' if p=='WifiShare43' else super().task_app(p)
    def task_safe_page(self,p):
        return 'FileList' if p=='WifiShare43' else super().task_safe_page(p)
    def capture_allowed36(self):
        return self.page!='WifiShare43' and super().capture_allowed36()
    def status_allowed37(self):
        return self.page!='WifiShare43' and super().status_allowed37()
    def connections41(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,35,'Connections',18,anchor='lm')
        rows=(('Wi-Fi','Wireless network','Wi-Fi'),('Bluetooth','Pair and manage devices','SetBluetooth'),
              ('Bluetooth sharing','Send and receive files','share41'),('Wi-Fi sharing','Transfer files over local Wi-Fi','wifi-share43'),('Terminal','Advanced network controls','Terminal'))
        for i,(label,desc,key) in enumerate(rows):
            y=51+i*46
            d.rounded_rectangle((5,y,234,y+41),5,fill=c['card'])
            self.text35(d,12,y+12,label,14,c['ink'],'lm',205)
            self.text35(d,12,y+29,desc,10,c['sub'],'lm',205)
            self.text35(d,225,y+20,'›',16,c['ink']);self.hit35(5,y,230,42,key)
        self.nav35(im);return im
    def wifi_open43(self):
        self.page='WifiShare43';self.wifi_view43='menu';self.wifi_offset43=0;self.wifi_file43=None
        self.guard()
    def wifi_items43(self):
        p=self.wifi_dir43
        if p==self.home:
            return [(p/name,True) for name in WIFI_DIRS43 if (p/name).is_dir() and not (p/name).is_symlink()]
        try:
            if p.resolve()!=p or not p.is_relative_to(self.home):return []
            items=[]
            for v in p.iterdir():
                if v.is_symlink() or v.name.startswith('.'):continue
                try:
                    st=v.lstat()
                    if stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode) and st.st_size<=WIFI_MAX43:items.append((v,stat.S_ISDIR(st.st_mode)))
                except OSError:pass
                if len(items)>=2000:break
            return sorted(items,key=lambda r:(not r[1],r[0].name.casefold()))
        except OSError:return []
    def wifi_qr_image43(self,url):
        if self.wifi_qr_url43==url:return self.wifi_qr43
        self.wifi_qr_url43=url;self.wifi_qr43=None
        try:
            import qrcode
            qr=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,border=4,box_size=1)
            qr.add_data(url);qr.make(fit=True);mat=qr.get_matrix()
            size=len(mat);scale=max(1,148//size)
            raw=Image.new('RGB',(size,size),'white');raw.putdata([(0,0,0) if v else (255,255,255) for row in mat for v in row])
            self.wifi_qr43=raw.resize((size*scale,size*scale),Image.Resampling.NEAREST)
        except (ImportError,ValueError,RuntimeError):pass
        return self.wifi_qr43
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'wifi43'):return changed
        session=self.wifi43.session
        if self.page!='WifiShare43' or self.pinmode or self.locked_view() or self.screen_blank or self.alarm or self.cal_notice:
            if session and not session.closed.is_set():self.wifi43.stop()
            if self.wifi_view43!='menu':
                self.wifi_view43='menu';self.wifi_file43=None
        if session:
            session.expire()
            data=session.snapshot()
            seen=(id(session),session.rev,data['seconds'] if data['state'] in ('waiting','approval','approved') else None)
            if seen!=self.wifi_seen43:self.wifi_seen43=seen;return True
        return changed
    def wifi_draw43(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'Wi-Fi sharing',18,anchor='lm');d.line((5,48,234,48),fill=c['line'])
        def txt(y,s,z=12,col=None):self.text35(d,120,y,s,z,col or c['ink'],maxw=228)
        def btn(x,y,w,h,key,label,active=False):self.panel35(im,d,x,y,w,h,key,label,active)
        def full(y,key,label,active=False):btn(6,y,228,38,key,label,active)
        view=self.wifi_view43
        if view=='menu':
            txt(71,'Connect both devices to the same Wi-Fi.',11,c['sub'])
            full(99,'wf-send','Send a file',True)
            full(146,'wf-receive','Receive a file')
            txt(205,'Open the link in your phone or PC browser.',10,c['sub'])
            txt(224,'Received files: Downloads/WiFi',11,c['sub'])
            txt(246,'Use only on a trusted local network.',10,c['sub'])
            txt(262,'One file · up to 512 MiB · HTTP',10,c['sub'])
        elif view=='files':
            txt(64,self.wifi_dir43.name if self.wifi_dir43!=self.home else 'Choose a folder')
            items=self.wifi_items43();pages=max(1,(len(items)+3)//4)
            self.wifi_offset43=max(0,min(self.wifi_offset43,pages-1))
            for i,(path,directory) in enumerate(items[self.wifi_offset43*4:self.wifi_offset43*4+4]):
                btn(6,79+i*38,228,34,('wf-file',path,directory),('▸ ' if directory else '')+path.name)
            if not items:txt(126,'No files found')
            btn(6,233,55,32,'wf-prev','‹');btn(179,233,55,32,'wf-next','›');txt(249,f'{self.wifi_offset43+1} / {pages}')
        elif view=='confirm':
            txt(75,'Share this file?',17)
            txt(110,self.wifi_file43.name if self.wifi_file43 else '',13)
            try:txt(131,f'{self.wifi_file43.stat().st_size/1048576:.2f} MiB',11,c['sub'])
            except OSError:pass
            txt(159,'Anyone with the private link',11,c['sub'])
            txt(175,'on this local network can download it.',11,c['sub'])
            full(198,'wf-start','Start sharing',True);full(242,'wf-back','Cancel')
        elif self.wifi43.session is None:
            txt(77,'Could not start sharing',17)
            for i,line in enumerate(textwrap.wrap(self.wifi43.error,width=31)[:5]):txt(109+i*17,line,12)
            full(230,'wf-back','Done')
        else:
            session=self.wifi43.session;data=session.snapshot();state=data['state']
            if state=='waiting':
                txt(61,'Scan or open this link' if self.wifi_qr_image43(session.url) else 'Open this link in a browser',12)
                txt(78,session.origin+'/',12,c['primary']);txt(91,session.token,12,c['primary'])
                qr=self.wifi_qr_image43(session.url)
                if qr:
                    im.paste(qr,((240-qr.width)//2,100))
                    txt(252,f'{data["seconds"]}s · '+('Download' if session.mode=='send' else 'Upload'),10,c['sub'])
                    btn(6,263,228,23,'wf-cancel','Stop sharing')
                else:
                    txt(115,'Enter both lines as one URL.',10,c['sub'])
                    txt(142,'Ready to download' if session.mode=='send' else 'Ready to receive',15)
                    if session.mode=='send':txt(165,data['name'],12)
                    txt(190,f'Expires in {data["seconds"]} seconds',12,c['sub'])
                    full(235,'wf-cancel','Stop sharing')
            elif state=='approval':
                txt(73,'Incoming file',17);txt(102,data['name'],13)
                txt(124,f'{data["total"]/1048576:.2f} MiB',12)
                txt(145,'From '+data.get('peer',''),11,c['sub'])
                btn(6,176,112,42,'wf-reject','Decline');btn(122,176,112,42,'wf-accept','Accept',True)
                txt(238,f'Approval expires in {data["seconds"]}s',11,c['sub'])
            elif state=='approved':
                txt(86,'Approved',17);txt(116,'Waiting for browser to upload…',12)
                txt(143,data['name'],12);txt(172,f'{data["seconds"]} seconds left',11,c['sub']);full(230,'wf-cancel','Cancel transfer')
            elif state=='active':
                txt(75,'Transferring…',17);txt(104,data['name'],12)
                total=max(1,data['total']);fraction=min(1,max(0,data['bytes']/total))
                d.rounded_rectangle((12,132,227,146),6,fill=c['line'])
                if fraction>0:d.rounded_rectangle((12,132,12+round(215*fraction),146),6,fill=c['primary'])
                txt(165,f'{fraction*100:.0f}% · {data["speed"]/1048576:.2f} MiB/s')
                txt(190,f'{data["bytes"]/1048576:.2f} / {data["total"]/1048576:.2f} MiB',11,c['sub'])
                full(230,'wf-cancel','Cancel transfer')
            else:
                txt(80,{'complete':'Transfer complete','cancelled':'Sharing stopped','error':'Transfer failed'}.get(state,'Wi-Fi sharing'),17)
                for i,line in enumerate(textwrap.wrap(data.get('message',''),width=32)[:5]):txt(115+i*18,line,12)
                if session.mode=='receive' and state=='complete':txt(200,'Downloads/WiFi',11,c['sub'])
                full(230,'wf-back','Done')
        self.nav35(im);return im
    def gesture(self,a,b):
        if self.page not in ('SetConnections','WifiShare43') or self.locked_view() or self.protected35():return super().gesture(a,b)
        self.guard()
        if self.pinmode:return
        if max(abs(a[0]-b[0]),abs(a[1]-b[1]))>=23:return super().gesture(a,b)
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
        if self.page=='SetConnections':
            if k=='wifi-share43':self.wifi_open43();return
            return super().gesture(a,b)
        if k in ('Home','Recent'):
            self.wifi43.stop();self.page=k;return
        if k in ('Back','wf-back'):
            if self.wifi_view43=='files' and self.wifi_dir43!=self.home:
                self.wifi_dir43=self.wifi_dir43.parent;self.wifi_offset43=0
            elif self.wifi_view43=='menu':
                self.wifi43.stop();self.page='SetConnections'
            else:
                self.wifi43.stop();self.wifi_view43='menu';self.wifi_file43=None
            return
        if k=='wf-send':
            self.wifi_view43='files';self.wifi_dir43=self.home;self.wifi_offset43=0;return
        if k=='wf-receive':
            self.wifi_view43='transfer';self.wifi43.start('receive');return
        if k=='wf-prev':self.wifi_offset43=max(0,self.wifi_offset43-1);return
        if k=='wf-next':self.wifi_offset43+=1;return
        if isinstance(k,tuple) and k[0]=='wf-file':
            path,directory=k[1:]
            if directory:self.wifi_dir43=path
            else:self.wifi_file43=path;self.wifi_view43='confirm'
            self.wifi_offset43=0;return
        if k=='wf-start' and self.wifi_file43:
            self.wifi_view43='transfer';self.wifi43.start('send',self.wifi_file43);return
        session=self.wifi43.session
        if k=='wf-accept' and session:session.answer(True);return
        if k=='wf-reject' and session:session.answer(False);return
        if k=='wf-cancel':self.wifi43.stop();return
        if a[1]<18:
            self.wifi43.stop();self.quick_open('WifiShare43');return




# Foreground screen recorder: one replaceable RGB frame, one encoder thread.
# No microphone, ALSA loopback, desktop capture, or background audio capture.
RECORD_FPS44=(5,8,12)
RECORD_QUALITY44={'Low':(30,8),'Standard':(25,5),'High':(20,3)}
RECORD_LIMIT44=15*60
RECORD_FRAME44=240*320*3
RECORD_RESERVE44=64*1024*1024

def record_dir44(home):
    p=home.resolve()
    for name in ('Videos','ScreenRecordings'):
        p=p/name;p.mkdir(mode=0o700,exist_ok=True)
        if p.is_symlink() or not p.is_dir() or p.resolve()!=p:raise ValueError('Unsafe recording folder')
    return p

class ScreenRecorder44:
    def __init__(self,home):
        self.home=home;self.lock=threading.RLock();self.worker=None;self.proc=None
        self.stop_event=threading.Event();self.frame_event=threading.Event();self.latest=None
        self.state='idle';self.message='';self.path=None;self.rev=0;self.started=0.
        self.fps=8;self.quality='Standard';self.frames=0;self.stop_reason=''
    @property
    def active(self):return self.state in ('starting','recording')
    @property
    def busy(self):return self.state in ('starting','recording','saving')
    def update(self,state=None,message=None):
        with self.lock:
            if state is not None:self.state=state
            if message is not None:self.message=message
            self.rev+=1
    def elapsed(self):
        with self.lock:return max(0,int(time.monotonic()-self.started)) if self.started and self.active else int(self.frames/max(1,self.fps))
    def start(self,fps=8,quality='Standard'):
        with self.lock:
            if self.busy or self.worker is not None and self.worker.is_alive():return False
            if fps not in RECORD_FPS44 or quality not in RECORD_QUALITY44:raise ValueError('Invalid recorder setting')
            ff=shutil.which('ffmpeg');probe=shutil.which('ffprobe')
            if not ff or not probe:
                self.update('error','Install ffmpeg in PuTTY');return False
            try:
                dest=record_dir44(self.home)
                if shutil.disk_usage(dest).free<RECORD_RESERVE44+1024*1024:raise ValueError('Not enough free storage')
                if os.geteuid()==0:raise ValueError('Start as the normal PocketPi user')
            except (OSError,ValueError) as e:
                self.update('error',str(e));return False
            self.stop_event=threading.Event();self.frame_event=threading.Event();self.latest=None
            self.fps=fps;self.quality=quality;self.frames=0;self.started=0.;self.path=None;self.stop_reason=''
            self.update('starting','Starting screen recorder')
            self.worker=threading.Thread(target=self.run,args=(ff,probe,dest,self.stop_event,self.frame_event,fps,quality),daemon=True)
            self.worker.start();return True
    def submit(self,image):
        # Called only after the displayed frame is committed to the LCD.
        # The UI never waits for the encoder and queued frames cannot grow.
        if not self.active or self.stop_event.is_set():return
        if image.mode!='RGB' or image.size!=(240,320):return
        frame=image.tobytes()
        if len(frame)!=RECORD_FRAME44:return
        with self.lock:
            if self.active and not self.stop_event.is_set():
                self.latest=frame;self.frame_event.set()
    def stop(self,reason='Stopped'):
        with self.lock:
            if not self.active:return
            self.stop_reason=reason;self.latest=None
            self.stop_event.set();self.frame_event.set();self.update('saving','Saving recording…')
    def run(self,ff,probe,dest,stop,first,fps,quality):
        proc=None;temp=None;published=False;frames=0
        try:
            # Probe the installed encoder, not a remote service. MPEG-4 video
            # is a fallback if this board's FFmpeg lacks libx264.
            enc=sp.check_output([ff,'-hide_banner','-encoders'],stderr=sp.STDOUT,timeout=6,text=True)
            crf,q=RECORD_QUALITY44[quality]
            if re.search(r'^\s*V\S*\s+libx264\s',enc,re.M):
                codec=['-c:v','libx264','-preset','ultrafast','-tune','zerolatency','-crf',str(crf),'-threads:v','1','-g',str(fps*2)]
            elif re.search(r'^\s*V\S*\s+mpeg4\s',enc,re.M):
                codec=['-c:v','mpeg4','-q:v',str(q),'-threads:v','1','-g',str(fps*2)]
            else:raise ValueError('No supported MP4 encoder')
            if not first.wait(5):raise ValueError('No display frame received')
            with self.lock:
                if stop.is_set() or self.latest is None:
                    self.update('idle','Recording cancelled');return
                frame=self.latest
            fd,name=tempfile.mkstemp(prefix='.record-',suffix='.mp4',dir=dest)
            os.close(fd);temp=Path(name)
            cmd=[ff,'-hide_banner','-nostdin','-loglevel','error','-y','-protocol_whitelist','file,pipe','-f','rawvideo','-pixel_format','rgb24','-video_size','240x320','-framerate',str(fps),'-i','pipe:0','-an','-sn','-dn','-filter_threads','1']+codec+['-pix_fmt','yuv420p','-movflags','+faststart','-f','mp4',str(temp)]
            nice=shutil.which('nice')
            if nice:cmd=[nice,'-n','8']+cmd
            proc=sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.DEVNULL,stderr=sp.DEVNULL,bufsize=0)
            with self.lock:
                self.proc=proc
                if not stop.is_set():
                    self.started=time.monotonic();self.update('recording','Recording')
            pfd=proc.stdin.fileno();os.set_blocking(pfd,False)
            started=time.monotonic();deadline=started;space_due=started;period=1/fps
            while not stop.is_set():
                now=time.monotonic()
                if now<deadline:
                    if stop.wait(deadline-now):break
                now=time.monotonic()
                if now-started>=RECORD_LIMIT44:
                    self.stop('15 minute limit');break
                if now>=space_due:
                    if shutil.disk_usage(dest).free<RECORD_RESERVE44:
                        self.stop('Low storage');break
                    space_due=now+5
                if proc.poll() is not None:raise ValueError('Encoder stopped unexpectedly')
                if now-deadline>1.5:
                    self.stop('Encoder is slow; use 5 FPS');break
                with self.lock:
                    if stop.is_set():break
                    if self.latest is not None:frame=self.latest
                # Complete each raw frame even if Stop is tapped mid-write.
                # Bound a blocked pipe; never make the UI wait on FFmpeg.
                view=memoryview(frame);until=time.monotonic()+3
                while view:
                    remaining=until-time.monotonic()
                    if remaining<=0:raise ValueError('Encoder too slow; try 5 FPS')
                    if not select.select([], [pfd], [], min(.2,remaining))[1]:
                        if proc.poll() is not None:raise ValueError('Encoder exited')
                        continue
                    try:n=os.write(pfd,view)
                    except BlockingIOError:continue
                    if n<=0:raise ValueError('Encoder stopped')
                    view=view[n:]
                frames+=1
                with self.lock:self.frames=frames
                deadline=started+frames*period
            self.update('saving','Saving recording…')
            proc.stdin.close()
            if proc.wait(timeout=15)!=0:raise ValueError('Encoder could not finish MP4')
            if frames<1:
                self.update('idle','Recording cancelled');return
            if dest.resolve()!=dest or dest.is_symlink() or not temp.is_file() or temp.stat().st_size<512:raise ValueError('Recording file incomplete')
            check=sp.check_output([probe,'-v','error','-protocol_whitelist','file,pipe','-select_streams','v:0','-show_entries','stream=width,height','-of','json',str(temp)],stderr=sp.DEVNULL,timeout=10)
            streams=json.loads(check).get('streams',[])
            if not streams or streams[0].get('width')!=240 or streams[0].get('height')!=320:raise ValueError('Recording could not be verified')
            name='ScreenRecording-'+time.strftime('%Y%m%d-%H%M%S')+'-'+uuid4().hex[:6]+'.mp4'
            final=dest/name
            os.link(temp,final,follow_symlinks=False);published=True
            with self.lock:self.path=final
            self.update('complete','Recording saved' if self.stop_reason in ('','Stopped') else 'Saved · '+self.stop_reason)
        except (OSError,ValueError,sp.SubprocessError) as e:
            self.update('error',str(e)[:140] or 'Recording failed')
        finally:
            if proc:
                if proc.stdin and not proc.stdin.closed:
                    try:proc.stdin.close()
                    except OSError:pass
                if proc.poll() is None:
                    try:proc.terminate();proc.wait(timeout=2)
                    except sp.TimeoutExpired:proc.kill();proc.wait()
                    except ProcessLookupError:pass
            if temp:
                try:temp.unlink(missing_ok=True)
                except OSError:pass
            with self.lock:self.proc=None;self.latest=None
    def shutdown(self):
        self.stop('App closed')
        worker=self.worker
        if worker and worker.is_alive():
            worker.join(timeout=20)
            if worker.is_alive():
                with self.lock:proc=self.proc
                if proc and proc.poll() is None:
                    try:proc.terminate()
                    except OSError:pass
                worker.join(timeout=3)




# Record ordinary local UI screens. Sensitive surfaces stop the recorder
# before their frames are offered to the encoder.
RECORD_PAGES44=frozenset(('Home','Apps','Calculator','CalcHistory','CalcUnits','Clock','Stopwatch','Timer','Calendar','CalDay','CalAgenda','Gallery','Music','Video','Settings','SetConnections','SetSound','SetDisplay','Appearance','SetDate','SetZones','SetCare','SetSystem','SetAbout','SetApps','AppInfo','SetSearch','App Store','Widgets36','Files','FileList'))

class Pocket44(Pocket43):
    alert_types=dict(Pocket43.alert_types,screenrec=('Video','Screen recording saved'))
    def __init__(self,*args):
        super().__init__(*args)
        self.rec44=ScreenRecorder44(self.home);self.rec_setup44=False
        self.rec_fps44=8;self.rec_quality44='Standard';self.rec_from44='Home'
        self.rec_seen44=None;self.rec_alert44=-1
    def record_allowed44(self,page=None):
        page=self.page if page is None else page
        if self.pinmode or self.locked_view() or self.screen_blank or self.alarm or self.cal_notice:return False
        if page=='Quick':
            return not (self.alert_mode or self.quick_confirm or self.rec_setup44) and self.rec_from44 in RECORD_PAGES44 and self.quick_return in RECORD_PAGES44
        return page in RECORD_PAGES44
    def record_frame44(self,im):
        rec=self.rec44
        if rec.active:
            if not self.record_allowed44():
                rec.stop('Private screen')
                return
            rec.submit(im)
    def quick_open(self,p=None):
        self.rec_from44=p if p is not None and p!='Quick' else self.page
        self.rec_setup44=False
        return super().quick_open(p)
    def quick_close(self):
        self.rec_setup44=False
        return super().quick_close()
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'rec44'):return changed
        w=self.rec44
        if self.rec_setup44 and (self.page!='Quick' or self.pinmode or self.locked_view() or self.screen_blank or self.alarm or self.cal_notice):
            self.rec_setup44=False;changed=True
        if w.active and not self.record_allowed44():w.stop('Private screen')
        seen=(w.rev,w.elapsed() if w.active else None)
        if seen!=self.rec_seen44:
            self.rec_seen44=seen;changed=True
            if w.state in ('complete','error') and self.rec_alert44!=w.rev:
                self.rec_alert44=w.rev
                self.toast36=w.message;self.toast_until36=time.monotonic()+4.0
                self.quick_msg=w.message
                if w.state=='complete':
                    try:self.post_alert('screenrec')
                    except OSError:pass
        return changed
    def record_options44(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'Screen recorder',18,anchor='lm')
        d.line((5,49,234,49),fill=c['line'])
        self.text35(d,8,67,'Frame rate (target)',13,c['ink'],'lm')
        for i,fps in enumerate(RECORD_FPS44):
            self.panel35(im,d,5+i*78,80,74,34,('rec44-fps',fps),str(fps)+' FPS',self.rec_fps44==fps)
        self.text35(d,8,134,'Quality',13,c['ink'],'lm')
        for i,quality in enumerate(RECORD_QUALITY44):
            self.panel35(im,d,5+i*78,147,74,34,('rec44-quality',quality),quality,self.rec_quality44==quality)
        self.text35(d,120,196,'240×320 MP4 · video only',11,c['sub'],maxw=228)
        self.text35(d,120,212,'Stops on private screens · max 15 min',10,c['sub'],maxw=228)
        self.text35(d,120,227,'Videos / ScreenRecordings',10,c['sub'])
        self.panel35(im,d,5,246,106,33,'rec44-back','Cancel')
        self.panel35(im,d,116,246,119,33,'rec44-start','Start recording',True)
        self.nav35(im);return im
    def quick35(self):
        if self.rec_setup44:return self.record_options44()
        im=super().quick35();d=NatureDraw(im,self.colors)
        self.buttons=[b for b in self.buttons if not (b[1]==249 and b[-1] in ('alerts','screenshot36','Power'))]
        im.paste(backdrop(self.light,self.accent).crop((0,248,240,277)),(0,248))
        labels=((5,55,'alerts','Alerts'),(63,59,'screenshot36','Screenshot'),(125,59,'rec44-record','Stop' if self.rec44.active else 'Saving' if self.rec44.state=='saving' else 'Record'),(187,48,'Power','Power'))
        for x,w,k,s in labels:
            self.panel35(im,d,x,249,w,26,k,s,self.rec44.active and k=='rec44-record')
        return im
    def draw(self):
        im=super().draw()
        if hasattr(self,'rec44') and self.rec44.active and self.record_allowed44():
            # A visible, persistent stop indicator even on full-screen video.
            im=im.copy();d=ImageDraw.Draw(im)
            d.rounded_rectangle((94,1,148,17),3,fill='#9a2029',outline='#ff999c')
            secs=self.rec44.elapsed();label=f'● {secs//60}:{secs%60:02d}'
            d.text((121,9),label,font=font(10),fill='#fff5f5',anchor='mm')
        return im
    def gesture(self,a,b):
        if self.locked_view() or self.pinmode or self.alarm or self.cal_notice or self.screen_blank:return super().gesture(a,b)
        dx,dy=b[0]-a[0],b[1]-a[1];tap=max(abs(dx),abs(dy))<23
        if tap and self.rec44.active and self.record_allowed44() and 93<=a[0]<150 and 0<=a[1]<18:
            self.rec44.stop();return
        if self.page=='Quick' and not (self.alert_mode or self.quick_confirm):
            k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
            if self.rec_setup44:
                if not tap:return
                if k in ('Back','rec44-back'):
                    self.rec_setup44=False;return
                if k in ('Home','Recent'):
                    self.rec_setup44=False;self.page=k;return
                if isinstance(k,tuple) and k[0]=='rec44-fps':
                    self.rec_fps44=k[1];return
                if isinstance(k,tuple) and k[0]=='rec44-quality':
                    self.rec_quality44=k[1];return
                if k=='rec44-start':
                    if self.rec_from44 not in RECORD_PAGES44 or self.quick_return not in RECORD_PAGES44:
                        self.rec_setup44=False;self.quick_msg='Recording unavailable here';return
                    if self.rec44.start(self.rec_fps44,self.rec_quality44):
                        self.quick_close()
                    else:
                        self.rec_setup44=False;self.quick_msg=self.rec44.message or 'Wait for recording to save'
                    return
                return
            if tap and k=='rec44-record':
                if self.rec44.active:self.rec44.stop();self.quick_msg='Saving recording…';return
                if self.rec44.busy:self.quick_msg='Saving recording…';return
                if self.rec_from44 not in RECORD_PAGES44 or self.quick_return not in RECORD_PAGES44:
                    self.quick_msg='Recording unavailable on this screen';return
                self.rec_setup44=True;return
        return super().gesture(a,b)
    def power_send(self):
        if hasattr(self,'rec44') and self.rec44.busy:
            self.rec44.stop('Power menu opened')
            self.power_action=None;self.page='Power';self.power_msg='Wait for recording to save'
            return
        return super().power_send()



# OTA: signed releases from the project's fixed GitHub directory. The UI has
# no root network access; the privileged broker independently revalidates bytes.
OTA45_URL='https://raw.githubusercontent.com/Musaiyaf/pocketpi-apps/main/firmware/'
OTA45_VERSION='3.18 Alpha 1'
OTA45_MAX=2**20
OTA46_BUILTIN_KEY=b'-----BEGIN PUBLIC KEY-----\nMIIBojANBgkqhkiG9w0BAQEFAAOCAY8AMIIBigKCAYEAk/ArBeVM8fjq1hW0Mk9F\ncV7LTLSpJLVD9yumP8Af5sr2VYb4YoQauQkqmzn39+ewOey41K6mN5TwTG85Rsy0\nMaQnG0MVaJ96LXUeSUv1YS5b3wP8nLv6K9KIDysArhcLaJrhBvg1YfHaotU/oEtx\ntm11tfZ+iZEK5HquurqptTSohJyJp/L/H99bucMB9X5F6T27TD6Z7nWcn18Nl3zS\nUq7v+10CcYJL/Ozbpng5l6IFBx7RtM8l/JzNhV/Nr3iTdcphRlqLMEExN84of1I2\njyGjZogM0y4beZYKtXFGsaCHyf/POpWuaZpX18fXANwmLE7PGAfqWlICjxMJ9cgQ\nkDfTK43BFiXldyFYJPCok83hBTTiEwpt5hiQ5bANLB6fZg/zgTfpn4Dt2QMPoQrl\nJuiCVjwsqx73UDSlIMZT/iJHp8PhzcmIpQhirJ6L2kWU9ettFz94pgyHYx5kCSxp\nY1moNVwlRbU8c/pmQjCCr48UmzNIPqBGKUULVi7Y/dQxAgMBAAE=\n-----END PUBLIC KEY-----\n'
def ota45_key():return BASE/'ota-public.pem'
def ota46_key_bytes():
    # A deliberately provisioned administrator key remains authoritative.
    # An absent key uses the public key embedded in the installed launcher.
    path=ota45_key()
    try:path.lstat()
    except FileNotFoundError:return OTA46_BUILTIN_KEY
    if not protected_build(path):raise ValueError('Invalid administrator OTA key')
    return ota45_read(path,4096)

def ota45_version(value):
    m=re.fullmatch(r'(\d{1,3})\.(\d{1,3}) Alpha (\d{1,3})',value or '')
    if not m:raise ValueError('Unsupported release version')
    return tuple(map(int,m.groups()))
def ota45_manifest(raw):
    if len(raw)>2048:raise ValueError('Manifest too large')
    obj=json.loads(raw)
    if not isinstance(obj,dict) or set(obj)!=set(('version','file','size','sha256')):raise ValueError('Invalid manifest')
    version=ota45_version(obj['version'])
    if obj['file']!='pocket%d%da%d.py'%version:raise ValueError('Invalid release filename')
    if type(obj['size']) is not int or not 0<obj['size']<=OTA45_MAX:raise ValueError('Invalid release size')
    if not isinstance(obj['sha256'],str) or not re.fullmatch('[0-9a-f]{64}',obj['sha256']):raise ValueError('Invalid SHA-256')
    return obj
def ota45_read(path,maxsize):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or not 0<st.st_size<=maxsize:raise ValueError('Invalid OTA file')
        data=f.read(maxsize+1)
        if len(data)!=st.st_size:raise ValueError('OTA file changed')
        return data
def ota45_verify(raw,sig):
    key=ota46_key_bytes()
    if not 0<len(sig)<=1024:raise ValueError('Invalid signature')
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'signature';p.write_bytes(sig)
        pub=Path(td)/'public.pem';pub.write_bytes(key)
        result=sp.run(['/usr/bin/openssl','dgst','-sha256','-verify',str(pub),'-signature',str(p)],input=raw,stdout=sp.PIPE,stderr=sp.PIPE,timeout=8)
    if result.returncode:raise ValueError('Release signature rejected')
    return ota45_manifest(raw)
def ota45_payload(info,data):
    if len(data)!=info['size'] or hashlib.sha256(data).hexdigest()!=info['sha256']:raise ValueError('Release SHA-256 mismatch')
    m=re.search(rb'PocketPi ([0-9]+\.[0-9]+ Alpha [0-9]+)',data)
    if not m or m[1].decode()!=info['version']:raise ValueError('Release version mismatch')
    compile(data,info['file'],'exec')
def ota45_paths(home):return tuple(home/n for n in ('.pocketpi-ota-manifest','.pocketpi-ota-signature','.pocketpi-ota-build'))
def ota45_stage(home,expected):
    if Path(__file__).resolve()!=ACTIVE or not protected_build(ACTIVE):raise ValueError('Install this firmware first')
    if not isinstance(expected,str) or not re.fullmatch('[0-9a-f]{64}',expected):raise ValueError('Invalid approval')
    with open('/run/pocketpi-update.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        a,b,c=ota45_paths(home)
        info=ota45_verify(ota45_read(a,2048),ota45_read(b,1024))
        if info['sha256']!=expected:raise ValueError('Approved release changed')
        if ota45_version(info['version'])<=ota45_version(release_info(ACTIVE)):raise ValueError('Release is not newer')
        payload=ota45_read(c,OTA45_MAX);ota45_payload(info,payload)
        put_launcher(STAGED,payload)
        update_status('Online build approved',100,info['version'])
    return 'Verified and staged. Select Install approved.'
class OTA45Redirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError('Unexpected update redirect')
class OTA45:
    def __init__(self,home):
        self.home=home;self.worker=None;self.state='idle';self.progress=0;self.message='Check for a signed release';self.info=None;self.rev=0
        self.cancelled=threading.Event()
    def set(self,state,msg,progress=None):
        self.state=state;self.message=msg
        if progress is not None:self.progress=progress
        self.rev+=1
    @property
    def busy(self):return self.worker is not None and self.worker.is_alive()
    def fetch(self,name,limit,progress=False):
        url=OTA45_URL+name+'?request='+str(time.time_ns());deadline=time.monotonic()+45
        with build_opener(OTA45Redirect()).open(Request(url,headers={'User-Agent':'PocketPi OTA','Accept-Encoding':'identity','Cache-Control':'no-cache','Pragma':'no-cache'}),timeout=8) as r:
            if r.geturl()!=url or r.headers.get('Content-Encoding','identity').lower()!='identity':raise ValueError('Invalid release response')
            result=bytearray()
            while True:
                if self.cancelled.is_set() or time.monotonic()>deadline:raise ValueError('Download cancelled or timed out')
                part=r.read(min(16384,limit+1-len(result)))
                if not part:break
                result.extend(part)
                if len(result)>limit:raise ValueError('Release exceeds limit')
                if progress:self.set('downloading','Downloading verified release',min(99,len(result)*100//limit))
            return bytes(result)
    def start(self,download=False):
        if self.busy:return
        self.cancelled.clear();self.set('downloading' if download else 'checking','Checking signed manifest',0)
        self.worker=threading.Thread(target=self.run,args=(download,),daemon=True);self.worker.start()
    def run(self,download):
        tmp=None
        try:
            ota46_key_bytes()
            raw=self.fetch('manifest.json',2048);sig=self.fetch('manifest.sig',1024);info=ota45_verify(raw,sig)
            if ota45_version(info['version'])<=ota45_version(OTA45_VERSION):
                self.info=info;self.set('current','Already up to date',100);return
            if not download:self.info=info;self.set('available','Signed update available',0);return
            if self.info!=info:raise ValueError('Release changed; check again')
            payload=self.fetch(info['file'],info['size'],True);ota45_payload(info,payload)
            for path,data in zip(ota45_paths(self.home),(raw,sig,payload)):
                with tempfile.NamedTemporaryFile(dir=self.home,delete=False) as f:
                    tmp=Path(f.name);f.write(data);f.flush();os.fsync(f.fileno())
                os.replace(tmp,path);tmp=None
            self.set('ready','Download verified',100)
        except Exception as exc:
            if self.cancelled.is_set():self.set('idle','Update cancelled',0)
            else:self.set('error',str(exc)[:100],0)
        finally:
            if tmp:tmp.unlink(missing_ok=True)
    def close(self):
        self.cancelled.set()
        if self.worker:self.worker.join(1)

class Pocket45(Pocket44):
    alert_types=dict(Pocket44.alert_types,otaavailable=('Update','Firmware update available'),otaready=('Update','Firmware downloaded'),otaerror=('Update','Update check failed'),download45=('Browser','Download finished'),transfer45=('Files','Transfer finished'))
    def __init__(self,*args):
        super().__init__(*args)
        self.ota45=OTA51(self.home);self.ota_seen45=-1;self.ota_pending45=False
        self.alert_expanded45=None;self.transfer_seen45={};self.progress_seen45=None
    def settings_result(self,r):
        super().settings_result(r)
        if getattr(self,'ota_pending45',False):
            self.ota_pending45=False
            self.ota45.set('staged' if r.get('ota45') else 'error',self.settings_error or 'Stage failed',100 if r.get('ota45') else 0)
    def progress45(self):
        rows=[]
        o=self.ota45
        if o.state in ('checking','downloading'):rows.append(('Firmware update',o.progress))
        d=self.download30
        if d.busy:rows.append(('Browser download',min(100,d.received*100//d.total) if d.total else None))
        sh=self.share41.data
        if sh.get('state')=='active':rows.append(('Bluetooth transfer',min(100,int(sh.get('bytes',0))*100//max(1,int(sh.get('total',0)))) if sh.get('total') else None))
        wf=self.wifi43.session
        if wf:
            data=wf.snapshot()
            if data.get('state') in ('active','transferring'):rows.append(('Wi-Fi transfer',min(100,int(data.get('bytes',0))*100//max(1,int(data.get('total',0)))) if data.get('total') else None))
        return rows
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'ota45'):return changed
        o=self.ota45
        if o.rev!=self.ota_seen45:
            self.ota_seen45=o.rev;changed=True
            key={'available':'otaavailable','ready':'otaready','error':'otaerror'}.get(o.state)
            if key:self.post_alert(key)
        if self.ota_pending45 and not self.wait and not self.settings_pending:
            self.ota_pending45=False;o.set('error','Approval failed',0)
        states={'browser':(self.download30.busy,self.download30.status),'bt':(bool(self.share41.proc),self.share41.data.get('state'))}
        wf=self.wifi43.session
        states['wifi']=(id(wf),wf.snapshot().get('state')) if wf else (None,None)
        for key,state in states.items():
            old=self.transfer_seen45.get(key);self.transfer_seen45[key]=state
            if old and state!=old:
                if key=='browser' and old[0] and not state[0] and str(state[1]).lower().startswith(('saved','complete','downloaded')):self.post_alert('download45');changed=True
                if key!='browser' and state[1]=='complete':self.post_alert('transfer45');changed=True
        if self.page=='Quick' and self.alert_mode:
            progress=self.progress45()
            if progress!=self.progress_seen45:self.progress_seen45=progress;changed=True
        return changed
    def update_online45(self):
        im,d=self.page40();c=self.colors;o=self.ota45
        self.text35(d,120,34,'Online update',18)
        self.text35(d,120,59,'Installed: '+OTA45_VERSION,12)
        self.text35(d,120,79,o.info['version'] if o.info else 'Signed GitHub releases',14,c['accent'])
        for i,line in enumerate(textwrap.wrap(o.message,width=31)[:3]):self.text35(d,120,110+i*17,line,12,maxw=224)
        d.rounded_rectangle((10,168,229,180),5,fill=c['card'])
        if o.progress:d.rounded_rectangle((10,168,10+int(219*o.progress/100),180),5,fill=c['accent'])
        self.text35(d,120,194,str(o.progress)+'%',11,c['sub'])
        if o.busy:self.panel35(im,d,5,211,230,32,'ota-cancel','Cancel')
        elif o.state=='available':self.panel35(im,d,5,211,230,32,'ota-download','Download')
        elif o.state=='ready':self.panel35(im,d,5,211,230,32,'ota-stage','Approve signed release')
        elif o.state=='staged':self.panel35(im,d,5,211,230,32,'ota-local','Install approved')
        else:self.panel35(im,d,5,211,230,32,'ota-check','Check for updates')
        self.panel35(im,d,5,250,230,30,'ota-local','Local updates / rollback')
        self.nav35(im);return im
    def draw(self):
        if self.page=='Quick' and self.alert_mode and not (self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank):
            self.tick();self.guard()
            if not (self.pinmode or self.locked_view()):
                self.map35=None;self.raw35=[];self.physical35=[]
                im,d=self.page40()
                return self.draw_alerts(im,d,None,None)
        if self.page=='Updates' and self.update_tab=='online' and not (self.pinmode or self.alarm or self.cal_notice or self.screen_blank):
            self.tick();self.guard()
            if not (self.pinmode or self.locked_view()):
                self.map35=None;self.raw35=[];self.physical35=[]
                return self.update_online45()
        im=super().draw()
        if self.page=='Updates' and self.update_tab=='main' and not (self.update_confirm or self.pinmode or self.alarm or self.cal_notice):
            d=NatureDraw(im,self.colors);self.panel35(im,d,6,247,228,29,'ota-online','Online updates')
        return im
    def gesture(self,a,b):
        if self.page=='Updates' and not (self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank):
            if max(abs(a[0]-b[0]),abs(a[1]-b[1]))<23:
                k=next((k for l,t,r,h,k in reversed(self.buttons) if l<=a[0]<r and t<=a[1]<h),None)
                if k=='confirm' and self.update_confirm and (self.rec44.busy or self.download30.busy or self.ota45.busy or self.share41.proc or (self.wifi43.session and not self.wifi43.session.closed.is_set())):
                    self.update_confirm=None;self.settings_error='Finish active transfers or recording';return
                if k=='ota-online':self.update_tab='online';return
                if self.update_tab=='online':
                    if k in ('Back','ota-local'):self.update_tab='main';self.update_refreshed=0;return
                    if k in ('Home','Recent'):self.page=k;return
                    if k=='ota-check':self.ota45.start();return
                    if k=='ota-download':self.ota45.start(True);return
                    if k=='ota-cancel':self.ota45.cancelled.set();return
                    if k=='ota-stage' and not self.wait and not self.settings_pending and self.ota45.state=='ready':
                        if self.sec and self.sec.get('apps'):self.ota45.set('error','Protected app locks active');return
                        self.settings_request('ota45-stage',sha=self.ota45.info['sha256'])
                        self.ota_pending45=self.settings_pending;return
                    return
            elif self.update_tab=='online':return
        return super().gesture(a,b)
    def alert_input(self,k,tap,dx,dy):
        if tap and isinstance(k,tuple) and k[0]=='card':
            self.alert_expanded45=None if self.alert_expanded45 is k[1] else k[1];return
        self.alert_expanded45=None
        return super().alert_input(k,tap,dx,dy)
    def draw_alerts(self,im,d,txt,btn):
        # Native 240x320 layout, no overlay onto navigation or other panels.
        c=self.colors;self.buttons=[];self.status35(im)
        self.text35(d,8,34,'Notifications',18,anchor='lm')
        self.panel35(im,d,177,22,58,25,'Back','Close')
        for i,(key,label) in enumerate((('active','Active'),('history','History'))):
            self.panel35(im,d,5+i*116,51,114,28,key,label,self.alert_mode==key)
        rows=self.alert_rows();progress=self.progress45() if self.alert_mode=='active' else []
        if self.alert_expanded45 is not None and not any(r is self.alert_expanded45 for r in rows):self.alert_expanded45=None
        if self.alert_expanded45 is not None:
            row=self.alert_expanded45;title,body=self.alert_types[row[0]]
            self.text35(d,120,103,title,17)
            for i,line in enumerate(textwrap.wrap(body,width=30)):self.text35(d,120,132+18*i,line,13)
            self.text35(d,120,190,time.strftime('%d %b %Y %H:%M',time.localtime(row[1])),12,c['sub'])
            self.panel35(im,d,5,220,110,32,('card',row),'Collapse')
            if row[2]:self.panel35(im,d,120,220,115,32,('dismiss',row),'Dismiss')
        elif progress:
            for i,(label,pct) in enumerate(progress[:3]):
                y=84+i*28;self.text35(d,8,y+7,label,11,anchor='lm',maxw=170)
                self.text35(d,232,y+7,'…' if pct is None else str(pct)+'%',11,c['sub'],'rm')
                d.rounded_rectangle((8,y+16,232,y+21),2,fill=c['card'])
                if pct:d.rounded_rectangle((8,y+16,8+int(224*pct/100),y+21),2,fill=c['accent'])
            # Show up to three notification rows beneath current transfers.
        if self.alert_expanded45 is None:
            start=84+28*min(3,len(progress));height=max(24,(246-start)//3)
            for i,row in enumerate(rows[self.alert_offset:self.alert_offset+3]):
                y=start+i*height;title,body=self.alert_types[row[0]]
                d.rounded_rectangle((5,y,234,y+height-3),5,fill=c['card'])
                self.text35(d,11,y+9,title,12,c['ink'],'lm',149)
                self.text35(d,184,y+9,time.strftime('%H:%M',time.localtime(row[1])),10,c['sub'],'rm')
                if height>=42:self.text35(d,11,y+height-17,body,11,c['sub'],'lm',172)
                self.hit35(5,y,185,height-2,('card',row))
                if row[2]:self.panel35(im,d,193,y+2,39,height-6,('dismiss',row),'×')
            if not rows:self.text35(d,120,min(225,start+30),'All caught up' if self.alert_mode=='active' else 'No dismissed alerts',13,c['sub'])
        self.panel35(im,d,5,253,52,28,'newer','‹')
        self.panel35(im,d,61,253,118,28,'clear' if self.alert_mode=='active' else 'active','Clear all' if self.alert_mode=='active' else 'Active')
        self.panel35(im,d,183,253,52,28,'older','›')
        # All actual panel actions are handled by the existing alert dispatcher.
        self.text35(d,120,304,'Back',12,c['ink']);self.hit35(0,288,240,32,'Back')
        return im


# Read-only diagnostics and opt-in UI power saving; never change thermal limits,
# radio settings, CPU frequency, or hardware backlight from this feature.
SAVER46_PAGES=frozenset(('Home','Apps','Settings','SetCare','SetDisplay','Appearance','Saver46','Diagnostics46','Lock'))
DIAG46_SERVICES=('pocketpi04.service','NetworkManager.service','bluetooth.service','alsa-restore.service')
def diag46_services():
    try:
        result=sp.run(['/usr/bin/systemctl','show','--no-pager','--property=Id,LoadState,ActiveState',*DIAG46_SERVICES],
                      stdout=sp.PIPE,stderr=sp.DEVNULL,text=True,timeout=5)
        found={}
        for block in result.stdout.split('\n\n'):
            fields=dict(line.split('=',1) for line in block.splitlines() if '=' in line)
            if fields.get('Id') in DIAG46_SERVICES:
                found[fields['Id']]=fields.get('ActiveState','Unknown') if fields.get('LoadState')=='loaded' else 'Not available'
        return {k:found.get(k,'Unavailable') for k in DIAG46_SERVICES}
    except (OSError,sp.SubprocessError):return dict.fromkeys(DIAG46_SERVICES,'Unavailable')
class Diagnostics46:
    def __init__(self):
        self.monitor=SystemMonitor();self.services={};self.worker=None;self.rev=0;self.checked=None
    @property
    def busy(self):return self.worker is not None and self.worker.is_alive()
    def refresh(self):
        if self.busy:return
        self.worker=threading.Thread(target=self.run,daemon=True);self.worker.start()
    def run(self):
        self.services=diag46_services();self.checked=time.monotonic();self.rev+=1
    def close(self):
        if self.worker:self.worker.join(.2)

class Pocket46(Pocket45):
    settings_pages=Pocket45.settings_pages+('Diagnostics46','Saver46')
    # Search icons are selected from existing built-in settings icons.
    entries3=Pocket45.entries3+(('Diagnostics46','Diagnostics','temperature health cpu ram storage service'),('Saver46','Power saving','battery power dim idle'))
    def __init__(self,*args):
        super().__init__(*args)
        self.prefs['saver46']=bool(self.prefs.get('saver46',False))
        self.saver_dim46=False;self.saver_blanked46=False
        self.diag46=Diagnostics46();self.diag_tab46=0;self.diag_rev46=-1
        self.care_page46=0
    def saver_safe46(self):
        return (self.page in SAVER46_PAGES and not (self.alarm or self.cal_notice or self.pinmode or self.wait or self.bt_busy
                or self.rec44.busy or self.ota45.busy or self.download30.busy or self.backup26.busy or self.fmjob
                or self.share41.proc or (self.wifi43.session and not self.wifi43.session.closed.is_set())))
    def saver_on46(self):return self.prefs.get('saver46',False)
    def saver_set46(self,value):
        old=self.prefs.copy();self.prefs['saver46']=bool(value)
        if not self.settings_save():self.prefs=old;return
        self.saver_dim46=False;self.saver_blanked46=False;self.last_touch=time.monotonic()
    def display_idle(self):
        changed=super().display_idle()
        if not hasattr(self,'saver_dim46'):return changed
        idle=time.monotonic()-self.last_touch
        safe=self.saver_on46() and self.saver_safe46()
        dim=bool(safe and idle>=15 and not self.screen_blank)
        if safe and idle>=60 and not self.screen_blank:
            self.screen_blank=True;self.saver_blanked46=True;changed=True;dim=False
        # If an alarm or a transfer needs the screen, remove only our own blank.
        if self.saver_blanked46 and not safe:
            self.saver_blanked46=False
            if self.screen_blank and not self.pinmode:
                self.screen_blank=False;changed=True
        if dim!=self.saver_dim46:self.saver_dim46=dim;changed=True
        return changed
    def touch_activity(self):
        dim=getattr(self,'saver_dim46',False)
        self.saver_dim46=False;self.saver_blanked46=False
        return super().touch_activity() or dim
    def display_frame(self,im):
        if getattr(self,'saver_dim46',False) and not self.screen_blank:
            level=min(self.prefs['brightness'],45)
            return im.point(brightness_table(level))
        return super().display_frame(im)
    def may_animate(self):
        return not self.saver_on46() and super().may_animate()
    def static_delay46(self):
        return 4.0 if self.saver_on46() and self.saver_safe46() else 2.0
    def idle_delay46(self,video_input):
        if self.page=='Zero' or video_input:return .006
        if self.screen_blank:return .025
        return .025 if self.saver_on46() and self.saver_safe46() else .012
    def tick(self):
        changed=super().tick()
        if hasattr(self,'diag46') and self.diag_rev46!=self.diag46.rev:
            self.diag_rev46=self.diag46.rev;changed=True
        return changed
    def settings_back(self):
        if self.page in ('Diagnostics46','Saver46'):
            self.page='SetCare';self.settings_error='';return
        return super().settings_back()
    def care46(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'Device care',18,anchor='lm')
        rows=(('Diagnostics46','Diagnostics','Live health and service checks'),('Saver46','Power saving','Enabled' if self.saver_on46() else 'Disabled'),('Updates','Update Center','Online updates and rollback'),
              ('Profiles','CPU power mode','Governor and temperature'),('SetProcesses','Process manager','CPU, RAM and sessions'),('BackupRecovery','Backup & recovery','Local and USB archives'),
              ('Security','Security','Screen PIN and app locks'),('Storage','Storage','Large files and cache'),('SetSystem','System information','Hardware and software'))
        for i,(key,name,detail) in enumerate(rows[self.care_page46*6:self.care_page46*6+6]):
            y=49+i*33
            d.rounded_rectangle((5,y,234,y+30),5,fill=c['card'])
            self.text35(d,12,y+9,name,13,c['ink'],'lm',207)
            self.text35(d,12,y+23,detail,10,c['sub'],'lm',207)
            self.text35(d,226,y+15,'›',16,c['ink']);self.hit35(5,y,230,31,key)
        self.panel35(im,d,5,251,52,28,'care-prev','‹')
        self.text35(d,120,265,str(self.care_page46+1)+' / 2',12,c['sub'])
        self.panel35(im,d,183,251,52,28,'care-next','›')
        self.nav35(im);self.task_capture(im);return im
    def saver_draw46(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'Power saving',18,anchor='lm')
        on=self.saver_on46()
        self.panel35(im,d,6,51,228,40,'saver-toggle','Power saving: '+('On' if on else 'Off'),on)
        for y,title,desc in ((104,'Idle dimming','45% maximum after 15 seconds'),(146,'Idle screen','Black screen after 60 seconds'),(188,'Less UI activity','Slower idle refresh, no transitions')):
            self.text35(d,9,y,title,14,c['ink'],'lm')
            self.text35(d,9,y+18,desc,11,c['sub'],'lm',224)
        self.text35(d,120,229,'Only on idle system screens',11,c['sub'])
        self.text35(d,120,244,'Audio, video and transfers unchanged',10,c['sub'])
        self.panel35(im,d,6,254,228,26,'saver-profile','CPU power mode')
        self.nav35(im);return im
    def diag_draw46(self):
        im,d=self.page40();c=self.colors;w=self.diag46
        self.text35(d,8,34,'Diagnostics',18,anchor='lm')
        for i,(key,label) in enumerate(((0,'System'),(1,'Services'))):
            self.panel35(im,d,5+i*116,49,114,29,('diag-tab',key),label,self.diag_tab46==key)
        def row(y,label,value,colour=None):
            d.rounded_rectangle((5,y,234,y+29),4,fill=c['card'])
            self.text35(d,11,y+15,label,12,c['ink'],'lm',102)
            self.text35(d,228,y+15,str(value),12,colour or c['sub'],'rm',119)
        if self.diag_tab46==0:
            v=w.monitor.get();avail,total,temp,storage=(v.get(k) for k in ('avail','total','temp','storage'))
            t='Unavailable' if temp is None else f'{temp:.1f} °C'
            row(83,'CPU temperature',t,c['hot'] if temp is not None and temp>=75 else None)
            row(116,'CPU usage','Sampling…' if v.get('cpu') is None else str(v['cpu'])+'%')
            row(149,'RAM used',f'{total-avail} / {total} MiB' if total and avail is not None else 'Unavailable')
            row(182,'Storage free',f'{storage.free/2**30:.2f} GiB' if storage else 'Unavailable')
            row(215,'Uptime',f'{v.get("uptime",0)//3600}h {v.get("uptime",0)//60%60}m')
            self.text35(d,120,263,'Live readings · no stress test',11,c['sub'])
        else:
            for i,(svc,label) in enumerate(zip(DIAG46_SERVICES,('PocketPi','NetworkManager','Bluetooth','ALSA restore'))):
                value=w.services.get(svc,'Checking…' if w.busy else 'Not checked')
                row(83+i*33,label,value,c['good'] if value=='active' else None)
            pcm=settings_read('/proc/asound/cards')
            row(215,'PocketPi I2S','Detected' if 'PocketPiI2S' in pcm else 'Not detected')
            self.panel35(im,d,5,253,230,28,'diag-refresh','Checking…' if w.busy else 'Refresh services')
        self.nav35(im);return im
    def draw(self):
        if self.page in ('SetCare','Diagnostics46','Saver46') and not (self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank):
            self.tick();self.guard()
            if not (self.pinmode or self.locked_view()):
                self.map35=None;self.raw35=[];self.physical35=[]
                if self.page=='SetCare':return self.care46()
                if self.page=='Saver46':return self.saver_draw46()
                return self.diag_draw46()
        return super().draw()
    def gesture(self,a,b):
        p=self.page
        if p in ('SetCare','Diagnostics46','Saver46') and not (self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank):
            self.guard()
            if not self.pinmode and max(abs(a[0]-b[0]),abs(a[1]-b[1]))<23:
                k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
                if p=='SetCare':
                    if k in ('care-prev','care-next'):self.care_page46=0 if k=='care-prev' else 1;return
                    if k=='Diagnostics46':self.page=k;self.diag_tab46=0;self.diag46.monitor=SystemMonitor();return
                    if k=='Saver46':self.page=k;return
                else:
                    if k=='Back':self.settings_back();return
                    if k in ('Home','Recent'):self.page=k;return
                    if k=='saver-toggle':self.saver_set46(not self.saver_on46());return
                    if k=='saver-profile':self.page='Profiles';self.action=None;self.settings_error='';return
                    if isinstance(k,tuple) and k[0]=='diag-tab':
                        self.diag_tab46=k[1]
                        if k[1]==1 and self.diag46.checked is None:self.diag46.refresh()
                        return
                    if k=='diag-refresh':self.diag46.refresh();return
        before=self.page
        result=super().gesture(a,b)
        if self.page=='SetCare' and before=='Settings':self.care_page46=0
        if self.page=='Diagnostics46' and before!=self.page:self.diag_tab46=0
        return result


class Pocket47(Pocket46):
    """One-screen updater; user approves a specific signed release once."""
    def __init__(self,*args):
        super().__init__(*args)
        self.ota_consent47=None;self.ota_inflight47=False;self.ota_since47=0
        self.ota_banner47='';self.ota_entered47=False
    def display_idle(self):
        if hasattr(self,'ota_inflight47') and self.page=='Updates' and not (self.sec or self.pinmode or self.alarm or self.cal_notice) and (self.ota45.busy or self.ota_inflight47):
            self.last_touch=time.monotonic()
        return super().display_idle()
    def ota_safe47(self):
        if self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank:
            return 'Unlock PocketPi and finish alerts first'
        if self.sec and self.sec.get('apps'):return 'Protected app locks active'
        if self.rec44.busy or self.download30.busy or self.share41.proc or self.backup26.busy or self.fmjob or (self.wifi43.session and not self.wifi43.session.closed.is_set()):
            return 'Finish recording, transfers or backup first'
        if self.wait or self.settings_pending:return 'Another request is running'
        return ''
    def ota_cancel47(self):
        self.ota_consent47=None
        if self.ota45.busy:self.ota45.cancelled.set()
    def ota_check47(self):
        if self.ota45.busy or self.ota_inflight47:return
        self.ota_consent47=None;self.ota_banner47='';self.ota45.start()
    def ota_accept47(self):
        o=self.ota45
        if o.busy or self.ota_inflight47 or o.state not in ('available','ready') or not o.info:return
        error=self.ota_safe47()
        if error:self.ota_banner47=error;return
        self.ota_banner47='';self.ota_consent47=o.info['sha256']
        if o.state=='available':o.start(True)
        # If already downloaded, tick will revalidate and schedule it.
    def settings_result(self,r):
        pending=getattr(self,'ota_inflight47',False)
        super().settings_result(r)
        if pending and self.ota45.state=='preparing47':
            if r.get('ota47') is True:
                self.ota45.set('installing47','Restarting to install update',100)
                self.ota_since47=time.monotonic()
            else:
                self.ota_inflight47=False
                self.ota45.set('error',r.get('error') or r.get('message') or 'Installation request failed',0)
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'ota_consent47'):return changed
        o=self.ota45
        if self.ota_consent47:
            if self.page!='Updates' or self.update_tab not in ('main','simple47') or self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank:
                self.ota_cancel47();changed=True
            elif o.state in ('error','current'):
                self.ota_consent47=None;changed=True
            elif o.state=='ready' and not o.busy:
                error=self.ota_safe47()
                if error:
                    self.ota_consent47=None;self.ota_banner47=error;changed=True
                elif not o.info or o.info.get('sha256')!=self.ota_consent47:
                    self.ota_consent47=None;o.set('error','Release changed; check again',0);changed=True
                else:
                    sha=self.ota_consent47;self.ota_consent47=None
                    if not self.note_flush():
                        self.ota_banner47='Save notes before installing';return True
                    self.music_checkpoint(True);self.music.stop();self.video.pause();self.sound.stop()
                    self.settings_request('ota47-install',sha=sha)
                    self.ota_inflight47=bool(self.settings_pending)
                    if self.ota_inflight47:
                        self.ota_since47=time.monotonic();o.set('preparing47','Verifying and preparing update',100)
                    else:o.set('error',self.settings_error or 'Update service unavailable',0)
                    changed=True
        if self.ota_inflight47 and o.state=='preparing47' and not self.wait and not self.settings_pending:
            self.ota_inflight47=False;o.set('error','No installer response; check update status',0);changed=True
        # No duplicate automatic request if a queued installer does not restart us.
        if self.ota_inflight47 and o.state=='installing47' and time.monotonic()-self.ota_since47>60:
            self.ota_inflight47=False;o.set('error','Restart not observed; check update status',0);changed=True
        return changed
    def update_simple47(self):
        im,d=self.page40();c=self.colors;o=self.ota45
        self.text35(d,8,34,'Software update',18,anchor='lm')
        self.text35(d,120,61,'Installed: '+OTA45_VERSION,12,c['sub'])
        active=o.state in ('checking','downloading','preparing47','installing47')
        available=o.state in ('available','ready')
        # Original PocketPi update illustration: concentric circle and arrow/check.
        d.ellipse((91,78,149,136),fill=c['card'],outline=c['line'],width=1)
        if o.state=='current':
            d.line([(105,107),(116,117),(136,95)],fill=c['good'],width=4)
        elif o.state=='error':
            d.line((120,92,120,112),fill=c['danger'],width=4);d.ellipse((118,118,122,122),fill=c['danger'])
        else:
            d.line((120,91,120,116),fill=c['accent'],width=3)
            d.line([(109,106),(120,117),(131,106)],fill=c['accent'],width=3)
            d.line((105,124,135,124),fill=c['accent'],width=2)
        title={'idle':'Check for updates','checking':'Checking for updates','current':'You are up to date','available':'Update available','downloading':'Downloading update','ready':'Ready to install','preparing47':'Verifying update','installing47':'Ready to restart','error':'Update unavailable','staged':'Update staged'}.get(o.state,'Software update')
        self.text35(d,120,151,title,15,c['ink'])
        if available or o.state=='downloading':
            self.text35(d,120,170,(o.info or {}).get('version',''),13,c['accent'])
        if o.state=='downloading':
            d.rounded_rectangle((12,184,228,195),5,fill=c['card'])
            if o.progress:d.rounded_rectangle((12,184,12+int(216*o.progress/100),195),5,fill=c['accent'])
            self.text35(d,120,205,str(o.progress)+'% downloaded',11,c['sub'])
        elif active:
            self.text35(d,120,190,{'checking':'Checking signed release','preparing47':'Checking signature and integrity','installing47':'Restarting to install'}[o.state],12,c['sub'])
        else:
            msg=self.ota_banner47 or (f"{(o.info or {}).get('size',0)/1048576:.2f} MiB · restarts after verification" if available else o.message)
            for i,line in enumerate(textwrap.wrap(msg,width=33)[:2]):self.text35(d,120,186+i*15,line,11,c['sub'],maxw=224)
        if active:
            if o.state in ('checking','downloading'):self.panel35(im,d,6,221,228,33,'u47-cancel','Cancel')
            else:self.text35(d,120,237,'Keep power connected',13,c['ink'])
        elif available:self.panel35(im,d,6,221,228,33,'u47-install','Download & install' if o.state=='available' else 'Install downloaded',True)
        else:self.panel35(im,d,6,221,228,33,'u47-check','Check for updates',True)
        if not self.ota_inflight47:self.panel35(im,d,6,259,228,24,'u47-advanced','Advanced / rollback')
        self.nav35(im);return im
    def update_advanced47(self):
        im,d=self.page40();c=self.colors;info=self.update_details()
        self.text35(d,8,34,'Update options',18,anchor='lm')
        if self.update_confirm:
            action,sha=self.update_confirm
            self.text35(d,120,85,'Restore previous version?' if action=='rollback' else 'Install approved build?',15)
            item=info.get('backup' if action=='rollback' else 'staged')
            self.text35(d,120,114,item['version'] if item else 'Unavailable',15,c['accent'])
            self.text35(d,120,150,'PocketPi will restart.',12,c['sub'])
            self.panel35(im,d,5,210,111,37,'cancel','Cancel')
            self.panel35(im,d,121,210,114,37,'confirm','Confirm',True)
        elif self.update_tab=='files':
            if self.update_files:
                self.update_index=max(0,min(self.update_index,len(self.update_files)-1))
                path,detail=self.update_files[self.update_index]
                self.text35(d,120,83,path.name,15)
                self.text35(d,120,110,detail['version'],14,c['accent'])
                self.text35(d,120,132,'SHA-256 '+detail['sha'][:12],11,c['sub'])
                if info.get('staged') and info['staged']['sha']==detail['sha']:self.panel35(im,d,5,156,230,34,'apply','Install approved')
                else:self.text35(d,120,173,'Stage local build using PuTTY',12,c['sub'])
                self.panel35(im,d,5,213,55,33,'prev','‹');self.panel35(im,d,180,213,55,33,'next','›')
                self.text35(d,120,229,f'{self.update_index+1}/{len(self.update_files)}',12)
            else:self.text35(d,120,116,'No local builds',15)
        else:
            for i,(key,label) in enumerate((('active','Installed'),('staged','Approved'),('backup','Previous'))):
                self.text35(d,8,61+i*23,label,12,c['sub'],'lm')
                self.text35(d,232,61+i*23,(info.get(key) or {}).get('version','None'),13,c['ink'],'rm',143)
            status=info.get('status') or {}
            self.text35(d,120,135,status.get('phase','No recent updates'),13)
            self.text35(d,120,153,status.get('detail',''),11,c['sub'])
            self.panel35(im,d,5,168,230,31,'files','Browse local builds')
            self.panel35(im,d,5,204,111,32,'apply','Install approved')
            self.panel35(im,d,121,204,114,32,'rollback','Roll back')
            self.panel35(im,d,5,251,230,30,'u47-simple','Software update')
        if self.settings_error:
            self.text35(d,120,267 if self.update_confirm or self.update_tab=='files' else 243,self.settings_error,10,c['sub'],maxw=225)
        self.nav35(im);return im
    def draw(self):
        if self.page=='Updates' and not (self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank):
            self.tick();self.guard()
            if not (self.pinmode or self.locked_view()):
                self.map35=None;self.raw35=[];self.physical35=[]
                if self.update_tab in ('main','simple47','online') and not self.update_confirm:
                    self.update_tab='simple47';return self.update_simple47()
                return self.update_advanced47()
        return super().draw()
    def gesture(self,a,b):
        before=self.page
        if before=='Updates' and not (self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank):
            self.guard()
            if self.pinmode:return super().gesture(a,b)
            if max(abs(a[0]-b[0]),abs(a[1]-b[1]))>=23:return
            k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
            if self.ota_inflight47:return
            if self.update_tab in ('main','simple47','online') and not self.update_confirm:
                if k=='u47-check':self.ota_check47();return
                if k=='u47-install':self.ota_accept47();return
                if k=='u47-cancel':self.ota_cancel47();return
                if k=='u47-advanced':
                    self.ota_cancel47();self.update_tab='advanced47';self.update_scan();return
                if k in ('Back','Home','Recent'):
                    self.ota_cancel47()
                    self.page='SetCare' if k=='Back' else k
                    return
                return
            if k=='u47-simple' or (k=='Back' and not self.update_confirm):
                self.update_tab='advanced47' if self.update_tab=='files' and k=='Back' else 'simple47'
                self.update_confirm=None;return
            if k=='confirm' and self.update_confirm:
                error=self.ota_safe47()
                if error:self.settings_error=error;self.update_confirm=None;return
            # Existing local approval/rollback handler retains hash and backup checks.
            return super().gesture(a,b)
        result=super().gesture(a,b)
        if before!='Updates' and self.page=='Updates':
            self.update_tab='simple47';self.update_confirm=None
            if not self.ota45.busy and not self.ota_inflight47:self.ota_check47()
        return result


# App permissions are enforceable only for PocketPi's package/runtime layer,
# not arbitrary Linux processes. External resources remain unavailable to runtime apps.
class AppPermissions48:
    def __init__(self,root):
        self.path=root/'permissions.json';self.values={};self.error=False
        try:
            if self.path.is_symlink() or root.resolve()!=root.absolute():raise ValueError('Unsafe permission file')
            with self.path.open('rb') as f:raw=f.read(32769)
            if len(raw)>32768:raise ValueError('Permission file too large')
            v=json.loads(raw)
            if not isinstance(v,dict) or len(v)>200:raise ValueError('Invalid permissions')
            for key,entry in v.items():
                if not (key in NATIVE31 or runtime_id34(key)) or not isinstance(entry,dict) or set(entry)-{'launch','save'} or any(type(x) is not bool for x in entry.values()):raise ValueError('Invalid permission entry')
            self.values=v
        except FileNotFoundError:pass
        except (OSError,ValueError,RecursionError):self.error=True
    def allowed(self,key,field):
        return not self.error and self.values.get(key,{}).get(field,True)
    def switch(self,key,field):
        if self.error or field not in ('launch','save') or not (key in NATIVE31 or runtime_id34(key)):return False
        v={k:dict(r) for k,r in self.values.items()}
        entry=v.setdefault(key,{})
        entry[field]=not self.allowed(key,field)
        if entry[field]:entry.pop(field)
        if not entry:v.pop(key,None)
        if len(v)>200:return False
        try:
            if self.path.parent.resolve()!=self.path.parent.absolute():raise OSError('Unsafe permissions path')
            atomic31(self.path,v)
        except OSError:return False
        self.values=v;return True

class OnlineStore48(OnlineStore32):
    def __init__(self,*args):
        super().__init__(*args);self.completion48=None;self.serial48=0
    def poll(self):
        item=super().poll()
        if item is not None:
            kind,key,_,error=item;self.serial48+=1;self.completion48=(self.serial48,kind,key,error)
        return item

class Pocket48(Pocket47):
    settings_pages=Pocket47.settings_pages+('AppPermissions48',)
    entries3=Pocket47.entries3+(('AppPermissions48','App permissions','application permission data privacy launch access'),)
    def __init__(self,*args):
        super().__init__(*args)
        self.permissions48=AppPermissions48(self.native31.root)
        self.permission_key48=None;self.permission_offset48=0;self.permission_msg48=''
        self.store48_updates=False;self.batch48_mode=None;self.batch48_queue=[];self.batch48_target=None
        self.batch48_total=0;self.batch48_good=0;self.batch48_failed=0;self.batch48_msg=''
        self.batch48_seen=0;self.batch48_page=None;self.batch48_last=-1e9
        self.prefs.setdefault('auto_apps48',False)
    def package_key48(self,page):
        if isinstance(page,str) and page.startswith('App:') and page[4:] in self.native31.installed:return page[4:]
        return next((k for k in self.native31.installed if self.native31.page_for(k)==page),None)
    def runtime48_persist(self,key):return self.permissions48.allowed(key,'save')
    def deny_launch48(self):
        self.toast36='App launch disabled in permissions';self.toast_until36=time.monotonic()+4
        self.store31_message='App launch disabled in permissions'
    def openapp(self,k):
        if hasattr(self,'permissions48'):
            key=self.package_key48(k)
            if key and not self.permissions48.allowed(key,'launch'):
                self.deny_launch48();return
            if k=='App Store' and self.page!='App Store':self.store48_updates=False
        return super().openapp(k)
    def batch48_candidates(self):
        return [(k,v['version']) for k,v in self.online32.entries.items() if k in self.native31.installed and self.native31.installed[k]['version']<v['version']]
    def batch48_safe(self):
        return self.page=='App Store' and not (self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank or self.rec44.busy or self.ota45.busy or getattr(self,'ota_inflight47',False) or self.backup26.busy or self.fmjob)
    def batch48_start(self,mode):
        o=self.online32
        if self.batch48_mode or not o.repo or not self.batch48_safe():return False
        if mode=='auto' and (o.repo.lower()!=DEFAULT_REPO32.lower() or self.saver_on46()):return False
        if o.job and o.job[0]!='refresh':return False
        if not o.job and not o.start('refresh'):return False
        self.batch48_mode=mode;self.batch48_queue=[];self.batch48_target=None
        self.batch48_total=self.batch48_good=self.batch48_failed=0;self.batch48_msg='Checking installed apps'
        self.batch48_last=time.monotonic()
        if mode=='manual':self.store48_updates=True
        return True
    def batch48_cancel(self):
        if self.batch48_mode:
            self.online32.cancel();self.batch48_mode=None;self.batch48_queue=[];self.batch48_target=None
            self.batch48_msg='Updates cancelled'
    def batch48_next(self):
        o=self.online32
        if not self.batch48_mode:return
        if not self.batch48_safe():self.batch48_cancel();return
        while self.batch48_queue:
            key,version=self.batch48_queue.pop(0)
            old=self.native31.installed.get(key);entry=o.entries.get(key)
            if not old or not entry or entry['version']!=version or old['version']>=version:
                self.batch48_failed+=1;continue
            if o.start('install',key):
                self.batch48_target=(key,version);self.batch48_msg='Updating '+self.store_name34(key);return
            self.batch48_failed+=1
        self.batch48_mode=None;self.batch48_target=None
        self.batch48_msg=f'{self.batch48_good} updated · {self.batch48_failed} failed' if self.batch48_total else 'All installed apps up to date'
    def tick(self):
        if hasattr(self,'permissions48'):
            key=self.package_key48(self.page)
            if key and not self.permissions48.allowed(key,'launch'):
                self.deny_launch48();self.runtime34.generation+=1;self.runtime34_page=None;self.page='Apps'
            if self.batch48_mode and not self.batch48_safe():self.batch48_cancel()
        changed=super().tick()
        if not hasattr(self,'permissions48'):return changed
        o=self.online32;completion=o.completion48
        if completion and completion[0]!=self.batch48_seen:
            self.batch48_seen,kind,key,error=completion
            if self.batch48_mode:
                if kind=='refresh':
                    if error:self.batch48_msg=error;self.batch48_mode=None
                    else:
                        self.batch48_queue=self.batch48_candidates();self.batch48_total=len(self.batch48_queue)
                        if self.batch48_total:self.store48_updates=True
                        self.batch48_next()
                elif kind=='install' and self.batch48_target and key==self.batch48_target[0]:
                    target=self.batch48_target[1]
                    if not error and self.native31.installed.get(key,{}).get('version')==target:self.batch48_good+=1
                    else:self.batch48_failed+=1
                    self.batch48_target=None;self.batch48_next()
                changed=True
        if self.batch48_page!=self.page:
            self.batch48_page=self.page
            if self.page=='App Store' and self.prefs.get('auto_apps48') and time.monotonic()-self.batch48_last>=900:
                if self.batch48_start('auto'):changed=True
        return changed
    def settings_back(self):
        if self.page=='AppPermissions48':
            if self.permission_key48:self.permission_key48=None
            else:self.page='SetApps'
            return
        if self.page=='AppInfo':
            self.page='SetApps';self.settings_offset=self.apps.index(self.app_choice)//4 if self.app_choice in self.apps else 0;return
        return super().settings_back()
    def apps48_draw(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'Applications',18,anchor='lm')
        self.panel35(im,d,6,48,228,31,'permissions48','App permissions')
        pages=max(1,(len(self.apps)+3)//4);self.settings_offset=max(0,min(self.settings_offset,pages-1))
        for i,k in enumerate(self.apps[self.settings_offset*4:self.settings_offset*4+4]):
            y=84+i*39;d.rounded_rectangle((5,y,234,y+35),5,fill=c['card'])
            self.text35(d,11,y+10,self.app_label34(k),14,anchor='lm',maxw=206)
            status='Hidden' if k in self.prefs['hidden'] else 'Pinned' if k in self.prefs['pinned'] else 'Visible'
            self.text35(d,11,y+25,status,11,c['sub'],'lm')
            self.text35(d,224,y+17,'›',16,c['accent']);self.hit35(5,y,230,36,('app48',k))
        self.panel35(im,d,5,251,52,28,'apps48-prev','‹')
        self.text35(d,120,265,f'{self.settings_offset+1} / {pages}',12,c['sub'])
        self.panel35(im,d,183,251,52,28,'apps48-next','›')
        self.nav35(im);return im
    def permissions48_draw(self):
        im,d=self.page40();c=self.colors;mgr=self.permissions48
        self.text35(d,8,34,'App permissions',18,anchor='lm')
        if self.permission_key48 not in self.native31.installed:self.permission_key48=None
        if self.permission_key48:
            key=self.permission_key48;runtime=runtime_id34(key)
            self.text35(d,120,61,self.store_name34(key),16,c['ink'])
            launch=mgr.allowed(key,'launch');save=mgr.allowed(key,'save')
            self.panel35(im,d,5,82,230,36,'permit-launch48','App launch: '+('Allowed' if launch else 'Blocked'),launch)
            if runtime:
                self.panel35(im,d,5,123,230,36,'permit-save48','Save private data: '+('Allowed' if save else 'Blocked'),save)
                self.text35(d,120,174,'Blocked = session-only data',11,c['sub'])
                self.text35(d,120,188,'Existing saved data is kept',11,c['sub'])
                self.text35(d,120,211,'Runtime cannot access:',12,c['ink'])
                self.text35(d,120,227,'Network, files, camera, mic, GPIO',11,c['sub'])
            else:
                self.text35(d,120,140,'Built-in app package',13,c['sub'])
                self.text35(d,120,161,'Its data is managed by PocketPi',11,c['sub'])
                self.text35(d,120,184,'External access controls apply',11,c['sub'])
                self.text35(d,120,199,'only to independent runtime apps.',11,c['sub'])
            self.text35(d,120,264,self.permission_msg48 or ('Permission file invalid' if mgr.error else ''),11,c['danger'] if mgr.error else c['sub'])
        else:
            keys=list(self.native31.installed);pages=max(1,(len(keys)+4)//5)
            self.permission_offset48=max(0,min(self.permission_offset48,pages-1))
            self.text35(d,8,58,'Installed PocketPi packages',11,c['sub'],'lm')
            for i,k in enumerate(keys[self.permission_offset48*5:self.permission_offset48*5+5]):
                y=71+i*35;d.rounded_rectangle((5,y,234,y+32),5,fill=c['card'])
                self.text35(d,11,y+10,self.store_name34(k),13,anchor='lm',maxw=200)
                self.text35(d,11,y+23,'Launch allowed' if mgr.allowed(k,'launch') else 'Launch blocked',10,c['sub'],'lm')
                self.text35(d,225,y+16,'›',15,c['accent']);self.hit35(5,y,230,33,('perm48',k))
            if not keys:self.text35(d,120,145,'No installed packages',14,c['sub'])
            self.panel35(im,d,5,251,52,28,'perm-prev48','‹')
            self.text35(d,120,265,f'{self.permission_offset48+1} / {pages}',12,c['sub'])
            self.panel35(im,d,183,251,52,28,'perm-next48','›')
        self.nav35(im);return im
    def store_updates48_draw(self):
        im,d=self.page40();c=self.colors;o=self.online32
        self.text35(d,8,34,'App updates',18,anchor='lm')
        self.panel35(im,d,6,48,228,29,'auto-apps48','Auto on store open: '+('On' if self.prefs.get('auto_apps48') else 'Off'),self.prefs.get('auto_apps48'))
        if self.batch48_mode or o.job:
            self.text35(d,120,108,self.batch48_msg or o.status,14,c['ink'],maxw=223)
            self.text35(d,120,135,f'{self.batch48_good+self.batch48_failed} / {self.batch48_total} apps' if self.batch48_total else 'Checking catalog…',12,c['sub'])
            percent=min(100,int(100*o.received/o.total)) if o.total else 0
            d.rounded_rectangle((10,157,230,168),5,fill=c['card'])
            if percent:d.rounded_rectangle((10,157,10+int(220*percent/100),168),5,fill=c['accent'])
            self.text35(d,120,185,f'{percent}%' if o.total else 'Please wait',11,c['sub'])
            self.panel35(im,d,6,220,228,34,'batch-cancel48','Cancel')
        else:
            pending=self.batch48_candidates()
            self.text35(d,120,91,f'{len(pending)} updates available',14,c['ink'])
            for i,(k,v) in enumerate(pending[:3]):
                y=106+i*30;d.rounded_rectangle((5,y,234,y+27),4,fill=c['card'])
                self.text35(d,11,y+14,self.store_name34(k),12,anchor='lm',maxw=140)
                self.text35(d,229,y+14,f'v{self.native31.installed[k]["version"]} → {v}',11,c['sub'],'rm',79)
            if len(pending)>3:self.text35(d,120,202,f'+{len(pending)-3} more',11,c['sub'])
            self.panel35(im,d,6,218,228,32,'batch-start48','Check & update all',True)
            self.text35(d,120,262,self.batch48_msg or 'Automatic updates: default repo only',10,c['sub'],maxw=225)
        self.nav35(im);return im
    def store35(self):
        # Existing store actions and cards remain available, with a native updates tab.
        im=super().store35();d=NatureDraw(im,self.colors)
        self.buttons=[row for row in self.buttons if row[-1] not in ('catalog','installed','repo32')]
        im.paste(backdrop(self.light,self.accent).crop((0,47,240,75)),(0,47))
        for x,w,k,label in ((5,57,'catalog','All'),(64,57,'installed','Installed'),(123,57,'updates48','Updates'),(182,53,'repo32','Repo')):
            self.panel35(im,d,x,48,w,26,k,label,k==self.store31_view)
        return im
    def draw(self):
        if not (self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank):
            if self.page in ('SetApps','AppPermissions48') or (self.page=='App Store' and self.store48_updates):
                self.tick();self.guard()
                if not (self.pinmode or self.locked_view()):
                    self.map35=None;self.raw35=[];self.physical35=[]
                    if self.page=='SetApps':return self.apps48_draw()
                    if self.page=='AppPermissions48':return self.permissions48_draw()
                    return self.store_updates48_draw()
        return super().draw()
    def gesture(self,a,b):
        if not (self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank) and max(abs(a[0]-b[0]),abs(a[1]-b[1]))<23:
            p=self.page;k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
            if p=='SetApps':
                if k=='permissions48':self.page='AppPermissions48';self.permission_key48=None;self.permission_offset48=0;return
                if k in ('apps48-prev','apps48-next'):
                    self.settings_offset=max(0,min((len(self.apps)-1)//4,self.settings_offset+(-1 if k=='apps48-prev' else 1)));return
                if isinstance(k,tuple) and k[0]=='app48':self.app_choice=k[1];self.page='AppInfo';return
            if p=='AppPermissions48':
                if k=='Back':self.settings_back();return
                if k in ('Home','Recent'):self.page=k;return
                if isinstance(k,tuple) and k[0]=='perm48':self.permission_key48=k[1];self.permission_msg48='';return
                if k in ('perm-prev48','perm-next48'):self.permission_offset48=max(0,self.permission_offset48+(-1 if k=='perm-prev48' else 1));return
                if k in ('permit-launch48','permit-save48') and self.permission_key48:
                    field='launch' if k=='permit-launch48' else 'save'
                    if field=='save' and not runtime_id34(self.permission_key48):return
                    self.permission_msg48='Permission saved' if self.permissions48.switch(self.permission_key48,field) else 'Could not save permission'
                    return
                return
            if p=='App Store':
                if k=='updates48':self.store48_updates=True;self.batch48_msg='';return
                if self.store48_updates:
                    if k in ('Back','Home','Recent'):
                        if self.batch48_mode:self.batch48_cancel()
                        elif self.online32.job:self.online32.cancel()
                        self.store48_updates=False
                        if k!='Back':self.page=k
                        return
                    if k=='batch-start48':
                        if not self.batch48_start('manual'):self.batch48_msg='Update check unavailable'
                        return
                    if k=='batch-cancel48':
                        if self.batch48_mode:self.batch48_cancel()
                        else:self.online32.cancel()
                        return
                    if k=='auto-apps48':
                        if self.online32.repo.lower()!=DEFAULT_REPO32.lower() and not self.prefs.get('auto_apps48'):
                            self.batch48_msg='Auto updates need default repository';return
                        old=self.prefs.copy();self.prefs['auto_apps48']=not self.prefs.get('auto_apps48')
                        if not self.settings_save():self.prefs=old
                        elif not self.prefs['auto_apps48'] and self.batch48_mode=='auto':self.batch48_cancel()
                        return
                    return
        return super().gesture(a,b)


# Restore and reset are prepared as an unprivileged transaction; apply only
# before the next UI instance opens any data files. Never modify OS files.
class Backup49(Backup26):
    META=Backup26.META+('.pocket-stars.json','.pocket-browser-library30.json','.pocket-alerts.json')
    MEDIA=tuple(n for n in Backup26.ROOTS if n!='PocketApps')
    APP=('PocketApps/Installed','PocketApps/Packages','PocketApps/Data')
    RESTORE=META+MEDIA+APP
    RESET=RESTORE+('PocketApps/online.json','.pocket-note.txt','.pocket-gallery-trash','.pocket-browser29','.pocket-chrome38')
    def __init__(self,home):
        super().__init__(home)
        self.vault=self.home/'.pocket-recovery49';self.pending=self.vault/'pending'
        self.last=self.vault/'last.json'
    @staticmethod
    def exists(p):return p.exists() or p.is_symlink()
    @staticmethod
    def syncdir(path):
        fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:os.fsync(fd)
        finally:os.close(fd)
    def private49(self,path):
        self.private_dir(path)
        if path.resolve()!=path.absolute() or path.stat().st_uid!=os.getuid() or path.stat().st_mode&0o077:
            raise ValueError('Recovery folder must be private')
    def vault49(self):
        self.private49(self.vault)
    def check_policy49(self):
        # Security settings are not part of export, restore or reset.
        pin=self.home/'.pocket-pin.json'
        if self.exists(pin):
            if pin.is_symlink() or not pin.is_file() or pin.stat().st_size>2048:raise ValueError('Security settings unavailable')
            sec=json.loads(pin.read_text())
            if not isinstance(sec,dict) or not isinstance(sec.get('apps'),list) or sec['apps']:
                raise ValueError('Protected app locks active')
    def target49(self,key):
        if key not in self.RESET:raise ValueError('Invalid recovery target')
        p=self.home/key
        if p.parent.resolve()!=p.parent.absolute() or p.is_symlink():raise ValueError('Unsafe recovery target')
        if self.exists(p):
            if p.resolve()!=p.absolute() or not (p.is_file() or p.is_dir()):raise ValueError('Unsafe recovery target')
            if os.path.ismount(p) or p.stat().st_dev!=self.home.stat().st_dev:raise ValueError('Unmount external storage first')
            # Bind mounts can share a filesystem device; include mounted descendants.
            with open('/proc/self/mountinfo') as f:
                for line in f:
                    v=line.split()
                    if len(v)<5:continue
                    mount=Path(re.sub(r'\\([0-7]{3})',lambda m:chr(int(m[1],8)),v[4]))
                    if mount==p or p in mount.parents:raise ValueError('Unmount external storage first')
        return p
    def new49(self):
        self.check_policy49();self.vault49()
        if self.exists(self.pending):raise ValueError('Restart or cancel the pending operation first')
        stage=Path(tempfile.mkdtemp(prefix='.prepare-',dir=self.vault))
        (stage/'new').mkdir(mode=0o700);(stage/'old').mkdir(mode=0o700)
        return stage
    def publish49(self,stage,mode,keys):
        if not keys:raise ValueError('Nothing to restore')
        self.check_cancel();self.check_policy49()
        for key in keys:self.target49(key)
        atomic31(stage/'plan.json',{'mode':mode,'keys':list(keys),'id':self.unique(),'slots':{str(self.RESET.index(k)):k for k in keys}})
        self.syncdir(stage/'new');self.syncdir(stage/'old');self.syncdir(stage)
        if self.exists(self.pending):raise ValueError('Another recovery is pending')
        os.rename(stage,self.pending);self.syncdir(self.vault)
        return self.pending
    def prepare_reset49(self):
        stage=self.new49()
        try:
            self.report('Preparing reset')
            keys=[k for k in self.RESET if self.exists(self.target49(k))]
            if not keys:keys=[self.META[0]]
            return self.publish49(stage,'reset',keys)
        finally:
            if stage.exists():shutil.rmtree(stage)
    def prepare_restore49(self,archive):
        stage=self.new49();old_restored=self.restored;keys=[]
        try:
            # Inherited ZIP parser rejects unexpected paths, links, duplicate
            # entries, oversized archives and mismatched hashes before staging.
            self.restored=stage/'extract'
            recovered=self.recover(archive)
            for key in self.RESTORE:
                self.check_cancel()
                src=recovered/('settings' if key in self.META else 'files')/key
                if not src.exists():continue
                if key in self.META:
                    if not src.is_file() or src.stat().st_size>2*1024**2:raise ValueError('Invalid settings in backup')
                    with src.open('rb') as f:value=json.load(f)
                    if not isinstance(value,(dict,list)):raise ValueError('Invalid settings in backup')
                    if key=='.pocket-settings.json' and (not isinstance(value,dict) or src.stat().st_size>8192):raise ValueError('Invalid launcher settings')
                if key in self.APP:
                    if not src.is_dir():raise ValueError('Invalid app folder')
                    for path in src.iterdir():
                        if not path.is_file() or path.is_symlink():raise ValueError('Invalid app backup')
                        if key.endswith('/Installed'):
                            if path.suffix!='.json' or read_package31(path)['id']!=path.stem:raise ValueError('Invalid installed package')
                        elif key.endswith('/Packages'):
                            if path.suffix!='.ppapp':raise ValueError('Invalid package file')
                            read_package31(path)
                        else:
                            if path.suffix!='.json' or path.stat().st_size>2*1024**2:raise ValueError('Invalid app data')
                            with path.open('rb') as f:json.load(f)
                idx=self.RESET.index(key)
                os.rename(src,stage/'new'/str(idx));keys.append(key)
            shutil.rmtree(stage/'extract')
            return self.publish49(stage,'restore',keys)
        finally:
            self.restored=old_restored
            if stage.exists():shutil.rmtree(stage)
    def plan49(self):
        self.vault49();self.private49(self.pending)
        path=self.pending/'plan.json'
        if path.is_symlink() or not path.is_file() or path.stat().st_size>16384:raise ValueError('Invalid recovery plan')
        plan=json.loads(path.read_text())
        keys=plan.get('keys');mode=plan.get('mode')
        if not isinstance(keys,list) or not keys or len(keys)>len(self.RESET) or any(not isinstance(k,str) or k not in (self.RESTORE if mode=='restore' else self.RESET) for k in keys) or len(set(keys))!=len(keys) or mode not in ('restore','reset') or not re.fullmatch(r'PocketPi-[0-9]{8}-[0-9]{6}-[0-9a-f]{8}',plan.get('id','')):
            raise ValueError('Invalid recovery plan')
        if 'had' in plan and (not isinstance(plan['had'],dict) or set(plan['had'])!=set(keys) or any(type(v) is not bool for v in plan['had'].values())):raise ValueError('Invalid recovery journal')
        self.private49(self.pending/'new');self.private49(self.pending/'old')
        return plan
    def cancel49(self):
        plan=self.plan49()
        if 'had' in plan:raise ValueError('Recovery already started')
        shutil.rmtree(self.pending);self.syncdir(self.vault)
    def move49(self,a,b):
        os.rename(a,b);self.syncdir(a.parent)
        if b.parent!=a.parent:self.syncdir(b.parent)
    def result49(self,mode,status,detail):
        self.vault49()
        atomic31(self.last,{'mode':mode,'status':status,'detail':detail})
        self.syncdir(self.vault)
    def apply49(self):
        if not self.exists(self.pending):return
        self.check_policy49();plan=self.plan49();mode=plan['mode'];keys=plan['keys']
        prior=self.vault/('prior-'+plan['id'])
        if self.exists(prior):raise ValueError('Recovery destination already exists')
        # Preflight all targets before moving anything. After a power cut the
        # immutable journal identifies moved originals and installed copies.
        for key in keys:
            dest=self.target49(key)
            idx=str(self.RESET.index(key));new=self.pending/'new'/idx;old=self.pending/'old'/idx
            for p in (new,old):
                if self.exists(p) and (p.is_symlink() or not (p.is_file() or p.is_dir())):raise ValueError('Unsafe recovery staging')
            if mode=='restore' and 'had' not in plan and not self.exists(new):raise ValueError('Staged copy missing')
        if 'had' not in plan:
            plan['had']={key:self.exists(self.target49(key)) for key in keys}
            atomic31(self.pending/'plan.json',plan);self.syncdir(self.pending)
        try:
            for key in keys:
                dest=self.target49(key);idx=str(self.RESET.index(key))
                old=self.pending/'old'/idx;new=self.pending/'new'/idx
                if plan['had'][key] and not self.exists(old):
                    if not self.exists(dest):raise ValueError('Original missing')
                    self.move49(dest,old)
                if mode=='restore' and self.exists(new):
                    if self.exists(dest):raise ValueError('Restore target changed')
                    if not dest.parent.exists():dest.parent.mkdir(mode=0o700);self.syncdir(dest.parent.parent)
                    self.move49(new,dest)
                if mode=='restore' and not self.exists(dest):raise ValueError('Restored copy missing')
                if mode=='reset' and self.exists(dest):raise ValueError('Reset target changed')
            self.move49(self.pending,prior)
            self.result49(mode,'complete',prior.name)
        except Exception:
            # Retain original data even if an I/O error prevents rollback.
            if self.exists(self.pending):
                try:
                    for key in reversed(keys):
                        dest=self.target49(key);idx=str(self.RESET.index(key))
                        old=self.pending/'old'/idx;new=self.pending/'new'/idx
                        if mode=='restore' and not self.exists(new) and self.exists(dest) and (self.exists(old) or not plan['had'][key]):
                            self.move49(dest,new)
                        if self.exists(old) and not self.exists(dest):self.move49(old,dest)
                    self.move49(self.pending,self.vault/('failed-'+plan['id']))
                except Exception:
                    raise RuntimeError('Recovery interrupted; original files retained in private recovery folder')
            raise
    def startup49(self):
        if not self.exists(self.pending):return
        try:self.apply49()
        except Exception as exc:
            print('[Recovery]',str(exc),flush=True)
            try:self.result49('recovery','error',str(exc)[:160])
            except Exception:pass
    def last49(self):
        try:
            if self.last.is_symlink() or self.last.stat().st_size>4096:return {}
            v=json.loads(self.last.read_text());return v if isinstance(v,dict) else {}
        except (OSError,ValueError):return {}

class Pocket49(Pocket48):
    entries3=Pocket48.entries3+(('BackupRecovery','Factory reset','reset backup restore recovery erase data'),)
    def __init__(self,*args):
        super().__init__(*args)
        self.backup26=Backup49(self.home)
        self.recovery49_confirm=None;self.recovery49_auth=None;self.recovery49_msg=''
    def recovery49_error(self):
        error=self.ota_safe47()
        if error:return error
        if self.online32.job or self.batch48_mode or self.runtime34.worker or self.doc33.busy or self.ota45.busy or self.ota_inflight47:return 'Finish active app or update work first'
        return ''
    def recovery49_start(self,action,path=None):
        b=self.backup26
        error=self.recovery49_error()
        if error:self.recovery49_msg=error;return
        if not self.note_flush():self.recovery49_msg='Could not save notes';return
        self.music_checkpoint(True)
        if action=='create':b.launch(b.write_backup)
        elif action=='verify':b.launch(b.recover,path,True)
        elif action=='copy':b.launch(b.recover,path)
        elif action=='export':
            drives=b.drives()
            if len(drives)!=1:self.recovery49_msg='Connect one mounted writable drive';return
            b.launch(b.export,path,drives[0])
        elif action=='restore':b.launch(b.prepare_restore49,path)
        elif action=='reset':b.launch(b.prepare_reset49)
        self.recovery49_msg=''
    def pin_input(self,k):
        mode=self.pinmode
        super().pin_input(k)
        if mode=='Confirm recovery PIN' and not self.pinmode:
            action=self.recovery49_auth;self.recovery49_auth=None
            if k!='cancel' and action and self.page=='BackupRecovery':self.recovery49_start(*action)
    def settings_back(self):
        if self.page=='BackupRecovery':
            self.recovery49_confirm=None;self.page='SetCare';return
        return super().settings_back()
    def display_idle(self):
        if hasattr(self,'recovery49_confirm') and self.page=='BackupRecovery' and self.backup26.busy and not self.sec:self.last_touch=time.monotonic()
        return super().display_idle()
    def recovery49_draw(self):
        im,d=self.page40();c=self.colors;b=self.backup26
        self.text35(d,8,34,'Backup & reset',18,anchor='lm')
        def label(y,s,size=12,color=None):self.text35(d,120,y,s,size,color or c['sub'],maxw=225)
        def btn(x,y,w,h,k,s,active=False):self.panel35(im,d,x,y,w,h,k,s,active)
        if b.busy:
            label(95,b.phase,16,c['ink']);f=min(1,b.done/b.total)
            d.rounded_rectangle((12,121,228,133),5,fill=c['card'])
            if f:d.rounded_rectangle((12,121,12+int(216*f),133),5,fill=c['accent'])
            label(148,f'{f:.0%} · {fm_size(b.done)}');label(180,'Keep PocketPi powered')
            btn(5,218,230,36,'cancel49-job','Cancel')
        elif b.exists(b.pending):
            try:p=b.plan49();started='had' in p;mode=p['mode'];settings_only=mode=='reset' and p['keys']==['.pocket-settings.json']
            except Exception:started=True;mode='recovery';settings_only=False
            label(79,'Recovery interrupted' if started else 'Ready to restart',17,c['ink'])
            label(107,'Check recovery status after restart.' if started else ('Restore queued' if mode=='restore' else 'Settings reset queued' if settings_only else 'Factory reset queued'))
            label(129,('Your old preferences will be kept' if settings_only else 'Your current files will be kept') if not started else 'Original data is retained')
            label(145,'in a private safety copy.')
            btn(5,180,230,37,'restart49','Restart now',True)
            if not started:btn(5,223,230,35,'cancel49-pending','Cancel scheduled operation')
        elif not self.backup_allowed():
            label(104,'Backup & reset unavailable',15,c['ink'])
            label(135,'Protected app locks are active.')
            label(153,'Security settings are preserved.')
        elif self.recovery49_confirm:
            action,path=self.recovery49_confirm
            label(74,{'create':'Create backup?','restore':'Restore this backup?','reset':'Factory reset PocketPi?','reset-settings54':'Reset settings only?','copy':'Recover a copy?','export':'Export backup?'}[action],16,c['ink'])
            descriptions={
                'create':('Private ZIP, not encrypted','Settings, apps and media','Keep a copy off the SD card.'),
                'restore':('Replaces backed-up folders','and settings on next restart.','Current data kept in safety copy.'),
                'reset':('Moves active apps and user files','and restores default settings.','Backups, PIN and firmware stay.'),
                'reset-settings54':('Restore default preferences.','Apps, media, PIN and firmware stay.','Old preferences kept in safety copy.'),
                'copy':('Extract to a separate folder.','Current files stay unchanged.','No apps or settings applied.'),
                'export':('Copy to a mounted drive.','Archive is not encrypted.','Keep the drive connected.')}
            for y,line in zip((105,126,147),descriptions[action]):label(y,line,11)
            if action in ('restore','reset'):label(171,'Not a secure erase.',11,c['danger'])
            btn(5,205,110,39,'cancel49-confirm','Cancel')
            btn(122,205,113,39,'confirm49','Continue',True)
        else:
            btn(5,48,230,31,'create49','Create backup',True)
            btn(5,83,230,26,'source49','Source: '+('USB drive' if self.backup_source=='usb' else 'Local backups'))
            files=self.backup_choices();self.backup_index=max(0,min(self.backup_index,len(files)-1))
            if files:
                path=files[self.backup_index]
                label(121,path.name,10,c['ink'])
                try:label(136,f'{self.backup_index+1}/{len(files)} · '+fm_size(path.stat().st_size),10)
                except OSError:label(136,'Unavailable',10)
                btn(5,146,37,27,'prev49','‹');btn(45,146,75,27,'verify49','Verify')
                btn(123,146,72,27,'copy49','Copy out');btn(197,146,38,27,'next49','›')
                btn(5,177,113,31,'restore49','Restore')
                if self.backup_source=='local':btn(122,177,113,31,'export49','Export USB')
            else:label(144,'No backups found',14)
            btn(5,213,230,31,'reset49','Factory reset')
            last=b.last49();msg=self.recovery49_msg or b.message or (('Reset' if last.get('mode')=='reset' else 'Restore')+' complete · safety copy kept' if last.get('status')=='complete' else last.get('detail',''))
            label(261,msg or 'Keep backup files safe',10)
        self.nav35(im);return im
    def draw(self):
        if self.page=='BackupRecovery' and not (self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank):
            self.tick();self.guard()
            if not (self.pinmode or self.locked_view()):
                self.map35=None;self.raw35=[];self.physical35=[]
                return self.recovery49_draw()
        return super().draw()
    def gesture(self,a,b):
        if self.page!='BackupRecovery' or self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank:
            before=self.page;result=super().gesture(a,b)
            if before!=self.page and self.page=='BackupRecovery':
                self.recovery49_confirm=None;self.recovery49_msg='';self.backup_index=0
            return result
        self.guard()
        if self.pinmode or max(abs(a[0]-b[0]),abs(a[1]-b[1]))>=23:return
        k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None);b=self.backup26
        if b.busy:
            if k=='cancel49-job':b.cancel=True
            return
        if b.exists(b.pending):
            if k=='restart49':
                self.power_action='reboot';self.power_send()
            elif k=='cancel49-pending':
                try:b.cancel49();b.message='Scheduled operation cancelled'
                except Exception as exc:self.recovery49_msg=str(exc)
            return
        if k in ('Back','Home','Recent'):
            self.recovery49_confirm=None;self.page='SetCare' if k=='Back' else k;return
        if not self.backup_allowed():return
        if self.recovery49_confirm:
            action=self.recovery49_confirm;self.recovery49_confirm=None
            if k=='confirm49':
                if self.sec:
                    self.recovery49_auth=action;self.ask_pin('Confirm recovery PIN')
                else:self.recovery49_start(*action)
            return
        if k=='source49':self.backup_source='usb' if self.backup_source=='local' else 'local';self.backup_index=0;return
        files=self.backup_choices()
        if k=='prev49':self.backup_index=max(0,self.backup_index-1)
        elif k=='next49':self.backup_index=min(max(0,len(files)-1),self.backup_index+1)
        elif k=='create49':self.recovery49_confirm=('create',None)
        elif k=='reset49':self.recovery49_confirm=('reset',None)
        elif files:
            path=files[min(self.backup_index,len(files)-1)]
            if k=='verify49':self.recovery49_start('verify',path)
            elif k in ('copy49','restore49','export49'):
                self.recovery49_confirm=({'copy49':'copy','restore49':'restore','export49':'export'}[k],path)



# Notifications retain the existing compatible row format. Dismissed history
# is private on the device and can be deleted independently of active alerts.
class Pocket50(Pocket49):
    settings_pages=Pocket49.settings_pages+('Recovery50',)
    entries3=Pocket49.entries3+(('Recovery50','Firmware recovery','previous firmware boot repair rollback'),('SetApps','Notification controls','notifications alerts mute history'))
    alert_sources=dict(Pocket49.alert_sources,Files=('copy','failed','unzip','zipfail','transfer45'),Gallery=('screenshot',),Video=('screenrec',),Browser=('download45',),Settings=('ready','otaavailable','otaready','otaerror'))
    def __init__(self,*args):
        super().__init__(*args)
        self.alert_sources_page50=0;self.alert_confirm50=False;self.alert_progress50=False;self.alert_msg50='';self.recovery_info50=None;self.recovery_checked50=0
    def save_alerts(self):
        try:atomic31(self.alert_file,self.alerts);self.alert_error=False;return True
        except OSError:self.alert_error=True;return False
    def quick_open(self,p=None):
        if hasattr(self,'alert_confirm50'):
            self.alert_confirm50=False;self.alert_progress50=False;self.alert_expanded45=None;self.alert_msg50='';self.alert_from_settings50=False
        return super().quick_open(p)
    def alert_mutate50(self,fn):
        old=[list(r) for r in self.alerts];fn()
        if not self.save_alerts():
            self.alerts[:]=old;self.alert_msg50='Could not save notifications'
        else:self.alert_msg50=''
        self.alert_expanded45=None
    def alert_input(self,k,tap,dx,dy):
        mode=self.alert_mode
        if not tap:
            if self.alert_confirm50:return
            if abs(dy)>max(35,abs(dx)):
                if mode=='sources50':self.alert_sources_page50=max(0,min(1,self.alert_sources_page50+(1 if dy<0 else -1)))
                else:self.alert_offset+=3 if dy<0 else -3
                self.alert_expanded45=None;return
            if mode=='active' and dx>45 and dx>abs(dy) and isinstance(k,tuple) and k[0] in ('card','dismiss'):
                k=('dismiss',k[1]);tap=True
            else:return
        if self.alert_confirm50:
            self.alert_confirm50=False
            if k=='clear-history-confirm50':
                self.alert_mutate50(lambda:self.alerts.__setitem__(slice(None),[r for r in self.alerts if r[2]]))
                self.alert_offset=0
            return
        if k in ('active','history','sources50','Back'):
            self.alert_confirm50=False;self.alert_progress50=False;self.alert_expanded45=None;self.alert_msg50=''
            self.alert_offset=0
            if k=='Back' and getattr(self,'alert_from_settings50',False):
                self.alert_from_settings50=False;self.alert_mode=None;self.quick_close();return
            if k=='sources50':self.alert_sources_page50=0
            self.alert_mode=None if k=='Back' else k;return
        if k=='progress50' and mode=='active':self.alert_progress50=True;return
        if k=='progress-back50':self.alert_progress50=False;return
        if self.alert_progress50:return
        if mode=='sources50':
            if k in ('source-prev50','source-next50'):
                self.alert_sources_page50=max(0,min(1,self.alert_sources_page50+(-1 if k=='source-prev50' else 1)));return
            if isinstance(k,tuple) and k[0]=='source50' and k[1] in self.alert_sources:
                old=self.prefs.copy();muted=list(self.prefs['muted']);app=k[1]
                if app in muted:muted.remove(app)
                else:muted.append(app)
                self.prefs['muted']=muted
                if not self.settings_save():self.prefs=old;self.alert_msg50='Could not save preference'
                else:self.alert_msg50=''
            return
        if k=='clear-history50' and mode=='history':
            if any(not r[2] for r in self.alerts):self.alert_confirm50=True;self.alert_expanded45=None
            return
        if k=='clear' and mode=='active':
            self.alert_mutate50(lambda:[r.__setitem__(2,False) for r in self.alerts]);self.alert_offset=0;return
        if isinstance(k,tuple) and isinstance(k[1],list):
            row=next((r for r in self.alerts if r is k[1]),None)
            if row is None:return
            if k[0]=='dismiss' and row[2] and mode=='active':
                self.alert_mutate50(lambda:row.__setitem__(2,False));return
            if k[0]=='delete50' and not row[2] and mode=='history':
                self.alert_mutate50(lambda:self.alerts.__setitem__(slice(None),[r for r in self.alerts if r is not row]));return
            if k[0]=='card':self.alert_expanded45=None if self.alert_expanded45 is row else row;return
        if k in ('older','newer'):
            self.alert_expanded45=None;self.alert_offset+=3 if k=='older' else -3;return
        if k=='collapse50':self.alert_expanded45=None
    def draw_alerts(self,im,d,txt,btn):
        c=self.colors;self.buttons=[];self.status35(im)
        self.text35(d,8,34,'Notifications',18,anchor='lm')
        self.panel35(im,d,177,22,58,25,'Back','Close')
        for x,w,key,label in ((5,75,'active','Active'),(83,75,'history','History'),(161,74,'sources50','Apps')):
            self.panel35(im,d,x,50,w,27,key,label,self.alert_mode==key)
        if self.alert_confirm50:
            self.text35(d,120,112,'Clear notification history?',16,c['ink'])
            self.text35(d,120,140,'Dismissed alerts will be deleted.',11,c['sub'])
            self.text35(d,120,158,'Active alerts are kept.',12,c['sub'])
            self.panel35(im,d,5,203,111,38,'cancel-history50','Cancel')
            self.panel35(im,d,121,203,114,38,'clear-history-confirm50','Clear history',True)
        elif self.alert_progress50 and self.alert_mode=='active':
            progress=self.progress45()
            for i,(label,pct) in enumerate(progress[:4]):
                y=87+i*37;self.text35(d,9,y+5,label,12,anchor='lm',maxw=166)
                self.text35(d,232,y+5,'…' if pct is None else str(pct)+'%',11,c['sub'],'rm')
                d.rounded_rectangle((8,y+17,232,y+24),3,fill=c['card'])
                if pct:d.rounded_rectangle((8,y+17,8+int(224*min(100,pct)/100),y+24),3,fill=c['accent'])
            if not progress:self.text35(d,120,157,'No active transfers',14,c['sub'])
            self.panel35(im,d,5,253,230,28,'progress-back50','Back to alerts')
        elif self.alert_mode=='sources50':
            apps=list(self.alert_sources);page=self.alert_sources_page50
            for i,app in enumerate(apps[page*4:page*4+4]):
                y=85+i*37;on=app not in self.prefs['muted']
                d.rounded_rectangle((5,y,234,y+32),5,fill=c['card'])
                self.text35(d,11,y+16,app,13,anchor='lm',maxw=132)
                self.panel35(im,d,164,y+3,67,26,('source50',app),'On' if on else 'Off',on)
            self.text35(d,120,238,self.alert_msg50 or 'Only future notification cards',10,c['sub'])
            self.panel35(im,d,5,253,52,28,'source-prev50','‹')
            self.text35(d,120,266,f'{page+1} / 2',12,c['sub'])
            self.panel35(im,d,183,253,52,28,'source-next50','›')
        else:
            rows=self.alert_rows();active=self.alert_mode=='active'
            if self.alert_expanded45 is not None and not any(r is self.alert_expanded45 for r in rows):self.alert_expanded45=None
            if self.alert_expanded45 is not None:
                row=self.alert_expanded45;title,body=self.alert_types[row[0]]
                self.text35(d,120,105,title,17)
                for i,line in enumerate(textwrap.wrap(body,width=30)):self.text35(d,120,132+18*i,line,13)
                self.text35(d,120,188,time.strftime('%d %b %Y %H:%M',time.localtime(row[1])),12,c['sub'])
                self.panel35(im,d,5,218,111,34,'collapse50','Collapse')
                self.panel35(im,d,121,218,114,34,('dismiss' if row[2] else 'delete50',row),'Dismiss' if row[2] else 'Delete')
            else:
                progress=self.progress45() if active else []
                start=83
                if progress:
                    text,pct=progress[0];self.text35(d,9,90,text+(f' +{len(progress)-1}' if len(progress)>1 else ''),11,anchor='lm',maxw=168)
                    self.hit35(5,80,230,30,'progress50')
                    self.text35(d,232,90,'…' if pct is None else str(pct)+'%',10,c['sub'],'rm')
                    d.rounded_rectangle((8,101,232,106),2,fill=c['card'])
                    if pct:d.rounded_rectangle((8,101,8+int(224*min(100,pct)/100),106),2,fill=c['accent'])
                    start=111
                height=(242-start)//3
                for i,row in enumerate(rows[self.alert_offset:self.alert_offset+3]):
                    y=start+i*height;title,body=self.alert_types[row[0]]
                    d.rounded_rectangle((5,y,234,y+height-4),5,fill=c['card'])
                    self.text35(d,11,y+11,title,12,c['ink'],'lm',111)
                    stamp=time.localtime(row[1]);when=time.strftime('%H:%M' if stamp[:3]==time.localtime()[:3] else '%d %b',stamp)
                    self.text35(d,186,y+11,when,10,c['sub'],'rm',61)
                    self.text35(d,11,y+height-15,body,11,c['sub'],'lm',175)
                    self.hit35(5,y,185,height-4,('card',row))
                    self.panel35(im,d,193,y+3,38,height-10,('dismiss' if active else 'delete50',row),'×')
                if not rows:self.text35(d,120,166,'All caught up' if active else 'No dismissed alerts',14,c['sub'])
                if self.alert_error or self.alert_msg50:self.text35(d,120,245,self.alert_msg50 or 'Notification save failed',10,c['danger'])
                self.panel35(im,d,5,253,42,28,'newer','‹')
                self.panel35(im,d,51,253,138,28,'clear' if active else 'clear-history50','Dismiss all' if active else 'Clear history')
                self.panel35(im,d,193,253,42,28,'older','›')
        self.text35(d,120,304,'Back',12,c['ink']);self.hit35(0,288,240,32,'Back')
        return im
    def apps48_draw(self):
        im=super().apps48_draw();d=NatureDraw(im,self.colors)
        self.buttons=[r for r in self.buttons if r[-1]!='permissions48']
        im.paste(backdrop(self.light,self.accent).crop((5,47,235,80)),(5,47))
        self.panel35(im,d,5,48,114,31,'permissions48','App permissions')
        self.panel35(im,d,122,48,113,31,'notifications50','Notifications')
        return im
    def care46(self):
        im=super().care46()
        if self.care_page46==1:
            d=NatureDraw(im,self.colors);c=self.colors;y=148
            d.rounded_rectangle((5,y,234,y+30),5,fill=c['card'])
            self.text35(d,12,y+9,'Firmware recovery',13,c['ink'],'lm',207)
            self.text35(d,12,y+23,'Restore when startup fails',10,c['sub'],'lm',207)
            self.text35(d,226,y+15,'›',16,c['ink']);self.hit35(5,y,230,31,'Recovery50')
        return im
    def task_safe_page(self,p):
        return 'SetCare' if p=='Recovery50' else super().task_safe_page(p)
    def settings_back(self):
        if self.page=='Recovery50':self.page='SetCare';return
        return super().settings_back()
    def recovery50_draw(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'Firmware recovery',18,anchor='lm')
        if self.recovery_info50 is None or time.monotonic()-self.recovery_checked50>5:
            self.recovery_info50=(protected_build(BASE/'recovery.py'),build_details(BACKUP) if protected_build(BACKUP) else None)
            self.recovery_checked50=time.monotonic()
        ready,previous=self.recovery_info50
        self.text35(d,120,61,'Recovery tool: '+('Ready' if ready else 'Unavailable'),13,c['good'] if ready else c['danger'])
        self.text35(d,120,84,'Previous: '+(previous['version'] if previous else 'Unavailable'),12,c['sub'])
        self.panel35(im,d,5,105,230,35,'recovery-rollback50','Open rollback options',True)
        self.text35(d,120,159,'If the touchscreen will not start:',12,c['ink'])
        for y,line in ((180,'Connect through PuTTY (SSH).'),(199,'Run the recovery tool as root.'),(218,'User files are kept.')):
            self.text35(d,120,y,line,11,c['sub'])
        self.panel35(im,d,5,241,230,35,'recovery-help50','Recovery instructions')
        self.nav35(im);return im
    def draw(self):
        if self.page=='Recovery50' and not (self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank):
            self.tick();self.guard()
            if not (self.pinmode or self.locked_view()):
                self.map35=None;self.raw35=[];self.physical35=[]
                if getattr(self,'recovery_help50',False):
                    im,d=self.page40();c=self.colors
                    self.text35(d,8,34,'Recovery over SSH',18,anchor='lm')
                    self.text35(d,120,65,'In PuTTY, run:',12)
                    for y,line in ((91,'sudo python3 -I'),(110,'/opt/pocketpi04/recovery.py'),(130,'--restore')):
                        self.text35(d,120,y,line,12,c['accent'])
                    self.text35(d,120,158,'Type RESTORE when asked.',12)
                    self.text35(d,120,177,'Use --status to inspect first.',11,c['sub'])
                    self.text35(d,120,203,'Keep power connected.',12,c['sub'])
                    self.panel35(im,d,5,246,230,32,'recovery-help-back50','Done')
                    self.nav35(im);return im
                return self.recovery50_draw()
        return super().draw()
    def gesture(self,a,b):
        if not (self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank) and max(abs(a[0]-b[0]),abs(a[1]-b[1]))<23:
            self.guard()
            if self.pinmode:return
            k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
            if self.page=='SetApps' and k=='notifications50':
                self.quick_open('SetApps');self.alert_mode='sources50';self.alert_sources_page50=0;self.alert_from_settings50=True;return
            if self.page=='SetCare' and k=='Recovery50':
                self.page='Recovery50';self.recovery_info50=None;self.recovery_help50=False;return
            if self.page=='Recovery50':
                if k=='recovery-help50':self.recovery_help50=True
                elif k=='recovery-help-back50' or k=='Back' and getattr(self,'recovery_help50',False):self.recovery_help50=False
                elif k=='Back':self.settings_back()
                elif k in ('Home','Recent'):self.page=k
                elif k=='recovery-rollback50':
                    self.page='Updates';self.update_tab='advanced47';self.update_confirm=None;self.update_scan()
                return
        return super().gesture(a,b)


RECOVERY50_SOURCE='#!/usr/bin/python3\n"""PocketPi standalone firmware recovery. Requires Python standard library only."""\nimport os,sys,stat,fcntl,tempfile,hashlib,subprocess,time,json,re,uuid\nfrom pathlib import Path\nBASE=Path(\'/opt/pocketpi04\')\nACTIVE=BASE/\'ui.py\'\nBACKUP=BASE/\'ui.previous.py\'\nSTATUS=BASE/\'update-status.json\'\nSERVICE=\'pocketpi04.service\'\nUPDATE_LOCK=Path(\'/run/pocketpi-update.lock\')\nDISPLAY_LOCK=Path(\'/run/pocketpi04.lock\')\nLIMIT=2**20\n\ndef secure_base():\n    st=BASE.lstat()\n    if not stat.S_ISDIR(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022:raise ValueError(\'Installation directory not root-protected\')\n\ndef read_build(path,missing=False,validate=False):\n    try:fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)\n    except FileNotFoundError:\n        if missing:return None\n        raise\n    with os.fdopen(fd,\'rb\') as f:\n        st=os.fstat(f.fileno())\n        if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022 or not 0<=st.st_size<=LIMIT:raise ValueError(\'Unsafe launcher: \'+path.name)\n        data=f.read(LIMIT+1)\n        if len(data)!=st.st_size:raise ValueError(\'Launcher changed during read\')\n    if validate:\n        if not re.search(rb\'PocketPi [0-9]+\\.[0-9]+\',data):raise ValueError(\'Invalid previous build identity\')\n        compile(data,str(path),\'exec\')\n    return data\n\ndef version(data):\n    if data is None:return \'Missing\'\n    try:compile(data,\'<launcher>\',\'exec\')\n    except (ValueError,SyntaxError):return \'Invalid (syntax error)\'\n    m=re.search(rb\'PocketPi ([0-9]+\\.[0-9]+(?: RC[0-9]+| Alpha [0-9]+| Beta)?)\',data)\n    return m[1].decode() if m else \'Unknown\'\n\ndef syncdir():\n    fd=os.open(BASE,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)\n    try:os.fsync(fd)\n    finally:os.close(fd)\n\ndef write_atomic(path,data):\n    tmp=None\n    try:\n        with tempfile.NamedTemporaryFile(dir=BASE,delete=False) as f:\n            tmp=Path(f.name);f.write(data);f.flush();os.fchmod(f.fileno(),0o644);os.fsync(f.fileno())\n        os.replace(tmp,path);tmp=None;syncdir()\n    finally:\n        if tmp:tmp.unlink(missing_ok=True)\n\ndef lock_file(path):\n    fd=os.open(path,os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o644)\n    f=os.fdopen(fd,\'r+\')\n    try:\n        st=os.fstat(fd)\n        if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022:raise ValueError(\'Unsafe lock file\')\n        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)\n        return f\n    except BaseException:f.close();raise\n\ndef ctl(*args,check=True):\n    return subprocess.run([\'/usr/bin/systemctl\',*args],check=check,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=40,env={\'PATH\':\'/usr/bin:/usr/sbin\',\'LC_ALL\':\'C\'})\n\ndef service_state():\n    r=ctl(\'show\',\'-p\',\'ActiveState\',\'-p\',\'SubState\',\'-p\',\'MainPID\',\'-p\',\'NRestarts\',SERVICE)\n    fields=dict(line.split(\'=\',1) for line in r.stdout.splitlines() if \'=\' in line)\n    return (fields.get(\'ActiveState\'),fields.get(\'SubState\'),fields.get(\'MainPID\'),fields.get(\'NRestarts\'))\n\ndef service_ready():\n    initial=None\n    for _ in range(8):\n        time.sleep(1);state=service_state()\n        if state[0:2]!=(\'active\',\'running\') or not state[2] or state[2]==\'0\':return False\n        if initial is None:initial=state\n        elif initial!=state:return False\n    return True\n\ndef check_service():\n    text=ctl(\'show\',\'-p\',\'ExecStart\',\'--value\',SERVICE).stdout\n    if not re.search(r\'(?<!\\S)\'+re.escape(str(ACTIVE))+r\'(?=\\s|;|$)\',text):\n        raise ValueError(\'Boot service launcher does not match PocketPi\')\n    \ndef status(phase,detail):\n    try:write_atomic(STATUS,json.dumps({\'phase\':phase,\'percent\':100,\'detail\':str(detail)[:160],\'time\':time.time()}).encode())\n    except OSError as e:print(\'Status not saved:\',e,file=sys.stderr)\n\ndef report():\n    secure_base()\n    for label,p in ((\'Installed\',ACTIVE),(\'Previous\',BACKUP)):\n        try:\n            data=read_build(p,missing=True);print(label+\':\',version(data))\n            if data is not None:print(\'  SHA-256:\',hashlib.sha256(data).hexdigest())\n        except (ValueError,OSError) as e:print(label+\':\',str(e))\n    try:print(\'Boot service:\',service_state()[0])\n    except (OSError,subprocess.SubprocessError):print(\'Boot service: unavailable\')\n    print(\'Recovery preserves user data and the previous build.\')\n\ndef recover(confirm=input):\n    secure_base()\n    with lock_file(UPDATE_LOCK):\n        check_service()\n        candidate=read_build(BACKUP,validate=True)\n        old=read_build(ACTIVE,missing=True)\n        if old==candidate:\n            # A stopped launcher with the same bytes can still be started.\n            print(\'Previous build already installed:\',version(candidate))\n        print(\'Restore locally saved previous build:\',version(candidate))\n        print(\'Current launcher:\',version(old))\n        if confirm(\'Type RESTORE to continue: \').strip()!=\'RESTORE\':\n            print(\'Cancelled. No changes made.\');return 1\n        was_running=service_state()[0] in (\'active\',\'activating\',\'reloading\')\n        changed=False\n        quarantine=None\n        try:\n            ctl(\'stop\',SERVICE)\n            with lock_file(DISPLAY_LOCK):\n                # Copy current bytes, even if syntax is invalid; retain previous\n                # backup instead of replacing it with the failed launcher.\n                if old is not None and old!=candidate:\n                    quarantine=BASE/(\'ui.failed-\'+uuid.uuid4().hex[:12]+\'.py\')\n                    write_atomic(quarantine,old)\n                if old!=candidate:\n                    changed=True;write_atomic(ACTIVE,candidate)\n            ctl(\'start\',SERVICE)\n            if not service_ready():raise RuntimeError(\'Restored launcher did not remain running\')\n            status(\'Recovery complete\',version(candidate))\n            print(\'Previous firmware restored. Check touchscreen.\')\n            if quarantine:print(\'Former launcher retained:\',quarantine.name)\n            return 0\n        except BaseException as exc:\n            if changed:\n                ctl(\'stop\',SERVICE,check=False)\n                if old is None:ACTIVE.unlink(missing_ok=True);syncdir()\n                else:write_atomic(ACTIVE,old)\n            if was_running:ctl(\'start\',SERVICE,check=False)\n            status(\'Recovery failed\',str(exc));raise\n\ndef main(args=None):\n    args=sys.argv[1:] if args is None else args\n    if os.geteuid()!=0:print(\'Run with sudo.\',file=sys.stderr);return 1\n    try:\n        if args==[\'--status\']:report();return 0\n        if args==[\'--restore\']:return recover()\n        print(\'Usage: sudo python3 -I /opt/pocketpi04/recovery.py --status | --restore\');return 1\n    except (OSError,ValueError,SyntaxError,RuntimeError,subprocess.SubprocessError,EOFError) as exc:\n        print(\'Recovery:\',exc,file=sys.stderr);return 1\n\nif __name__==\'__main__\':raise SystemExit(main())\n'
def install_recovery50():
    # Only the root-protected active launcher may install a recovery helper.
    path=BASE/'recovery.py'
    if os.geteuid()!=0 or Path(__file__).resolve()!=ACTIVE or not protected_build(ACTIVE):return False
    try:
        st=BASE.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid or st.st_mode&0o022:return False
        if path.exists() or path.is_symlink():
            if not protected_build(path):raise ValueError('Recovery file is not protected')
            compile(path.read_bytes(),str(path),'exec')
            return True
        put_launcher(path,RECOVERY50_SOURCE.encode())
        return True
    except (OSError,ValueError,SyntaxError) as exc:
        print('[Recovery] Tool not installed:',exc,flush=True);return False



# Resolve the branch through the GitHub API, then never fetch mutable raw /main/
# URLs for OTA. Each approval refers to a signature-verified immutable commit.
from urllib.error import HTTPError, URLError
OTA51_HEAD='https://api.github.com/repos/Musaiyaf/pocketpi-apps/git/ref/heads/main'
OTA51_RAW='https://raw.githubusercontent.com/Musaiyaf/pocketpi-apps/'

class OTA51(OTA45):
    def __init__(self,home):
        super().__init__(home);self.commit51=None
    def http51(self,url,limit,progress=False,api=False):
        headers={'User-Agent':'PocketPi OTA 3.18','Accept-Encoding':'identity','Cache-Control':'no-cache','Pragma':'no-cache'}
        if api:headers['Accept']='application/vnd.github+json'
        deadline=time.monotonic()+45
        if self.cancelled.is_set():raise ValueError('Update cancelled')
        try:
            with build_opener(OTA45Redirect()).open(Request(url,headers=headers),timeout=8) as r:
                if r.geturl()!=url or r.headers.get('Content-Encoding','identity').lower()!='identity':raise ValueError('Invalid update response')
                length=r.headers.get('Content-Length')
                if length and (not length.isdecimal() or int(length)>limit):raise ValueError('Release exceeds limit')
                result=bytearray()
                while True:
                    if self.cancelled.is_set() or time.monotonic()>deadline:raise ValueError('Download cancelled or timed out')
                    part=r.read(min(16384,limit+1-len(result)))
                    if not part:break
                    result.extend(part)
                    if len(result)>limit:raise ValueError('Release exceeds limit')
                    if progress:self.set('downloading','Downloading signed build',min(99,len(result)*100//limit))
                if length and len(result)!=int(length):raise ValueError('Incomplete release response')
                return bytes(result)
        except HTTPError as exc:
            if api and exc.code in (403,429):raise ValueError('GitHub API unavailable or rate limited; retry later') from exc
            if api and exc.code==404:raise ValueError('GitHub release branch unavailable') from exc
            raise ValueError(f'GitHub update request failed ({exc.code})') from exc
        except URLError as exc:raise ValueError('Could not reach GitHub; retry') from exc
    def head51(self):
        raw=self.http51(OTA51_HEAD+'?request='+str(time.time_ns()),16384,api=True)
        v=json.loads(raw)
        if not isinstance(v,dict) or v.get('ref')!='refs/heads/main' or not isinstance(v.get('object'),dict):
            raise ValueError('Invalid GitHub branch response')
        obj=v['object'];sha=obj.get('sha')
        if obj.get('type')!='commit' or not isinstance(sha,str) or not re.fullmatch('[0-9a-f]{40}',sha):
            raise ValueError('Invalid GitHub commit')
        return sha
    def fetch(self,name,limit,progress=False):
        if not isinstance(self.commit51,str) or not re.fullmatch('[0-9a-f]{40}',self.commit51):raise ValueError('No resolved release commit')
        if name not in ('manifest.json','manifest.sig') and not re.fullmatch(r'pocket[0-9]{2,6}a[0-9]{1,3}\.py',name):raise ValueError('Invalid release file')
        return self.http51(OTA51_RAW+self.commit51+'/firmware/'+name,limit,progress)
    def run(self,download):
        tmp=None
        try:
            ota46_key_bytes()
            if download:
                if not self.info or not self.commit51:raise ValueError('Check for updates first')
                approved=dict(self.info)
            else:
                self.info=None;self.commit51=None
                self.set('checking','Resolving GitHub release',0)
                self.commit51=self.head51()
            raw=self.fetch('manifest.json',2048)
            sig=self.fetch('manifest.sig',1024)
            info=ota45_verify(raw,sig)
            remote=ota45_version(info['version']);current=ota45_version(OTA45_VERSION)
            if remote<current:raise ValueError('Published release is older than installed; retry later')
            if remote==current:
                self.info=info;self.set('current','Already up to date',100);return
            if not download:
                self.info=info;self.set('available','Signed update available',0);return
            if approved!=info:raise ValueError('Release changed; check again')
            payload=self.fetch(info['file'],info['size'],True)
            ota45_payload(info,payload)
            for path,data in zip(ota45_paths(self.home),(raw,sig,payload)):
                if self.cancelled.is_set():raise ValueError('Update cancelled')
                with tempfile.NamedTemporaryFile(dir=self.home,delete=False) as f:
                    tmp=Path(f.name);f.write(data);f.flush();os.fsync(f.fileno())
                os.replace(tmp,path);tmp=None
            if self.cancelled.is_set():raise ValueError('Update cancelled')
            self.set('ready','Download verified',100)
        except Exception as exc:
            self.info=None;self.commit51=None
            if self.cancelled.is_set():self.set('idle','Update cancelled',0)
            else:self.set('error',str(exc)[:100] or 'Update check failed',0)
        finally:
            if tmp:tmp.unlink(missing_ok=True)


# Low-memory recent-task list: navigation history, not a list of Linux
# processes. No screen previews are captured, including private screens.
import gc
RECENT51_LIMIT=16
QUIET51_PAGES=frozenset(('Home','Apps','Settings','SetCare','SetDisplay','Appearance','Recent','Memory51','Stability52','AutoUpdate53','Accessibility54','Performance54'))
def memory_stats51():
    def read_fields(path,keys):
        values={}
        try:
            for line in Path(path).read_text().splitlines():
                key,sep,value=line.partition(':')
                if sep and key in keys:values[key]=int(value.split()[0])
        except (OSError,ValueError,IndexError):pass
        return values
    m=read_fields('/proc/meminfo',{'MemTotal','MemAvailable'})
    p=read_fields('/proc/self/status',{'VmRSS'})
    return (m.get('MemTotal'),m.get('MemAvailable'),p.get('VmRSS'))

class Pocket51(Pocket50):
    settings_pages=Pocket50.settings_pages+('Memory51',)
    entries3=Pocket50.entries3+(('Memory51','Memory','RAM cache performance usage'),)
    def __init__(self,*args):
        super().__init__(*args)
        self.memory51_value=(None,None,None);self.memory51_checked=-1e9;self.memory51_trim_at=-1e9
        self.memory51_msg='';self.recent_page51=0;self.task_stamp51=None
    def task51_visible(self,app):
        if not app or app not in self.apps or app in self.prefs['hidden']:return False
        if hasattr(self,'permissions48'):
            key=self.package_key48(app)
            if key and not self.permissions48.allowed(key,'launch'):return False
        return True
    def task_record51(self,p):
        if not hasattr(self,'task_order') or not hasattr(self,'native31') or self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank:return
        app=self.task_app(p)
        if not self.task51_visible(app):return
        self.task_views[app]=self.task_safe_page(p)
        if not self.task_order or self.task_order[0]!=app:
            if app in self.task_order:self.task_order.remove(app)
            self.task_order.insert(0,app)
            # Eviction removes navigation metadata only, not media/terminal tasks.
            while len(self.task_order)>RECENT51_LIMIT:
                old=self.task_order.pop();self.task_views.pop(old,None)
        self.task_images.clear();self.task_stamps.clear()
    def task_capture(self,im):
        self.task_record51(self.page)
    def task_safe_page(self,p):
        if p in ('Memory51','Recovery50','BackupRecovery','Updates','AppPermissions48'):return 'SetCare'
        if p in ('SetBluetooth','BtDevice'):return 'SetConnections'
        return super().task_safe_page(p)
    def openapp(self,k):
        if k=='Recent' and hasattr(self,'recent_page51'):self.recent_page51=0
        return super().openapp(k)
    def recent51_entries(self):
        return [app for app in self.task_order if app in self.task_views and self.task51_visible(app)]
    def task_resume(self,app):
        if not self.task51_visible(app) or app not in self.task_order or app not in self.task_views:return
        return super().task_resume(app)
    def recent51_other(self):
        origin=self.task_app(self.recent_return)
        return next((app for app in self.recent51_entries() if app!=origin),None)
    def recent51_state(self,app):
        if self.sec and app in self.sec.get('apps',[]):return 'Locked'
        if app=='Music' and self.music.proc:return 'Paused' if self.music.paused else 'Playing'
        if app=='Terminal' and self.terms:return 'Shell session'
        if app=='Browser':return 'Reopen browser'
        if app.startswith('App:'):return 'Reopen app'
        return 'Resume view'
    def quiet51(self):
        return self.page in QUIET51_PAGES and not (
            self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank or self.wait or self.bt_busy
            or self.rec44.busy or self.ota45.busy or self.ota_inflight47 or self.download30.busy or self.backup26.busy or self.fmjob
            or self.online32.job or self.runtime34.worker or self.doc33.busy or self.share41.proc
            or (self.wifi43.session and not self.wifi43.session.closed.is_set()))
    def trim51(self,manual=False):
        if not self.quiet51():
            if manual:self.memory51_msg='Finish active work first'
            return False
        # Only discard regenerable UI rendering caches. No OS cache drops,
        # force-stopping processes, app data deletion or changes to CPU policy.
        count=0
        for f in (measure36,glyph36,resized_tile36,classic_icon35,icon,badge3,keycap3):
            if hasattr(f,'cache_clear'):
                count+=f.cache_info().currsize;f.cache_clear()
        self.task_images.clear();self.task_stamps.clear()
        gc.collect(0);self.memory51_trim_at=time.monotonic()
        self.memory51_value=memory_stats51();self.memory51_checked=self.memory51_trim_at
        if manual:self.memory51_msg=f'{count} cached UI entries cleared'
        else:self.memory51_msg='UI cache trimmed for low RAM'
        return True
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'memory51_checked'):return changed
        stamp=(self.page,bool(self.pinmode),self.locked_view(),bool(self.alarm),bool(self.cal_notice),self.screen_blank)
        if stamp!=self.task_stamp51:
            self.task_stamp51=stamp;self.task_record51(self.page)
        now=time.monotonic()
        if self.page=='Recent':
            self.recent_page51=max(0,min(self.recent_page51,max(0,(len(self.recent51_entries())-1)//4)))
        if self.quiet51() and now-self.memory51_checked>=5:
            prev=self.memory51_value;self.memory51_value=memory_stats51();self.memory51_checked=now
            available=self.memory51_value[1]
            if available is not None and available<160*1024 and now-self.memory51_trim_at>=60:
                self.trim51();changed=True
            if self.page=='Memory51' and prev!=self.memory51_value:changed=True
        return changed
    def idle_delay46(self,video_input):
        if not video_input and self.quiet51():return .025
        return super().idle_delay46(video_input)
    def task_clear(self):
        super().task_clear()
        self.recent_page51=0
    def recent51_draw(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'Recent apps',18,anchor='lm')
        apps=self.recent51_entries();pages=max(1,(len(apps)+3)//4)
        self.recent_page51=max(0,min(self.recent_page51,pages-1))
        other=self.recent51_other()
        if other:self.panel35(im,d,5,48,230,29,'recent-switch51','Switch to '+self.label35(other),True)
        else:self.text35(d,120,63,'Switch between recently used apps',11,c['sub'])
        for i,app in enumerate(apps[self.recent_page51*4:self.recent_page51*4+4]):
            y=82+i*40
            d.rounded_rectangle((5,y,234,y+36),5,fill=c['card'])
            pic=resized_tile36(app,time.strftime('%d').lstrip('0') if app=='Calendar' else '',29)
            im.paste(pic,(9,y+4),pic)
            self.text35(d,45,y+10,self.label35(app),13,anchor='lm',maxw=143)
            self.text35(d,45,y+25,self.recent51_state(app),10,c['sub'],'lm',143)
            self.hit35(5,y,185,37,('resume51',app))
            self.panel35(im,d,194,y+4,37,28,('close51',app),'×')
        if not apps:self.text35(d,120,153,'No recent apps',15,c['sub'])
        self.panel35(im,d,5,249,42,29,'recent-prev51','‹')
        self.panel35(im,d,51,249,140,29,'recent-clear51','Clear recents')
        self.panel35(im,d,195,249,40,29,'recent-next51','›')
        # Show pagination without taking room from large touch targets.
        self.text35(d,120,284,f'{self.recent_page51+1} / {pages}',9,c['sub'])
        self.nav35(im);return im
    def memory51_draw(self):
        im,d=self.page40();c=self.colors;total,available,rss=self.memory51_value
        self.text35(d,8,34,'Memory',18,anchor='lm')
        if total and available is not None:
            used=max(0,total-available)
            self.text35(d,120,64,f'{used//1024} / {total//1024} MiB used',16,c['ink'])
            d.rounded_rectangle((10,82,230,96),6,fill=c['card'])
            fill=max(0,min(220,int(220*used/total)))
            if fill:d.rounded_rectangle((10,82,10+fill,96),6,fill=c['accent'])
            self.text35(d,120,112,f'{available//1024} MiB available',12,c['sub'])
        else:self.text35(d,120,85,'RAM readings unavailable',13,c['sub'])
        self.text35(d,120,145,'PocketPi UI process',13)
        self.text35(d,120,165,(f'{rss//1024} MiB RSS' if rss is not None else 'Unavailable'),14,c['accent'])
        self.text35(d,120,192,'Automatically trims UI caches',11,c['sub'])
        self.text35(d,120,207,'when available RAM is under 160 MiB.',10,c['sub'])
        self.panel35(im,d,5,224,230,33,'trim51','Clear UI cache')
        self.text35(d,120,273,self.memory51_msg or 'Apps and files remain open',10,c['sub'],maxw=225)
        self.nav35(im);return im
    def care46(self):
        im=super().care46()
        if self.care_page46==1:
            d=NatureDraw(im,self.colors);c=self.colors;y=181
            d.rounded_rectangle((5,y,234,y+30),5,fill=c['card'])
            self.text35(d,12,y+9,'Memory',13,c['ink'],'lm',207)
            self.text35(d,12,y+23,'Live RAM and cache management',10,c['sub'],'lm',207)
            self.text35(d,226,y+15,'›',16,c['ink']);self.hit35(5,y,230,31,'Memory51')
        return im
    def settings_back(self):
        if self.page=='Memory51':self.page='SetCare';return
        return super().settings_back()
    def draw(self):
        if self.page in ('Recent','Memory51') and not (self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank):
            self.tick();self.guard()
            if not (self.pinmode or self.locked_view()):
                self.map35=None;self.raw35=[];self.physical35=[]
                return self.recent51_draw() if self.page=='Recent' else self.memory51_draw()
        return super().draw()
    def gesture(self,a,b):
        p=self.page
        if not (self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank):
            dx,dy=b[0]-a[0],b[1]-a[1];tap=max(abs(dx),abs(dy))<23
            k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
            if tap and p=='SetCare' and k=='Memory51':
                self.page='Memory51';self.memory51_checked=-1e9;self.memory51_msg='';return
            if p=='Memory51' and tap:
                if k=='Back':self.settings_back()
                elif k=='Home':self.page='Home'
                elif k=='Recent':self.openapp('Recent')
                elif k=='trim51':self.trim51(True)
                return
            if p=='Recent':
                if a[1]<18:return super().gesture(a,b)
                self.guard()
                if self.pinmode:return
                if not tap:
                    if abs(dx)>36 and abs(dx)>abs(dy):
                        self.recent_page51+=1 if dx<0 else -1
                    elif dy<-40 and abs(dy)>abs(dx) and isinstance(k,tuple) and k[0]=='resume51':self.task_dismiss(k[1])
                    return
                if k=='Home':self.page='Home'
                elif k=='Back':
                    origin=self.task_app(self.recent_return)
                    if origin in self.recent51_entries():self.task_resume(origin)
                    else:self.page='Home'
                elif k in ('recent-switch51','Recent'):
                    app=self.recent51_other()
                    if app:self.task_resume(app)
                elif k in ('recent-prev51','recent-next51'):self.recent_page51+=-1 if k=='recent-prev51' else 1
                elif k=='recent-clear51':self.task_clear()
                elif isinstance(k,tuple) and k[0]=='resume51':self.task_resume(k[1])
                elif isinstance(k,tuple) and k[0]=='close51':self.task_dismiss(k[1])
                return
        result=super().gesture(a,b)
        if p!='Recent' and self.page=='Recent':
            self.recent_page51=0;self.recent_return=self.task_safe_page(p) if self.task_app(p) else 'Home'
        return result



# 3.14: privacy-conscious launcher failure diagnostics, bounded on-device history.
CRASH52_NAME='.pocket-crashes52.json'
CRASH52_LIMIT=20
def crash52_read(home):
    try:
        path=Path(home)/CRASH52_NAME
        with path.open('rb') as f:raw=f.read(32769)
        if len(raw)>32768:return []
        rows=json.loads(raw)
        return [r for r in rows[-CRASH52_LIMIT:] if isinstance(r,dict) and
                all(isinstance(r.get(k),str) for k in ('date','kind','error','where'))] if isinstance(rows,list) else []
    except (OSError,ValueError,TypeError):return []

CRASH52_LOCK=threading.Lock()
def crash52_record(home,kind,exc,tb,*,persist=True):
    # No exception message, source text, input, URLs, credentials or locals.
    while tb is not None and tb.tb_next is not None:tb=tb.tb_next
    filename=Path(tb.tb_frame.f_code.co_filename).name if tb else "unknown"
    where=(filename+":"+str(tb.tb_lineno)) if tb else "Unknown location"
    row=dict(date=time.strftime('%Y-%m-%d %H:%M:%S'),kind=kind,
             error=type(exc).__name__[:80],where=where[:100])
    print('[PocketPi failure] '+row['kind']+' '+row['error']+' at '+row['where'],flush=True)
    if not persist or os.geteuid()==0:return
    tmp=None
    try:
        with CRASH52_LOCK:
            path=Path(home)/CRASH52_NAME
            rows=(crash52_read(home)+[row])[-CRASH52_LIMIT:]
            with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
                tmp=f.name;os.fchmod(f.fileno(),0o600)
                f.write(json.dumps(rows,separators=(',',':')).encode());f.flush();os.fsync(f.fileno())
            os.replace(tmp,path);tmp=None
    except (OSError,ValueError,TypeError):pass
    finally:
        if tmp:
            try:os.unlink(tmp)
            except OSError:pass

def touch_points52(samples,m,video=False):
    # A brief tap needs two mutually consistent readings; one is noise.
    if len(samples)<2:return None
    def location(group):
        return pixel(m,*(statistics.median_low(q) for q in zip(*group)))
    n=min(5,max(1,len(samples)//2))
    first,lastpt=location(samples[:n]),location(samples[-n:])
    delta=max(abs(a-b) for a,b in zip(first,lastpt))
    if len(samples)==2 and delta>12 and not video:return None
    if delta<20:first=lastpt=location(samples)
    if not (0<=first[0]<240 and 0<=first[1]<320):return None
    return first,lastpt

class Pocket52(Pocket51):
    settings_pages=Pocket51.settings_pages+('Stability52',)
    entries3=Pocket51.entries3+(('Stability52','Boot & crash logs','startup timing stability errors diagnostics'),)
    def __init__(self,*args):
        super().__init__(*args)
        self.boot52=None;self.crashes52=[];self.crash_page52=0
    def task_safe_page(self,p):
        return 'SetCare' if p=='Stability52' else super().task_safe_page(p)
    def settings_back(self):
        if self.page=='Stability52':self.page='SetCare';return
        return super().settings_back()
    def care46(self):
        im=super().care46()
        if self.care_page46==1:
            d=NatureDraw(im,self.colors);c=self.colors;y=214
            d.rounded_rectangle((5,y,234,y+30),5,fill=c['card'])
            self.text35(d,12,y+9,'Boot & crash logs',13,c['ink'],'lm',207)
            self.text35(d,12,y+23,'Launcher reliability',10,c['sub'],'lm',207)
            self.text35(d,226,y+15,'›',16,c['ink']);self.hit35(5,y,230,31,'Stability52')
        return im
    def stability52_draw(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'Boot & crash logs',18,anchor='lm')
        d.rounded_rectangle((5,49,234,110),5,fill=c['card'])
        self.text35(d,12,60,'Launcher startup',12,c['sub'],'lm')
        self.text35(d,12,80,('%.2f s to first screen'%self.boot52 if self.boot52 is not None else 'Timing not recorded'),15,c['ink'],'lm',215)
        self.text35(d,12,99,'Linux startup excluded',10,c['sub'],'lm')
        rows=self.crashes52;pages=max(1,(len(rows)+1)//2)
        self.crash_page52=max(0,min(self.crash_page52,pages-1))
        self.text35(d,8,124,'Recent launcher failures',13,c['ink'],'lm',178)
        self.text35(d,232,124,str(len(rows)),12,c['sub'],'rm')
        if not rows:self.text35(d,120,167,'No failures recorded',13,c['sub'])
        for i,r in enumerate(rows[self.crash_page52*2:self.crash_page52*2+2]):
            y=138+i*49
            d.rounded_rectangle((5,y,234,y+45),5,fill=c['card'])
            self.text35(d,12,y+9,r['date'],10,c['sub'],'lm',216)
            self.text35(d,12,y+23,r['kind']+' / '+r['error'],12,c['danger'],'lm',216)
            self.text35(d,12,y+37,r['where'],10,c['sub'],'lm',216)
        self.panel35(im,d,5,239,54,25,'crash-prev52','‹')
        self.panel35(im,d,181,239,54,25,'crash-next52','›')
        self.text35(d,120,251,f'{self.crash_page52+1} / {pages}',11,c['sub'])
        self.text35(d,120,276,'Up to 20 failures; no input saved',10,c['sub'])
        self.nav35(im);return im
    def draw(self):
        if self.page=='Stability52' and not self.protected35() and not self.locked_view():
            self.tick();self.guard()
            if not self.protected35() and not self.locked_view():
                self.map35=None;self.raw35=[];self.physical35=[]
                return self.stability52_draw()
        return super().draw()
    def gesture(self,a,b):
        if not self.protected35() and not self.locked_view():
            tap=max(abs(a[0]-b[0]),abs(a[1]-b[1]))<23
            k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
            if tap and self.page in ('SetCare','SetSearch') and k=='Stability52':
                self.crashes52=list(reversed(crash52_read(self.home)));self.crash_page52=0
                self.page='Stability52';return
            if self.page=='Stability52' and a[1]>=18 and tap:
                if k=='Back':self.settings_back()
                elif k=='Home':self.page='Home'
                elif k=='Recent':self.openapp('Recent')
                elif k=='crash-prev52':self.crash_page52-=1
                elif k=='crash-next52':self.crash_page52+=1
                return
        return super().gesture(a,b)


# 3.15: first-run setup, actionable notifications, opt-in signed OTA checks.
class Pocket53(Pocket52):
    settings_pages=Pocket52.settings_pages+('Setup53','AutoUpdate53')
    entries3=Pocket52.entries3+(('Setup53','Setup wizard','first boot welcome appearance initial setup'),
                               ('AutoUpdate53','Automatic updates','automatic firmware checks update settings'))
    alert_sources=dict(Pocket52.alert_sources,Settings=Pocket52.alert_sources['Settings']+('space',))
    def __init__(self,*args):
        home=Path(args[0])
        fresh=not any(os.path.lexists(home/n) for n in ('.pocket-settings.json','.pocket-alerts.json','.pocket-pin.json'))
        super().__init__(*args)
        try:
            with self.settings_file.open('rb') as f:raw=f.read(8193)
            data=json.loads(raw) if len(raw)<=8192 else {}
            if not isinstance(data,dict):data={}
        except (OSError,ValueError,TypeError):data={}
        done=data.get('setup53_done')
        self.prefs['setup53_done']=done if type(done) is bool else not fresh
        self.prefs['auto_ota53']=data.get('auto_ota53') is True
        last=data.get('auto_last53',0)
        self.prefs['auto_last53']=last if type(last) is int and 0<=last<4102444800 else 0
        result=data.get('auto_result53','never')
        self.prefs['auto_result53']=result if result in ('never','checking','error','current','available','idle') else 'never'
        age=time.time()-self.prefs['auto_last53']
        interval=86400 if self.prefs['auto_result53'] in ('current','available') else 3600
        remaining=max(0,interval-age) if self.prefs['auto_last53'] and 0<=age<=interval else 0
        self.auto_due53=time.monotonic()+max(60,remaining)
        self.auto_running53=False;self.auto_notice53=''
        self.setup_step53=0;self.setup_first53=False;self.setup_msg53=''
        self.setup_light53=self.light;self.setup_timeout53=self.prefs['timeout'];self.setup_auto53=self.prefs['auto_ota53']
        self.undo53=[];self.undo_until53=0
    def setup_first_run53(self):
        if not self.prefs['setup53_done'] and self.settings_load_ok and not self.sec:
            # Record incomplete first-run status before rendering, including across power loss.
            self.settings_save();self.setup_begin53(True)
    def setup_begin53(self,first=False):
        self.setup_step53=0;self.setup_first53=first;self.setup_msg53=''
        self.setup_light53=self.light;self.setup_timeout53=self.prefs['timeout'];self.setup_auto53=self.prefs['auto_ota53']
        self.page='Setup53'
    def setup_finish53(self,skip=False):
        old=self.prefs.copy()
        if not skip:
            self.prefs.update(light=self.setup_light53,timeout=self.setup_timeout53,auto_ota53=self.setup_auto53)
        self.prefs['setup53_done']=True
        if not self.settings_save():
            self.prefs=old;self.setup_msg53='Settings could not be saved'
            # A failing SD card must never trap the user in onboarding.
            if not skip:return
        else:
            self.light=self.prefs.get('light',True);self.colors=palette(self.light,self.accent)
            self.task_images.clear();self.task_stamps.clear();keycap3.cache_clear()
            if self.prefs['auto_ota53'] and not old['auto_ota53']:self.auto_due53=time.monotonic()+60
            elif not self.prefs['auto_ota53'] and self.auto_running53:self.ota45.cancelled.set()
        self.last_touch=time.monotonic();self.page='Home' if self.setup_first53 else 'Settings'
    def task_safe_page(self,p):
        if p=='Setup53':return 'Settings'
        if p=='AutoUpdate53':return 'SetCare'
        return super().task_safe_page(p)
    def setup_draw53(self):
        im,d=self.page40();c=self.colors;i=self.setup_step53
        self.text35(d,8,34,'PocketPi setup',18,anchor='lm')
        self.text35(d,232,34,f'{i+1} / 3',11,c['sub'],'rm')
        for j in range(3):
            d.rounded_rectangle((8+j*76,47,80+j*76,51),2,fill=c['accent'] if j<=i else c['line'])
        if i==0:
            self.text35(d,120,87,'Welcome to PocketPi',17,c['ink'])
            self.text35(d,120,116,'Make your device your own.',12,c['sub'])
            for y,title,detail in ((147,'Appearance','Choose light or dark'),(183,'Screen timeout','Set when the screen sleeps'),(219,'Software updates','Choose automatic checks')):
                self.text35(d,12,y,title,13,c['ink'],'lm',215)
                self.text35(d,12,y+15,detail,11,c['sub'],'lm',215)
            self.panel35(im,d,5,258,100,27,'setup-skip53','Skip')
            self.panel35(im,d,111,258,124,27,'setup-next53','Start',True)
        elif i==1:
            self.text35(d,8,70,'Appearance',14,c['ink'],'lm')
            for j,light in enumerate((True,False)):
                x=5+j*116;cc=palette(light,self.accent)
                d.rounded_rectangle((x,83,x+113,143),5,fill=cc['bg'],outline=c['accent'] if self.setup_light53==light else c['line'],width=2)
                d.rounded_rectangle((x+10,94,x+103,126),4,fill=cc['card'])
                self.text35(d,x+56,110,'Light' if light else 'Dark',14,cc['ink'])
                self.text35(d,x+56,135,'Selected' if self.setup_light53==light else 'Tap to select',9,cc['sub'])
                self.hit35(x,83,114,61,('setup-theme53',light))
            self.text35(d,8,163,'Screen timeout',14,c['ink'],'lm')
            for j,t in enumerate((0,30,60,120,300)):
                x=5+(j%3)*77;y=177+(j//3)*33
                self.panel35(im,d,x,y,74,29,('setup-time53',t),'Never' if not t else str(t//60)+' min' if t>=60 else str(t)+' sec',t==self.setup_timeout53)
            self.panel35(im,d,5,258,72,27,'setup-prev53','Back')
            self.panel35(im,d,83,258,152,27,'setup-next53','Next',True)
        else:
            self.text35(d,120,82,'Software updates',17,c['ink'])
            self.text35(d,120,105,'Check for signed releases daily.',12,c['sub'])
            self.panel35(im,d,5,122,230,40,'setup-auto53','Automatic checks: '+('On' if self.setup_auto53 else 'Off'),self.setup_auto53)
            for y,line in ((180,'Checks use connected Wi-Fi.'),(197,'Downloads and installation'),(214,'always need your approval.'),(234,'Connect Wi-Fi in Settings later.')):
                self.text35(d,120,y,line,12,c['sub'],maxw=224)
            self.panel35(im,d,5,258,72,27,'setup-prev53','Back')
            self.panel35(im,d,83,258,152,27,'setup-done53','Finish setup',True)
        if self.setup_msg53:self.text35(d,120,249,self.setup_msg53,10,c['danger'])
        self.nav35(im);return im
    def auto_set53(self,on):
        prev=self.prefs.copy();self.prefs['auto_ota53']=bool(on)
        if not self.settings_save():
            self.prefs=prev;self.auto_notice53='Could not save preference';return
        self.auto_notice53=''
        if on:self.auto_due53=time.monotonic()+5
        elif self.auto_running53:self.ota45.cancelled.set()
    def auto_safe53(self):
        o=self.ota45
        return (self.page in ('Home','Apps','Settings','SetCare','AutoUpdate53') and self.quiet51()
                and not self.saver_on46() and not self.ota_consent47 and not self.ota_inflight47
                and not o.busy and o.state not in ('ready','staged','preparing47','installing47','downloading')
                and not self.batch48_mode and not self.settings_pending and not self.bt_busy
                and (not self.music.proc or self.music.proc.poll() is not None)
                and not self.video.playing)
    def auto_poll53(self,target_now):
        o=self.ota45
        if self.auto_running53:
            if o.busy:return False
            self.auto_running53=False
            result=o.state if o.state in ('current','available','error','idle') else 'error'
            self.prefs['auto_result53']=result
            self.auto_due53=target_now+(86400 if result in ('current','available') else 3600)
            self.settings_save()
            return True
        if not self.prefs['auto_ota53'] or not self.prefs['setup53_done'] or target_now<self.auto_due53:return False
        if not self.auto_safe53():
            self.auto_due53=target_now+60;return False
        if not self.radio20()[0]:
            self.auto_due53=target_now+300;return False
        # Check only: do not set consent, download, stage or invoke the installer.
        self.auto_running53=True;self.prefs['auto_last53']=max(0,int(time.time()))
        self.prefs['auto_result53']='checking'
        self.auto_due53=target_now+3600;self.settings_save()
        o.start(False);return True
    def auto_draw53(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'Automatic updates',18,anchor='lm')
        on=self.prefs['auto_ota53']
        self.panel35(im,d,5,51,230,39,'auto-toggle53','Check automatically: '+('On' if on else 'Off'),on)
        self.text35(d,8,110,'Last automatic check',13,c['ink'],'lm')
        stamp=self.prefs['auto_last53']
        self.text35(d,8,130,time.strftime('%d %b %Y %H:%M',time.localtime(stamp)) if stamp else 'Not checked yet',12,c['sub'],'lm',224)
        result=self.prefs['auto_result53']
        self.text35(d,8,150,{'never':'Waiting for first check','checking':'Checking signed release…','error':'Check failed; retry later','current':'Up to date','available':'New version available','idle':'Check cancelled'}.get(result,'Unknown'),12,c['ink'],'lm',224)
        for y,line in ((177,'Checks every 24 hours on Wi-Fi.'),(193,'Deferred during busy tasks.'),(209,'Installation is never automatic.')):
            self.text35(d,120,y,line,11,c['sub'],maxw=228)
        self.panel35(im,d,5,228,230,32,'auto-center53','Open software update',True)
        if self.auto_notice53:self.text35(d,120,277,self.auto_notice53,10,c['danger'])
        self.nav35(im);return im
    def update_simple47(self):
        im=super().update_simple47();d=NatureDraw(im,self.colors)
        self.panel35(im,d,179,22,56,25,'auto-settings53','Auto')
        return im
    def post_alert(self,key):
        # Collapse duplicate outstanding update alerts, without hiding ordinary task events.
        if key in ('otaavailable','otaerror','otaready') and any(r[0]==key and r[2] for r in self.alerts):return
        if key=='otaerror' and getattr(self,'auto_running53',False):return
        return super().post_alert(key)
    def quick_open(self,p=None):
        self.undo53=[];self.undo_until53=0
        return super().quick_open(p)
    def ota_check47(self):
        if getattr(self,'alert_entry53',False) and self.ota45.state in ('available','ready') and self.ota45.info:return
        return super().ota_check47()
    def alert_target53(self,row):
        key=row[0]
        if key.startswith('ota'):return 'Updates'
        if key=='space':return 'Storage'
        if key=='ready':return 'Settings'
        return next((app for app,keys in self.alert_sources.items() if key in keys),None)
    def alert_open53(self,row):
        if self.pinmode or self.locked_view() or self.alarm or self.cal_notice or self.screen_blank:return
        if not any(r is row for r in self.alerts):return
        app=self.alert_target53(row)
        if app not in ('Updates','Storage') and (app not in self.apps or app in self.prefs['hidden']):return
        self.alert_expanded45=None;self.alert_mode=None
        self.quick_close()
        if app in ('Updates','Storage'):
            self.openapp('Settings')
            if self.page=='Settings' and not self.pinmode:
                self.page=app
                if app=='Updates':
                    self.update_tab='simple47';self.update_confirm=None;self.alert_entry53=True
        else:self.openapp(app) # All existing launch, hidden and app-lock gates still apply.
    def alert_input(self,k,tap,dx,dy):
        if tap and isinstance(k,tuple) and k[0]=='open-alert53':
            self.alert_open53(k[1]);return
        if tap and k=='alert-sound53' and self.alert_mode=='sources50':
            old=self.prefs.copy();self.prefs['audio_alerts']=not self.prefs['audio_alerts']
            if not self.settings_save():self.prefs=old;self.alert_msg50='Could not save preference'
            else:self.alert_msg50=''
            return
        if tap and k=='undo-alert53' and self.alert_mode=='active':
            if time.monotonic()<self.undo_until53:
                rows=[r for r in self.alerts if any(r is saved for saved in self.undo53)]
                self.alert_mutate50(lambda:[r.__setitem__(2,True) for r in rows])
            self.undo53=[];return
        # Track only rows actually dismissed by the existing handler, including swipe.
        before=[r for r in self.alerts if r[2]] if self.alert_mode=='active' else []
        result=super().alert_input(k,tap,dx,dy)
        after=[r for r in before if not r[2] and any(r is current for current in self.alerts)]
        if after and not self.alert_error:
            self.undo53=after;self.undo_until53=time.monotonic()+10
        if self.alert_mode!='active':self.undo53=[]
        return result
    def draw_alerts(self,im,d,txt,btn):
        im=super().draw_alerts(im,d,txt,btn);d=NatureDraw(im,self.colors);c=self.colors
        a=sum(r[2] for r in self.alerts);h=len(self.alerts)-a
        self.buttons=[r for r in self.buttons if r[-1] not in ('active','history')]
        self.panel35(im,d,5,50,75,27,'active',f'Active {a}',self.alert_mode=='active')
        self.panel35(im,d,83,50,75,27,'history',f'History {h}',self.alert_mode=='history')
        if self.alert_mode=='sources50':
            # Replace the informational footer with a global notification-sound switch.
            im.paste(backdrop(self.light,self.accent).crop((5,230,235,251)),(5,230))
            self.panel35(im,d,5,230,230,21,'alert-sound53',self.alert_msg50 or ('Alert sounds: '+('On' if self.prefs['audio_alerts'] else 'Off')),self.prefs['audio_alerts'])
        row=self.alert_expanded45
        if row is not None and self.alert_mode in ('active','history') and not self.alert_confirm50 and not self.alert_progress50:
            target=self.alert_target53(row)
            if target in ('Updates','Storage') or target in self.apps and target not in self.prefs['hidden']:
                self.buttons=[r for r in self.buttons if r[-1]!='collapse50' and not (isinstance(r[-1],tuple) and r[-1][0] in ('dismiss','delete50'))]
                im.paste(backdrop(self.light,self.accent).crop((5,218,235,253)),(5,218))
                self.panel35(im,d,5,218,68,34,'collapse50','Collapse')
                self.panel35(im,d,77,218,83,34,('open-alert53',row),'Open',True)
                self.panel35(im,d,164,218,71,34,('dismiss' if row[2] else 'delete50',row),'Dismiss' if row[2] else 'Delete')
        elif self.alert_mode=='active' and not self.alert_confirm50 and not self.alert_progress50 and self.undo53 and time.monotonic()<self.undo_until53:
            self.buttons=[r for r in self.buttons if r[-1]!='clear']
            self.panel35(im,d,51,253,138,28,'undo-alert53','Undo dismissal',True)
        return im
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'auto_due53'):return changed
        now=time.monotonic()
        if self.undo53 and now>=self.undo_until53:self.undo53=[];changed=True
        return self.auto_poll53(now) or changed
    def draw(self):
        if self.page in ('Setup53','AutoUpdate53') and not self.protected35() and not self.locked_view():
            self.tick();self.guard()
            if not self.protected35() and not self.locked_view():
                self.map35=None;self.raw35=[];self.physical35=[]
                return self.setup_draw53() if self.page=='Setup53' else self.auto_draw53()
        return super().draw()
    def gesture(self,a,b):
        if not self.protected35() and not self.locked_view() and max(abs(a[0]-b[0]),abs(a[1]-b[1]))<23:
            self.guard()
            if self.pinmode:return super().gesture(a,b)
            k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
            if self.page=='SetSearch' and k=='Setup53':self.setup_begin53();return
            if self.page=='SetSearch' and k=='AutoUpdate53':self.page='AutoUpdate53';return
            if self.page=='Updates' and k=='auto-settings53' and not self.ota_inflight47 and not self.ota_consent47:
                self.page='AutoUpdate53';return
            if self.page=='AutoUpdate53':
                if k=='auto-toggle53':self.auto_set53(not self.prefs['auto_ota53'])
                elif k in ('auto-center53','Back'):self.page='Updates';self.update_tab='simple47';self.update_confirm=None
                elif k=='Home':self.page='Home'
                elif k=='Recent':self.openapp('Recent')
                return
            if self.page=='Setup53':
                if k=='setup-next53':self.setup_step53=min(2,self.setup_step53+1)
                elif k=='setup-prev53':self.setup_step53=max(0,self.setup_step53-1)
                elif k=='setup-auto53':self.setup_auto53=not self.setup_auto53
                elif isinstance(k,tuple) and k[0]=='setup-theme53':self.setup_light53=k[1]
                elif isinstance(k,tuple) and k[0]=='setup-time53':self.setup_timeout53=k[1]
                elif k=='setup-done53':self.setup_finish53()
                elif k in ('setup-skip53','Home','Recent'):self.setup_finish53(True)
                elif k=='Back':
                    if self.setup_step53:self.setup_step53-=1
                    else:self.setup_finish53(True)
                return
        if self.page=='Setup53' and not self.protected35() and not self.locked_view():return
        try:return super().gesture(a,b)
        finally:self.alert_entry53=False



# 3.16: accessible native settings, safe reset choices and adaptive UI polling.
class Backup54(Backup49):
    def prepare_settings54(self):
        stage=self.new49()
        try:
            self.report('Preparing settings reset')
            return self.publish49(stage,'reset',['.pocket-settings.json'])
        finally:
            if stage.exists():shutil.rmtree(stage)

def contrast54(light,accent,enabled):
    c=palette(light,accent)
    if enabled:
        if light:c.update(ink='#101c20',sub='#233d40',line='#52716b',card='#ffffff',accent='#07554c',danger='#850b2c',good='#075330')
        else:c.update(ink='#ffffff',sub='#e1f1ee',line='#86aaa9',card='#203e49',accent='#b4f8e2',danger='#ffd2d4',good='#b3f8ca')
    return c

def fit54(d,s,size,maxw):
    # A binary prefix search replaces one-by-one truncation for long labels.
    # Small labels retain exactly the previous font and measurement behavior.
    def width(v,z):
        f=font(z)
        if len(v)<=96 and isinstance(f,ImageFont.FreeTypeFont):return measure36(z,v)
        return d.textlength(v,font=f)
    if len(s)>1024:s=s[:1023]+'…'
    while size>9 and width(s,size)>maxw:size-=1
    if width(s,size)<=maxw:return s,size
    lo,hi=0,len(s)
    while lo<hi:
        mid=(lo+hi+1)//2
        if width(s[:mid]+'…',size)<=maxw:lo=mid
        else:hi=mid-1
    return (s[:lo]+'…' if width('…',size)<=maxw else ''),size

LARGE54=frozenset(('Settings','SetCare','SetSearch','SetDisplay','Accessibility54','Performance54','Memory51','Stability52','AutoUpdate53','SetConnections','Setup53','BackupRecovery'))
class Pocket54(Pocket53):
    settings_pages=Pocket53.settings_pages+('Accessibility54','Performance54')
    entries3=Pocket53.entries3+(('Accessibility54','Accessibility','font text size high contrast reduce motion'),
                               ('Performance54','Performance','adaptive polling memory render speed optimization'))
    def __init__(self,*args):
        super().__init__(*args)
        try:
            with self.settings_file.open('rb') as f:raw=f.read(8193)
            data=json.loads(raw) if len(raw)<=8192 else {}
            if not isinstance(data,dict):data={}
        except (OSError,ValueError,TypeError,RecursionError):data={}
        self.prefs['large54']=data.get('large54') is True
        self.prefs['contrast54']=data.get('contrast54') is True
        self.prefs['adaptive54']=data.get('adaptive54') is not False
        self.colors=contrast54(self.light,self.accent,self.prefs['contrast54'])
        self.reset_menu54=False;self.access_msg54='';self.perf_msg54=''
        self.perf_count54=0;self.perf_samples54=[]
        self.backup26=Backup54(self.home)
    def text35(self,d,x,y,s,size=12,col=None,anchor='mm',maxw=228,shadow=False):
        if getattr(self,'prefs',{}).get('large54') and self.page in LARGE54 and 22<=y<288:
            # Fixed row heights are retained; do not enlarge compact 9–10 px
            # status/metadata, or allow labels to invade adjacent controls.
            size=min(22,size+(2 if size>=14 else 1)) if 11<=size<=20 else size
        label,z=fit54(d,str(s).replace('\n',' '),size,maxw)
        if label:draw_label36(d,x,y,label,z,col or self.colors['ink'],anchor,shadow)
    def change_style(self,k):
        super().change_style(k)
        self.colors=contrast54(self.light,self.accent,self.prefs.get('contrast54',False))
    def setup_finish53(self,skip=False):
        result=super().setup_finish53(skip)
        self.colors=contrast54(self.light,self.accent,self.prefs['contrast54']);return result
    def pref54(self,k,value):
        old=self.prefs.copy();self.prefs[k]=bool(value)
        if not self.settings_save():self.prefs=old;return False
        self.colors=contrast54(self.light,self.accent,self.prefs['contrast54'])
        self.task_images.clear();self.task_stamps.clear()
        return True
    def task_safe_page(self,p):
        if p=='Accessibility54':return 'SetDisplay'
        if p=='Performance54':return 'SetCare'
        return super().task_safe_page(p)
    def settings_back(self):
        if self.page=='Accessibility54':self.page='SetDisplay';return
        if self.page=='Performance54':self.page='SetCare';return
        return super().settings_back()
    def display54_draw(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'Display',18,anchor='lm')
        self.panel35(im,d,177,22,58,25,'reset-display','Reset')
        self.text35(d,8,59,'Software dimming',13,c['ink'],'lm')
        for i,v in enumerate(SET_BRIGHTNESS):
            self.panel35(im,d,5+i*46,74,44,32,('brightness',v),str(v)+'%',v==self.prefs['brightness'])
        self.text35(d,120,117,'LCD backlight stays powered',10,c['sub'])
        timeout=self.prefs['timeout']
        for i,(key,title,desc) in enumerate((('timeout','Screen timeout','Never' if not timeout else str(timeout)+' seconds'),
                   ('lock','Lock on wake','On' if self.prefs['lock_wake'] else 'Off'),
                   ('Appearance','Appearance',('Light' if self.light else 'Dark')+' · '+self.accent),
                   ('Accessibility54','Accessibility','Text size, contrast and motion'))):
            y=130+i*37
            d.rounded_rectangle((5,y,234,y+33),5,fill=c['card'])
            self.text35(d,12,y+10,title,13,c['ink'],'lm',210)
            self.text35(d,12,y+24,desc,10,c['sub'],'lm',210)
            self.text35(d,226,y+16,'›',16,c['ink']);self.hit35(5,y,230,34,key)
        self.nav35(im);return im
    def access54_draw(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'Accessibility',18,anchor='lm')
        self.text35(d,8,58,'Native interface text',13,c['ink'],'lm')
        self.panel35(im,d,5,72,113,36,('large54',False),'Standard',not self.prefs['large54'])
        self.panel35(im,d,122,72,113,36,('large54',True),'Large',self.prefs['large54'])
        d.rounded_rectangle((5,117,234,163),5,fill=c['card'])
        self.text35(d,12,130,'Sample text',14,c['ink'],'lm',210)
        self.text35(d,12,148,'Readable settings labels',12,c['sub'],'lm',210)
        self.panel35(im,d,5,173,230,32,'contrast54','High contrast: '+('On' if self.prefs['contrast54'] else 'Off'),self.prefs['contrast54'])
        self.panel35(im,d,5,213,230,32,'motion54','Reduce motion: '+('Off' if self.motion else 'On'),not self.motion)
        self.text35(d,120,259,'Web pages and compact keys unchanged',10,c['sub'],maxw=226)
        if self.access_msg54:self.text35(d,120,277,self.access_msg54,10,c['danger'])
        self.nav35(im);return im
    def memory51_draw(self):
        im=super().memory51_draw();d=NatureDraw(im,self.colors);c=self.colors
        # Move the cache button from y224 into two non-overlapping actions.
        self.buttons=[r for r in self.buttons if r[-1]!='trim51']
        im.paste(backdrop(self.light,self.accent).crop((5,224,235,258)),(5,224))
        self.panel35(im,d,5,224,112,33,'trim51','Clear UI cache')
        self.panel35(im,d,122,224,113,33,'Performance54','Performance')
        return im
    def adaptive_safe54(self):
        return (self.prefs.get('adaptive54',True) and time.monotonic()-self.last_touch>=15
                and self.quiet51() and self.deadline is None and self.start is None
                and not self.video.playing and not (self.music.proc and self.music.proc.poll() is None)
                and not self.settings_pending and not self.batch48_mode)
    def idle_delay46(self,video_input):
        # Do not slow any video, guest UI, alarm, active transfer or media loop.
        if not video_input and self.adaptive_safe54():return .04
        return super().idle_delay46(video_input)
    def static_delay46(self):
        return max(4.0,super().static_delay46()) if self.adaptive_safe54() else super().static_delay46()
    def perf54_draw(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'Performance',18,anchor='lm')
        self.panel35(im,d,5,51,230,38,'adaptive54','Adaptive idle: '+('On' if self.prefs['adaptive54'] else 'Off'),self.prefs['adaptive54'])
        self.text35(d,12,108,'UI rendering (this session)',13,c['ink'],'lm')
        samples=self.perf_samples54
        self.text35(d,12,130,(f'{sum(samples)/len(samples):.1f} ms average' if samples else 'Collecting samples'),14,c['accent'],'lm',214)
        self.text35(d,12,150,f'{self.perf_count54} native frames rendered',11,c['sub'],'lm')
        for y,line in ((176,'Slower polling only on idle screens.'),(193,'Touch, playback and jobs stay active.'),(210,'CPU clock and thermal limits unchanged.')):
            self.text35(d,120,y,line,11,c['sub'],maxw=226)
        self.panel35(im,d,5,229,230,31,'perf-memory54','Memory and cache')
        if self.perf_msg54:self.text35(d,120,277,self.perf_msg54,10,c['danger'])
        self.nav35(im);return im
    def reset_choices54_draw(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'Reset options',18,anchor='lm')
        self.text35(d,8,63,'Reset settings only',15,c['ink'],'lm')
        self.text35(d,8,84,'Restore preferences to defaults.',11,c['sub'],'lm')
        self.text35(d,8,101,'Keep apps, media and accounts.',11,c['sub'],'lm')
        self.panel35(im,d,5,115,230,32,'reset-settings54','Reset settings')
        d.line((5,159,234,159),fill=c['line'])
        self.text35(d,8,174,'Factory reset PocketPi',15,c['danger'],'lm')
        self.text35(d,8,195,'Move active apps and files to safety copy.',11,c['sub'],'lm',224)
        self.text35(d,8,212,'PIN, firmware and backups are kept.',11,c['sub'],'lm',224)
        self.panel35(im,d,5,226,230,34,'reset-full54','Full reset')
        self.nav35(im);return im
    def recovery49_draw(self):
        if self.reset_menu54 and not self.backup26.busy and not self.backup26.exists(self.backup26.pending) and self.backup_allowed():
            return self.reset_choices54_draw()
        return super().recovery49_draw()
    def recovery49_start(self,action,path=None):
        if action!='reset-settings54':return super().recovery49_start(action,path)
        error=self.recovery49_error()
        if error:self.recovery49_msg=error;return
        if not self.note_flush():self.recovery49_msg='Could not save notes';return
        self.music_checkpoint(True)
        self.backup26.launch(self.backup26.prepare_settings54);self.recovery49_msg=''
    def draw(self):
        t=time.monotonic();page=self.page
        if page in ('SetDisplay','Accessibility54','Performance54') and not self.protected35() and not self.locked_view():
            self.tick();self.guard()
            if not self.protected35() and not self.locked_view():
                self.map35=None;self.raw35=[];self.physical35=[]
                im={'SetDisplay':self.display54_draw,'Accessibility54':self.access54_draw,'Performance54':self.perf54_draw}[page]()
            else:im=super().draw()
        else:im=super().draw()
        if hasattr(self,'perf_samples54') and page not in ('Video','Zero','Browser','Terminal'):
            self.perf_samples54.append((time.monotonic()-t)*1000)
            del self.perf_samples54[:-64];self.perf_count54+=1
        return im
    def gesture(self,a,b):
        if not self.protected35() and not self.locked_view() and max(abs(a[0]-b[0]),abs(a[1]-b[1]))<23:
            self.guard()
            if self.pinmode:return super().gesture(a,b)
            k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
            if self.page in ('SetSearch','SetDisplay') and k=='Accessibility54':
                self.page='Accessibility54';self.access_msg54='';return
            if self.page in ('SetSearch','Memory51') and k=='Performance54':
                self.page='Performance54';self.perf_msg54='';return
            if self.page in ('Accessibility54','Performance54') and a[1]>=18:
                if k=='Back':self.settings_back()
                elif k=='Home':self.page='Home'
                elif k=='Recent':self.openapp('Recent')
                elif self.page=='Accessibility54':
                    if isinstance(k,tuple) and k[0]=='large54':self.access_msg54='' if self.pref54('large54',k[1]) else 'Could not save text size'
                    elif k=='contrast54':self.access_msg54='' if self.pref54('contrast54',not self.prefs['contrast54']) else 'Could not save contrast'
                    elif k=='motion54':self.change_style('motion');self.access_msg54=self.settings_error
                elif k=='adaptive54':self.perf_msg54='' if self.pref54('adaptive54',not self.prefs['adaptive54']) else 'Could not save preference'
                elif k=='perf-memory54':self.page='Memory51'
                return
            if self.page=='BackupRecovery' and not self.backup26.busy and not self.backup26.exists(self.backup26.pending) and self.backup_allowed():
                if k=='reset49' and not self.recovery49_confirm:
                    self.reset_menu54=True;return
                if self.reset_menu54:
                    if k in ('reset-full54','reset-settings54'):
                        self.recovery49_confirm=('reset' if k=='reset-full54' else 'reset-settings54',None)
                    elif k=='Home':self.page='Home'
                    elif k=='Recent':self.openapp('Recent')
                    elif k!='Back':return
                    self.reset_menu54=False;return
        result=super().gesture(a,b)
        if self.page!='BackupRecovery':self.reset_menu54=False
        return result



# 3.17: separate, read-only USB file access and explicit background-job controls.
USB55_MAX=512*1024*1024
USB55_TYPES=frozenset(('vfat','exfat','ntfs','ntfs3','ext2','ext3','ext4','iso9660','udf'))
USB55_PAGES=('USB55','USBFiles55','USBItem55')
def usb_name55(v):
    return isinstance(v,str) and 0<len(v)<=200 and not v.startswith('.') and '/' not in v and all(ord(c)>=32 and ord(c)!=127 and not 0xD800<=ord(c)<=0xDFFF for c in v) and len(os.fsencode(v))<=240

def usb_rows55(data,verify=True):
    out=[]
    def walk(rows,usb=False,depth=0):
        if depth>5 or not isinstance(rows,list):return
        for v in rows[:128]:
            if not isinstance(v,dict):continue
            kind=v.get('type');via=usb or (kind=='disk' and v.get('tran')=='usb')
            dev=v.get('path');num=v.get('maj:min');fs=v.get('fstype')
            if via and kind in ('disk','part') and isinstance(fs,str) and fs.lower() in USB55_TYPES and isinstance(dev,str) and re.fullmatch(r'/dev/[A-Za-z0-9._-]{1,80}',dev) and isinstance(num,str) and re.fullmatch(r'\d{1,5}:\d{1,7}',num):
                valid=True
                if verify:
                    try:
                        st=os.lstat(dev);valid=stat.S_ISBLK(st.st_mode) and f'{os.major(st.st_rdev)}:{os.minor(st.st_rdev)}'==num
                    except OSError:valid=False
                if valid:
                    mounts=v.get('mountpoints')
                    mounts=[x for x in mounts if isinstance(x,str) and x.startswith('/')] if isinstance(mounts,list) else []
                    uuid=str(v.get('uuid') or '')[:128]
                    out.append(dict(id=(dev,num,uuid),dev=dev,num=num,fs=fs,size=max(0,v.get('size',0)) if type(v.get('size')) is int else 0,
                                    name=str(v.get('label') or Path(dev).name)[:100],mounts=mounts))
            walk(v.get('children'),via,depth+1)
    walk(data.get('blockdevices',[]) if isinstance(data,dict) else [])
    return out[:32]

def usb_scan55():
    r=sp.run(['/usr/bin/lsblk','--json','--bytes','--tree','--output','PATH,TYPE,TRAN,SIZE,FSTYPE,LABEL,UUID,MAJ:MIN,MOUNTPOINTS'],stdout=sp.PIPE,stderr=sp.PIPE,timeout=8,check=True)
    if len(r.stdout)>1024*1024:raise ValueError('Too many block devices')
    return usb_rows55(json.loads(r.stdout))

def usb_root55(row):
    if len(row['mounts'])!=1:raise ValueError('Volume must have one safe mount point')
    root=Path(row['mounts'][0])
    if not any(base in root.parents for base in (Path('/media'),Path('/run/media'),Path('/mnt'))) or root.resolve()!=root or not root.is_dir() or not os.path.ismount(root):
        raise ValueError('Mount point is outside removable storage')
    st=root.stat()
    if f'{os.major(st.st_dev)}:{os.minor(st.st_dev)}'!=row['num']:
        # Some filesystems report a virtual st_dev; do not trust a mismatched mount.
        raise ValueError('Mount identity could not be verified')
    return root

def usb_open55(root,parts=(),file=False,expected=None):
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    base=os.fstat(fd).st_dev
    try:
        if expected and f'{os.major(base)}:{os.minor(base)}'!=expected:raise ValueError('USB mount changed')
        for i,name in enumerate(parts):
            if not usb_name55(name):raise ValueError('Unsafe filename')
            flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK
            if not (file and i==len(parts)-1):flags|=os.O_DIRECTORY
            nextfd=os.open(name,flags,dir_fd=fd)
            os.close(fd);fd=nextfd
            st=os.fstat(fd)
            if st.st_dev!=base:raise ValueError('Nested mounts are not browsed')
        if file and not stat.S_ISREG(os.fstat(fd).st_mode):raise ValueError('Regular files only')
        return fd
    except BaseException:
        os.close(fd);raise

def usb_list55(root,parts,expected=None):
    fd=usb_open55(root,parts,expected=expected)
    try:
        rows=[];limited=False;dev=os.fstat(fd).st_dev
        with os.scandir(fd) as scan:
            for i,e in enumerate(scan):
                if i>=2000:limited=True;break
                if not usb_name55(e.name):continue
                try:st=e.stat(follow_symlinks=False)
                except OSError:continue
                if st.st_dev!=dev:continue
                if stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode):
                    rows.append((e.name,stat.S_ISDIR(st.st_mode),st.st_size))
        return sorted(rows,key=lambda r:(not r[1],r[0].casefold())),limited
    finally:os.close(fd)

def usb_import55(home,root,parts,cancel,progress,expected=None,folder="USB Imports"):
    if folder not in ("USB Imports","Phone Imports"):raise ValueError("Invalid import destination")
    if not parts or not usb_name55(parts[-1]):raise ValueError('Select a regular file')
    home=Path(home)
    src=usb_open55(root,parts,True,expected)
    dest=None;tmp=None;child=None
    try:
        before=os.fstat(src)
        if not 0<=before.st_size<=USB55_MAX:raise ValueError('Import limit is 512 MiB per file')
        # Descend via no-follow directory descriptors; never follow a user symlink.
        dest=os.open(home,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        base=os.fstat(dest).st_dev
        for name in ('Downloads',folder):
            try:os.mkdir(name,mode=0o700,dir_fd=dest)
            except FileExistsError:pass
            child=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=dest)
            if os.fstat(child).st_dev!=base:
                os.close(child);child=None;raise ValueError('Import destination is not internal storage')
            os.close(dest);dest=child;child=None
        fs=os.fstatvfs(dest)
        if fs.f_bavail*fs.f_frsize<before.st_size+32*1024*1024:raise ValueError('Insufficient free storage')
        name=parts[-1];tmp='.pocket-usb-'+uuid4().hex
        out=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=dest)
        done=0
        with os.fdopen(out,'wb') as target:
            while True:
                if cancel.is_set():raise ValueError('Import cancelled')
                block=os.read(src,262144)
                if not block:break
                done+=len(block)
                if done>before.st_size:raise ValueError('File changed during import')
                target.write(block);progress(done,before.st_size)
            after=os.fstat(src)
            if done!=before.st_size or after.st_mtime_ns!=before.st_mtime_ns or after.st_size!=before.st_size:raise ValueError('File changed during import')
            target.flush();os.fsync(target.fileno())
        if cancel.is_set():raise ValueError('Import cancelled')
        for n in range(1000):
            final=name if n==0 else str(n)+'-'+name
            try:
                os.link(tmp,final,src_dir_fd=dest,dst_dir_fd=dest,follow_symlinks=False)
                os.unlink(tmp,dir_fd=dest);tmp=None;os.fsync(dest)
                return final
            except FileExistsError:continue
        raise ValueError('Too many files with the same name')
    finally:
        os.close(src)
        if child is not None:os.close(child)
        if dest is not None:
            if tmp is not None:
                try:os.unlink(tmp,dir_fd=dest)
                except OSError:pass
            os.close(dest)

class USBWorker55:
    def __init__(self,home):
        self.home=Path(home);self.thread=None;self.kind='';self.result=None;self.cancel=threading.Event()
        self.rows=[];self.files=[];self.limited=False;self.message='Refresh to detect USB storage';self.rev=0;self.done=0;self.total=0
    @property
    def busy(self):return self.thread is not None and self.thread.is_alive()
    def start(self,kind,ident=None,parts=()):
        if self.thread is not None:return False
        self.kind=kind;self.cancel.clear();self.result=None;self.done=self.total=0;self.limited=False
        self.message={'scan':'Detecting USB volumes','mount':'Mounting read-only','eject':'Unmounting volume','browse':'Reading files','import':'Importing file'}[kind];self.rev+=1
        def work():
            try:
                rows=usb_scan55()
                if kind=='scan':value=('rows',rows,'No compatible USB volumes' if not rows else 'Select a volume')
                else:
                    row=next((v for v in rows if v['id']==ident),None)
                    if row is None:raise ValueError('USB volume no longer available')
                    if kind in ('mount','eject'):
                        binary=shutil.which('udisksctl',path='/usr/bin:/bin')
                        if not binary:raise ValueError('Install udisks2 to mount or eject')
                        if kind=='mount':
                            if row['mounts']:raise ValueError('Volume is already mounted')
                            cmd=[binary,'mount','--block-device',row['dev'],'--options','ro,nosuid,nodev,noexec','--no-user-interaction']
                        else:
                            usb_root55(row)
                            cmd=[binary,'unmount','--block-device',row['dev'],'--no-user-interaction']
                        r=sp.run(cmd,stdout=sp.PIPE,stderr=sp.PIPE,timeout=20,check=False,text=True)
                        if r.returncode:raise ValueError('Mount/unmount denied or volume busy')
                        value=('rows',usb_scan55(),'Mounted; select Browse' if kind=='mount' else 'Unmounted; check all other volumes')
                    else:
                        root=usb_root55(row)
                        if kind=='browse':value=('files',usb_list55(root,parts,row['num']),'Read-only USB browser')
                        else:
                            def progress(done,total):self.done=done;self.total=total
                            value=('import',usb_import55(self.home,root,parts,self.cancel,progress,row['num']),'Imported to Downloads/USB Imports')
                self.result=value
            except (OSError,ValueError,sp.SubprocessError,TypeError,KeyError) as exc:
                self.result=('error',None,str(exc)[:100] or 'USB operation failed')
        self.thread=threading.Thread(target=work,daemon=True);self.thread.start();return True
    def poll(self):
        if self.thread is None or self.busy:return None
        self.thread=None;result=self.result or ('error',None,'USB operation failed')
        kind,value,self.message=result
        if kind=='rows':self.rows=value
        if kind=='files':self.files,self.limited=value
        if kind=='error' and self.kind in ('scan','mount','eject'):self.rows=[]
        self.rev+=1;return kind
    def close(self):
        self.cancel.set()
        if self.thread:self.thread.join(1)

class Pocket55(Pocket54):
    fm_pages=Pocket54.fm_pages+USB55_PAGES
    settings_pages=Pocket54.settings_pages+('Background55',)
    entries3=Pocket54.entries3+(('Background55','Background tasks','running apps active jobs playback management'),)
    def __init__(self,*args):
        super().__init__(*args)
        self.usb55=USBWorker55(self.home);self.usb_id55=None;self.usb_parts55=();self.usb_offset55=0;self.usb_volume55=0;self.usb_selected55=None
        self.usb_confirm55=None;self.usb_seen55=None;self.bg_page55=0;self.bg_confirm55=None;self.bg_msg55=''
    def task_safe_page(self,p):
        if p in USB55_PAGES:return 'Files'
        if p=='Background55':return 'SetCare'
        return super().task_safe_page(p)
    def capture_allowed36(self):
        return self.page not in USB55_PAGES and super().capture_allowed36()
    def quiet51(self):
        return not (hasattr(self,'usb55') and self.usb55.thread is not None) and super().quiet51()
    def ota_safe47(self):
        if hasattr(self,'usb55') and self.usb55.thread is not None:return 'Finish USB work first'
        return super().ota_safe47()
    def fm_refresh(self):
        super().fm_refresh()
        if self.fmsort=='size':
            def size(q):
                try:return (not q.is_dir(),-q.stat().st_size if q.is_file() else 0,q.name.casefold())
                except OSError:return (True,0,q.name.casefold())
            self.fmitems.sort(key=size)
    def files55_draw(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'My files',18,anchor='lm');self.panel35(im,d,169,22,66,25,'search','Search')
        for i,k in enumerate(list(FILE_GROUPS)+['Recent files']):
            x=5+(i%3)*78;y=51+(i//3)*44
            self.panel35(im,d,x,y,74,40,k,k)
        usage=shutil.disk_usage(self.fmroot)
        self.panel35(im,d,5,143,230,39,'internal','Internal storage')
        self.text35(d,120,188,fm_size(usage.free)+' free',10,c['sub'])
        self.panel35(im,d,5,199,113,36,'usb-open55','USB drive',True)
        self.panel35(im,d,122,199,113,36,'mtp-open','USB phone',True)
        self.panel35(im,d,5,241,113,31,'Favorites','Favorites')
        self.panel35(im,d,122,241,113,31,'trash','Recycle bin')
        self.nav35(im);return im
    def list55_draw(self):
        im,d=self.page40();c=self.colors
        name=self.fmcategory or ('Search: '+self.fmquery if self.fmquery else 'Internal storage' if self.fmfolder==self.fmroot else self.fmfolder.name)
        self.panel35(im,d,5,22,31,26,'up','‹')
        self.text35(d,42,35,name,15,c['ink'],'lm',123)
        self.panel35(im,d,169,22,66,26,'sort',{'name':'Recent' if self.fmcategory=='Recent files' else 'A–Z','date':'Date','size':'Size'}.get(self.fmsort,'A–Z'))
        for x,w,key,label in ((5,56,'search','Search'),(64,57,'select','Done' if self.fmselect else 'Select'),(124,55,'refresh55','Refresh'),(182,53,'folder','+ Folder')):
            if key!='folder' or not (self.fmcategory or self.fmquery):self.panel35(im,d,x,53,w,28,key,label,key=='select' and self.fmselect)
        for i,q in enumerate(self.fmitems[self.fmoffset*4:self.fmoffset*4+4]):
            y=87+i*37
            try:
                isdir=q.is_dir();desc='Folder' if isdir else fm_size(q.stat().st_size)
                if self.fmcategory or self.fmquery:desc=str(q.parent.relative_to(self.fmroot))+' · '+desc
            except (OSError,ValueError):isdir=False;desc='Unavailable'
            active=self.fmselect and q in self.fmmarked
            d.rounded_rectangle((5,y,234,y+33),5,fill=c['selected'] if active else c['card'])
            self.text35(d,12,y+10,('▸ ' if isdir else '')+q.name,13,c['ink'],'lm',214)
            self.text35(d,12,y+24,('Selected · ' if active else '')+desc,10,c['sub'],'lm',214)
            self.hit35(5,y,230,34,('item',str(q)))
        if not self.fmitems:self.text35(d,120,155,'No files',14,c['sub'])
        if self.fmselect and self.fmmarked:self.panel35(im,d,5,239,230,29,'batch',f'Copy selected ({len(self.fmmarked)})',True)
        elif self.fmclip and not (self.fmcategory or self.fmquery):
            self.panel35(im,d,5,239,145,29,'paste','Paste '+self.fmclip[0],True);self.panel35(im,d,154,239,81,29,'clearclip','Cancel')
        else:
            self.panel35(im,d,5,239,40,29,'prev','‹')
            self.text35(d,120,253,f'{self.fmoffset+1} / {max(1,(len(self.fmitems)+3)//4)} · {len(self.fmitems)} items',10,c['sub'])
            self.panel35(im,d,195,239,40,29,'next','›')
        self.text35(d,120,279,self.fmmsg or ('Scan limited to 4,000 entries' if self.fmtruncated else 'Swipe up or down to page'),9,c['sub'],maxw=230)
        self.nav35(im);return im
    def usb_begin55(self):
        self.page='USB55';self.usb_confirm55=None;self.usb_volume55=0
        if self.usb55.thread is None:self.usb55.start('scan')
    def usb_browse55(self,parts=()):
        self.usb_parts55=tuple(parts);self.usb_offset55=0;self.usb55.files=[];self.usb_selected55=None
        if self.usb55.start('browse',self.usb_id55,self.usb_parts55):self.page='USBFiles55'
    def usb_draw55(self):
        im,d=self.page40();c=self.colors;w=self.usb55
        self.text35(d,8,34,'USB storage' if self.page=='USB55' else 'USB files' if self.page=='USBFiles55' else 'Import file',18,anchor='lm')
        if w.thread is not None:
            self.text35(d,120,117,w.message,15,c['ink'])
            if w.kind=='import':
                pct=w.done*100//max(1,w.total)
                self.text35(d,120,144,f'{pct}% · '+fm_size(w.done),13,c['sub'])
                d.rounded_rectangle((10,166,230,178),5,fill=c['card'])
                if pct:d.rounded_rectangle((10,166,10+min(220,int(pct*2.2)),178),5,fill=c['accent'])
                self.panel35(im,d,5,218,230,33,'usb-cancel55','Cancel import')
            else:self.text35(d,120,146,'Please wait',12,c['sub'])
        elif self.usb_confirm55:
            action=self.usb_confirm55
            self.text35(d,120,94,'Unmount this volume?' if action=='eject' else 'Mount USB read-only?',16,c['ink'])
            self.text35(d,120,124,'Close other files on this volume.' if action=='eject' else 'No automatic writes to the drive.',11,c['sub'])
            self.text35(d,120,145,'Remove only after all volumes unmount.' if action=='eject' else 'Uses Debian udisks2 permissions.',11,c['sub'])
            self.panel35(im,d,5,208,112,35,'usb-no55','Cancel')
            self.panel35(im,d,122,208,113,35,'usb-yes55','Unmount' if action=='eject' else 'Mount',True)
        elif self.page=='USB55':
            rows=w.rows;self.usb_volume55=max(0,min(self.usb_volume55,len(rows)-1))
            self.panel35(im,d,5,49,230,29,'usb-refresh55','Refresh volumes')
            if rows:
                row=rows[self.usb_volume55];self.usb_id55=row['id']
                d.rounded_rectangle((5,84,234,149),5,fill=c['card'])
                self.text35(d,12,97,row['name'],14,c['ink'],'lm',216)
                self.text35(d,12,115,row['fs'].upper()+' · '+fm_size(row['size']),11,c['sub'],'lm')
                self.text35(d,12,135,'Mounted' if row['mounts'] else 'Not mounted',12,c['sub'],'lm')
                self.panel35(im,d,5,155,43,28,'usb-prev55','‹')
                self.text35(d,120,169,f'{self.usb_volume55+1} / {len(rows)}',11,c['sub'])
                self.panel35(im,d,192,155,43,28,'usb-next55','›')
                if row['mounts']:
                    self.panel35(im,d,5,192,113,37,'usb-browse55','Browse',True)
                    self.panel35(im,d,122,192,113,37,'usb-eject55','Unmount')
                else:self.panel35(im,d,5,192,230,37,'usb-mount55','Mount read-only',True)
            else:
                self.text35(d,120,125,'No USB volumes detected',14,c['sub'])
                self.text35(d,120,145,'Connect a compatible USB drive.',11,c['sub'])
        elif self.page=='USBFiles55':
            self.text35(d,120,58,' / '.join(self.usb_parts55) or 'USB root',12,c['sub'],maxw=220)
            self.panel35(im,d,5,72,112,27,'usb-up55','Up')
            self.panel35(im,d,122,72,113,27,'usb-file-refresh55','Refresh')
            files=w.files;self.usb_offset55=max(0,min(self.usb_offset55,max(0,(len(files)-1)//4)))
            for i,(name,isdir,size) in enumerate(files[self.usb_offset55*4:self.usb_offset55*4+4]):
                y=104+i*33
                d.rounded_rectangle((5,y,234,y+30),5,fill=c['card'])
                self.text35(d,12,y+9,('▸ ' if isdir else '')+name,13,c['ink'],'lm',214)
                self.text35(d,12,y+23,'Folder' if isdir else fm_size(size),10,c['sub'],'lm')
                self.hit35(5,y,230,31,('usb-item55',name,isdir,size))
            if not files:self.text35(d,120,160,'No readable files',13,c['sub'])
            self.panel35(im,d,5,237,42,29,'usb-file-prev55','‹')
            self.text35(d,120,251,f'{self.usb_offset55+1} / {max(1,(len(files)+3)//4)}',11,c['sub'])
            self.panel35(im,d,193,237,42,29,'usb-file-next55','›')
        else:
            row=self.usb_selected55
            if row:
                self.text35(d,120,95,row[0],16,c['ink'],maxw=222)
                self.text35(d,120,126,fm_size(row[2]),12,c['sub'])
                self.text35(d,120,151,'Import a copy to internal storage.',11,c['sub'])
                self.panel35(im,d,5,191,230,42,'usb-import55','Import to Downloads',True)
        self.text35(d,120,278,w.message if not w.limited or self.page!='USBFiles55' else 'First 2,000 entries scanned',9,c['sub'],maxw=231)
        self.nav35(im);return im
    def bg_rows55(self):
        rows=[]
        if self.music.proc or self.music.held:rows.append(('music','Music','Paused' if self.music.paused else 'Playing','Music'))
        if self.video.path and self.video.state in ('Paused','Playing'):rows.append(('video','Video',self.video.state,'Video'))
        if self.terms:rows.append(('terminal','Terminal',f'{len(self.terms)} shell session(s)','Terminal'))
        if self.zero.proc and self.zero.proc.poll() is None:rows.append(('zero','CP0','Guest session','Zero'))
        if self.chrome38.running or self.chromium29.running:rows.append(('browser','Browser','Browser process','Browser'))
        for key,name,busy in (('usb','USB storage',self.usb55.thread is not None),('copy','File copy',self.fmjob is not None),('download','Browser download',self.download30.busy),('backup','Backup / restore',self.backup26.busy),('ota','Software update',self.ota45.busy or self.ota_inflight47),('record','Screen recording',self.rec44.busy),('bt','Bluetooth transfer',bool(self.share41.proc)),('wifi','Wi-Fi transfer',bool(self.wifi43.session and not self.wifi43.session.closed.is_set())),('app','App task',self.runtime34.busy or bool(self.online32.job))):
            if busy:rows.append((key,name,'Active job',None))
        return rows
    def bg55_draw(self):
        im,d=self.page40();c=self.colors
        self.text35(d,8,34,'Background tasks',18,anchor='lm')
        if self.bg_confirm55:
            self.text35(d,120,105,'Stop '+self.bg_confirm55+'?',17,c['ink'])
            self.text35(d,120,136,'Playback will stop.',12,c['sub'])
            self.panel35(im,d,5,202,112,36,'bg-no55','Cancel')
            self.panel35(im,d,122,202,113,36,'bg-yes55','Stop',True)
        else:
            rows=self.bg_rows55();self.bg_page55=max(0,min(self.bg_page55,max(0,(len(rows)-1)//4)))
            for i,(key,title,detail,app) in enumerate(rows[self.bg_page55*4:self.bg_page55*4+4]):
                y=51+i*46
                d.rounded_rectangle((5,y,234,y+42),5,fill=c['card'])
                self.text35(d,12,y+11,title,13,c['ink'],'lm',136)
                self.text35(d,12,y+29,detail,11,c['sub'],'lm',136)
                if app and app in self.apps and app not in self.prefs['hidden']:
                    self.hit35(5,y,139,43,('bg-open55',app))
                if key=='music':
                    self.panel35(im,d,144,y+5,44,32,'bg-music-pause55','Play' if self.music.paused else 'Pause')
                    self.panel35(im,d,191,y+5,40,32,('bg-stop55','music'),'Stop')
                elif key=='video':self.panel35(im,d,165,y+5,66,32,('bg-stop55','video'),'Stop')
                elif app and app in self.apps and app not in self.prefs['hidden']:self.panel35(im,d,165,y+5,66,32,('bg-open55',app),'Open')
            if not rows:self.text35(d,120,143,'No background jobs',15,c['sub'])
            self.panel35(im,d,5,240,43,29,'bg-prev55','‹')
            self.text35(d,120,254,f'{len(rows)} active · {self.bg_page55+1} / {max(1,(len(rows)+3)//4)}',11,c['sub'])
            self.panel35(im,d,192,240,43,29,'bg-next55','›')
        self.text35(d,120,279,self.bg_msg55 or 'Recent apps are not all running jobs',9,c['sub'],maxw=230)
        self.nav35(im);return im
    def recent51_draw(self):
        im=super().recent51_draw();d=NatureDraw(im,self.colors)
        self.panel35(im,d,174,22,61,25,'bg-open-page55','Tasks')
        return im
    def settings_back(self):
        if self.page=='Background55':self.page='Recent';return
        return super().settings_back()
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'usb55'):return changed
        w=self.usb55;result=w.poll()
        if result=='import':self.post_alert('copy');self.page='USBFiles55' if self.page=='USBItem55' else self.page
        state=(w.rev,w.done//262144,w.total)
        if state!=self.usb_seen55:self.usb_seen55=state;changed=True
        return changed
    def draw(self):
        if self.page in ('Files','FileList','Background55')+USB55_PAGES and not self.protected35() and not self.locked_view():
            self.tick();self.guard()
            if not self.protected35() and not self.locked_view():
                self.map35=None;self.raw35=[];self.physical35=[]
                if self.page=='Files':return self.files55_draw()
                if self.page=='FileList':return self.list55_draw()
                if self.page=='Background55':return self.bg55_draw()
                if self.page in USB55_PAGES:return self.usb_draw55()
        return super().draw()
    def gesture(self,a,b):
        if not self.protected35() and not self.locked_view():
            self.guard()
            if self.pinmode:return super().gesture(a,b)
            tap=max(abs(a[0]-b[0]),abs(a[1]-b[1]))<23
            k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
            if tap and self.page=='Files' and k=='usb-open55':self.usb_begin55();return
            if tap and self.page=='FileList' and k in ('sort','refresh55'):
                if k=='sort':self.fmsort=('name','date','size')[(('name','date','size').index(self.fmsort)+1)%3];self.fmoffset=0
                try:self.fm_refresh();self.fmmsg=''
                except (OSError,ValueError):self.fmmsg='Folder unavailable'
                return
            if tap and ((self.page=='Recent' and k=='bg-open-page55') or (self.page=='SetSearch' and k=='Background55')):
                self.page='Background55';self.bg_page55=0;self.bg_confirm55=None;self.bg_msg55='';return
            if self.page=='Background55':
                if not tap:return
                if k=='Back':self.page='Recent';self.bg_confirm55=None
                elif k in ('Home','Recent'):self.page=k;self.bg_confirm55=None
                elif self.bg_confirm55:
                    action=self.bg_confirm55;self.bg_confirm55=None
                    if k=='bg-yes55':
                        if action=='music':self.music_checkpoint(True);self.music.stop()
                        elif action=='video':self.video.stop()
                        self.bg_msg55='Playback stopped'
                elif k in ('bg-prev55','bg-next55'):self.bg_page55+=1 if k=='bg-next55' else -1
                elif k=='bg-music-pause55':
                    if self.music.proc:self.music.pause()
                    else:self.bg_msg55='Open Music to resume'
                elif isinstance(k,tuple) and k[0]=='bg-stop55':self.bg_confirm55=k[1]
                elif isinstance(k,tuple) and k[0]=='bg-open55' and k[1] in self.apps and k[1] not in self.prefs['hidden']:self.openapp(k[1])
                return
            if self.page in USB55_PAGES:
                w=self.usb55
                if not tap:
                    if self.page=='USBFiles55' and abs(b[1]-a[1])>30:self.usb_offset55+=1 if b[1]<a[1] else -1
                    return
                if k=='usb-cancel55':w.cancel.set();return
                if k in ('Home','Recent'):self.usb_confirm55=None;self.page=k;return
                if w.thread is not None:
                    if k=='Back':self.page='Files'
                    return
                if self.usb_confirm55:
                    action=self.usb_confirm55;self.usb_confirm55=None
                    if k=='usb-yes55':
                        if self.backup26.busy or self.fmjob or self.ota45.busy or self.ota_inflight47:w.message='Finish active storage work first'
                        else:w.start(action,self.usb_id55)
                    return
                if self.page=='USB55':
                    if k=='Back':self.page='Files'
                    elif k=='usb-refresh55':w.start('scan')
                    elif k in ('usb-prev55','usb-next55'):self.usb_volume55+=1 if k=='usb-next55' else -1
                    elif k=='usb-mount55':self.usb_confirm55='mount'
                    elif k=='usb-eject55':self.usb_confirm55='eject'
                    elif k=='usb-browse55':self.usb_browse55()
                elif self.page=='USBFiles55':
                    if k in ('Back','usb-up55'):
                        if self.usb_parts55:self.usb_browse55(self.usb_parts55[:-1])
                        else:self.page='USB55';w.start('scan')
                    elif k=='usb-file-refresh55':self.usb_browse55(self.usb_parts55)
                    elif k in ('usb-file-prev55','usb-file-next55'):self.usb_offset55+=1 if k=='usb-file-next55' else -1
                    elif isinstance(k,tuple) and k[0]=='usb-item55':
                        if k[2]:self.usb_browse55(self.usb_parts55+(k[1],))
                        else:self.usb_selected55=k[1:];self.page='USBItem55'
                elif self.page=='USBItem55':
                    if k=='Back':self.page='USBFiles55'
                    elif k=='usb-import55' and self.usb_selected55:
                        if self.backup26.busy or self.fmjob or self.ota45.busy or self.ota_inflight47:w.message='Finish active storage work first'
                        else:w.start('import',self.usb_id55,self.usb_parts55+(self.usb_selected55[0],))
                return
        return super().gesture(a,b)



# USB phones expose MTP objects, not Linux block devices. Keep the two
# storage backends separate and mount only the explicitly selected phone.
MTP56_PAGES=('Phone56','PhoneFiles56','PhoneItem56')
def mtp_rows56(data):
    rows=[];seen=set()
    for line in data.splitlines()[:4096]:
        m=re.fullmatch(r'\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*0x([0-9a-fA-F]{4})\s*,\s*0x([0-9a-fA-F]{4})\s*,\s*(.*)',line)
        if not m:continue
        bus,dev=int(m[1]),int(m[2]);ident=(bus,dev,m[3].lower(),m[4].lower())
        if not 1<=bus<=255 or not 1<=dev<=127 or ident in seen:continue
        seen.add(ident)
        name=''.join(c for c in m[5] if c.isprintable()).strip()[:100]
        rows.append((ident,name or 'MTP device'))
    return rows[:32]

def mtp_scan56():
    binary=shutil.which('jmtpfs',path='/usr/bin:/bin')
    if not binary:raise ValueError('Install jmtpfs on the Pi')
    r=sp.run([binary,'-l'],stdout=sp.PIPE,stderr=sp.PIPE,timeout=12,check=False)
    rows=mtp_rows56(r.stdout[:262144].decode('utf-8','replace'))
    if r.returncode and not rows:raise ValueError('Unlock phone; allow file transfer')
    return rows

def mtp_mount56(root):
    with open('/proc/self/mountinfo',encoding='utf-8',errors='replace') as f:
        for line in f:
            a,sep,b=line.partition(' - ')
            if not sep:continue
            cols=a.split();tail=b.split()
            if len(cols)<6 or len(tail)<2:continue
            path=re.sub(r'\\([0-7]{3})',lambda m:chr(int(m[1],8)),cols[4])
            if path==str(root):
                if tail[0]!='fuse.jmtpfs' and not (tail[0]=='fuse' and tail[1]=='jmtpfs'):raise ValueError('Unexpected mount type')
                if not {'ro','nosuid','nodev','noexec'}.issubset(cols[5].split(',')):raise ValueError('Unsafe phone mount options')
                return cols[2]
    return None

class MTPWorker56:
    def __init__(self,home):
        self.home=Path(home);self.thread=None;self.proc=None;self.root=None;self.dev=None
        self.rows=[];self.files=[];self.limited=False;self.message='Unlock phone and select file transfer';self.kind=''
        self.rev=0;self.done=0;self.total=0;self.result=None;self.cancel=threading.Event();self.deadline=0
    @property
    def connected(self):
        return self.root is not None and self.proc is not None and self.proc.poll() is None and self.dev is not None
    def abort(self):
        self.cancel.set()
        proc=self.proc
        if proc is not None and proc.poll() is None:
            try:proc.terminate()
            except OSError:pass
    def cleanup(self):
        root,proc=self.root,self.proc
        self.dev=None
        if root:
            binary=shutil.which('fusermount',path='/usr/bin:/bin') or shutil.which('fusermount3',path='/usr/bin:/bin')
            if binary:
                try:sp.run([binary,'-u',str(root)],stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=5)
                except (OSError,sp.SubprocessError):pass
        if proc and proc.poll() is None:
            try:proc.terminate();proc.wait(timeout=3)
            except sp.TimeoutExpired:
                try:proc.kill();proc.wait(timeout=2)
                except (OSError,sp.SubprocessError):pass
            except OSError:pass
        if root:
            if binary:
                try:sp.run([binary,'-u',str(root)],stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=3)
                except (OSError,sp.SubprocessError):pass
            try:root.rmdir()
            except OSError:pass
        self.root=self.proc=None
    def start(self,kind,ident=None,parts=()):
        if self.thread is not None:return False
        self.kind=kind;self.cancel.clear();self.result=None;self.done=self.total=0
        self.deadline=time.monotonic()+(90 if kind=='import' else 35)
        self.message={'scan':'Detecting phones','connect':'Connecting read-only','disconnect':'Disconnecting phone','browse':'Reading phone files','import':'Importing file'}[kind];self.rev+=1
        def work():
            try:
                if kind=='scan':
                    if self.root:self.cleanup()
                    rows=mtp_scan56();value=('rows',rows,'Select a phone' if rows else 'Unlock phone; select File transfer')
                elif kind=='connect':
                    if self.root:self.cleanup()
                    if not any(row[0]==ident for row in mtp_scan56()):raise ValueError('Phone no longer detected')
                    if self.cancel.is_set():raise ValueError('Connection cancelled')
                    binary=shutil.which('jmtpfs',path='/usr/bin:/bin')
                    if not binary:raise ValueError('Install jmtpfs on the Pi')
                    self.root=Path(tempfile.mkdtemp(prefix='.pocket-mtp-',dir=self.home))
                    self.proc=sp.Popen([binary,'-f',f'-device={ident[0]},{ident[1]}','-o','ro,nosuid,nodev,noexec',str(self.root)],stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True)
                    end=time.monotonic()+18
                    while time.monotonic()<end and not self.cancel.is_set() and self.proc.poll() is None:
                        self.dev=mtp_mount56(self.root)
                        if self.dev:break
                        time.sleep(.15)
                    if not self.connected or self.cancel.is_set():raise ValueError('Connection failed; unlock phone and allow access')
                    value=('connected',None,'Connected read-only')
                elif kind=='disconnect':
                    self.cleanup();value=('disconnected',None,'Disconnected')
                else:
                    if not self.connected or mtp_mount56(self.root)!=self.dev:raise ValueError('Phone disconnected')
                    if kind=='browse':
                        value=('files',usb_list55(self.root,parts,self.dev),'Read-only phone storage')
                    else:
                        def progress(done,total):
                            self.done=done;self.total=total;self.deadline=time.monotonic()+90
                        value=('import',usb_import55(self.home,self.root,parts,self.cancel,progress,self.dev,'Phone Imports'),'Saved in Downloads/Phone Imports')
                if self.cancel.is_set() and kind!='disconnect':raise ValueError('Phone operation cancelled')
                self.result=value
            except (OSError,ValueError,sp.SubprocessError,TypeError,KeyError):
                if kind!='scan':
                    self.cleanup()
                self.result=('error',None,'Install jmtpfs on the Pi' if not shutil.which('jmtpfs',path='/usr/bin:/bin') else 'Cancelled / unavailable' if self.cancel.is_set() else 'Unlock phone; allow file transfer')
        self.thread=threading.Thread(target=work,daemon=True);self.thread.start();return True
    def poll(self):
        if self.thread is None:return None
        if self.thread.is_alive():
            if time.monotonic()>self.deadline and not self.cancel.is_set():self.abort()
            return None
        self.thread=None;kind,value,self.message=self.result or ('error',None,'Phone operation failed')
        if kind=='rows':self.rows=value
        elif kind=='files':self.files,self.limited=value
        elif kind in ('error','disconnected'):self.files=[];self.rows=[]
        self.rev+=1;return kind
    def close(self):
        self.abort()
        if self.thread:self.thread.join(3)
        if not self.thread or not self.thread.is_alive():self.cleanup()

class Pocket56(Pocket55):
    fm_pages=Pocket55.fm_pages+MTP56_PAGES
    def __init__(self,*args):
        super().__init__(*args)
        self.mtp56=MTPWorker56(self.home);self.mtp_index56=0;self.mtp_parts56=();self.mtp_offset56=0
        self.mtp_item56=None;self.mtp_seen56=None
    def task_safe_page(self,p):
        if p in MTP56_PAGES:return 'Files'
        return super().task_safe_page(p)
    def capture_allowed36(self):
        return self.page not in MTP56_PAGES and super().capture_allowed36()
    def quiet51(self):
        return not (hasattr(self,'mtp56') and (self.mtp56.thread is not None or self.mtp56.root is not None)) and super().quiet51()
    def ota_safe47(self):
        if hasattr(self,'mtp56') and (self.mtp56.thread is not None or self.mtp56.root is not None):return 'Disconnect phone first'
        return super().ota_safe47()
    def bg_rows55(self):
        rows=super().bg_rows55()
        if self.mtp56.thread is not None:rows.append(('mtp','Phone transfer','Active job',None))
        return rows
    def mtp_browse56(self,parts=()):
        self.mtp_parts56=tuple(parts);self.mtp_offset56=0;self.mtp56.files=[];self.mtp_item56=None
        if self.mtp56.start('browse',parts=self.mtp_parts56):self.page='PhoneFiles56'
    def tick(self):
        changed=super().tick()
        if not hasattr(self,'mtp56'):return changed
        w=self.mtp56;result=w.poll()
        private=self.page not in MTP56_PAGES or self.protected35() or self.locked_view() or bool(self.pinmode)
        if private:
            if w.thread is not None and w.kind not in ('disconnect','scan'):w.abort()
            elif w.thread is None and w.root:w.start('disconnect')
        elif result=='connected':self.mtp_browse56()
        elif result=='import':self.post_alert('copy');self.page='PhoneFiles56'
        elif result in ('error','disconnected'):
            self.page='Phone56';self.mtp_parts56=();self.mtp_item56=None
        elif w.thread is None and w.root and not w.connected:
            w.start('disconnect');self.page='Phone56'
        state=(w.rev,w.done//262144,w.total)
        if state!=self.mtp_seen56:self.mtp_seen56=state;changed=True
        return changed
    def mtp_draw56(self):
        im,d=self.page40();c=self.colors;w=self.mtp56
        self.text35(d,8,34,{'Phone56':'USB phone','PhoneFiles56':'Phone files','PhoneItem56':'Import file'}[self.page],18,anchor='lm')
        if w.thread is not None:
            self.text35(d,120,109,w.message,15,c['ink'],maxw=226)
            if w.kind=='import':
                pct=min(100,w.done*100//max(1,w.total))
                self.text35(d,120,141,f'{pct}% · '+fm_size(w.done),13,c['sub'])
                d.rounded_rectangle((10,165,230,178),5,fill=c['card'])
                if pct:d.rounded_rectangle((10,165,10+int(pct*2.2),178),5,fill=c['accent'])
            else:self.text35(d,120,143,'Please wait',12,c['sub'])
            if w.kind!='disconnect':self.panel35(im,d,5,216,230,35,'mtp-cancel','Cancel')
        elif self.page=='Phone56':
            self.panel35(im,d,5,50,230,31,'mtp-refresh','Refresh phones')
            if w.connected:
                self.text35(d,120,110,'Connected (read-only)',15,c['ink'])
                self.panel35(im,d,5,185,113,40,'mtp-browse','Browse',True)
                self.panel35(im,d,122,185,113,40,'mtp-disconnect','Disconnect')
            elif w.rows:
                self.mtp_index56=max(0,min(self.mtp_index56,len(w.rows)-1))
                row=w.rows[self.mtp_index56]
                d.rounded_rectangle((5,89,234,146),5,fill=c['card'])
                self.text35(d,12,103,row[1],14,c['ink'],'lm',214)
                self.text35(d,12,126,'USB MTP · '+row[0][3]+':'+row[0][2],11,c['sub'],'lm')
                self.panel35(im,d,5,152,40,28,'mtp-prev','‹')
                self.text35(d,120,166,f'{self.mtp_index56+1} / {len(w.rows)}',11,c['sub'])
                self.panel35(im,d,195,152,40,28,'mtp-next','›')
                self.panel35(im,d,5,190,230,39,'mtp-connect','Connect read-only',True)
            else:
                self.text35(d,120,111,'No phone detected',15,c['ink'])
                self.text35(d,120,139,'Unlock your phone.',12,c['sub'])
                self.text35(d,120,159,'Select USB File transfer.',12,c['sub'])
                self.text35(d,120,181,'Allow access on the phone.',12,c['sub'])
        elif self.page=='PhoneFiles56':
            self.text35(d,120,58,' / '.join(self.mtp_parts56) or 'Phone storage',12,c['sub'],maxw=220)
            for x,key,label in ((5,'mtp-up','Up'),(82,'mtp-files-refresh','Refresh'),(159,'mtp-disconnect','Disconnect')):
                self.panel35(im,d,x,72,76,27,key,label)
            files=w.files;self.mtp_offset56=max(0,min(self.mtp_offset56,max(0,(len(files)-1)//4)))
            for i,(name,isdir,size) in enumerate(files[self.mtp_offset56*4:self.mtp_offset56*4+4]):
                y=104+i*33
                d.rounded_rectangle((5,y,234,y+30),5,fill=c['card'])
                self.text35(d,12,y+9,('▸ ' if isdir else '')+name,13,c['ink'],'lm',214)
                self.text35(d,12,y+23,'Folder' if isdir else fm_size(size),10,c['sub'],'lm')
                self.hit35(5,y,230,31,('mtp-item',name,isdir,size))
            if not files:self.text35(d,120,160,'No readable files',13,c['sub'])
            self.panel35(im,d,5,237,42,29,'mtp-file-prev','‹')
            self.text35(d,120,251,f'{self.mtp_offset56+1} / {max(1,(len(files)+3)//4)}',11,c['sub'])
            self.panel35(im,d,193,237,42,29,'mtp-file-next','›')
        elif self.mtp_item56:
            row=self.mtp_item56
            self.text35(d,120,95,row[0],16,c['ink'],maxw=222)
            self.text35(d,120,126,fm_size(row[2]),12,c['sub'])
            self.text35(d,120,151,'Copy to Downloads/Phone Imports',11,c['sub'],maxw=228)
            self.panel35(im,d,5,191,230,40,'mtp-import','Import file',True)
        self.text35(d,120,278,w.message if not w.limited or self.page!='PhoneFiles56' else 'First 2,000 entries scanned',9,c['sub'],maxw=231)
        self.nav35(im);return im
    def draw(self):
        if self.page in MTP56_PAGES and not self.protected35() and not self.locked_view():
            self.tick();self.guard()
            if self.page in MTP56_PAGES and not self.protected35() and not self.locked_view():
                self.map35=None;self.raw35=[];self.physical35=[]
                return self.mtp_draw56()
        return super().draw()
    def gesture(self,a,b):
        if not self.protected35() and not self.locked_view():
            self.guard()
            if self.pinmode:return super().gesture(a,b)
            tap=max(abs(a[0]-b[0]),abs(a[1]-b[1]))<23
            k=next((k for l,t,r,h,k in self.buttons if l<=a[0]<r and t<=a[1]<h),None)
            w=self.mtp56
            if tap and self.page=='Files' and k=='mtp-open':
                self.page='Phone56';self.mtp_index56=0
                if w.thread is None:w.start('scan')
                return
            if self.page in MTP56_PAGES:
                if not tap:
                    if self.page=='PhoneFiles56' and abs(b[1]-a[1])>30:self.mtp_offset56+=1 if b[1]<a[1] else -1
                    return
                if k=='mtp-cancel':w.abort();return
                if k in ('Home','Recent') or (k=='Back' and self.page=='Phone56'):
                    if w.thread is not None and w.kind!='disconnect':w.abort()
                    elif w.root and w.thread is None:w.start('disconnect')
                    self.page='Files' if k=='Back' else k;return
                if w.thread is not None:return
                if k=='mtp-disconnect':w.start('disconnect');self.page='Phone56';return
                if self.page=='Phone56':
                    if k=='mtp-refresh' and not w.connected:w.start('scan')
                    elif k in ('mtp-prev','mtp-next'):self.mtp_index56+=1 if k=='mtp-next' else -1
                    elif k=='mtp-connect' and w.rows:
                        if self.backup26.busy or self.fmjob or self.ota45.busy or self.ota_inflight47:w.message='Finish active storage work first'
                        else:w.start('connect',w.rows[self.mtp_index56][0])
                    elif k=='mtp-browse':self.mtp_browse56()
                elif self.page=='PhoneFiles56':
                    if k in ('Back','mtp-up'):
                        if self.mtp_parts56:self.mtp_browse56(self.mtp_parts56[:-1])
                        else:self.page='Phone56'
                    elif k=='mtp-files-refresh':self.mtp_browse56(self.mtp_parts56)
                    elif k in ('mtp-file-prev','mtp-file-next'):self.mtp_offset56+=1 if k=='mtp-file-next' else -1
                    elif isinstance(k,tuple) and k[0]=='mtp-item':
                        if k[2]:self.mtp_browse56(self.mtp_parts56+(k[1],))
                        else:self.mtp_item56=k[1:];self.page='PhoneItem56'
                elif self.page=='PhoneItem56':
                    if k=='Back':self.page='PhoneFiles56'
                    elif k=='mtp-import' and self.mtp_item56:
                        if self.backup26.busy or self.fmjob or self.ota45.busy or self.ota_inflight47:w.message='Finish active storage work first'
                        elif self.mtp_item56[2]>USB55_MAX:w.message='Maximum file size: 512 MiB'
                        else:w.start('import',parts=self.mtp_parts56+(self.mtp_item56[0],))
                return
        return super().gesture(a,b)


def video_display_regions(diff,fullscreen=False):
    # Keep the moving picture independent of the time/seek controls.
    # Each nonempty window is transmitted as one contiguous pixel stream.
    if fullscreen:
        box=diff.getbbox()
        return [box] if box else []
    regions=[]
    for top,bottom in ((0,31),(31,211),(211,320)):
        box=diff.crop((0,top,240,bottom)).getbbox()
        if box:
            l,t,r,b=box;regions.append((l,t+top,r,b+top))
    return regions

class VideoTouchBuffer:
    def __init__(self):
        self.samples=[];self.started=None;self.released=False
    def capture(self,irq,read):
        if self.released:return
        if irq():
            if self.samples:self.released=True
            return
        if self.started is None:self.started=time.monotonic()
        sample=(read(0xd0),read(0x90))
        if not irq():self.samples.append(sample)
        elif self.samples:self.released=True
        if len(self.samples)>200:self.samples.pop(100)
    def take(self):
        result=(self.started,self.samples,self.released)
        self.started=None;self.samples=[];self.released=False
        return result

def lcd_pixels(lcd,data):
    # spidev.writebytes2 accepts buffer-protocol objects and handles its own chunks.
    # Older spidev releases retain the previously working manual transfer.
    method=getattr(lcd,'writebytes2',None)
    if method:
        try:
            method(data);return
        except (TypeError,NotImplementedError):pass
    for j in range(0,len(data),3840):lcd.writebytes(list(data[j:j+3840]))

@lru_cache(5)
def brightness_table(level):
    return [int(v*level/100) for v in range(256)]*3

RGB565_TABLES=tuple([fn(v) for v in range(256)] for fn in (lambda v:v&248,lambda v:v>>5,lambda v:(v&28)<<3,lambda v:v>>3))
def encode(im):
    r,g,b=im.split()
    a,c,e,f=RGB565_TABLES
    hi=ImageChops.add(r.point(a),g.point(c))
    lo=ImageChops.add(g.point(e),b.point(f))
    return Image.merge('LA',(hi,lo)).tobytes()

from PIL import ImageChops
def calibration(path):
    with path.open('rb') as f:m=json.loads(f.read(32769))['affine']
    if not (isinstance(m,list) and len(m)==2 and all(isinstance(row,list) and len(row)==3 and all(type(v) in (int,float) and math.isfinite(v) and abs(v)<1e6 for v in row) for row in m)):
        raise ValueError('Expected two finite calibration rows')
    if abs(m[0][0]*m[1][1]-m[1][0]*m[0][1])<1e-12:raise ValueError('Degenerate touch calibration')
    return m

def board_check():
    import importlib
    failed=[]
    print('PocketPi 3.18 Alpha 1 | Read-only checks',flush=True)
    def check(name,fn,required=True):
        try:
            result=fn()
            if not result:raise ValueError('not detected')
            print('[OK]',name,'' if result is True else result,flush=True)
        except (Exception,SystemExit) as exc:
            if required:failed.append(name)
            print('[FAIL]' if required else '[INFO]',name,str(exc)[:100],flush=True)
    def module(name,attrs):
        obj=importlib.import_module(name)
        return all(hasattr(obj,key) for key in attrs)
    def tools():
        missing=[v for v in ('gcc','bwrap','sfdisk','mount','umount','systemctl') if not shutil.which(v)]
        if missing:raise ValueError(', '.join(missing)+' missing')
        return True
    def service():
        if str(ACTIVE) not in ctl('show','-p','ExecStart','--value',SERVICE).stdout:raise ValueError('Unexpected service path')
        return 'active' if running() else 'stopped'
    check('Board',lambda:settings_read('/sys/firmware/devicetree/base/model').strip('\0'),False)
    for name,attrs in [('gpiod',['Chip','LINE_REQ_DIR_IN','LINE_REQ_DIR_OUT']),('spidev',['SpiDev']),('evdev',['UInput']),('pyte',['HistoryScreen','ByteStream']),('wcwidth',['wcswidth']),('PIL.Image',['Resampling'])]:
        check(name,lambda:module(name,attrs))
    check('Bluetooth bindings',lambda:module('gi.repository.Gio',['DBusConnection']),False)
    check('System tools',tools)
    check('Video decoder',lambda:all(shutil.which(x) for x in ('ffmpeg','ffprobe')),False)
    check('Graphical Chrome',lambda:not chrome_deps38()[1],False)
    for node in ('spidev1.0','spidev1.1','gpiochip0'):
        check(node,lambda:stat.S_ISCHR((Path('/dev')/node).stat().st_mode))
    check('Virtual keyboard',lambda:Path('/dev/uinput').exists() or Path('/sys/module/uinput').exists(),False)
    check('Touch calibration',lambda:bool(calibration(Path('/home/orangepi/phone_touch.json'))))
    check('Boot service',service)
    check('Installed launcher',lambda:ACTIVE.is_file() and not ACTIVE.is_symlink() and release_info(ACTIVE))
    check('CP0 partition header',lambda:IMAGE.is_file() and not IMAGE.is_symlink() and bool(image_partition(IMAGE)))
    check('Wi-Fi link',lambda:settings_read('/sys/class/net/wlan0/operstate'),False)
    check('Bluetooth controller',lambda:any(Path('/sys/class/bluetooth').glob('hci*')),False)
    check('Free space',lambda:'%.2f GiB'%(shutil.disk_usage('/').free/2**30),False)
    check('RGB565 conversion',lambda:encode(Image.new('RGB',(1,1),'red'))==bytes([248,0]))
    print('Preflight failed: '+', '.join(failed) if failed else 'Preflight passed. Display and touch still need a live test.',flush=True)
    return 1 if failed else 0

PANEL_POINTS=((26,30),(213,30),(120,156),(26,288),(213,288))
def panel_page(index,msg=''):
    im=Image.new('RGB',(240,320),'#0e1a31');d=ImageDraw.Draw(im)
    d.rounded_rectangle((1,1,238,318),15,outline='#9dbfec',width=2)
    def text(y,s,z=14,c='white'):
        d.text((120,y),s,font=font(z),anchor='mm',fill=c)
    text(67,'Display & touch',20)
    for i,col in enumerate(('#ff0000','#00ff00','#0000ff','#ffffff','#000000')):
        x=20+i*40;d.rectangle((x,88,x+39,109),fill=col)
    for i,(x,y) in enumerate(PANEL_POINTS):
        if i>index:continue
        if i<index:
            d.ellipse((x-8,y-8,x+8,y+8),fill='#78e4c5')
        else:
            d.ellipse((x-19,y-19,x+19,y+19),outline='#ffcd7b',width=3)
            d.line((x-12,y,x+12,y),'white',2);d.line((x,y-12,x,y+12),'white',2)
    text(204,'Touch the crosshair' if index<len(PANEL_POINTS) else 'Touch test passed',16)
    text(229,msg or f'Target {index+1} of 5',13,'#b9d5ff')
    return im

def panel_test(show,irq,read,m):
    print('Check the border and red, green, blue, white and black bars. Tap the five targets.',flush=True)
    errors=[];misses=0
    for i,(x,y) in enumerate(PANEL_POINTS):
        show(panel_page(i));end=time.monotonic()+25
        while True:
            while irq.get_value():
                if time.monotonic()>end:raise SystemExit('Touch timed out. Calibration unchanged.')
                time.sleep(.008)
            samples=[];start=time.monotonic()
            while not irq.get_value():
                if time.monotonic()-start>3:raise SystemExit('Touch remained pressed. Release the screen and check IRQ.')
                samples.append((read(0xd0),read(0x90)));time.sleep(.004)
            if time.monotonic()>end:raise SystemExit('Touch timed out. Calibration unchanged.')
            if len(samples)<3:continue
            px,py=pixel(m,*(statistics.median_low(q) for q in zip(*samples)))
            distance=math.hypot(px-x,py-y)
            print(f'Target {i+1}/5   offset {px-x:+d}, {py-y:+d} px',flush=True)
            if distance<=19:
                errors.append(distance);break
            misses+=1;show(panel_page(i,'Missed. Tap the center again'))
    msg=f'Max error {max(errors):.1f} px · {misses} misses'
    show(panel_page(5,msg));print('Touch targets passed. '+msg,flush=True)
    time.sleep(1)

def run(stack):
    boot_started52=time.monotonic()
    install_recovery50()
    import gpiod,spidev
    lock=stack.enter_context(open('/run/pocketpi04.lock','a'))
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    os.environ["PATH"]="/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
    control=broker(stack)
    hardware=make_keyboard(stack) if os.environ.get("CP0_MOUNT") else None
    chip=gpiod.Chip('gpiochip0')
    stack.callback(chip.close)
    def line(n,output):
        l=chip.get_line(n)
        if output:l.request(consumer='phone-cal',type=gpiod.LINE_REQ_DIR_OUT,default_vals=[1])
        else:l.request(consumer='phone-cal',type=gpiod.LINE_REQ_DIR_IN)
        stack.callback(l.release)
        return l
    def bus(cs,hz):
        s=spidev.SpiDev()
        s.open(1,cs)
        stack.callback(s.close)
        s.mode=0
        s.max_speed_hz=hz
        return s
    dc,rst,irq=line(262,True),line(228,True),line(226,False)
    lcd,touch=bus(0,4000000),bus(1,500000)
    def cmd(c,*args):
        dc.set_value(0)
        lcd.writebytes([c])
        dc.set_value(1)
        if args:lcd.writebytes(list(args))
    previous=None
    ui=None
    lcd_hz=4000000;bulk_video=True;bulk_ui=True
    fps_since=time.monotonic();fps_count=0;fps_last=None
    video_touch=VideoTouchBuffer()
    wait_release=False
    def show(im,direction=None):
        nonlocal previous,lcd_hz,bulk_video,bulk_ui,fps_since,fps_count,fps_last
        video_mode=bool(ui is not None and ui.page=='Video' and ui.video_view=='Playing'
                        and not (ui.pinmode or ui.alarm or ui.cal_notice or ui.screen_blank))
        wanted=ui.video_spi_mhz*1000000 if video_mode else 4000000
        if wanted!=lcd_hz:
            try:
                lcd.max_speed_hz=wanted;lcd_hz=wanted
            except OSError:
                lcd.max_speed_hz=4000000;lcd_hz=4000000
                if video_mode:ui.video_set_speed(4)
                print('[Video] SPI speed rejected; using 4 MHz',flush=True)
            # Full refresh on clock changes so any corrupted prior frame is replaced.
            previous=None
        logical_frame=im
        if ui is not None:im=ui.display_frame(im)
        if previous is None:regions=[(0,0,240,320)]
        else:
            diff=ImageChops.difference(previous,im)
            regions=video_display_regions(diff,ui.video_full) if video_mode else changed_regions(diff,direction)
        def send(regions):
            for x,y,r,b in regions:
                data=encode(im.crop((x,y,r,b)))
                cmd(0x2a,0,x,0,r-1)
                cmd(0x2b,y>>8,y&255,(b-1)>>8,(b-1)&255)
                cmd(0x2c)
                if video_mode:
                    # Poll the touch controller between SPI chunks. Both devices
                    # share the bus, so never access them from competing threads.
                    for j in range(0,len(data),3840):
                        if not wait_release:video_touch.capture(irq.get_value,read)
                        chunk=data[j:j+3840]
                        if bulk_video:lcd_pixels(lcd,chunk)
                        else:lcd.writebytes(list(chunk))
                    if not wait_release:video_touch.capture(irq.get_value,read)
                elif bulk_ui:
                    lcd_pixels(lcd,data)
                else:
                    for j in range(0,len(data),3840):lcd.writebytes(list(data[j:j+3840]))
        try:send(regions)
        except OSError:
            if not video_mode:
                if not bulk_ui:raise
                bulk_ui=False
                print('[UI] Bulk SPI transfer failed; retrying legacy writes at 4 MHz',flush=True)
            else:
                if lcd_hz==4000000 and not bulk_video:raise
                lcd.max_speed_hz=4000000;lcd_hz=4000000;bulk_video=False;ui.video_set_speed(4)
                print('[Video] SPI transfer failed; retrying with legacy writes at 4 MHz',flush=True)
            send([(0,0,240,320)])
        previous=im
        if ui is not None:ui.record_frame44(logical_frame)
        now=time.monotonic()
        if video_mode and ui.video.playing:
            token=(ui.video.generation,ui.video.shown)
            if token!=fps_last and ui.video.shown and regions:fps_count+=1;fps_last=token
            if now-fps_since>=3:
                print(f'[Video] LCD {lcd_hz/1e6:g} MHz: {fps_count/(now-fps_since):.1f} displayed fps',flush=True)
                fps_count=0;fps_since=now
        else:fps_count=0;fps_since=now;fps_last=None
    def read(c):
        _,a,b=touch.xfer2([c,0,0])
        return ((a<<8)|b)>>3

    rst.set_value(0)
    time.sleep(.1)
    rst.set_value(1)
    time.sleep(.2)
    for c in (1,17):
        cmd(c)
        time.sleep(.2)
    cmd(58,85)
    cmd(54,72)
    cmd(19)
    cmd(41)
    time.sleep(.1)
    user=pwd.getpwnam('orangepi')
    if os.geteuid()==0:
        if user.pw_uid==0:raise SystemExit('Launch via sudo from orangepi')
        os.initgroups(user.pw_name,user.pw_gid)
        os.setgid(user.pw_gid)
        os.setuid(user.pw_uid)
    os.environ.update(HOME=user.pw_dir,USER=user.pw_name,LOGNAME=user.pw_name)
    os.chdir(user.pw_dir)
    m=calibration(Path(user.pw_dir)/'phone_touch.json')
    if os.environ.get('POCKET_PANEL_TEST')=='1':
        panel_test(show,irq,read,m)
    Backup49(Path(user.pw_dir)).startup49()
    # Worker exceptions are recorded only after dropping privileges.
    def worker_failure52(args):
        if args.exc_type is not SystemExit:
            crash52_record(Path(user.pw_dir),'Worker',args.exc_value,args.exc_traceback)
    threading.excepthook=worker_failure52
    ui=Pocket56(Path(user.pw_dir),control,hardware)
    ui.setup_first_run53()
    stack.callback(ui.usb55.close)
    stack.callback(ui.mtp56.close)
    stack.callback(ui.diag46.close)
    stack.callback(ui.ota45.close)
    stack.callback(ui.rec44.shutdown)
    stack.callback(ui.wifi43.shutdown)
    stack.callback(ui.share41.shutdown)
    stack.callback(ui.chrome38.close)
    stack.callback(ui.runtime34.close)
    stack.callback(ui.doc33.close)
    stack.callback(ui.online32.close)
    stack.callback(ui.chromium29.close)
    stack.callback(ui.download30.close)
    stack.callback(ui.music.stop)
    stack.callback(ui.video.release)
    stack.callback(ui.backup26.close)
    stack.callback(ui.music_checkpoint,True)
    stack.callback(ui.sound.stop)
    stack.callback(ui.term_cleanup)
    stack.callback(ui.fm_cancel)
    stack.callback(ui.note_flush)
    # Retain the splash, without six artificial animation pauses and SPI writes.
    logo=splash()
    show(logo)
    stack.callback(ui.zero.stop)
    stack.callback(lambda:ui.shell.close() if ui.shell else None)
    print('PocketPi ready. Ctrl+C exits.',flush=True)
    if ui.prefs['audio_startup']:ui.sound_play('startup')
    last=None
    due=0;transition=None;wait_release=False
    while not ui.exit:
        if ui.zero.esc_poll():due=0
        ui.poll()
        if ui.tick():due=0
        if ui.display_idle():last=None;due=0
        video_input=ui.page=='Video' and not (ui.pinmode or ui.alarm or ui.cal_notice or ui.screen_blank)
        if not video_input:video_touch.take()
        # Handle touches before starting another video frame.
        if time.monotonic()>=due and not (video_input and not wait_release and last is not None and (video_touch.samples or not irq.get_value())):
            im=Image.new('RGB',(240,320),'black') if ui.screen_blank else ui.draw()
            pixels=im.tobytes()
            if pixels!=last:
                show(im,transition if ui.may_animate() else None)
                if ui.boot52 is None:
                    ui.boot52=time.monotonic()-boot_started52
                    print(f'[Boot] Launcher first screen: {ui.boot52:.2f} s',flush=True)
                last=pixels
            transition=None
            if ui.alarm or ui.cal_notice:due=time.monotonic()+.5
            elif ui.screen_blank:due=time.monotonic()+2
            elif ui.pinmode:due=time.monotonic()+.5
            elif (ui.page=='Lock' or ui.quiet51()) and not ui.wait and ui.deadline is None:
                due=time.monotonic()+min(ui.static_delay46(),60-time.time()%60)
            elif ui.page=='Video' and ui.video.playing:due=time.monotonic()+.065
            elif ui.page=='Timer' and ui.deadline is not None:due=time.monotonic()+.15
            elif ui.page=='Stopwatch' and ui.start is not None:
                now=time.monotonic()
                due=now+.1-((ui.elapsed+now-ui.start)%.1)
            elif ui.page in ('Clock','SetDate'):
                due=time.monotonic()+1-time.time()%1
            else:due=time.monotonic()+(.024 if ui.page=="Zero" else .12 if ui.page=="Terminal" else .45)
        if wait_release:
            if irq.get_value():wait_release=False
            else:time.sleep(.025);continue
        captured_start,captured_samples,captured_release=video_touch.take()
        if irq.get_value() and not captured_samples:
            time.sleep(ui.idle_delay46(video_input))
            continue
        touch_begin=captured_start if captured_samples else time.monotonic()
        woke=ui.touch_activity()
        if woke:show(ui.draw());last=None
        alerted=(ui.alarm,ui.cal_notice)
        samples=captured_samples
        while not captured_release and not irq.get_value():
            if time.monotonic()-touch_begin>=8:
                wait_release=True;last=None;due=0
                print('Touch held for eight seconds. Ignoring until released.',flush=True)
                break
            ui.zero.esc_poll()
            if ui.tick():
                ui.display_idle()
                if not video_input:show(ui.draw());last=None
            samples.append((read(0xd0),read(0x90)))
            if not video_input and len(samples)==4 and not woke and last is not None and not ui.screen_blank:
                pt=pixel(m,*(statistics.median_low(q) for q in zip(*samples)))
                highlighted=ui.touch_feedback3(*pt,im)
                if highlighted is not None:show(highlighted);last=None;due=0
            time.sleep(.004)
            if len(samples)>200:samples.pop(100)
        if wait_release:continue
        ui.last_touch=time.monotonic()
        points=touch_points52(samples,m,video_input) if not woke and (ui.alarm,ui.cal_notice)==alerted else None
        if points is not None:
            first,lastpt=points
            ui.touch_begin=touch_begin
            before=ui.view_key()
            ui.gesture(first,lastpt)
            if video_input:print(f'[Video] Touch {first} -> {lastpt}',flush=True)
            transition=ui.transition_from(before,first,lastpt)
            ui.touch_begin=None
            due=0
        time.sleep(.008) # Preserve release sampling; shorten post-gesture delay.
    show(Image.new('RGB',(240,320)))

BASE=Path('/opt/pocketpi04')
ACTIVE=BASE/'ui.py'
STAGED=BASE/'ui.pending.py'
BACKUP=BASE/'ui.previous.py'
UPDATE_STATUS=BASE/'update-status.json'
IMAGE=BASE/'cp0.img'
SERVICE='pocketpi04.service'
def ctl(*args,check=True):
    return sp.run(['/usr/bin/systemctl',*args],check=check,stdout=sp.PIPE,text=True)
def running():
    return ctl('is-active','--quiet',SERVICE,check=False).returncode==0
def put_launcher(path,data):
    compile(data,str(path),'exec')
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(dir=BASE,delete=False) as f:
            tmp=f.name;f.write(data);f.flush();os.fchmod(f.fileno(),0o644);os.fsync(f.fileno())
        os.replace(tmp,path)
        fd=os.open(BASE,os.O_DIRECTORY|os.O_RDONLY)
        try:os.fsync(fd)
        finally:os.close(fd)
    finally:
        if tmp:Path(tmp).unlink(missing_ok=True)
def launcher_ready():
    # Catch immediate startup failures; physical display still requires a visual test.
    for _ in range(8):
        time.sleep(1)
        if not running():return False
    return True
def update_launcher(mode,stage_source=None,expected_sha=None):
    verify=mode=='--verify'
    if verify:mode='--test'
    if not BASE.is_dir() or BASE.is_symlink() or BASE.stat().st_uid or BASE.stat().st_mode&0o022:
        raise SystemExit('Expected a root-owned PocketPi installation in /opt/pocketpi04')
    with open('/run/pocketpi-update.lock','a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            for path in Path('/proc').glob('[0-9]*/fdinfo/*'):
                try:
                    if 'FLOCK' not in path.read_text() or not os.path.samefile(path.parent.parent/'fd'/path.name,lock.name):continue
                    args=(path.parent.parent/'cmdline').read_bytes().split(b'\0')
                    action=next((a.decode() for a in args if a in (b'--test',b'--verify',b'--install',b'--rollback',b'--status')),'unknown')
                    print('PocketPi lock owner PID',path.parts[2],action)
                    if action in ('--test','--verify'):print('Press Ctrl+C in the original test window. Wait for the prompt.')
                    else:print('Wait for the update to finish.')
                    break
                except (OSError,ValueError):continue
            raise SystemExit('Update lock busy. No changes made.')
        if not protected_build(ACTIVE):raise SystemExit('Installed launcher is not root-owned and protected')
        if not IMAGE.is_file() or IMAGE.is_symlink():raise SystemExit('Missing or invalid '+str(IMAGE))
        if str(ACTIVE) not in ctl('show','-p','ExecStart','--value',SERVICE).stdout:
            raise SystemExit('Existing boot service uses a different launcher. No changes made.')
        active=running()
        if mode=='--status':
            print('Boot service:', 'running' if active else 'stopped')
            print('Boot enabled:',ctl('is-enabled',SERVICE,check=False).stdout.strip())
            print('This build installed:',ACTIVE.read_bytes()==Path(__file__).read_bytes())
            print('Rollback available:',BACKUP.is_file())
            print('Free space: %.2f GiB'%(shutil.disk_usage(BASE).free/2**30))
            return 0
        old=ACTIVE.read_bytes()
        compile(old,str(ACTIVE),'exec')
        if mode in ('--stage','--stage-file'):
            try:
                payload=staged_candidate(stage_source,Path('/home/orangepi')) if mode=='--stage-file' else Path(__file__).read_bytes()
                if len(payload)>2**20:raise ValueError('Build too large')
                put_launcher(STAGED,payload)
            except (OSError,ValueError,SyntaxError) as exc:
                update_status('Approval failed',100,str(exc));raise SystemExit(str(exc))
            update_status('Build approved',100,release_info(STAGED))
            print('Staged local launcher. Open Device care > Update Center.');return 0
        source=BACKUP if mode=='--rollback' else STAGED if mode=='--apply-staged' else Path(__file__)
        if not source.is_file() or source.is_symlink():raise SystemExit('No valid launcher at '+str(source))
        if mode in ('--rollback','--apply-staged') and (source.stat().st_uid or source.stat().st_mode&0o022):
            raise SystemExit('Backup must be root-owned and protected.')
        new=source.read_bytes()
        if expected_sha is not None and hashlib.sha256(new).hexdigest()!=expected_sha:
            update_status('Update rejected',100,'Approved build changed');raise SystemExit('Approved build changed')
        compile(new,str(source),'exec')
        if mode!='--test' and old==new:
            update_status('Already installed',100,release_info(ACTIVE))
            print('Already installed. No changes made.');return 0
        if not Path('/home/orangepi/phone_touch.json').is_file():raise SystemExit('Touch calibration missing')
        changed=False
        previous_backup=BACKUP.read_bytes() if mode!='--test' and protected_build(BACKUP) else None
        try:
            if mode!='--test':update_status('Preparing update',10,release_info(source))
            if active:ctl('stop',SERVICE)
            with open('/run/pocketpi04.lock','a') as display:
                try:fcntl.flock(display,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:raise SystemExit('Close the manual PocketPi session with Ctrl+C first.')
            if mode=='--test':
                print('Testing PocketPi 3.18 Alpha 1. Ctrl+C ends this test.',flush=True)
                return supervise(IMAGE,verify=True) if verify else supervise(IMAGE)
            update_status('Saving previous build',30)
            # Preserve the installed build on rollback too, allowing reversal.
            put_launcher(BACKUP,old)
            changed=True
            update_status('Installing launcher',55)
            put_launcher(ACTIVE,new)
            update_status('Checking boot service',75)
            ctl('start',SERVICE)
            if not launcher_ready():raise RuntimeError('Launcher stopped during startup')
            if mode=='--apply-staged':STAGED.unlink(missing_ok=True)
            update_status('Update complete',100,release_info(ACTIVE))
            print('Launcher restored.' if mode=='--rollback' else 'Launcher updated. Previous version saved.')
            print('Service stayed active for 8 seconds. Check the touchscreen.')
            return 0
        except BaseException as exc:
            if changed:
                ctl('stop',SERVICE,check=False)
                put_launcher(ACTIVE,old)
                if previous_backup is not None:put_launcher(BACKUP,previous_backup)
                else:BACKUP.unlink(missing_ok=True)
                print('Restored the launcher and prior rollback file after failed startup.')
            if active and mode!='--test':ctl('start',SERVICE)
            if mode!='--test':update_status('Rolled back' if changed else 'Update failed',100,str(exc))
            raise
        finally:
            if mode=='--test' and active:
                ctl('start',SERVICE)
                print('Previous boot service restart requested.')

if __name__=='__main__':
    if os.geteuid()!=0:raise SystemExit('Start via sudo as orangepi')
    os.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'
    if len(sys.argv)==2 and sys.argv[1] in ('--recovery-status','--recover'):
        ns={'__name__':'pocketpi_recovery'};exec(compile(RECOVERY50_SOURCE,'recovery.py','exec'),ns)
        raise SystemExit(ns['main'](['--status' if sys.argv[1]=='--recovery-status' else '--restore']))
    if len(sys.argv)==2 and sys.argv[1] in ('--check','--verify'):
        result=board_check()
        if result or sys.argv[1]=='--check':raise SystemExit(result)
        raise SystemExit(update_launcher('--verify'))
    if len(sys.argv)==3 and sys.argv[1]=='--stage-file':
        raise SystemExit(update_launcher('--stage-file',stage_source=Path(sys.argv[2])))
    if len(sys.argv)==4 and sys.argv[1] in ('--rollback','--apply-staged') and sys.argv[2]=='--expect-sha' and re.fullmatch('[0-9a-f]{64}',sys.argv[3]):
        raise SystemExit(update_launcher(sys.argv[1],expected_sha=sys.argv[3]))
    if len(sys.argv)==2 and sys.argv[1] in ('--status','--test','--install','--rollback','--stage','--apply-staged'):
        raise SystemExit(update_launcher(sys.argv[1]))
    if len(sys.argv)>1:
        if len(sys.argv)!=3 or sys.argv[1]!='--image':raise SystemExit('Usage: pocket318a1.py --check | --verify | --stage | --status | --test | --install | --rollback | --image FILE')
        os.environ['PATH']='/usr/sbin:/usr/bin:/sbin:/bin'
        raise SystemExit(supervise(sys.argv[2]))
    try:
        with ExitStack() as stack:run(stack)
    except KeyboardInterrupt:print('Stopped')
    except Exception as exc:
        crash52_record(Path.home(),'Launcher',exc,exc.__traceback__)
        raise SystemExit(1) from None
