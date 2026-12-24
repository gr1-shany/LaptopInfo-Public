import re
from pathlib import Path

def binary(p):
    try:return Path(p).read_bytes()
    except OSError:return b''

def raw_memory(data):
    kinds={18:'DDR',19:'DDR2',24:'DDR3',26:'DDR4',27:'LPDDR',28:'LPDDR2',29:'LPDDR3',30:'LPDDR4',34:'DDR5',35:'LPDDR5'}
    i=0
    while i+4<=len(data):
        t,n=data[i:i+2]
        if n<4 or t==127:break
        end=data.find(b'\0\0',i+n)
        r=data[i:i+n]
        i=len(data) if end<0 else end+2
        if t!=17 or len(r)<19:continue
        def get(j,w=2):
            return int.from_bytes(r[j:j+w],'little') if len(r)>=j+w else 0
        size=get(12)
        if size in (0,65535):continue
        if size==32767:size=get(28,4)&0x7fffffff
        elif size&32768:size=(size&32767)/1024
        def speed(j,k):
            s=get(j)
            return get(k,4)&0x7fffffff if s==65535 else s
        mhz=speed(32,88) or speed(21,84)
        if size:yield size,kinds.get(r[18],''),f'{mhz} MT/s' if mhz else ''

def memory(run):
    candidates=[]
    data=binary('/sys/firmware/dmi/tables/DMI')
    candidates.append(('SMBIOS',list(raw_memory(data))))
    if not candidates[0][1]:
        run('modprobe','dmi_sysfs')
        entries=sorted(Path('/sys/firmware/dmi/entries').glob('17-*/raw'))
        candidates.append(('DMI sysfs',[m for p in entries for m in raw_memory(binary(p))]))
    rows=[]
    for block in re.split(r'(?m)^\s*Memory Device\s*$',run('dmidecode','-t','17'))[1:]:
        fields=dict(re.findall(r'(?m)^[ \t]*([^:\n]+):[ \t]*(.+)$',block))
        size=re.match(r'(\d+)\s*([MGT])B',fields.get('Size',''))
        if size:
            mb=int(size[1])*dict(M=1,G=1024,T=1048576)[size[2]]
            speed=next((fields[k] for k in ('Configured Memory Speed','Configured Clock Speed','Speed') if fields.get(k,'')[:1].isdigit()),'')
            rows.append((mb,fields.get('Type',''),speed))
    candidates.append(('dmidecode',rows))
    props=dict(line.split('=',1) for line in run('udevadm','info','-q','property','-p','/sys/devices/virtual/dmi/id').splitlines() if '=' in line)
    rows=[]
    for k,v in props.items():
        if re.fullmatch('MEMORY_DEVICE_[0-9]+_SIZE',k) and v.isdigit() and int(v):
            prefix=k[:-4]
            speed=props.get(prefix+'CONFIGURED_SPEED_MTS') or props.get(prefix+'SPEED_MTS')
            rows.append((int(v)/1048576,props.get(prefix+'TYPE',''),speed+' MT/s' if speed else ''))
    candidates.append(('udev',rows))
    for src,rows in candidates:
        if not rows:continue
        def values(i):return ' / '.join(dict.fromkeys(r[i] for r in rows if r[i] not in ('','Unknown','Other')))
        return dict(RAM_GB=sum(r[0] for r in rows)/1024,RAM_Layout=' + '.join(f'{r[0]/1024:g} GB' for r in rows),RAM_Type=values(1),RAM_Speed=values(2),RAM_Source=src)
    return dict(RAM_GB=None,RAM_Layout='',RAM_Type='',RAM_Speed='',RAM_Source='Visible only')

def choose_os():
    options=['Unknown','Windows 10','Windows 11','Windows','Ubuntu','Linux','No OS']
    answers={str(i):v for i,v in enumerate(options)}
    answers.update({v.lower():v for v in options})
    answers.update({'10':'Windows 10','11':'Windows 11','win10':'Windows 10','win11':'Windows 11'})
    while True:
        print('\nINSTALLED OS | type number and press Enter')
        for i,v in enumerate(options):print(f'  {i}  {v}')
        print('  7  Other / exact version')
        key=input('OS > ').strip().lower()
        value=input('OS name and version > ').strip()[:80] if key=='7' else answers.get(key)
        if value:
            print('Selected OS:',value)
            return value
        print('Invalid selection. Use 0 for Unknown.')
