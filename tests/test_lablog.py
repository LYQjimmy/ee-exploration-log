import copy
import io
import json
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
from contextlib import redirect_stdout, redirect_stderr
import lablog

SAMPLE = json.loads(Path('examples/synthetic-log.json').read_text(encoding='utf-8'))

class LogTests(unittest.TestCase):
    def setUp(self): self.doc=copy.deepcopy(SAMPLE)
    def test_synthetic_roundtrip(self):
        self.assertEqual(lablog.validate(json.loads(json.dumps(self.doc))),self.doc)
    def test_zero_is_valid(self):
        self.doc['records'][0]['measurement']['value']=0
        self.assertEqual(lablog.validate(self.doc)['records'][0]['measurement']['value'],0)
    def test_invalid_numeric_values(self):
        for value in [True, float('nan'),float('inf'),1e13,'2']:
            with self.subTest(value=value):
                self.doc['records'][0]['measurement']['value']=value
                with self.assertRaises(ValueError): lablog.validate(self.doc)
    def test_incomplete_cannot_be_completed(self):
        self.doc['records'][0]['measurement']=None
        with self.assertRaises(ValueError): lablog.validate(self.doc)
    def test_skip_requires_reason(self):
        self.doc['records'][0].update(status='skipped',measurement=None)
        with self.assertRaises(ValueError): lablog.validate(self.doc)
        self.doc['records'][0]['skip_reason']='Waiting for equipment'
        lablog.validate(self.doc)
    def test_duplicate_ids_and_unknown_fields(self):
        self.doc['records'].append(copy.deepcopy(self.doc['records'][0]))
        with self.assertRaises(ValueError): lablog.validate(self.doc)
        self.doc=copy.deepcopy(SAMPLE);self.doc['private_field']='excluded'
        with self.assertRaises(ValueError): lablog.validate(self.doc)
    def test_calendar_date(self):
        self.doc['records'][0]['date']='2026-02-30'
        with self.assertRaises(ValueError): lablog.validate(self.doc)
    def test_report_escapes_markup(self):
        self.doc['records'][0]['notes']='<script>alert(1)</script> [link](target)'
        output=lablog.report(self.doc)
        self.assertNotIn('<script>',output);self.assertNotIn('[link](target)',output)
    def test_duplicate_keys_and_large_input(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'input.json'
            for payload in ['{"a":1,"a":2}',' '*100001]:
                path.write_text(payload,encoding='utf-8')
                with self.assertRaises(ValueError): lablog.load(path)
    def test_real_cli_contract_and_read_only_input(self):
        before=Path('examples/synthetic-log.json').read_bytes()
        for op in ['validate','report']:
            output=io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(lablog.main([op,'examples/synthetic-log.json']),0)
            self.assertTrue(output.getvalue())
        self.assertEqual(Path('examples/synthetic-log.json').read_bytes(),before)
        with redirect_stderr(io.StringIO()):
            self.assertEqual(lablog.main(['validate','missing.json']),2)


    def test_regression_huge_integers_and_numeric_boundaries(self):
        for value in [10**400, -(10**400), 10**12+1, -(10**12+1)]:
            with self.subTest(value_sign=value>0):
                self.doc['records'][0]['measurement']['value']=value
                with self.assertRaises(ValueError): lablog.validate(self.doc)
        for value in [-(10**12), 10**12]:
            self.doc['records'][0]['measurement']['value']=value
            self.assertEqual(lablog.validate(self.doc)['records'][0]['measurement']['value'],value)

    def test_regression_control_characters_in_text_fields(self):
        controls=[chr(n) for n in range(32) if n not in (9,10,13)]+[chr(n) for n in range(127,160)]
        for field in ['title','notes','skip_reason','unit']:
            for control in controls:
                with self.subTest(field=field,code=ord(control)):
                    doc=copy.deepcopy(SAMPLE)
                    target=doc['records'][0]['measurement'] if field=='unit' else doc['records'][0]
                    target[field]='before'+control+'after'
                    with self.assertRaises(ValueError): lablog.validate(doc)

    def test_regression_normal_unicode_and_whitespace(self):
        row=self.doc['records'][0]
        row['title']='中文\t標題\r\n第二行'
        row['notes']='café 🚀\r\nline two\rline three\tend\u2028next\u2029last'
        row['measurement']['unit']='demo\tunit'
        original=copy.deepcopy(self.doc)
        self.assertEqual(lablog.validate(self.doc),original)
        output=lablog.report(self.doc)
        self.assertIn('## 中文 標題 第二行',output)
        self.assertIn('Notes: café 🚀 line two line three end next last',output)
        for control in ['\r','\t','\u2028','\u2029']:
            self.assertNotIn(control,output)
        self.assertEqual(self.doc,original)

    def test_regression_report_helper_rejects_terminal_controls(self):
        for code in list(range(0,9))+[11,12]+list(range(14,32))+list(range(127,160)):
            with self.subTest(code=code):
                with self.assertRaises(ValueError): lablog.md('before'+chr(code)+'after')

    def test_regression_cli_rejects_huge_integers_and_escape(self):
        cases=[]
        for value in [10**400,-(10**400)]:
            doc=copy.deepcopy(SAMPLE);doc['records'][0]['measurement']['value']=value;cases.append(doc)
        for control in ['\x1b[31m','\x9b31m']:
            doc=copy.deepcopy(SAMPLE);doc['records'][0]['notes']='before'+control+'after';cases.append(doc)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'input.json'
            for case in cases:
                path.write_text(json.dumps(case,ensure_ascii=False),encoding='utf-8')
                before=path.read_bytes()
                for operation in ['validate','report']:
                    result=subprocess.run([sys.executable,'-X','utf8','lablog.py',operation,str(path)],capture_output=True,text=True,encoding='utf-8')
                    self.assertEqual(result.returncode,2)
                    self.assertEqual(result.stdout,'')
                    self.assertIn('ERROR: input is unreadable or invalid; no files changed',result.stderr)
                    self.assertNotIn('Traceback',result.stderr)
                    self.assertNotIn('\x1b',result.stderr);self.assertNotIn('\x9b',result.stderr)
                self.assertEqual(path.read_bytes(),before)

    def test_regression_cli_report_flattens_safe_whitespace(self):
        doc=copy.deepcopy(SAMPLE)
        doc['records'][0]['notes']='中文 café 🚀\r\nsecond\rthird\tend'
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'input.json';path.write_text(json.dumps(doc,ensure_ascii=False),encoding='utf-8')
            result=subprocess.run([sys.executable,'-X','utf8','lablog.py','report',str(path)],capture_output=True,text=True,encoding='utf-8')
            self.assertEqual(result.returncode,0)
            self.assertIn('Notes: 中文 café 🚀 second third end',result.stdout)
            self.assertNotIn('\r',result.stdout);self.assertNotIn('\t',result.stdout)
            self.assertEqual(result.stderr,'')

if __name__=='__main__': unittest.main()
