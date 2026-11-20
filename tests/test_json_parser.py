#!/usr/bin/env python3
# coding=utf-8

#
# Copyright (c) 2026 Huawei Device Co., Ltd.
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

import json
import os
import stat
import tempfile
import unittest

from xdevice import JsonParser
from xdevice import ParamError


def _write_json_file(path, payload):
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    modes = stat.S_IWUSR | stat.S_IRUSR
    with os.fdopen(os.open(path, flags, modes), "w", encoding="utf-8") as handle:
        json.dump(payload, handle)


class TestJsonParser(unittest.TestCase):
    """Regression tests for JsonParser inline JSON and testSuiteName handling."""

    def test_parse_json_string_success(self):
        payload = {
            "description": "Config for inline json test",
            "environment": [{"type": "device", "label": "ohos"}],
            "kits": [{"type": "PushKit", "push": []}],
            "driver": {"type": "OHJSUnitTest", "bundle-name": "com.example"},
            "subsystem": "testfwk",
            "part": "xdevice",
            "testSuiteName": "InlineTestSuite",
            "testCaseList": ["test_a", "test_b"],
        }
        parser = JsonParser(json.dumps(payload))

        self.assertEqual(parser.get_description(), "Config for inline json test")
        self.assertEqual(parser.get_environment(), payload["environment"])
        self.assertEqual(parser.get_kits(), payload["kits"])
        self.assertEqual(parser.get_driver(), payload["driver"])
        self.assertEqual(parser.get_driver_type(), "OHJSUnitTest")
        self.assertEqual(parser.get_module_subsystem(), "testfwk")
        self.assertEqual(parser.get_module_part(), "xdevice")
        self.assertEqual(parser.get_test_suite_name(), "InlineTestSuite")
        self.assertEqual(parser.get_test_case_list(), ["test_a", "test_b"])

    def test_parse_json_file_returns_configured_test_suite_name(self):
        payload = {
            "description": "File config",
            "environment": [{"type": "device", "label": "ipcamera"}],
            "kits": [{"type": "MountKit"}],
            "driver": {"type": "CppTestLite"},
            "testSuiteName": "CustomFileSuite",
        }
        with tempfile.TemporaryDirectory() as tmp_dir:
            config_path = os.path.join(tmp_dir, "test.json")
            _write_json_file(config_path, payload)

            parser = JsonParser(config_path)
            self.assertEqual(parser.get_description(), "File config")
            self.assertEqual(parser.get_driver_type(), "CppTestLite")
            self.assertEqual(parser.get_test_suite_name(), "CustomFileSuite")

    def test_get_test_suite_name_default_when_missing_or_empty(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            missing_path = os.path.join(tmp_dir, "missing_suite.json")
            _write_json_file(missing_path, {"driver": {"type": "CppTest"}})

            empty_path = os.path.join(tmp_dir, "empty_suite.json")
            _write_json_file(empty_path, {"testSuiteName": ""})

            parser_missing = JsonParser(missing_path)
            self.assertEqual(parser_missing.get_test_suite_name(), "AppTest")
            self.assertEqual(parser_missing.get_config().test_suite_name, "")

            parser_empty = JsonParser(empty_path)
            self.assertEqual(parser_empty.get_test_suite_name(), "AppTest")
            self.assertEqual(parser_empty.get_config().test_suite_name, "")

    def test_parse_json_string_with_utf8_characters(self):
        payload = {
            "description": "中文测试配置",
            "testSuiteName": "中文测试套",
            "driver": {"type": "OHJSUnitTest"},
        }
        parser = JsonParser(json.dumps(payload, ensure_ascii=False))
        self.assertEqual(parser.get_description(), "中文测试配置")
        self.assertEqual(parser.get_test_suite_name(), "中文测试套")

    def test_parse_empty_json_object_defaults(self):
        parser = JsonParser("{}")
        self.assertEqual(parser.get_description(), "")
        self.assertEqual(parser.get_kits(), [])
        self.assertEqual(parser.get_environment(), [])
        self.assertEqual(parser.get_driver(), {})
        self.assertEqual(parser.get_driver_type(), "")
        self.assertEqual(parser.get_module_subsystem(), "")
        self.assertEqual(parser.get_module_part(), "")
        self.assertEqual(parser.get_test_suite_name(), "AppTest")
        self.assertEqual(parser.get_test_case_list(), [])

    def test_parse_invalid_json_string_raises_param_error(self):
        with self.assertRaises(ParamError) as ctx:
            JsonParser("{invalid json")
        self.assertEqual(ctx.exception.error_no, "00111")
        self.assertIsInstance(ctx.exception.__cause__, json.JSONDecodeError)

    def test_parse_missing_file_raises_param_error(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            missing = os.path.join(tmp_dir, "does_not_exist.json")
            with self.assertRaises(ParamError) as ctx:
                JsonParser(missing)
            self.assertIn("0101027", str(ctx.exception))

    def test_parse_missing_type_key_raises_param_error(self):
        with self.assertRaises(ParamError) as ctx:
            JsonParser(json.dumps({"driver": {"bundle-name": "com.example"}}))
        self.assertIn("0101030", str(ctx.exception))

        with tempfile.TemporaryDirectory() as tmp_dir:
            bad_path = os.path.join(tmp_dir, "bad_kit.json")
            _write_json_file(bad_path, {"kits": ["not-a-dict"]})
            with self.assertRaises(ParamError) as ctx_file:
                JsonParser(bad_path)
            self.assertIn("0101029", str(ctx_file.exception))


if __name__ == "__main__":
    unittest.main()
