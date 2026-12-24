"""Use the system identity only, never the mainboard or disk serial."""
import re

EMPTY = {
    'na', 'unknown', 'none', 'notspecified', 'notapplicable', 'notavailable',
    'defaultstring', 'default', 'tobefilledbyoem', 'oem', 'invalid', 'undefined',
    'systemserialnumber', 'serialnumber', 'systemproductname', 'systemsku',
    'systemskunumber', 'skunumber', 'sku', 'systemversion', 'noserial',
    '123456789', '1234567890', '0123456789', 'notset', 'notprovided', 'null',
    'notdefined', 'invalidserialnumber', 'noserialnumber', 'type1productconfigid',
}

def valid(value):
    s = str(value or '').strip()
    key = re.sub(r'[\W_]', '', s.casefold())
    if not key or key in EMPTY or re.fullmatch(r'0+|f{4,}|x{3,}', key):
        return ''
    if len(s)>100 or not s.isprintable() or '\ufffd' in s:
        return ''
    return s

def code_from(info):
    vendor = str(info.get('Manufacturer') or '').upper()
    name = valid(info.get('Model')).upper()
    sku = valid((info.get('SKU') or '').split('#')[0]).upper()
    if 'LENOVO' in vendor:
        mt = re.search(r'(?:^|[_ ])MT[_ -]([A-Z0-9]{4})(?:[_ ]|$)', sku)
        if mt and valid(mt[1]) and any(c.isdigit() for c in mt[1]):
            return mt[1]
        for field in (name, sku):
            if re.fullmatch(r'[0-9]{2}[A-Z0-9]{2}(?:[A-Z0-9]{6})?', field):
                return valid(field[:4])
        return ''
    # Prefer the product number on HP. Dell often reports a generic platform
    # SKU, so use a model identifier from the product name instead.
    if 'DELL' in vendor:
        m = re.fullmatch(r'(?:DELL )?(?:LATITUDE|PRECISION|INSPIRON|VOSTRO|XPS) (?:[0-9]{2} )?([0-9]{4}[A-Z]?)', name)
        if m:
            return m[1]
    def compact(s):
        return bool(re.fullmatch(r'(?=.*[0-9])[A-Z0-9][A-Z0-9._/-]{2,31}', s))
    if ('HP' in vendor or 'HEWLETT' in vendor) and compact(sku):
        return sku
    if 'ASUS' in vendor and '_' in name and compact(name.rsplit('_', 1)[1]):
        return name.rsplit('_', 1)[1]
    if compact(name):
        return name
    if 'DELL' not in vendor and compact(sku) and re.search('[A-Z]',sku):
        return sku
    return ''

def resolve(info):
    code = code_from(info)
    serial = valid(info.get('Serial')).upper()
    while not code:
        code = valid(input('Model code / Код модели (например, 21MS) > ')).upper()
    print('Model code:', code)
    while not serial:
        serial = valid(input('S/N с наклейки / Serial > ')).upper()
    print('S/N:', serial)
    return code, serial
