"""
病历文本解析器单元测试

测试各种病历文本的解析功能：
- 主诉提取
- 现病史提取
- 体格检查提取
- 症状提取
- 诊断提取
- 检验结果提取
"""

import unittest
from datetime import datetime

from src.parser import (
    parse_clinical_text,
    extract_patient_id,
    extract_admission_date,
    extract_chief_complaint,
    extract_history,
    extract_physical_exam,
    extract_symptoms,
    extract_diagnosis,
    extract_lab_results,
    extract_section
)
from src.models import ClinicalRecord, LabResult


class TestPatientIdExtraction(unittest.TestCase):
    """测试患者ID提取"""

    def test_patient_id_with_label(self):
        text = "患者ID：A123456\n主诉：发热3天"
        self.assertEqual(extract_patient_id(text), "A123456")

    def test_patient_id_with_id_label(self):
        text = "ID: B789012\n主诉：咳嗽3天"
        self.assertEqual(extract_patient_id(text), "B789012")

    def test_patient_id_with_medical_record_number(self):
        text = "病历号：C345678\n主诉：胸痛2小时"
        self.assertEqual(extract_patient_id(text), "C345678")

    def test_patient_id_with_hospitalization_number(self):
        text = "住院号：D456789\n主诉：腹痛1天"
        self.assertEqual(extract_patient_id(text), "D456789")

    def test_no_patient_id(self):
        text = "主诉：发热3天"
        self.assertEqual(extract_patient_id(text), "")


class TestAdmissionDateExtraction(unittest.TestCase):
    """测试入院日期提取"""

    def test_date_with_dashes(self):
        text = "入院日期：2024-01-15\n主诉：发热"
        result = extract_admission_date(text)
        self.assertIsNotNone(result)
        self.assertEqual(result.year, 2024)
        self.assertEqual(result.month, 1)
        self.assertEqual(result.day, 15)

    def test_date_with_slashes(self):
        text = "2024/03/20\n主诉：咳嗽"
        result = extract_admission_date(text)
        self.assertIsNotNone(result)
        self.assertEqual(result.year, 2024)
        self.assertEqual(result.month, 3)
        self.assertEqual(result.day, 20)

    def test_date_with_chinese_format(self):
        text = "入院日期：2024年6月8日\n主诉：胸闷"
        result = extract_admission_date(text)
        self.assertIsNotNone(result)
        self.assertEqual(result.year, 2024)
        self.assertEqual(result.month, 6)
        self.assertEqual(result.day, 8)

    def test_no_date(self):
        text = "主诉：发热"
        self.assertIsNone(extract_admission_date(text))


class TestChiefComplaintExtraction(unittest.TestCase):
    """测试主诉提取"""

    def test_chief_complaint_with_label(self):
        text = """主诉：转移性右下腹痛12小时

现病史：患者12小时前无明显诱因出现腹痛...
"""
        result = extract_chief_complaint(text)
        self.assertEqual(result, "转移性右下腹痛12小时")

    def test_chief_complaint_simple(self):
        text = "主诉：发热、咳嗽3天"
        result = extract_chief_complaint(text)
        self.assertEqual(result, "发热、咳嗽3天")

    def test_chief_complaint_multiline(self):
        text = """主诉：
反复胸闷、心悸1年，加重伴头晕3天

现病史：患者1年前开始出现胸闷...
"""
        result = extract_chief_complaint(text)
        self.assertIn("胸闷", result)
        self.assertIn("心悸", result)
        self.assertIn("1年", result)


class TestHistoryExtraction(unittest.TestCase):
    """测试现病史提取"""

    def test_history_extraction(self):
        text = """主诉：腹痛3天

现病史：
患者3天前无明显诱因出现腹痛，呈阵发性绞痛，以右下腹为著，伴恶心、呕吐，呕吐物为胃内容物。无发热、腹泻。自发病以来，精神差，食欲不振，小便正常。

体格检查：腹部平坦...
"""
        result = extract_history(text)
        self.assertIn("3天前", result)
        self.assertIn("腹痛", result)
        self.assertIn("恶心", result)

    def test_no_history(self):
        text = "主诉：发热"
        result = extract_history(text)
        self.assertEqual(result, "")


class TestPhysicalExamExtraction(unittest.TestCase):
    """测试体格检查提取"""

    def test_physical_exam_extraction(self):
        text = """体格检查：
T 38.5℃，P 90次/分，R 20次/分，BP 120/80mmHg
神志清，精神可
皮肤黏膜无黄染，浅表淋巴结未及肿大
心肺未闻及明显异常
腹平软，无压痛、反跳痛

辅助检查：
"""
        result = extract_physical_exam(text)
        self.assertIn("38.5℃", result)
        self.assertIn("120/80mmHg", result)

    def test_physical_exam_with_check_label(self):
        text = """查体：
体温正常，心肺无异常
腹软无压痛

辅助检查：
"""
        result = extract_physical_exam(text)
        self.assertIn("体温正常", result)

    def test_no_physical_exam(self):
        text = "主诉：发热"
        result = extract_physical_exam(text)
        self.assertEqual(result, "")


class TestSymptomExtraction(unittest.TestCase):
    """测试症状提取"""

    def test_extract_common_symptoms(self):
        text = """主诉：腹痛3天

现病史：
患者3天前出现发热，体温最高38.5℃，伴头痛、乏力。
"""
        result = extract_symptoms(text)
        self.assertIn("腹痛", result)
        self.assertIn("发热", result)
        self.assertIn("头痛", result)
        self.assertIn("乏力", result)

    def test_extract_respiratory_symptoms(self):
        text = "患者出现胸闷、呼吸困难，咳嗽、咳痰，痰中带血"
        result = extract_symptoms(text)
        self.assertIn("胸闷", result)
        self.assertIn("呼吸困难", result)
        self.assertIn("咳嗽", result)
        self.assertIn("咳痰", result)

    def test_no_symptoms(self):
        text = "这是一段普通文本，不包含症状描述"
        result = extract_symptoms(text)
        self.assertEqual(result, [])


class TestDiagnosisExtraction(unittest.TestCase):
    """测试诊断提取"""

    def test_diagnosis_with_label(self):
        text = """初步诊断：
1. 急性阑尾炎
2. 高血压病2级

现病史：
"""
        result = extract_diagnosis(text)
        self.assertIn("急性阑尾炎", result)
        self.assertIn("高血压病2级", result)

    def test_diagnosis_multiple_lines(self):
        text = """出院诊断：
肺炎（社区获得性）
冠心病
心律失常
"""
        result = extract_diagnosis(text)
        self.assertTrue(len(result) >= 3)

    def test_diagnosis_with_keywords(self):
        text = """现病史：
患者反复胸闷、心悸3年。外院诊断：冠心病、心律失常。

查体：
BP 150/95mmHg

辅助检查：
心电图示ST段改变
"""
        result = extract_diagnosis(text)
        # 应该能检测到诊断关键词
        self.assertTrue(len(result) >= 2)
        all_diagnoses = ' '.join(result)
        self.assertIn("冠心病", all_diagnoses)
        self.assertIn("心律失常", all_diagnoses)


class TestLabResultsExtraction(unittest.TestCase):
    """测试检验结果提取"""

    def test_extract_blood_routine(self):
        text = """辅助检查：
血常规：WBC 12.5×10^9/L，N 75%，L 20%
RBC 4.2×10^12/L，HGB 130g/L，PLT 180×10^9/L
"""
        result = extract_lab_results(text)
        test_names = [lr.test_name for lr in result]

        self.assertIn("白细胞", test_names)
        self.assertIn("红细胞", test_names)
        self.assertIn("血红蛋白", test_names)
        self.assertIn("血小板", test_names)

        # 验证白细胞值
        wbc = next((lr for lr in result if lr.test_name == "白细胞"), None)
        self.assertIsNotNone(wbc)
        self.assertEqual(wbc.value, 12.5)

    def test_extract_biochemistry(self):
        text = """辅助检查：
血糖 5.6mmol/L
尿素氮 4.5mmol/L
肌酐 78μmol/L
谷丙转氨酶 25U/L
"""
        result = extract_lab_results(text)
        test_names = [lr.test_name for lr in result]

        self.assertIn("血糖", test_names)
        self.assertIn("尿素氮", test_names)
        self.assertIn("肌酐", test_names)
        self.assertIn("谷丙转氨酶", test_names)

    def test_extract_with_abnormal_flag(self):
        text = """辅助检查：
白细胞(WBC)：15.0×10^9/L ↑
中性粒细胞(NEUT)：85% ↑
"""
        result = extract_lab_results(text)
        self.assertTrue(len(result) > 0)

    def test_no_lab_results(self):
        text = "这是一段普通文本，不包含检验结果"
        result = extract_lab_results(text)
        self.assertEqual(result, [])


class TestParseClinicalText(unittest.TestCase):
    """测试完整的病历文本解析"""

    def test_parse_complete_clinical_record(self):
        text = """
患者ID：P123456
入院日期：2024-03-15

主诉：反复胸闷、心悸2年，加重伴头晕1周

现病史：
患者2年前开始出现胸闷，多于活动后出现，休息后可缓解。伴心悸，无胸痛、恶心。曾在外院诊断"冠心病"，规律服药（具体不详）。1周前受凉后胸闷加重，伴头晕、乏力，无发热、咳嗽。

体格检查：
T 36.8℃，P 78次/分，R 18次/分，BP 130/85mmHg
神志清，精神可
双肺呼吸音清，未闻及干湿啰音
心率78次/分，律齐，各瓣膜区未闻及病理性杂音
腹软，无压痛、反跳痛

辅助检查：
血常规：WBC 8.5×10^9/L，RBC 4.5×10^12/L，HGB 135g/L，PLT 220×10^9/L
血糖 5.8mmol/L

初步诊断：
1. 冠心病
2. 高血压病2级（高危）
"""
        result = parse_clinical_text(text)

        self.assertIsInstance(result, ClinicalRecord)
        self.assertEqual(result.patient_id, "P123456")
        self.assertIn("胸闷", result.chief_complaint)
        self.assertIn("心悸", result.chief_complaint)
        self.assertIn("2年", result.history)
        self.assertIn("胸闷", result.history)
        self.assertIn("36.8℃", result.physical_exam)
        self.assertTrue(len(result.diagnosis) >= 2)
        self.assertTrue(len(result.lab_results) >= 4)

    def test_parse_minimal_record(self):
        text = "主诉：发热1天"
        result = parse_clinical_text(text)

        self.assertIsInstance(result, ClinicalRecord)
        self.assertEqual(result.patient_id, "")
        self.assertIn("发热", result.chief_complaint)
        self.assertEqual(result.history, "")


class TestExtractSection(unittest.TestCase):
    """测试通用章节提取"""

    def test_extract_custom_section(self):
        text = """
个人史：吸烟20年，每日20支

现病史：
患者2天前开始发热
"""
        result = extract_section(text, "个人史")
        self.assertIn("吸烟", result)
        self.assertIn("20年", result)


if __name__ == '__main__':
    unittest.main()
