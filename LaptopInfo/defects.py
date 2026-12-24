"""Terminal checklist. Plain numbered input also works without curses."""
import os
import re
import sys
import textwrap

from summary import summary,ram_size

OPTIONS = [
    ('Дефектов не выявлено','No defects found'),
    ('Устаревший процессор','Outdated processor'),
    ('Износ корпуса','Case wear'),
    ('Износ аккумулятора','Battery wear'),
    ('Недостаточный объём оперативной памяти','Insufficient RAM'),
    ('Устаревшая модель','Outdated model'),
    ('Механические повреждения','Physical damage'),
    ('Повреждение матрицы','Damaged display panel'),
    ('Неисправность клавиатуры или тачпада','Keyboard or touchpad fault'),
    ('Ноутбук не включается','Laptop does not power on'),
    ('Другое — ввести текст','Other - enter details'),
]
OTHER = len(OPTIONS)-1

def numbered(en, data):
    print(*summary(*data,en),sep="\n")
    print('\nDEFECTS / ДЕФЕКТЫ')
    for i, pair in enumerate(OPTIONS):
        print(f'{i:2}  {pair[en]}')
    while True:
        s=input('Номера через пробел / Numbers (1 2 3 4) > ').strip()
        if re.fullmatch(r'[0-9]{1,2}(?:[ ,;+]+[0-9]{1,2})*',s):
            chosen={int(t) for t in re.findall('[0-9]+',s)}
            if max(chosen)<=OTHER and not (0 in chosen and len(chosen)>1):
                return chosen
        print('Выберите один или несколько номеров. 0 только отдельно. / 0 alone.')

def popup(screen, curses, en, data):
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    screen.keypad(True)
    pos = 1
    top = 0
    chosen = set()
    error = False
    while True:
        h,w=screen.getmaxyx()
        specs=[part for t in summary(*data,en)
               for part in textwrap.wrap(t,width=max(1,w-4),replace_whitespace=True)]
        extra=len(specs)+1
        if h<extra+9 or w<62 or any(len(t)>w-4 for t in specs):
            return None,en
        h,w=min(h,len(OPTIONS)+6+extra),min(w,max(80,4+max(map(len,specs))))
        page=h-6-extra
        top=min(max(top,pos-page+1),pos,len(OPTIONS)-page)
        win=screen.derwin(h,w,(screen.getmaxyx()[0]-h)//2,(screen.getmaxyx()[1]-w)//2)
        screen.erase()
        win.border(124,124,45,45,43,43,43,43)
        def line(y,s,style=0):
            win.addnstr(y,2,s.ljust(w-4),w-4,style)
        for j,t in enumerate(specs,1):
            line(j,t,curses.A_BOLD if j==1 else 0)
        line(extra,'-'*(w-4))
        line(extra+1,('ДЕФЕКТЫ  |  Выбрано: ','DEFECTS  |  Selected: ')[en]+str(len(chosen))+f'     {pos+1}/{len(OPTIONS)}',curses.A_BOLD)
        line(extra+2,('Стрелки: выбор   Пробел: отметить   Enter: готово','Arrows: move   Space: select   Enter: done')[en])
        for offset in range(page):
            i=top+offset
            label=f"[{'x' if i in chosen else ' '}] {i:2}  {OPTIONS[i][en]}"
            line(extra+offset+3,label,curses.A_REVERSE if i==pos else 0)
        line(h-3,('Выберите хотя бы один пункт','Select at least one item')[en] if error else
             ('0 — без дефектов. Другие пункты можно сочетать.','0 = no defects. Other choices allow multiple items.')[en])
        line(h-2,'F2: RU/EN    N: numbers    PgUp/PgDn: page')
        screen.refresh()
        k=screen.getch()
        if k in (curses.KEY_UP,ord('k')):pos=max(0,pos-1)
        elif k in (curses.KEY_DOWN,ord('j')):pos=min(OTHER,pos+1)
        elif k==curses.KEY_NPAGE:pos=min(OTHER,pos+page)
        elif k==curses.KEY_PPAGE:pos=max(0,pos-page)
        elif k==curses.KEY_HOME:pos=0
        elif k==curses.KEY_END:pos=OTHER
        elif k in (curses.KEY_F2,ord('l'),ord('L')):en=not en
        elif k in (ord('n'),ord('N')):return None,en
        elif k in (ord(' '),ord('0')):
            if k==ord('0'):pos=0
            if pos in chosen:chosen.remove(pos)
            elif pos==0:chosen={0}
            else:
                chosen.discard(0)
                chosen.add(pos)
            error=False
        elif k in (10,13,curses.KEY_ENTER):
            if chosen:return chosen,en
            error=True

def choose_defects(info,disks,bats,manual=False):
    data=(info,disks,bats)
    en=False
    chosen=None
    if not manual and sys.stdin.isatty() and sys.stdout.isatty() and os.getenv('TERM','dumb')!='dumb':
        try:
            import curses
        except ImportError:
            pass
        else:
            try:
                chosen,en=curses.wrapper(popup,curses,en,data)
            except (curses.error,UnicodeError,OSError):
                pass
    if not chosen:
        chosen=numbered(en,data)
    items=[]
    for i in sorted(chosen):
        if i==OTHER:continue
        if i==4 and ram_size(info):
            items.append(ram_size(info)+' оперативной памяти недостаточно для работы')
        else:
            items.append(OPTIONS[i][0])
    if OTHER in chosen:
        details=''
        while not details:
            details=input('Другой дефект / Other defect > ').strip()[:500]
        items.append(details)
    return items
