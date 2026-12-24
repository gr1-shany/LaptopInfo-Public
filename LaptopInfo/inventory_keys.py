def keys(item):
    unit=(item.get('Unit') or '').strip().upper()
    tag=str(item['ID']).strip().upper().replace('BP-','БП-').replace('BU-','БУ-')
    serial=(item.get('Serial') or '').strip().upper()
    if not tag or not serial:
        raise ValueError('В записи отсутствует инвентарный номер или S/N.')
    return unit,tag,serial

def target(old,unit,tag,serial,default):
    found=None
    for p,item in old.items():
        u,t,s=keys(item)
        if s==serial.strip().upper():
            if tag!=t or u not in ('',unit) or found is not None:
                raise SystemExit(f'S/N {s} уже записан: {u or "юнит неизвестен"} / {t}. Ничего не сохранено.')
            found=p
        elif t==tag:
            if u==unit:
                raise SystemExit(f'{unit} / {tag} уже занят ноутбуком с S/N {s}. Ничего не сохранено.')
            if not u:
                raise SystemExit(f'{tag} уже есть без юнита. Сначала обновите запись с S/N {s}, выбрав её юнит. Ничего не сохранено.')
    if found is not None:
        print('Совпали номер и S/N:',tag,serial,'|',old[found].get('Unit') or 'без юнита','->',unit)
        if input('Обновить запись? / Update? [y/N] ').strip().lower()!='y':
            raise SystemExit('Отменено.')
        return found
    if default.exists():
        raise SystemExit('Файл уже существует. Ничего не сохранено.')
    return default
