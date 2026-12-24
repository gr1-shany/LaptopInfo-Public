"""Start a new inventory. Never delete previous files."""
from pathlib import Path
import datetime
import os
from storage import RESULTS, REPORTS
from report import write_excel

def reset(base):
    src=[base/name for name in (RESULTS,REPORTS)]
    for p in src:
        if p.is_symlink() or getattr(p,'is_junction',lambda:False)() or (p.exists() and not p.is_dir()):
            raise ValueError(f'Некорректный каталог: {p}')
    print('Папка / Folder:',base)
    print('Записей / Records:',len(list(src[0].glob('*.json'))))
    print('Отчётов / Reports:',len(list(src[1].rglob('Laptops.xlsx'))))
    print('Закройте Excel. Записи и отчёты версии 2.0 будут перемещены в Backups.')
    print('Close Excel. Move all v2 records and reports to Backups and start empty.')
    if input('Для очистки введите CLEAR / Type CLEAR to reset > ').strip()!='CLEAR':
        print('Отменено. / Cancelled.')
        return None
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    backup=base/'Backups'/stamp
    backup.mkdir(parents=True)
    ready=backup/'empty.tmp'
    write_excel(ready,[])
    moved=[]
    made=[]
    try:
        for folder in src:
            if folder.exists():
                folder.rename(backup/folder.name)
                moved.append(folder)
            folder.mkdir()
            made.append(folder)
        fresh=src[1]/stamp
        fresh.mkdir()
        made.append(fresh)
        ready.rename(fresh/'Laptops.xlsx')
    except BaseException:
        print('Ошибка. Проверьте копию / Check backup:',backup)
        for folder in reversed(made):
            if folder.exists():
                folder.rmdir()
        for folder in reversed(moved):
            (backup/folder.name).rename(folder)
        raise
    print('Готово. Записей: 0. / Records: 0')
    print('Резервная копия / Backup:',backup)
    print('Новая таблица / Empty report:',fresh/'Laptops.xlsx')
    return fresh

if __name__=='__main__':
    folder=reset(Path(__file__).resolve().parent)
    if folder and hasattr(os,'startfile'):
        os.startfile(str(folder))
