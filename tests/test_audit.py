import io, sys, unittest, zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from audit_dataset import inspect_doc, norm, audit
class AuditTests(unittest.TestCase):
    def test_normalization(self): self.assertEqual(norm(' А  Б\n'),'а б')
    def test_table(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z: z.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Текст</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Ячейка</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>')
        r=inspect_doc(b.getvalue()); self.assertEqual(r['tables'],1); self.assertEqual(r['nonempty_paragraphs'],2)
    def test_invalid(self):
        with self.assertRaises(zipfile.BadZipFile): inspect_doc(b'bad')
if __name__=='__main__': unittest.main()
