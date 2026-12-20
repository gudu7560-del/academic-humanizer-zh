"""Run from the repository root with python -m unittest discover -s tests."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from scripts.audit import audit, compare_contexts, markers, scan, W, M


class ContentTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / "原 稿.txt"
        self.dst = self.root / "复核稿.md"

    def pair(self, a, b):
        self.src.write_text(a, encoding="utf-8-sig")
        self.dst.write_text(b, encoding="utf-8")
        return audit(self.src, self.dst)

    def test_changed_number(self):
        r = self.pair("最大应力为 80 MPa。", "最大应力为 85 MPa。")
        self.assertEqual(r["减少"], {"80MPa": 1})
        self.assertEqual(r["增加"], {"85MPa": 1})

    def test_switched_axles(self):
        r = self.pair("前轴载荷为 500 N，后轴载荷为 300 N。", "后轴载荷为 500 N，前轴载荷为 300 N。")
        self.assertFalse(r["标记序列变化"])
        self.assertEqual([x["变化"]["对象"] for x in r["需复核"]], [["前轴", "后轴"], ["后轴", "前轴"]])

    def test_evidence_change(self):
        r = self.pair("在均载假设下，静力计算所得最大应力为 80 MPa。", "试验测得最大应力为 80 MPa。")
        self.assertEqual(r["需复核"][0]["变化"], {"工况": ["均载", None], "证据": ["静力计算", "实测"]})

    def test_added_cliches(self):
        flags = scan(["值得注意的是，该方法为后续研究提供了有力支撑。"])
        self.assertEqual(flags[0]["提示"], ["值得注意的是", "提供了有力支撑"])

    def test_refs(self):
        r = self.pair("见图 3-2[5]。", "见图 3-3[6]。")
        self.assertEqual(r["减少"], {"图3-2": 1, "[5]": 1})
        self.assertEqual(r["增加"], {"图3-3": 1, "[6]": 1})

    def test_removed_cliches(self):
        r = self.pair("在均载假设下，静力计算得到支架的最大应力为 80 MPa。这充分证明了该结构安全可靠。",
                      "在均载假设下，静力计算得到支架的最大应力为 80 MPa。")
        self.assertEqual(r["原稿提示"][0]["提示"], ["充分证明", "安全可靠"])
        self.assertEqual(r["修订稿提示"], [])
        self.assertEqual(r["需复核"], [])

    def test_respectively(self):
        r = self.pair("前轴和后轴的载荷分别为 850 N 和 420 N。", "后轴和前轴的载荷分别为 850 N 和 420 N。")
        self.assertEqual([(x["数值"], x["变化"]["对象"]) for x in r["需复核"]],
                         [("850N", ["前轴", "后轴"]), ("420N", ["后轴", "前轴"])])

    def test_ambiguous_list(self):
        self.assertTrue(scan(["前轴和后轴的载荷分别为 850 N、420 N 和 330 N。"]))
        self.assertFalse(scan(["前轴和后轴的载荷分别为 850 N、420 N。"]))

    def test_peak_mean_and_evidence(self):
        r = self.pair("在均载假设下，有限元计算得支架最大应力为 74 MPa，见图 4-2[3]。",
                      "台架试验测得支架平均应力为 74 MPa，见图 4-2[3]。")
        self.assertEqual(r["需复核"][0]["变化"],
                         {"限定": ["最大", "平均"], "证据": ["仿真", "台架"], "工况": ["均载", None]})

    def test_qualifier_and_condition(self):
        r = self.pair("均载下，位移不超过 1 mm", "偏载下，位移超过 1 mm")
        self.assertEqual(r["需复核"][0]["变化"], {"限定": ["上限", "大于"], "工况": ["均载", "非均载"]})

    def test_synonyms(self):
        self.assertFalse(compare_contexts(["前桥载荷为 10 N"], ["前轴载荷 10N"]))

    def test_multiple_values_reordered(self):
        a = ["前轴载荷为 100 N", "后轴载荷为 100 N", "支架载荷为 90 N"]
        r = self.pair("\n".join(a), "\n".join(reversed(a)))
        self.assertTrue(r["标记序列变化"])
        self.assertFalse(r["需复核"])

    def test_repeated_values_with_change(self):
        a = ["前轴载荷 100 N", "后轴载荷 100 N"]
        b = ["支架载荷 100 N", "前轴载荷 100 N"]
        r = compare_contexts(a, b)
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["变化"]["对象"], ["后轴", "支架"])
        self.assertTrue(r[0]["同值多处"])
        self.assertEqual((r[0]["原稿段"], r[0]["修订稿段"]), (2, 1))

    def test_no_stylistic_quota(self):
        self.assertEqual(scan(["表 2-1 给出转速、扭矩和温度。", "在 500 N 载荷下，实测最大位移为 0.32 mm。"]), [])

    def test_repeated_paragraph_structure(self):
        r = scan(["首先设计支架，其次验证强度，最后安装。", "首先选择材料，其次准备样件，最后测量。"])
        self.assertTrue(any("相邻段落" in x for x in r[-1]["提示"]))

    def test_units_and_ranges(self):
        self.assertEqual(markers(["≤0.020 mm，−2.5e-3 MPa，120 r/min，图 3-1，式（4-1），[1–3]，α，90 N·m"]),
                         ["≤0.020mm", "−2.5e-3MPa", "120r/min", "图3-1", "式（4-1）", "[1–3]", "α", "90N·m"])

    def test_docx_table_and_formula(self):
        def write_doc(path, value):
            xml = f"""<w:document xmlns:w="{W[1:-1]}" xmlns:m="{M[1:-1]}">
             <w:body><w:p><w:r><w:t>测试</w:t></w:r></w:p>
             <w:tbl><w:tr><w:tc><w:p><w:r><w:t>充分证明 {value} N</w:t></w:r></w:p></w:tc></w:tr></w:tbl>
             <w:p><m:oMath><m:r><m:t>{value}</m:t></m:r></m:oMath></w:p></w:body></w:document>"""
            with zipfile.ZipFile(path, "w") as doc:
                doc.writestr("word/document.xml", xml)
        a, b = self.root / "初稿.docx", self.root / "终稿.docx"
        write_doc(a, 22)
        write_doc(b, 25)
        r = audit(a, b)
        self.assertEqual(r["原稿提示"][0]["段"], 2)
        self.assertEqual(r["Word对象XML变化"], {"表格": [1, 1], "公式": [1, 1]})
        self.assertEqual(audit(a, a)["Word对象XML变化"], {})

    def test_cli_read_only(self):
        self.src.write_text("具有重要意义", encoding="utf-8")
        before = self.src.read_bytes()
        data = subprocess.check_output([sys.executable, "scripts/audit.py", str(self.src)])
        self.assertEqual(json.loads(data)["原稿提示"][0]["段"], 1)
        self.assertEqual(before, self.src.read_bytes())

    def test_bad_file(self):
        for suffix in (".docx", ".pdf", ".md"):
            p = self.root / ("错误" + suffix)
            p.write_bytes(b"\xff")
            r = subprocess.run([sys.executable, "scripts/audit.py", str(p)], capture_output=True)
            self.assertEqual(r.returncode, 2)
            self.assertNotIn(b"Traceback", r.stderr)
