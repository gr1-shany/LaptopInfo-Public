from pathlib import Path
from summary import capacity
import datetime
import json
import re
import textwrap
import xlsxwriter
from inventory_keys import keys
from storage import REPORTS, RESULTS

HEAD = [
    '№','Название','Вид','Модель','Комплектация','Инв номер','S/N',
    'Описание (дефекты и почему списать)','Производитель','Оперативная память',
    'Конфигурация накопителей','Объем накопителей','Операционная система',
    'Процессор','Диагональ','Видеокарта','Цвет',
    'Время работы, заряд аккумулятора, количество циклов зарядки',
    'Примерная стоимость ремонта','Комментарий','Ссылка на фото','Местоположение',
]
WIDTHS=[7,49,15,19,21,19,23,52,20,19,23,24,23,39,15,51,19,33,23,37,29,25]

def text(x):
    s=str(x or '').strip()
    return '' if s.lower() in ('n/a','unknown','none','not specified','default string','to be filled by o.e.m.','system product name') else s

def row(record):
    a=record['info']
    def get(k):return text(a.get(k))
    vendor=get('Manufacturer')
    vendor={'dell inc.':'Dell','hewlett-packard':'HP','lenovo':'Lenovo','asustek computer inc.':'ASUS'}.get(vendor.lower(),vendor)
    model=get('Model') or get('ModelCode')
    if vendor=='Lenovo' and get('Product_Version').lower().startswith(('think','idea','legion','yoga')):
        model=get('Product_Version')
    if vendor and not model.lower().startswith(vendor.lower()+' '):model=(vendor+' '+model).strip()
    sku=get('SKU')
    if vendor=='HP' and sku and sku.lower() not in model.lower():model+=' '+sku
    diag=get('Diagonal_in')+'"' if get('Diagonal_in') else ''
    ram=get('RAM_GB').removesuffix('.0')+' ГБ' if get('RAM_GB') else ''
    types=[];sizes=[]
    for d in record.get('disks',[]):
        kind=text(d.get('Disk_Type'))
        types.append('SSD' if 'SSD' in kind else kind or 'н/д')
        sizes.append(capacity(d))
    parts=['Ноутбук '+model,diag,get('Cores')+'-ядерный' if get('Cores') else '',
           ' '.join(filter(None,[ram,get('RAM_Type')]))]
    parts.extend(f'{n} {k}' for n,k in zip(sizes,types))
    bat=[];levels=[]
    for b in record.get('batteries',[]):
        c=b.get('Cycles');h=b.get('Health_pct')
        if h is not None:levels.append(float(h))
        bat.append((str(c) if c is not None else 'н/д')+' - '+(f'{h:g}%' if h is not None else 'н/д'))
    values=[None,', '.join(filter(None,parts)),'Ноутбук',get('ModelCode'),get('Charger'),
            str(a['ID']),get('Serial').upper(),'; '.join(a['Defects']),vendor,ram,
            ' / '.join(types),' + '.join(sizes),
            {'Unknown':'Неизвестно','No OS':'Без ОС'}.get(a.get('OS'),get('OS')),
            get('CPU'),diag,get('GPU'),get('Color'),' / '.join(bat),None,None,None,None]
    return [v if v is None or v else 'н/д' for v in values],min(levels,default=None),any(d.get('SMART') in ('CHECK','FAIL') for d in record.get('disks',[]))

def write_excel(file,records,units=None):
    with xlsxwriter.Workbook(str(file),{'strings_to_formulas':False,'strings_to_urls':False}) as w:
        s=w.add_worksheet('Ноутбуки')
        s.freeze_panes(1,2)
        s.set_zoom(80)
        s.hide_gridlines(2)
        s.set_row(0,68)
        s.set_default_row(50)
        fmt={'text_wrap':True,'valign':'vcenter','font_size':11,'font_name':'Calibri'}
        headers=[w.add_format(dict(fmt,bold=True,bg_color=x,font_color='white',align='center')) for x in ('#173653','#12655E','#4B496B')]
        regular=[w.add_format(dict(fmt,bg_color=x,bottom=1,bottom_color='#DCE7EC')) for x in ('#F1F7F9','#FFFFFF')]
        marks=[w.add_format(dict(fmt,bg_color=x,bold=True)) for x in ('#CFF3DD','#FFE9B2','#FFCBC5')]
        for j,width in enumerate(WIDTHS):s.set_column(j,j,width)
        cols=[{'header':k,'header_format':headers[0 if j<8 else 1 if j<18 else 2]} for j,k in enumerate(HEAD)]
        if records:
            s.add_table(0,0,len(records),len(HEAD)-1,{'name':'Laptops','style':'Table Style Light 9','columns':cols})
        else:
            for j,col in enumerate(cols):
                s.write_string(0,j,col['header'],col['header_format'])
            s.autofilter(0,0,1,len(HEAD)-1)
        s.write_comment('R1','Как в предыдущей версии, указаны циклы и остаточная ёмкость относительно заводской. Процент показывает состояние батареи. Текущий заряд хранится в исходных данных.')
        for i,(values,h,warn) in enumerate(records,1):
            if units:
                s.write_comment(i,5,'Юнит: '+units[values[6]],{'author':'LaptopInfo'})
            lines=max(len(textwrap.wrap(v or '',max(6,int(width*0.84)))) for v,width in zip(values,WIDTHS))
            s.set_row(i,min(409,max(68,18*lines+8)))
            for j,v in enumerate(values):
                f=regular[i%2]
                if j==17 and h is not None:f=marks[0 if h>=80 else 1 if h>=60 else 2]
                if j==10 and warn:f=marks[2]
                if v is None:s.write_blank(i,j,None,f)
                else:s.write_string(i,j,v,f)
        s.data_validation(1,12,max(1,len(records)),12,{'validate':'list','source':['Windows 10','Windows 11','Windows','Ubuntu','Linux','Без ОС','Неизвестно'],'show_error':False})
        s.repeat_rows(0)
        s.set_landscape()
        s.fit_to_pages(1,0)
        s.set_paper(8)

def build(base):
    records=[]
    by_tag={}
    units={}
    for p in (base/RESULTS).glob('*.json'):
        record=json.loads(p.read_text(encoding='utf8'))
        unit,tag,serial=keys(record['info'])
        group=by_tag.setdefault(tag,set())
        if serial in units:
            raise ValueError(f'Повтор S/N {serial} в {p.name}')
        if unit in group or (group and (not unit or '' in group)):
            raise ValueError(f'Повтор номера {tag} внутри юнита или неизвестный юнит в {p.name}')
        group.add(unit)
        units[serial]=unit or 'не указан'
        records.append(row(record))
    records.sort(key=lambda t:re.sub('[0-9]+',lambda m:m[0].zfill(16),t[0][5]))
    out=base/REPORTS/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    out.mkdir(parents=True)
    file=out/'Laptops.xlsx'
    tmp=out/'Laptops.tmp'
    write_excel(tmp,records,units)
    tmp.replace(file)
    print('Ноутбуков / Laptops:',len(records),'| Excel:',file)
    return out

if __name__=='__main__':
    folder=build(Path(__file__).resolve().parent)
    import os
    if hasattr(os,'startfile'):
        os.startfile(str(folder))
