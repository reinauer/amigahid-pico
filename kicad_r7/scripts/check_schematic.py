#!/usr/bin/env python3
"""Check circuit.json against the hand-drawn schematic.

The KiCad schematic is the source of truth for connectivity. circuit.json stays the
parts database used by check_reset.py and tests/check-r7-pins.py, so this script
fails if the two disagree on any part field or pin net. It also requires parts that
share an LCSC code to share value, footprint and MPN, so Fabrication Toolkit groups
them into one BOM row. It never writes any files.
"""
from pathlib import Path
import json, shutil, subprocess, sys, tempfile, xml.etree.ElementTree as ET

R = Path(__file__).resolve().parents[1]
CLI = shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
parts = json.loads((R / 'circuit.json').read_text())['parts']

with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / 'net.xml'
    subprocess.run([CLI, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', str(out),
                    str(R / 'amigahid.kicad_sch')], check=True, capture_output=True)
    root = ET.parse(out).getroot()

sch = {}
for c in root.iter('comp'):
    f = {x.get('name'): (x.text or '') for x in c.iter('field')}
    sch[c.get('ref')] = dict(value=c.findtext('value', ''), footprint=c.findtext('footprint', ''), fields=f)
pinnet = {}
for n in root.iter('net'):
    for node in n.iter('node'):
        pinnet[(node.get('ref'), node.get('pin'))] = n.get('name')

errors = []
want = {c['ref']: c for c in parts if not c['ref'].startswith('#')}
for ref in sorted(set(want) ^ set(sch)):
    errors.append(f'{ref}: only in {"circuit.json" if ref in want else "schematic"}')
for ref, c in sorted(want.items()):
    s = sch.get(ref)
    if not s: continue
    checks = [('value', c['value'], s['value']), ('footprint', c['footprint'], s['footprint']),
              ('LCSC Part #', c['lcsc'], s['fields'].get('LCSC Part #', '')),
              ('MPN', c['mpn'], s['fields'].get('MPN', '')),
              ('Manufacturer', c['manufacturer'], s['fields'].get('Manufacturer', ''))]
    errors += [f'{ref}: {k} circuit.json {a!r} != schematic {b!r}' for k, a, b in checks if a != b]
    for pin, net in c['nets'].items():
        got = pinnet.get((ref, pin), '')
        if got.startswith('unconnected-'): got = ''
        if (net or '') != got:
            errors.append(f'{ref}.{pin}: circuit.json {net!r} != schematic {got!r}')

groups = {}
for c in parts:   # one LCSC code = one Fabrication Toolkit BOM row
    if c.get('lcsc'):
        sig = (c['value'], c['footprint'], c['mpn'])
        if groups.setdefault(c['lcsc'], sig) != sig:
            errors.append(f"{c['ref']}: {c['lcsc']} differs from other parts with that code: {sig} vs {groups[c['lcsc']]}")

if errors:
    print(f'{len(errors)} mismatches between circuit.json and the schematic:')
    for e in errors: print('  ' + e)
    sys.exit(1)
print(f'circuit.json matches the schematic: {len(want)} parts, {len(set(pinnet.values()))} nets.')
