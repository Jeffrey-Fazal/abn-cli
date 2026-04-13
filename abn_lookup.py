# /// script
# dependencies = [
#   "requests",
#   "python-dotenv",
# ]
# ///

import os
import sys
import requests
import xml.etree.ElementTree as ET
from datetime import datetime
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding='utf-8')
load_dotenv()

GUID = os.getenv('ABR_GUID')
W = 65  # total inner width of boxes

# ── XML helpers ────────────────────────────────────────────────────────────────

def clean_tag(tag):
    return tag.split('}')[-1] if '}' in tag else tag

def find_child(el, tag):
    return next((c for c in el if clean_tag(c.tag).lower() == tag.lower()), None)

def find_all(el, tag):
    return [c for c in el if clean_tag(c.tag).lower() == tag.lower()]

def child_text(el, tag):
    child = find_child(el, tag)
    return (child.text or '').strip() if child is not None else ''

def find_any(el, tag):
    """Search entire subtree for first matching tag."""
    return next((e for e in el.iter() if clean_tag(e.tag).lower() == tag.lower()), None)

# ── Formatting helpers ─────────────────────────────────────────────────────────

def fmt_date(s):
    if not s or s.strip() == '0001-01-01':
        return 'Present'
    try:
        return datetime.strptime(s.strip(), '%Y-%m-%d').strftime('%d %b %Y').lstrip('0')
    except Exception:
        return s

def fmt_abn(abn):
    return f"{abn[:2]} {abn[2:5]} {abn[5:8]} {abn[8:]}"

def fmt_acn(acn):
    acn = acn.replace(' ', '')
    return f"{acn[:3]} {acn[3:6]} {acn[6:]}" if len(acn) == 9 else acn

# ── Box-drawing printers ───────────────────────────────────────────────────────

def _row(label, value, c1):
    c2 = W - c1 - 1
    l = f" {label}"[:c1].ljust(c1)
    v = f" {value}"[:c2].ljust(c2)
    return f"│{l}│{v}│"

def print_kv_section(title, rows, c1=26):
    c2 = W - c1 - 1
    print(f"┌{'─'*W}┐")
    print(f"│ {title.upper().ljust(W - 1)}│")
    print(f"├{'─'*c1}┬{'─'*c2}┤")
    for label, value in rows:
        print(_row(label, value, c1))
    print(f"└{'─'*c1}┴{'─'*c2}┘")

def print_table_section(title, headers, rows, c1):
    c2 = W - c1 - 1
    print(f"┌{'─'*W}┐")
    print(f"│ {title.upper().ljust(W - 1)}│")
    print(f"├{'─'*c1}┬{'─'*c2}┤")
    print(_row(headers[0], headers[1], c1))
    print(f"├{'─'*c1}┼{'─'*c2}┤")
    for r in rows:
        print(_row(r[0], r[1], c1))
    print(f"└{'─'*c1}┴{'─'*c2}┘")

# ── Core lookup ────────────────────────────────────────────────────────────────

def lookup(abn_number):
    url = "https://abr.business.gov.au/abrxmlsearchRPC/AbrXmlSearch.asmx/SearchByABNv201408"
    params = {
        'searchString': abn_number,
        'includeHistoricalDetails': 'Y',
        'authenticationGuid': GUID,
    }

    try:
        resp = requests.get(url, params=params)
        resp.raise_for_status()
        root = ET.fromstring(resp.content)

        for el in root.iter():
            if clean_tag(el.tag) == 'exceptionDescription':
                print(f"\n⚠️  ABR Error: {el.text}\n")
                return

        entity = find_any(root, 'businessEntity201408')
        if entity is None:
            print("No entity data returned.")
            return

        # Entity name (company or sole trader)
        main_name_el = find_child(entity, 'mainName')
        org_name = child_text(main_name_el, 'organisationName') if main_name_el is not None else ''
        if not org_name:
            ln = find_child(entity, 'legalName')
            if ln is not None:
                org_name = f"{child_text(ln, 'givenName')} {child_text(ln, 'familyName')}".strip()

        # Current entity status
        status_code, status_from = '', ''
        for st in find_all(entity, 'entityStatus'):
            if child_text(st, 'effectiveTo') in ('0001-01-01', ''):
                status_code = child_text(st, 'entityStatusCode')
                status_from = fmt_date(child_text(st, 'effectiveFrom'))
                break
        abn_status = f"{status_code} from {status_from}" if status_code else '—'

        # Entity type
        entity_desc = ''
        et_el = find_child(entity, 'entityType')
        if et_el is not None:
            entity_desc = child_text(et_el, 'entityDescription')

        # GST (search full subtree — may be nested under history containers)
        gst = 'Not registered'
        for gst_el in (e for e in entity.iter() if clean_tag(e.tag).lower() == 'goodsandservicestax'):
            eff_to = child_text(gst_el, 'effectiveTo')
            if eff_to in ('0001-01-01', ''):
                gst_from = fmt_date(child_text(gst_el, 'effectiveFrom'))
                gst = f"Registered from {gst_from}"
                break

        # Current main business address
        location = '—'
        for addr in find_all(entity, 'mainBusinessPhysicalAddress'):
            if child_text(addr, 'effectiveTo') in ('0001-01-01', ''):
                state = child_text(addr, 'stateCode')
                postcode = child_text(addr, 'postcode')
                location = f"{state} {postcode}".strip() or '—'
                break

        # ASIC
        asic_raw = child_text(entity, 'ASICNumber')
        asic = fmt_acn(asic_raw) if asic_raw else None

        # Business names
        biz_names = [
            (child_text(bn, 'organisationName'), fmt_date(child_text(bn, 'effectiveFrom')))
            for bn in find_all(entity, 'businessName')
            if child_text(bn, 'organisationName')
        ]

        # ── Print ──────────────────────────────────────────────────────────────
        print(f"\n{'═'*W}")
        print(f" ABN: {fmt_abn(abn_number)}".center(W))
        print('═'*W + '\n')

        abn_rows = [
            ('Entity Name',            org_name or '—'),
            ('ABN Status',             abn_status),
            ('Entity Type',            entity_desc or '—'),
            ('Goods & Services Tax',   gst),
            ('Main Business Location', location),
        ]
        if asic:
            abn_rows.append(('ASIC Number', asic))

        print_kv_section('ABN Details', abn_rows)

        if biz_names:
            print()
            print_table_section('Business Names', ('Business Name', 'From'), biz_names, c1=44)

        print()

    except Exception as e:
        print(f"💥 Error: {e}")
        raise


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raw = input("Enter ABN: ").strip()
    else:
        raw = " ".join(sys.argv[1:])

    target = "".join(filter(str.isdigit, raw))

    if len(target) == 11:
        lookup(target)
    else:
        print(f"❌ ABN must be 11 digits (got {len(target)}).")
