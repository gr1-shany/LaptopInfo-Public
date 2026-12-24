from hardware import memory,choose_os
from pathlib import Path as P
import re, json, os, subprocess, datetime, math
from storage import RESULTS
from defects import choose_defects
from identity import resolve, valid, code_from
root=P(__file__).resolve().parent/RESULTS
NA='N/A'
def read(p):
 try:return P(p).read_text(errors='replace').strip()
 except OSError:return ''
def run(*a):
 try:return subprocess.run(a,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=18,env=dict(os.environ,LC_ALL='C')).stdout.decode(errors='replace').strip()
 except (OSError,subprocess.TimeoutExpired):return ''
def obj(*a):
 try:return json.loads(run(*a))
 except ValueError:return {}
def num(x):
 try:return int(x)
 except:return None
def battery(p):
 def n(k):return num(read(p/k))
 for unit in ('energy','charge'):
  f,d=n(unit+'_full'),n(unit+'_full_design')
  if f and d:break
 v=1 if unit=='energy' else (n('voltage_min_design') or 0)/1e6
 h=round(f*100/d,1) if f and d else None
 return dict(Battery=p.name,Design_Wh=round(d*v/1e6,2) if d and v else None,Full_Wh=round(f*v/1e6,2) if f and v else None,Health_pct=h,Wear_pct=max(0,round(100-h,1)) if h else None,Cycles=n('cycle_count'),Charge_pct=n('capacity'))
def disk(b):
 a=obj('smartctl','-a','-j',b['path'])
 if 'nvme' in b['path'] and not a.get('nvme_smart_health_information_log'):
  extra=obj('smartctl','-a','-j',re.sub(r'n[0-9]+$','',b['path']))
  if extra.get('nvme_smart_health_information_log'):a.update(extra)
 node=P('/sys/class/block')/P(b['path']).name/'device'

 nv=a.get('nvme_smart_health_information_log',{})
 at={str(t['id']):t.get('raw',{}).get('value') for t in a.get('ata_smart_attributes',{}).get('table',[])}
 ok=a.get('smart_status',{}).get('passed')
 warn=any(nv.get(k) for k in ('critical_warning','media_errors')) or any(at.get(k) for k in ('5','197','198')) or (nv.get('percentage_used') or 0)>=100
 st='FAIL' if ok is False else 'CHECK' if warn else 'PASS' if ok else NA
 return dict(Disk_Model=b.get('model') or a.get('model_name') or read(node/'model') or read(node/'name'),Disk_Serial=b.get('serial') or a.get('serial_number') or read(node/'serial'),Disk_Type='NVMe SSD' if 'nvme' in b['path'] else 'eMMC' if 'mmc' in b['path'] else 'HDD' if b.get('rota') else 'SSD',Bus=b.get('tran'),Size_Bytes=str(b['size']),Size_GB=int(b['size'])/10**9,SMART=st,Hours=a.get('power_on_time',{}).get('hours'),Temperature_C=a.get('temperature',{}).get('current'),NVMe_Used_pct=nv.get('percentage_used'),Media_Errors=nv.get('media_errors'),Critical_Warning=nv.get('critical_warning'),Reallocated=at.get('5'),Pending=at.get('197'),Uncorrectable=at.get('198'))
def display():
 for p in P('/sys/class/drm').glob('card*-*'):
  if not re.search('-(eDP|LVDS|DSI)-',p.name) or read(p/'status')!='connected':continue
  try:e=(p/'edid').read_bytes()
  except OSError:e=b''
  modes=read(p/'modes').split()
  r=dict(Panel_Mode=modes[0] if modes else None)
  if len(e)>=128 and sum(e[:128])%256==0:
   d=e[54:72];w=d[12]+((d[14]>>4)<<8);h=d[13]+((d[14]&15)<<8)
   clock=int.from_bytes(d[:2],'little')*10000
   if not clock or not w or not h:w,h=e[21]*10,e[22]*10
   if w and h:r['Diagonal_in']=round(math.hypot(w,h)/25.4,1)
   def total(i):return d[i]+d[i+1]+((d[i+2]>>4)+(d[i+2]&15))*256
   t=total(2)*total(5)
   if clock and t:r['EDID_Hz']=round(clock/t,2)
  return r
 return {}
def scan():
 def dm(k):return read('/sys/class/dmi/id/'+k)
 cpu=dict(x.split(':',1) for x in run('lscpu').splitlines() if ':' in x)
 cores={x.rsplit(',',1)[0] for x in run('lscpu','-p=SOCKET,CORE,CPU').splitlines() if not x.startswith('#')}
 info=dict(Manufacturer=dm('sys_vendor'),Model=dm('product_name'),Product_Version=dm('product_version'),Serial=dm('product_serial'),BIOS=dm('bios_version'),CPU=cpu.get('Model name','').strip(),Cores=len(cores) or None,Threads=os.cpu_count(),RAM_Visible_GiB=round(os.sysconf('SC_PHYS_PAGES')*os.sysconf('SC_PAGE_SIZE')/2**30,2),GPU=' / '.join(x for x in run('lspci').splitlines() if re.search('VGA compatible|3D controller|Display controller',x)),Panel_Mode=None,Diagonal_in=None,EDID_Hz=None,Touch='Yes' if any('ID_INPUT_TOUCHSCREEN=1' in run('udevadm','info','-q','property','-n',str(p)) for p in P('/dev/input').glob('event*')) else NA)
 info.update(memory(run))
 info.update(display())
 for key,field in [('Manufacturer','system-manufacturer'),('Model','system-product-name'),('Product_Version','system-version'),('Serial','system-serial-number'),('BIOS','bios-version')]:
  if not valid(info[key]):info[key]=run('dmidecode','-s',field)
 if not info['CPU']:
  info['CPU']=next((x.split(':')[-1].strip() for x in read('/proc/cpuinfo').splitlines() if x.startswith('model name')),'')
 info['SKU']=dm('product_sku').split('#')[0]
 if not code_from(info):
  extra=run('dmidecode','-s','system-sku-number').split('#')[0]
  if valid(extra) and code_from(dict(info,SKU=extra)):info['SKU']=extra
 if not info['GPU']:
  info['GPU']=' / '.join(read(p/'vendor')+':'+read(p/'device') for p in P('/sys/bus/pci/devices').glob('*') if read(p/'class').startswith('0x03'))
 if info['Touch']!= 'Yes':
  devices=list(P('/dev/input').glob('event*'))
  if any('touchscreen' in read('/sys/class/input/'+p.name+'/device/name').lower() for p in devices):info['Touch']='Yes'
  elif devices and run('udevadm','info','-q','property','-n',str(devices[0])):info['Touch']='Not detected'

 disks=[disk(b) for b in obj('lsblk','-Jbd','-o','PATH,TYPE,TRAN,RM,ROTA,SIZE,MODEL,SERIAL').get('blockdevices',[]) if b['type']=='disk' and not b['rm'] and b.get('tran')!='usb' and re.fullmatch('/dev/(sd[a-z]+|nvme[0-9]+n[0-9]+|mmcblk[0-9]+|vd[a-z]+)',b['path']) and 'usb' not in str(P('/sys/class/block',P(b['path']).name).resolve())]
 bats=[battery(p) for p in P('/sys/class/power_supply').glob('*') if read(p/'type')=='Battery' and read(p/'scope')!='Device']
 return info,disks,bats
def choice(prompt, names, values, custom=False):
    while True:
        print(prompt)
        print(' | '.join(f'{i} {v}' for i,v in enumerate(names,1)))
        s=input('> ').strip()
        if not s and not custom:return ''
        if s in [str(i) for i in range(1,len(values)+1)]:return values[int(s)-1]
        if custom and s and not s.isdigit():return s
        if s.upper() in names:return s.upper()
        print('Select a listed number.')

UNITS = {
    '1': ('ЮНИТ 1', 'БП', 'BP', 'UNIT1'),
    '2': ('ЮНИТ 2', 'БУ', 'BU', 'UNIT2'),
    '3': ('ЮНИТ 3', 'БП', 'BP', 'UNIT3'),
}

def inventory():
    print('\nВыберите юнит / Select unit')
    for key,(name,prefix,latin,alias) in UNITS.items():
        print(f'  {key}  {name:<12} {prefix}    ({alias} / {latin})')
    while True:
        key=input('Юнит / Unit [1-3] > ').strip()
        if key in UNITS:
            break
        print('Введите 1, 2 или 3 / Enter 1, 2 or 3.')
    name,prefix,latin,_=UNITS[key]
    while True:
        raw=input(f'Инв. номер / Inventory {prefix}- ({latin}): ').strip().upper()
        m=re.fullmatch(r'(?:(БП|БУ|BP|BU)[ -]?)?([0-9]{1,6})',raw)
        if not m:
            print('Введите от 1 до 6 цифр / Enter 1 to 6 digits.')
        elif m[1] and m[1] not in (prefix,latin):
            print(f'Префикс не соответствует юниту {name}. Ожидается {prefix} / Expected {latin}.')
        else:
            digits=m[2].zfill(6)
            tag=f'{prefix}-{digits}'
            print(f'{name} | {tag} ({latin}-{digits})')
            return name,tag,f'PC_{UNITS[key][3]}_{latin}-{digits}.json'


def main(manual=False):
    # Enable Cyrillic glyphs on the live Linux console if a suitable font exists.
    if not manual and os.environ.get('TERM')=='linux' and os.isatty(1):
        for font in ('cyr-sun16','Cyr_a8x16','UniCyr_8x16'):
            if any(P('/usr/share/kbd/consolefonts').glob(font+'.psf*')):
                run('setfont',font)
                break
    root.mkdir(exist_ok=True)
    old={p:json.loads(p.read_text(encoding='utf8'))['info'] for p in root.glob('*.json')}
    print('LaptopInfo 2.3 | saved:',len(old))
    if manual:
        print('Ручной ввод. Характеристики этого компьютера не считываются.')
        print('Инвентарный номер — от 1 до 6 цифр. Затем введите серийный номер.')
    unit,tag,filename=inventory()
    if manual:
        from manual_fields import read_fields
        info,ds,bs,code,serial=read_fields()
    else:
        run('udevadm','settle','--timeout=5')
        print('Reading hardware ...')
        info,ds,bs=scan()
        code,serial=resolve(info)
    info.update(ModelCode=code,Serial=serial)
    from inventory_keys import target
    path=target(old,unit,tag,serial,root/filename)
    color=input('Цвет (Enter, если неизвестен) > ').strip() if manual else choice('Color (number or custom text)','Black Silver Grey White Blue Gold Dark-grey'.split(),
                 'Чёрный Серебристый Серый Белый Синий Золотистый Тёмно-серый'.split(),True)
    selected=(input('Установленная ОС (Enter, если неизвестна) > ').strip() or 'Unknown') if manual else choose_os()
    while True:
        key=input('Есть зарядка? 1 - да, 2 - нет / Charger? 1 Yes, 2 No > ').strip()
        if key in ('1','2'):break
        print('Введите 1 или 2 / Enter 1 or 2.')
    charger='Есть зарядка' if key=='1' else 'Нет зарядки'
    defects=choose_defects(info,ds,bs,manual)
    print('Комплектация:',charger)
    print('Описание:', '; '.join(defects))
    info.update(Unit=unit,ID=tag,Serial=serial,Color=color,OS=selected,
                ModelCode=code,Charger=charger,Defects=defects,
                Checked_UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
    print('Model code:',code,'| RAM:',info.get('RAM_GB'),'| OS:',selected)
    print('Disks:',len(ds),'| Batteries:',len(bs),'| Serial:',serial)
    if not ds and not manual:print('WARNING: no internal disk detected')
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',encoding='utf8') as f:
        json.dump(dict(info=info,disks=ds,batteries=bs),f,ensure_ascii=False,indent=2)
        f.flush();os.fsync(f.fileno())
    tmp.replace(path)
    if hasattr(os,'sync'):os.sync()
    print('SAVED',tag,unit,'| Total:',len(old)+int(path not in old))
if __name__=='__main__':main()
