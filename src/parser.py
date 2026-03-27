"""
病历文本解析器 - 诊断推理链逆向重建与偏离检测系统

从非结构化病历文本中提取临床要素，包括：
- 主诉、现病史、体格检查、辅助检查、诊断
- 症状提取
- 检验结果提取
- 诊断信息提取
"""

import re
from typing import List, Dict, Optional, Any
from datetime import datetime

from .models import ClinicalRecord, LabResult


def parse_clinical_text(text: str) -> ClinicalRecord:
    """
    从病历文本提取结构化信息

    Args:
        text: 原始病历文本

    Returns:
        ClinicalRecord: 结构化病历记录
    """
    # 提取各部分内容
    chief_complaint = extract_chief_complaint(text)
    history = extract_history(text)
    physical_exam = extract_physical_exam(text)
    lab_results = extract_lab_results(text)
    diagnosis = extract_diagnosis(text)
    patient_id = extract_patient_id(text)
    admission_date = extract_admission_date(text)

    return ClinicalRecord(
        patient_id=patient_id,
        chief_complaint=chief_complaint,
        history=history,
        physical_exam=physical_exam,
        lab_results=lab_results,
        diagnosis=diagnosis,
        admission_date=admission_date
    )


def extract_patient_id(text: str) -> str:
    """
    从病历文本提取患者ID

    Args:
        text: 病历文本

    Returns:
        str: 患者ID，若未找到则返回空字符串
    """
    # 常见格式：患者ID：xxx、ID: xxx、病历号：xxx
    patterns = [
        r'患者ID[：:]\s*([A-Za-z0-9\-]+)',
        r'ID[：:]\s*([A-Za-z0-9\-]+)',
        r'病历号[：:]\s*([A-Za-z0-9\-]+)',
        r'住院号[：:]\s*([A-Za-z0-9\-]+)',
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1).strip()

    return ""


def extract_admission_date(text: str) -> Optional[datetime]:
    """
    从病历文本提取入院日期

    Args:
        text: 病历文本

    Returns:
        Optional[datetime]: 入院日期，若未找到则返回None
    """
    # 常见格式：2024-01-15、2024年1月15日、2024/01/15
    patterns = [
        r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)',
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            date_str = match.group(1)
            # 转换格式
            date_str = date_str.replace('年', '-').replace('月', '-').replace('日', '')
            try:
                return datetime.strptime(date_str, '%Y-%m-%d')
            except ValueError:
                try:
                    return datetime.strptime(date_str, '%Y/%m/%d')
                except ValueError:
                    pass

    return None


def extract_chief_complaint(text: str) -> str:
    """
    从病历文本提取主诉

    Args:
        text: 病历文本

    Returns:
        str: 主诉内容
    """
    # 匹配主诉章节
    patterns = [
        r'主诉[：:]\s*(.+?)(?=\n\n|\n现病史|现病史[：:]|$)',
        r'主\s+诉[：:]\s*(.+?)(?=\n\n|\n现病史|现病史[：:]|$)',
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.DOTALL)
        if match:
            return match.group(1).strip()

    # 如果没有明确主诉标签，尝试提取第一段作为主诉
    paragraphs = text.split('\n')
    for para in paragraphs:
        para = para.strip()
        if para and len(para) > 5 and len(para) < 500:
            # 排除明显不是主诉的段落
            if not any(kw in para for kw in ['现病史', '体格检查', '辅助检查', '入院记录', '病程记录']):
                return para

    return ""


def extract_history(text: str) -> str:
    """
    从病历文本提取现病史

    Args:
        text: 病历文本

    Returns:
        str: 现病史内容
    """
    patterns = [
        r'现病史[：:]\s*(.+?)(?=\n\n|\n体格检查|体格检查[：:]|\n辅助检查|辅助检查[：:]|\n初步诊断|初步诊断[：:]|$)',
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.DOTALL)
        if match:
            return match.group(1).strip()

    return ""


def extract_physical_exam(text: str) -> str:
    """
    从病历文本提取体格检查

    Args:
        text: 病历文本

    Returns:
        str: 体格检查内容
    """
    patterns = [
        r'体格检查[：:]\s*(.+?)(?=\n\n|\n辅助检查|辅助检查[：:]|\n检验结果|检验结果[：:]|\n初步诊断|初步诊断[：:]|\n入院诊断|入院诊断[：:]|$)',
        r'查体[：:]\s*(.+?)(?=\n\n|\n辅助检查|辅助检查[：:]|\n检验结果|检验结果[：:]|\n初步诊断|初步诊断[：:]|\n入院诊断|入院诊断[：:]|$)',
        r'体征[：:]\s*(.+?)(?=\n\n|\n辅助检查|辅助检查[：:]|\n检验结果|检验结果[：:]|\n初步诊断|初步诊断[：:]|\n入院诊断|入院诊断[：:]|$)',
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.DOTALL)
        if match:
            return match.group(1).strip()

    return ""


def extract_symptoms(text: str) -> List[str]:
    """
    从病历文本提取症状描述列表

    Args:
        text: 病历文本

    Returns:
        List[str]: 症状描述列表
    """
    symptoms = []

    # 常见症状关键词（必须有明确医学症状含义的词）
    symptom_keywords = [
        '发热', '体温升高', '高热', '低热',
        '头痛', '头晕', '眩晕',
        '胸痛', '胸闷', '心悸', '呼吸困难', '气促', '喘息',
        '腹痛', '腹胀', '恶心', '呕吐', '腹泻', '便秘', '呕血', '便血',
        '咳嗽', '咳痰', '咯血', '痰中带血',
        '水肿', '浮肿', '下肢水肿', '眼睑水肿',
        '乏力', '疲倦', '纳差', '食欲不振', '食欲下降',
        '皮疹', '瘙痒', '皮肤瘙痒',
        '黄疸', '皮肤黄染', '出血', '瘀斑', '皮下出血',
        '尿频', '尿急', '尿痛', '血尿', '蛋白尿', '排尿困难',
        '关节痛', '腰痛', '背痛', '肌肉酸痛', '四肢酸痛',
        '失眠', '嗜睡', '意识障碍', '抽搐', '神志不清',
        '视力模糊', '视力下降', '听力下降', '耳鸣',
        '口干', '咽痛', '吞咽困难', '声音嘶哑',
        '畏寒', '寒战', '盗汗', '体重下降', '体重增加', '消瘦',
        '面色苍白', '面色萎黄', '面色晦暗',
        '心慌', '烦躁', '焦虑', '抑郁',
        '腹水', '肝脾肿大', '淋巴结肿大',
    ]

    # 排除词：包含这些词的句子不作为症状
    exclude_keywords = [
        '不包含', '无明显', '未提及', '否认', '无', '未', '否',
        '未见', '不存在', '没有', '不存在'
    ]

    # 按段落分析
    paragraphs = text.split('\n')
    for para in paragraphs:
        # 排除明显不是症状描述的段落
        if any(kw in para for kw in exclude_keywords):
            continue

        found_symptoms = []

        for symptom in symptom_keywords:
            if symptom in para:
                found_symptoms.append(symptom)

        # 去重并添加到结果
        for s in found_symptoms:
            if s not in symptoms:
                symptoms.append(s)

    return symptoms


def extract_diagnosis(text: str) -> List[str]:
    """
    从病历文本提取诊断信息

    Args:
        text: 病历文本

    Returns:
        List[str]: 诊断列表
    """
    diagnoses = []

    # 匹配诊断章节
    patterns = [
        r'(?:初步诊断|入院诊断|出院诊断|最终诊断|临床诊断)[：:]\s*(.+?)(?=\n\n|$)',
    ]

    for pattern in patterns:
        matches = re.findall(pattern, text, re.DOTALL)
        for match in matches:
            # 按换行或分隔符拆分多个诊断（包括中文顿号、）
            lines = re.split(r'[,，;；、\n]', match)
            for line in lines:
                line = line.strip()
                # 过滤掉无效内容
                if line and len(line) > 1 and not line.startswith(('无', '未', '否')):
                    # 去除诊断编号（如"1." "（1）"等）
                    line = re.sub(r'^[\d\.（）\)]+\s*', '', line)
                    if line and line not in diagnoses:
                        diagnoses.append(line)

    # 常见诊断关键词检测
    diagnosis_keywords = [
        '肺炎', '支气管炎', '肺结核', '肺癌', '慢阻肺', '哮喘',
        '高血压', '冠心病', '心绞痛', '心肌梗死', '心律失常', '心力衰竭',
        '胃炎', '胃溃疡', '十二指肠溃疡', '结肠炎', '肝炎', '肝硬化',
        '胆囊炎', '胆结石', '胰腺炎',
        '肾炎', '肾病综合征', '肾结石', '尿路感染',
        '糖尿病', '甲状腺功能亢进', '甲状腺功能减退',
        '贫血', '白血病', '血小板减少',
        '脑梗死', '脑出血', '癫痫', '帕金森',
        '类风湿性关节炎', '系统性红斑狼疮', '干燥综合征',
        '抑郁症', '焦虑症', '精神分裂症', '阿尔茨海默病',
        '带状疱疹', '湿疹', '银屑病', '荨麻疹',
        '骨折', '腰椎间盘突出', '颈椎病', '骨质疏松',
        '阑尾炎', '腹股沟疝', '痔疮',
        '妊娠', '分娩', '流产',
        '中耳炎', '鼻炎', '咽炎', '扁桃体炎', '喉炎',
        '结膜炎', '角膜炎', '青光眼', '白内障',
    ]

    # 查找包含诊断关键词的句子（先用中文顿号拆分，再按句子拆分）
    parts = re.split(r'[、\n]', text)
    for part in parts:
        sentences = re.split(r'[。;；]', part)
        for sentence in sentences:
            for keyword in diagnosis_keywords:
                if keyword in sentence:
                    # 提取包含关键词的完整诊断短语
                    diagnosis = extract_diagnosis_phrase(sentence, keyword)
                    if diagnosis and diagnosis not in diagnoses:
                        diagnoses.append(diagnosis)

    return diagnoses


def extract_diagnosis_phrase(sentence: str, keyword: str) -> str:
    """
    从句子中提取完整的诊断短语

    Args:
        sentence: 包含诊断关键词的句子
        keyword: 诊断关键词

    Returns:
        str: 完整的诊断短语
    """
    # 扩展关键词周围的内容
    pattern = rf'.{{0,15}}{re.escape(keyword)}.{{0,30}}'
    match = re.search(pattern, sentence)
    if match:
        phrase = match.group()
        # 清理开头
        phrase = re.sub(r'^[，。、\s]+', '', phrase)
        # 清理结尾
        phrase = re.sub(r'[，。、\s]+$', '', phrase)
        return phrase.strip()
    return keyword


def extract_lab_results(text: str) -> List[LabResult]:
    """
    从病历文本提取检验结果

    Args:
        text: 病历文本

    Returns:
        List[LabResult]: 检验结果列表
    """
    lab_results = []

    # 匹配检验结果章节
    lab_section_patterns = [
        r'辅助检查[：:]\s*(.+?)(?=\n\n|\n体格检查|体格检查[：:]|\n初步诊断|初步诊断[：:]|\n入院诊断|入院诊断[：:]|$)',
        r'检验结果[：:]\s*(.+?)(?=\n\n|\n体格检查|体格检查[：:]|\n初步诊断|初步诊断[：:]|\n入院诊断|入院诊断[：:]|$)',
        r'实验室检查[：:]\s*(.+?)(?=\n\n|\n体格检查|体格检查[：:]|\n初步诊断|初步诊断[：:]|\n入院诊断|入院诊断[：:]|$)',
    ]

    lab_text = ""
    for pattern in lab_section_patterns:
        match = re.search(pattern, text, re.DOTALL)
        if match:
            lab_text = match.group(1)
            break

    if not lab_text:
        # 尝试从全文提取检验项目
        lab_text = text

    # 常见检验项目 - 支持多种格式
    # 格式1: 白细胞(WBC): 12.5
    # 格式2: WBC 12.5×10^9/L
    # 格式3: 血糖 5.6mmol/L
    lab_patterns = {
        '白细胞': [
            r'(?:白细胞|WBC)[（(](?:WBC)[）)][：:\s]*([\d.]+)(?:×10[⁹^]*/L)?',
            r'WBC[：:\s]+([\d.]+)',
            r'白细胞[：:\s]*([\d.]+)',
        ],
        '红细胞': [
            r'(?:红细胞|RBC)[（(](?:RBC)[）)][：:\s]*([\d.]+)(?:×10[¹²^]*/L)?',
            r'RBC[：:\s]+([\d.]+)',
            r'红细胞[：:\s]*([\d.]+)',
        ],
        '血红蛋白': [
            r'(?:血红蛋白|HGB)[（(](?:HGB)[）)][：:\s]*([\d.]+)(?:g/L)?',
            r'HGB[：:\s]+([\d.]+)',
            r'血红蛋白[：:\s]*([\d.]+)',
        ],
        '血小板': [
            r'(?:血小板|PLT)[（(](?:PLT)[）)][：:\s]*([\d.]+)(?:×10[⁹^]*/L)?',
            r'PLT[：:\s]+([\d.]+)',
            r'血小板[：:\s]*([\d.]+)',
        ],
        '中性粒细胞': [
            r'(?:中性粒细胞|NEUT)[（(](?:NEUT)[）)][：:\s]*([\d.]+)%?',
            r'NEUT[：:\s]+([\d.]+)',
            r'中性粒细胞[：:\s]*([\d.]+)',
        ],
        '淋巴细胞': [
            r'(?:淋巴细胞|LYMPH)[（(](?:LYMPH)[）)][：:\s]*([\d.]+)%?',
            r'LYMPH[：:\s]+([\d.]+)',
            r'淋巴细胞[：:\s]*([\d.]+)',
        ],
        '血糖': [
            r'血糖[：:\s]*([\d.]+)(?:mmol/L)?',
            r'GLU[：:\s]*([\d.]+)',
        ],
        '糖化血红蛋白': [
            r'(?:糖化血红蛋白|HbA1c)[（(](?:HbA1c)[）)][：:\s]*([\d.]+)%?',
            r'HbA1c[：:\s]*([\d.]+)',
            r'糖化血红蛋白[：:\s]*([\d.]+)',
        ],
        '尿素氮': [
            r'尿素氮[：:\s]*([\d.]+)(?:mmol/L)?',
            r'BUN[：:\s]*([\d.]+)',
        ],
        '肌酐': [
            r'肌酐[：:\s]*([\d.]+)(?:μmol/L)?',
            r'Cr[：:\s]*([\d.]+)',
        ],
        '尿酸': [
            r'尿酸[：:\s]*([\d.]+)(?:μmol/L)?',
            r'UA[：:\s]*([\d.]+)',
        ],
        '谷丙转氨酶': [
            r'谷丙转氨酶[：:\s]*([\d.]+)(?:U/L)?',
            r'ALT[：:\s]*([\d.]+)',
        ],
        '谷草转氨酶': [
            r'谷草转氨酶[：:\s]*([\d.]+)(?:U/L)?',
            r'AST[：:\s]*([\d.]+)',
        ],
        '总胆红素': [
            r'总胆红素[：:\s]*([\d.]+)(?:μmol/L)?',
            r'TBIL[：:\s]*([\d.]+)',
        ],
        '直接胆红素': [
            r'直接胆红素[：:\s]*([\d.]+)(?:μmol/L)?',
            r'DBIL[：:\s]*([\d.]+)',
        ],
        '白蛋白': [
            r'白蛋白[：:\s]*([\d.]+)(?:g/L)?',
            r'ALB[：:\s]*([\d.]+)',
        ],
        '总蛋白': [
            r'总蛋白[：:\s]*([\d.]+)(?:g/L)?',
            r'TP[：:\s]*([\d.]+)',
        ],
        '甘油三酯': [
            r'甘油三酯[：:\s]*([\d.]+)(?:mmol/L)?',
            r'TG[：:\s]*([\d.]+)',
        ],
        '总胆固醇': [
            r'总胆固醇[：:\s]*([\d.]+)(?:mmol/L)?',
            r'TC[：:\s]*([\d.]+)',
        ],
        '高密度脂蛋白': [
            r'高密度脂蛋白[：:\s]*([\d.]+)(?:mmol/L)?',
            r'HDL[：:\s]*([\d.]+)',
        ],
        '低密度脂蛋白': [
            r'低密度脂蛋白[：:\s]*([\d.]+)(?:mmol/L)?',
            r'LDL[：:\s]*([\d.]+)',
        ],
        'C反应蛋白': [
            r'C反应蛋白[：:\s]*([\d.]+)(?:mg/L)?',
            r'CRP[：:\s]*([\d.]+)',
        ],
    }

    for test_name, patterns in lab_patterns.items():
        for pattern in patterns:
            matches = re.findall(pattern, lab_text, re.IGNORECASE)
            for match in matches:
                value_str = match if isinstance(match, str) else match[0] if isinstance(match, tuple) else str(match)
                try:
                    # 尝试提取数值
                    value_match = re.match(r'([\d.]+)', value_str)
                    if value_match:
                        value = float(value_match.group(1))
                    else:
                        value = float(value_str)

                    # 判断是否异常（简单规则）
                    is_abnormal = False
                    if test_name in ['白细胞', '血红蛋白', '血小板']:
                        if value < 3.5 or value > 12.0:
                            is_abnormal = True
                    elif test_name in ['血糖']:
                        if value > 7.0 or value < 3.9:
                            is_abnormal = True

                    lab_result = LabResult(
                        test_name=test_name,
                        value=value,
                        unit=None,
                        is_abnormal=is_abnormal
                    )
                    lab_results.append(lab_result)
                except (ValueError, TypeError):
                    continue

    # 去重
    seen = set()
    unique_results = []
    for lr in lab_results:
        key = lr.test_name
        if key not in seen:
            seen.add(key)
            unique_results.append(lr)

    return unique_results


def extract_section(text: str, section_name: str) -> str:
    """
    通用的章节提取函数

    Args:
        text: 病历文本
        section_name: 章节名称

    Returns:
        str: 章节内容
    """
    patterns = [
        rf'{section_name}[：:]\s*(.+?)(?=\n\n|\n[A-Z]|${section_name}|$)'
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()

    return ""
