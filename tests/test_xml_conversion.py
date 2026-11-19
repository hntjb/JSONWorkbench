"""JSON/XML navigation, local file import, round trips and output invalidation."""

import tempfile
import time
from pathlib import Path
import unittest
from unittest.mock import patch

from PySide6.QtWidgets import QApplication

from app.core.jsonformatter import json_equal
from app.core.jsonparser import parse_json
from app.modules.converter_page import ConverterPage
from app.utils.worker import shutdown_tasks
from app.widgets.mainwindow import MainWindow
from app.widgets.sidebar import NAV_ITEMS

_app = QApplication.instance() or QApplication([])


class TestXmlConversion(unittest.TestCase):
    def setUp(self):
        self.page = ConverterPage()
        self.page.select_conversion('json_xml')

    def tearDown(self):
        shutdown_tasks()
        _app.processEvents()
        self.page.close()
        self.page.deleteLater()

    def convert(self, text, direction='json_xml'):
        self.page.select_conversion(direction)
        self.page.input_editor.set_text(text)
        self.page.run_conversion()
        self.assertTrue(self.page._last_result.ok, self.page._last_result.error)
        return self.page.output_editor.text()

    def test_export_nested_data_and_reverse_preserves_values_and_literals(self):
        source = '{"name":"中文<&>","n":1.230,"exp":1e5,"items":[true,null,{},[],"007"]}'
        xml = self.convert(source)
        self.assertIn('中文&lt;&amp;&gt;', xml)
        self.page.reverse_conversion()
        self.assertEqual(self.page.current_spec().conv_id, 'xml_json')
        self.assertTrue(self.page._last_result.ok)
        output = self.page.output_editor.text()
        self.assertTrue(json_equal(parse_json(source).value, parse_json(output).value))
        self.assertIn('1.230', output)
        self.assertIn('1e5', output)

    def test_xml_attributes_and_repeated_children(self):
        xml = '<root><user id="1">Alice</user><user id="2">张三</user></root>'
        output = parse_json(self.convert(xml, 'xml_json')).value
        self.assertEqual(output['user'], [
            {'@id': 1, '#text': 'Alice'}, {'@id': 2, '#text': '张三'}])

    def test_custom_xml_root_and_attribute_conventions(self):
        self.page._forms['json_xml']['root_name'].setText('response')
        self.page._forms['json_xml']['attr_prefix'].setText('$')
        self.page._forms['json_xml']['text_key'].setText('value')
        source = '{"user":{"$id":7,"value":"Alice"}}'
        xml = self.convert(source)
        self.assertIn('<response', xml)
        self.assertIn('<user id="7">Alice</user>', xml)
        self.page.reverse_conversion()
        self.assertEqual(self.page._forms['xml_json']['attr_prefix'].text(), '$')
        self.assertTrue(json_equal(parse_json(source).value,
                                   parse_json(self.page.output_editor.text()).value))

    def test_disable_type_inference_preserves_xml_text(self):
        self.page.select_conversion('xml_json')
        self.page._forms['xml_json']['infer_types'].setChecked(False)
        output = parse_json(self.convert('<root><id>123</id><active>true</active></root>', 'xml_json')).value
        self.assertEqual(output, {'id': '123', 'active': 'true'})

    def test_root_array_round_trip(self):
        source = '[{"id":1},null,true,"001"]'
        self.convert(source)
        self.page.reverse_conversion()
        self.assertTrue(json_equal(parse_json(source).value,
                                   parse_json(self.page.output_editor.text()).value))

    def test_open_utf16_xml_file_selects_direction(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'users.xml'
            path.write_bytes('<?xml version="1.0" encoding="UTF-16"?><root><name>中文</name></root>'.encode('utf-16'))
            self.assertTrue(self.page.load_input_path(str(path)))
            self.assertEqual(self.page.current_spec().conv_id, 'xml_json')
            self.page.run_conversion()
            self.assertTrue(self.page._last_result.ok, self.page._last_result.error)
            self.assertEqual(parse_json(self.page.output_editor.text()).value, {'name':'中文'})

    def test_open_json_file_after_xml_selects_json_direction(self):
        self.page.select_conversion('xml_json')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'user.json'
            path.write_text('{"name":"张三"}', encoding='utf-8')
            self.assertTrue(self.page.load_input_path(str(path)))
            self.assertEqual(self.page.current_spec().conv_id, 'json_xml')
            self.page.run_conversion()
            self.assertIn('<name>张三</name>', self.page.output_editor.text())

    def test_cancel_file_dialog_preserves_input_and_output(self):
        xml = self.convert('{"a":1}')
        with patch('app.modules.converter_page.QFileDialog.getOpenFileName', return_value=('', '')):
            self.page.open_button.click()
        self.assertEqual(self.page.input_editor.text(), '{"a":1}')
        self.assertEqual(self.page.output_editor.text(), xml)

    def test_missing_file_keeps_current_input(self):
        self.page.input_editor.set_text('{"a":1}')
        with tempfile.TemporaryDirectory() as directory:
            self.assertFalse(self.page.load_input_path(str(Path(directory)/'missing.xml')))
        self.assertEqual(self.page.input_editor.text(), '{"a":1}')

    def test_output_invalidated_when_input_or_direction_changes(self):
        self.convert('{"a":1}')
        self.page.input_editor.set_text('{"a":2}')
        self.assertEqual(self.page.output_editor.text(), '')
        self.assertFalse(self.page.reverse_button.isEnabled())
        self.page.run_conversion()
        self.page.select_conversion('xml_json')
        self.assertIsNone(self.page._last_result)
        self.assertEqual(self.page.output_editor.text(), '')

    def test_duplicate_json_keys_are_rejected(self):
        self.page.input_editor.set_text('{"a":1,"a":2}')
        self.page.run_conversion()
        self.assertFalse(self.page._last_result.ok)
        self.assertTrue(self.page._last_result.error.startswith('duplicate_key:'))
        self.assertEqual(self.page.output_editor.text(), '')

    def test_unsafe_or_malformed_xml_does_not_replace_input(self):
        for xml in ('<root><a></root>', '<!DOCTYPE root [<!ENTITY x SYSTEM "file:///not-read">]><root>&x;</root>'):
            with self.subTest(xml=xml):
                self.page.select_conversion('xml_json')
                self.page.input_editor.set_text(xml)
                self.page.run_conversion()
                self.assertFalse(self.page._last_result.ok)
                self.assertEqual(self.page.input_editor.text(), xml)
                self.assertFalse(self.page.reverse_button.isEnabled())

    def test_switching_direction_discards_old_background_result(self):
        with patch('app.modules.converter_page.ASYNC_VALIDATE_CHARS', 1):
            self.page.input_editor.set_text('{"a":1}')
            self.page.run_conversion()
            self.page.select_conversion('xml_json')
            deadline = time.monotonic()+5
            while self.page._page_job.task is not None and time.monotonic()<deadline:
                _app.processEvents()
                time.sleep(.005)
            self.assertIsNone(self.page._page_job.task)
        self.assertEqual(self.page.output_editor.text(), '')
        self.assertIsNone(self.page._last_result)

    def test_saving_uses_xml_or_json_extension(self):
        with tempfile.TemporaryDirectory() as directory:
            for direction, source, suffix in (
                ('json_xml', '{"a":1}', 'xml'), ('xml_json', '<root><a>1</a></root>', 'json')):
                self.convert(source, direction)
                path = Path(directory)/('converted.'+suffix)
                with patch('app.modules.converter_page.QFileDialog.getSaveFileName', return_value=(str(path), '')) as dialog:
                    self.page.save_output()
                    self.assertEqual(dialog.call_args.args[2], 'converted.'+suffix)
                self.assertEqual(path.read_text(encoding='utf-8'), self.page.output_editor.text())


class TestXmlNavigation(unittest.TestCase):
    def test_both_directions_have_navigation_entries(self):
        ids = {item.item_id for item in NAV_ITEMS}
        self.assertTrue({'json_xml','xml_json'} <= ids)
        window = MainWindow()
        try:
            window.converter_page.input_editor.set_text('keep this input')
            for direction in ('json_xml','xml_json'):
                window._on_nav(direction)
                self.assertIs(window.stack.currentWidget(), window.converter_page)
                self.assertEqual(window.converter_page.current_spec().conv_id, direction)
                self.assertEqual(window.converter_page.input_editor.text(), 'keep this input')
        finally:
            for tab in window.workspace.tabs.editors():
                tab.document.set_modified(False)
                tab.cancel_validation()
            window.close()
            window.deleteLater()


if __name__ == '__main__':
    unittest.main()
