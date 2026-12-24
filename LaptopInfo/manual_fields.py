from identity import valid
import math

def number(prompt,integer=False):
    while True:
        t=input(prompt+' > ').strip().replace(',','.')
        if not t:return None
        try:
            v=int(t) if integer else float(t)
            if math.isfinite(v) and 0<v<1000000:return v
        except (ValueError,OverflowError):pass
        print('Введите положительное число или нажмите Enter.')

def read_fields():
    serial=''
    while not serial:
        serial=valid(input('S/N с наклейки > ')).upper()
    print('Неизвестные характеристики можно пропустить клавишей Enter.')
    code=input('Код модели > ').strip().upper()
    a={'Manual':True,'Manufacturer':input('Производитель > ').strip(),
       'Model':input('Название модели > ').strip(),
       'CPU':input('Процессор > ').strip(),
       'RAM_GB':number('Оперативная память, ГБ',True),
       'Diagonal_in':number('Диагональ в дюймах'),
       'GPU':input('Видеокарта > ').strip()}
    disks=[]
    while True:
        kind=input('Тип накопителя (SSD, HDD или Enter для завершения) > ').strip().upper()
        if not kind:break
        disks.append(dict(Disk_Type=kind,Size_GB=number('Объём накопителя, ГБ')))
    return a,disks,[],code,serial
