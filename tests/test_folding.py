"""Structural folding must preserve text, undo, navigation and nested state."""

import unittest

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from app.editor.folding import fold_ranges
from app.editor.jsoneditor import JsonEditor
from app.editor.findreplace import FindReplaceBar

_app = QApplication.instance() or QApplication([])
TEXT = '{\n  "items": [\n    {\n      "name": "test"\n    }\n  ],\n  "last": true\n}'


class TestStructure(unittest.TestCase):
    def test_nested_objects_and_arrays(self):
        self.assertEqual(fold_ranges(TEXT), {0: (7, '}'), 1: (5, ']'), 2: (4, '}')})

    def test_brackets_in_strings_and_jsonc_comments(self):
        text = '{\n "text": "\\\"{[}]", // ] }\n /* {\n ] */ "items": [\n  1\n ]\n}'
        self.assertEqual(fold_ranges(text), {0: (6, '}'), 3: (5, ']')})

    def test_unterminated_string_or_comment_does_not_create_false_regions(self):
        self.assertEqual(fold_ranges('{\n "broken [\n ]\n}'), {})
        self.assertEqual(fold_ranges('{\n /* [\n ]\n}'), {})

    def test_single_line_and_mismatched_containers(self):
        self.assertEqual(fold_ranges('{"a": [],"b":{}}'), {})
        self.assertEqual(fold_ranges('{\n ]\n}'), {})

    def test_multiple_openers_on_one_line_use_outer_region(self):
        self.assertEqual(fold_ranges('{"items":[\n 1\n]}'), {0: (2, '}')})


class TestEditorFolding(unittest.TestCase):
    def setUp(self):
        self.editor = JsonEditor()
        self.editor.resize(650, 400)
        self.editor.set_content(TEXT)
        self.editor.show()
        _app.processEvents()

    def tearDown(self):
        self.editor.close()
        self.editor.deleteLater()

    def visible(self, line):
        return self.editor.document().findBlockByNumber(line).isVisible()

    def test_click_gutter_collapses_and_expands(self):
        e = self.editor
        block = e.document().findBlockByNumber(1)
        rect = e.blockBoundingGeometry(block).translated(e.contentOffset())
        point = QPoint(e._gutter.width() - 9, int(rect.top() + e.fontMetrics().height()/2))
        QTest.mouseClick(e._gutter, Qt.LeftButton, pos=point)
        self.assertFalse(self.visible(2))
        self.assertTrue(self.visible(6))
        QTest.mouseClick(e._gutter, Qt.LeftButton, pos=point)
        self.assertTrue(all(self.visible(i) for i in range(e.blockCount())))

    def test_folding_does_not_edit_text_or_add_undo_entries(self):
        e = self.editor
        changes = []
        e.textChanged.connect(lambda: changes.append(1))
        e.folding.toggle(1)
        e.folding.expand_all()
        self.assertEqual(e.text(), TEXT)
        self.assertFalse(e.document().isModified())
        self.assertFalse(e.document().isUndoAvailable())
        self.assertEqual(changes, [])

    def test_nested_fold_state_survives_parent_expansion(self):
        e = self.editor
        e.folding.toggle(2)
        e.folding.toggle(1)
        e.folding.toggle(1)
        self.assertTrue(self.visible(2))
        self.assertFalse(self.visible(3))
        e.folding.expand_all()
        self.assertTrue(self.visible(3))

    def test_collapse_moves_hidden_caret_to_header(self):
        self.editor.goto_line(4)
        self.editor.folding.toggle(1)
        self.assertEqual(self.editor.current_line(), 2)

    def test_goto_and_find_reveal_hidden_content(self):
        e = self.editor
        e.folding.collapse_all()
        e.goto_line(4)
        self.assertTrue(self.visible(3))
        e.folding.collapse_all()
        bar = FindReplaceBar(e, e)
        e.attach_find_bar(bar)
        bar.find_edit.setText('test')
        self.assertTrue(bar.find_next())
        self.assertTrue(self.visible(3))
        self.assertEqual(e.textCursor().selectedText(), 'test')

    def test_edit_before_fold_tracks_new_line_numbers(self):
        e = self.editor
        e.folding.toggle(1)
        cursor = QTextCursor(e.document())
        cursor.insertText('\n')
        e.folding.rebuild()
        self.assertIn(2, e.folding.collapsed)
        self.assertFalse(self.visible(3))

    def test_loading_new_document_drops_old_folds(self):
        e = self.editor
        e.folding.collapse_all()
        e.set_content('{\n "new": 1\n}')
        self.assertEqual(e.folding.collapsed, set())
        self.assertTrue(self.visible(1))

    def test_edit_and_undo_preserve_complete_document(self):
        e = self.editor
        e.folding.toggle(1)
        e.goto_line(7)
        cursor = e.textCursor()
        cursor.movePosition(QTextCursor.EndOfBlock)
        cursor.insertText(' ')
        e.folding.rebuild()
        e.undo()
        e.folding.rebuild()
        self.assertEqual(e.text(), TEXT)
        e.folding.expand_all()
        self.assertTrue(all(self.visible(i) for i in range(e.blockCount())))

    def test_read_only_and_wrapped_editors_can_fold(self):
        e = self.editor
        e.setReadOnly(True)
        e.setLineWrapMode(e.LineWrapMode.WidgetWidth)
        e.folding.collapse_all()
        self.assertFalse(self.visible(1))
        e.folding.expand_all()
        self.assertTrue(self.visible(1))


if __name__ == '__main__':
    unittest.main()
