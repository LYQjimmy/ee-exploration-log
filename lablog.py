"""Small JSON experiment-log example. All operations read input and print output."""
import argparse
from datetime import date
import html
import json
import math
from pathlib import Path
import re
import sys

MAX_BYTES = 100_000

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key')
        result[key] = value
    return result

def has_unsafe_controls(value):
    return any((ord(c) < 32 and c not in "\t\n\r") or 127 <= ord(c) <= 159 for c in value)

def text(value, limit, empty=True):
    if not isinstance(value, str) or len(value) > limit or has_unsafe_controls(value):
        raise ValueError('Invalid text field')
    if not empty and not value.strip():
        raise ValueError('Required text is empty')
    return value

def validate(doc):
    if not isinstance(doc, dict) or set(doc) != {'schema_version', 'data_kind', 'records'}:
        raise ValueError('Invalid log envelope')
    if type(doc['schema_version']) is not int or doc['schema_version'] != 1:
        raise ValueError('Unsupported schema')
    if doc['data_kind'] not in ('synthetic', 'user-recorded'):
        raise ValueError('Explicit data kind is required')
    rows = doc['records']
    if not isinstance(rows, list) or len(rows) > 100:
        raise ValueError('At most 100 records are supported')
    ids = set()
    for row in rows:
        expected = {'id', 'date', 'title', 'status', 'measurement', 'notes', 'skip_reason'}
        if not isinstance(row, dict) or set(row) != expected:
            raise ValueError('Invalid record fields')
        ident = text(row['id'], 40, False)
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', ident) or ident in ids:
            raise ValueError('Invalid or duplicate record ID')
        ids.add(ident)
        value = text(row['date'], 10, False)
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value) or date.fromisoformat(value).isoformat() != value:
            raise ValueError('Invalid calendar date')
        text(row['title'], 120, False)
        text(row['notes'], 2000)
        text(row['skip_reason'], 500)
        if row['status'] not in ('pending', 'completed', 'skipped'):
            raise ValueError('Invalid status')
        measurement = row['measurement']
        if measurement is not None:
            if not isinstance(measurement, dict) or set(measurement) != {'value', 'unit'}:
                raise ValueError('Invalid measurement')
            n = measurement['value']
            if type(n) not in (int, float) or abs(n) > 1e12 or not math.isfinite(n):
                raise ValueError('Measurement must be a bounded finite number')
            text(measurement['unit'], 24, False)
        if row['status'] == 'completed' and (measurement is None or not row['notes'].strip()):
            raise ValueError('Completed records need a measurement and notes')
        if row['status'] == 'skipped' and not row['skip_reason'].strip():
            raise ValueError('Skipped records need a reason')
    return doc

def load(path):
    with Path(path).open('rb') as stream:
        payload = stream.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise ValueError('Input is larger than 100000 bytes')
    return validate(json.loads(payload.decode('utf-8'), object_pairs_hook=unique_object))

def md(value):
    value = str(value)
    if has_unsafe_controls(value):
        raise ValueError('Invalid text field')
    value = value.replace('\r\n', '\n').replace('\r', '\n').replace('\u2028', '\n').replace('\u2029', '\n')
    value = html.escape(value, quote=True)
    return re.sub(r'([\\`*{}\[\]()#+.!|_>~-])', r'\\\1', value).replace('\n', ' ').replace('\t', ' ')

def report(doc):
    validate(doc)
    lines = ['# Experiment log', '', 'Data kind: '+doc['data_kind'], '']
    for row in doc['records']:
        lines += ['## '+md(row['title']), '', 'Date: '+row['date'], 'Status: '+row['status']]
        if row['measurement'] is not None:
            m = row['measurement']
            lines.append('Recorded value: '+md(m['value'])+' '+md(m['unit']))
        lines += ['Notes: '+md(row['notes']), 'Skip reason: '+md(row['skip_reason']), '']
    return '\n'.join(lines)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['validate', 'report'])
    parser.add_argument('input', type=Path)
    args = parser.parse_args(argv)
    try:
        doc = load(args.input)
        print('VALID: '+str(len(doc['records']))+' records' if args.operation == 'validate' else report(doc))
        return 0
    except (ValueError, OSError, UnicodeError):
        print('ERROR: input is unreadable or invalid; no files changed', file=sys.stderr)
        return 2

if __name__ == '__main__':
    raise SystemExit(main())
