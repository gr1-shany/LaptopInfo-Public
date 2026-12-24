from decimal import Decimal, ROUND_HALF_UP

def capacity(d, en=False):
    n=d.get('Size_Bytes')
    x=Decimal(str(n))/10**9 if n else Decimal(str(d.get('Size_GB') or 0))
    return str(x.quantize(Decimal(1),rounding=ROUND_HALF_UP))+(' GB' if en else ' ГБ') if x else ('N/A' if en else 'н/д')

def ram_size(a, en=False):
    n=a.get('RAM_GB')
    return f'{n:g}'+(' GB' if en else ' ГБ') if n else ''

def summary(a,disks,bats,en=False):
    def tr(ru,eng):return eng if en else ru
    na=tr('н/д','N/A')
    def val(k):return ' '.join(str(a.get(k) or na).split())
    model=val('Model')
    if val('Manufacturer').upper()=='LENOVO' and val('Product_Version').lower().startswith(('think','idea','legion','yoga')):
        model=val('Product_Version')
    vendor=val('Manufacturer')
    if vendor!=na and not model.lower().startswith(vendor.lower()):
        model=vendor+' '+model if model!=na else vendor
    ram=ram_size(a,en)
    if not ram and a.get('RAM_Visible_GiB'):
        ram=tr('видно системе ','visible ')+str(a['RAM_Visible_GiB'])+' GiB'
    diag=val('Diagonal_in')+'"' if a.get('Diagonal_in') else na
    lines=[f"{model}  |  {val('ModelCode')}  |  S/N {val('Serial')}",
           'CPU   '+val('CPU'),
           f"RAM   {ram or na} {a.get('RAM_Type') or ''}   |   "+tr('Экран ','Display ')+diag+'  '+val('Panel_Mode')]
    for i,d in enumerate(disks,1):
        lines.append(tr('Диск ','Disk ')+f"{i}   {d.get('Disk_Type') or na}  {capacity(d,en)}   |   SMART {d.get('SMART') or na}")
    if not disks:lines.append(tr('Накопители и SMART: н/д','Drives and SMART: N/A'))
    for i,b in enumerate(bats,1):
        def number(k,suffix=''):
            return str(b[k])+suffix if b.get(k) is not None else na
        lines.append(tr('АКБ ','BAT ')+str(i)+tr('   Остаточная ёмкость ','   Health ')+number('Health_pct','%')+
                     tr('  |  Циклы ','  |  Cycles ')+number('Cycles')+tr('  |  Заряд ','  |  Charge ')+number('Charge_pct','%'))
    if not bats:lines.append(tr('Аккумулятор: н/д','Battery: N/A'))
    return lines
