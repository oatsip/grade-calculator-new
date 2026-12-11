from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from storage import import_subjects, load, save
from test_calculations import example


class Storage(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / 'subjects.json'

    def test_roundtrip(self):
        key = save('Математика', example(), 8, path=self.path)
        self.assertEqual(load(self.path)[key]['rows'], example())

    def test_broken_file_is_preserved(self):
        self.path.write_text('{broken', encoding='utf-8')
        with self.assertRaises(ValueError):
            save('Предмет', example(), 8, path=self.path)
        self.assertEqual(self.path.read_text(), '{broken')

    def test_import_copies_and_backup(self):
        save('Предмет', example(), 8, path=self.path)
        before = self.path.read_bytes()
        import_subjects(load(self.path), self.path)
        self.assertEqual(len(load(self.path)), 2)
        self.assertEqual(self.path.with_suffix('.bak').read_bytes(), before)

    def test_replace_failure(self):
        save('Первый', example(), 8, path=self.path)
        before = self.path.read_bytes()
        with patch('storage.Path.replace', side_effect=OSError('Нет доступа')):
            with self.assertRaises(OSError):
                save('Второй', example(), 8, path=self.path)
        self.assertEqual(self.path.read_bytes(), before)
