"""Regression cases use invented contracts, no real documents or external calls."""

import json
import unittest
from pathlib import Path
from engine import analyze, LAWS, RULES


class RefundTests(unittest.TestCase):
    def calc(self, text, price="课程总价：10,000.00 元", **extra):
        return analyze(dict(terms=text, price=price, **extra))

    def test_sample(self):
        demo = json.loads(
            (Path(__file__).resolve().parents[1] / "example.json").read_text(encoding="utf-8-sig")
        )
        r = analyze(demo)
        self.assertEqual((r["amount"], r["eligible"], r["worst"]), (1280000, 880000, 0))
        self.assertEqual(len(r["blocks"]), 2)
        self.assertEqual(len(r["questions"]), 3)
        self.assertEqual(r["confidence"], "高")
        self.assertEqual(r["risks"][0]["id"], "promise")
        self.assertEqual(len(RULES) + 1, 20)
        self.assertEqual(len(LAWS), 5)
        for item in r["risks"]:
            self.assertIn(item["law"], LAWS)
            for k in ("quote", "plain", "ask"):
                self.assertTrue(item[k])

    def test_empty(self):
        r = analyze({})
        self.assertIsNone(r["worst"])
        self.assertEqual(len(r["questions"]), 3)
        self.assertEqual(r["confidence"], "低")

    def test_promise_alone_not_proof(self):
        r = analyze({"chat": "不过全退，学费10000元，放心！"})
        self.assertIsNone(r["worst"])
        self.assertTrue(r["promise"])
        self.assertIsNone(r["amount"])

    def test_amount_no_terms(self):
        r = self.calc("")
        self.assertEqual(r["amount"], 1000000)
        self.assertIsNone(r["worst"])

    def test_proof_no_fee_page(self):
        r = self.calc("考试未通过，学费全额退还。", price="", proof="实付金额 ¥1,234.56")
        self.assertEqual(r["eligible"], 123456)

    def test_ocr_wrap(self):
        r = self.calc(
            "课程总价：12800元\n考试未通过，扣除资料费 1200 元、\n\n服务费 2800 元后退还余额。\n出勤率低于85%，不予退费。",
            price="",
        )
        self.assertEqual((r["eligible"], r["worst"]), (880000, 0))

    def test_nonrefundable_materials_are_not_whole_tuition(self):
        r = self.calc("资料费800元不退，余款退还。")
        self.assertEqual(r["worst"], 920000)
        self.assertFalse(r["blocks"])

    def test_only_fee_is_not_tuition(self):
        self.assertIsNone(self.calc("未通过，全额退款。", price="资料费：￥800元")["amount"])

    def test_attendance_is_not_discount(self):
        r = self.calc("出勤率低于80%不予退费。")
        self.assertEqual(r["worst"], 0)
        self.assertIsNone(r["eligible"])

    def test_percent(self):
        self.assertEqual(self.calc("未通过退还实付金额的70%。")["eligible"], 700000)

    def test_deduction_rate(self):
        self.assertEqual(self.calc("扣除20%违约金，余款退还。")["eligible"], 800000)

    def test_fixed_return(self):
        self.assertEqual(self.calc("未录取退还6000元。")["eligible"], 600000)

    def test_half_up(self):
        self.assertEqual(self.calc("考试未通过退还50%。", price="总价99.99元")["eligible"], 5000)

    def test_never_treat_negation_as_full(self):
        self.assertIsNone(self.calc("不予全额退款。")["eligible"])

    def test_ocr_corrupt(self):
        self.assertIsNone(self.calc("未通过全额退还。出勤率低于8596，不予退费。")["eligible"])

    def test_repeated_fee_not_counted_twice(self):
        self.assertEqual(self.calc("扣除资料费500元后退还余额。" * 2)["eligible"], 950000)

    def test_different_amounts(self):
        self.assertIsNone(self.calc("考试不过全额退款。", proof="实付金额8000元")["eligible"])

    def test_manual_confirms(self):
        self.assertEqual(
            self.calc("未通过全额退款。", proof="实付金额8000元", manual={"base": "8000"})["eligible"],
            800000,
        )

    def test_unknown_and_mixed(self):
        for text in [
            "未上课退还80%，已上课退还50%。",
            "扣除服务费1000元，再退还80%。",
            "按已学课时扣除，每课时100元。",
            "扣除教材费和实际发生服务费，退还余额。",
            "未录取按最高档退款。",
            "全退，但服务费不退。",
            "扣除资料费12000元后退还余额。",
        ]:
            with self.subTest(text=text):
                self.assertIsNone(self.calc(text)["eligible"])

    def test_manual_does_not_remove_conditions(self):
        r = self.calc("缺考不予退费。", manual={"base": "5000", "fee": "500"})
        self.assertEqual((r["eligible"], r["worst"]), (450000, 0))

    def test_manual_zero(self):
        self.assertEqual(self.calc("", manual={"pct": "0"})["eligible"], 0)

    def test_manual_invalid(self):
        for m in [{"pct": "101"}, {"base": "-12"}, {"fee": "NaN"}, {"pct": 15, "fee": 20}]:
            with self.assertRaises(ValueError):
                self.calc("", manual=m)


if __name__ == "__main__":
    unittest.main()
