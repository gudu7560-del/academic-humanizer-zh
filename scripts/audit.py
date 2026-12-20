"""Local, read-only checks for Chinese engineering manuscripts (Python 3.9+)."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
NUMBER = r"(?:(?:≤|≥|<=|>=|<|>|=|≈)\s*)?[+±−-]?(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][+-]?\d+)?"
UNIT = (r"(?:[kM]?N\s*[·⋅ ]\s*m(?:m)?|[kM]?N/mm²|m/s²|km/h|r/min|"
        r"[A-Za-zμΩ°℃%％]+(?:[²³])?(?:/[A-Za-zμΩ°℃]+[²³]?)?)")
MARK = re.compile(
    r"(?P<ref>[\[［]\s*\d+(?:[\s,，、–—~-]+\d+)*\s*[\]］]|"
    r"(?:图|表|式)\s*[（(]?\d+(?:[.－–-]\d+)*[）)]?)|"
    rf"(?P<quantity>{NUMBER}(?:\s*{UNIT})?)|"
    r"(?P<symbol>[α-ωΑ-Ω]+|[A-Za-z]+(?:_\w+)?)"
)
STYLE = re.compile(
    r"具有重要意义|显著提升|众所周知|不言而喻|奠定了坚实基础|安全可靠|充分证明|"
    r"值得注意的是|提供了?(?:有力|坚实|重要)(?:支撑|保障|依据)|"
    r"以下是(?:修改|润色|改写)后的|希望对你有帮助|综上所述|毫无疑问|"
    r"国内外专家一致认为|具有广阔的应用前景"
)
OUTLINE = re.compile(r"(?:首先|其次|最后|综上所述|由此可见|通过.{0,12}?(?:可知|可以看出)|"
                     r"具有重要意义|提供.{0,4}支撑)")
SENTENCE = re.compile(r"[^。！？；;!?]+")
CLAUSE = re.compile(r"[，,、]")
# Hints for human review. A label is not an inference about the manuscript.
LABELS = {
    "对象": {
        "前轴": "前轴|前桥", "后轴": "后轴|后桥", "前轮": "前轮", "后轮": "后轮",
        "左前轮": "左前轮", "右前轮": "右前轮", "左后轮": "左后轮", "右后轮": "右后轮",
        "左轮": "左轮", "右轮": "右轮", "单轮": "单轮", "整轴": "整轴",
        "单侧": "单侧", "双侧": "双侧", "单件": "单件", "总成": "总成",
        "主动轮": "主动轮", "从动轮": "从动轮", "制动盘": "制动盘", "制动钳": "制动钳",
        "导向销": "导向销", "支架": "支架", "轴承": "轴承", "轴管": "轴管",
        "输入轴": "输入轴", "输出轴": "输出轴", "传动轴": "传动轴",
        "方案一": "方案一|方案A|方案甲", "方案二": "方案二|方案B|方案乙",
    },
    "指标": {
        "载荷": "载荷|负载", "应力": "应力", "应变": "应变", "扭矩": "扭矩|转矩",
        "位移": "位移", "挠度": "挠度", "温升": "温升", "温度": "温度",
        "转速": "转速", "压力": "压力", "直径": "直径", "厚度": "厚度",
        "摩擦系数": "摩擦系数", "制动力": "制动力", "制动距离": "制动距离",
    },
    "工况": {
        "非均载": "非均载|不均载|偏载|不均匀载荷|非均布|不均匀分配",
        "均载": "均载|均匀载荷|均匀分配|平均分配|均布|等载|均分",
        "满载": "满载", "空载": "空载", "额定": "额定", "低速": "低速",
        "高速": "高速", "恒定": "恒定|保持不变", "稳态": "稳态", "瞬态": "瞬态",
        "单次制动": "单次制动", "连续制动": "连续制动", "紧急制动": "紧急制动",
    },
    "证据": {
        "仿真": "有限元(?:计算|分析|仿真)?|仿真|数值模拟|数值计算",
        "台架": "台架(?:试验|实验|测试|实测)?", "实车": "实车(?:试验|测试|测量|实测)?",
        "实测": "试验|实验|实测|测得|测量|测试",
        "静力计算": "静力(?:学)?(?:计算|分析|校核)", "计算": "解析|估算|计算|推导|理论值",
        "设计目标": "设计目标|设计要求|目标值", "假定": "假定值|经验取值|预设值",
    },
    "限定": {
        "最大": "最大|峰值", "最小": "最小", "平均": "平均值|平均(?!分配)|均值",
        "上限": "至多|不大于|不超过|小于等于", "下限": "至少|不小于|不低于|大于等于",
        "小于": "低于|小于", "大于": "高于|超过|大于", "近似": "大约|约为|近似|约(?=\\s*\\d)",
        "可能": "可能|预计|或许", "仅": "仅限|仅在|仅适用", "未": "未能|尚未|未发现|未达到|未经|未验证|不满足",
    },
}
# Prefer full expressions to overlapping shorter terms such as 非均载 / 均载.
LEXICON = {}
for family, entries in LABELS.items():
    alternatives = sorted(entries.items(), key=lambda item: -len(item[0]))
    names = [item[0] for item in alternatives]
    regex = re.compile("|".join(f"(?P<p{i}>{expr})" for i, (_, expr) in enumerate(alternatives)))
    LEXICON[family] = (names, regex)


def read(path):
    if path.suffix.lower() in (".txt", ".md"):
        return path.read_text(encoding="utf-8-sig").splitlines(), None
    if path.suffix.lower() != ".docx":
        raise ValueError("仅支持 txt、md、docx")
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    lines = []
    for p in root.iter(W + "p"):
        lines.append("".join((n.text or "") if n.tag == W + "t" else
                             " " + (n.text or "") + " "
                             for n in p.iter() if n.tag in (W + "t", M + "t")))
    objects = {}
    for name, tag in [("表格", W+"tbl"), ("绘图", W+"drawing"), ("域", W+"instrText"),
                      ("公式", M+"oMath"), ("书签", W+"bookmarkStart")]:
        objects[name] = [ET.tostring(n, encoding="unicode") for n in root.iter(tag)]
    return lines, objects


def parallel(sentence):
    """Resolve explicit Chinese lists only when labels and values are aligned."""
    if "分别" not in sentence:
        return {}, False
    head, _, tail = sentence.partition("分别")
    values = [m.start() + len(head) + 2 for m in MARK.finditer(tail) if m.lastgroup == "quantity"]
    if not values:
        return {}, False
    pairs = {pos: {} for pos in values}
    ambiguous = "分别" in tail
    aligned = False
    for key in ("对象", "指标", "工况", "限定"):
        names, regex = LEXICON[key]
        labels = [names[int(m.lastgroup[1:])] for m in regex.finditer(head)]
        if not labels:
            continue
        if len(labels) == len(values) and len(values) > 1:
            aligned = True
            for pos, label in zip(values, labels):
                pairs[pos][key] = label
        elif len(labels) == 1:
            for pos in values:
                pairs[pos][key] = labels[0]
        else:
            ambiguous = True
    return pairs, ambiguous or not aligned


def scan(lines):
    issues = []
    previous = ""
    outline = None
    for i, line in enumerate(lines, 1):
        reasons = STYLE.findall(line)
        if len(re.findall(r"(?:研究|分析|提出|验证|探讨|阐明)了", line)) >= 3:
            reasons.append("连续动宾")
        if re.search(r"的[^，。；]{1,14}的[^，。；]{1,14}的", line):
            reasons.append("多层定语")
        if re.search(r"不仅[^。！？]{1,60}(?:而且|还|更)", line):
            reasons.append("递进关系需核对")
        if re.search(r"\w{2,5}性、\w{2,5}性(?:、|和|与|及)\w{2,5}性", line):
            reasons.append("三项评价是否各有依据")
        if "分别" in line and any(parallel(s)[1] for s in SENTENCE.findall(line)):
            reasons.append("并列项与数值未能明确配对，请人工核查")
        for sent in re.split(r"[。！？\n]", line):
            start = sent.strip()[:6]
            if len(start) == 6 and start == previous:
                reasons.append("相邻句起句相同")
            if start:
                previous = start
        moves = tuple("分析" if x.startswith("通过") else x[:2] for x in OUTLINE.findall(line))
        if len(moves) >= 2 and moves == outline:
            reasons.append("相邻段落展开方式相似")
        if line.strip():
            outline = moves
        if reasons:
            issues.append({"段": i, "提示": list(dict.fromkeys(reasons))})
    return issues


def normalize(token):
    return re.sub(r"\s+", "", token)


def markers(lines):
    return [normalize(m.group()) for line in lines for m in MARK.finditer(line)]


def context(sentence, number):
    """Prefer the local clause. Inherit only explicit conditions and evidence."""
    left, right = number.span()
    prefix = sentence[:left]
    preceding = CLAUSE.split(prefix)
    following = CLAUSE.split(sentence[right:], maxsplit=1)[0]
    local = preceding[-1] + number.group() + following
    inherited = "，".join(preceding[:-1])
    result = {}
    for family, (names, regex) in LEXICON.items():
        matches = list(regex.finditer(local))
        if not matches and family in ("工况", "证据"):
            matches = list(regex.finditer(inherited))
            if matches:
                matches = matches[-1:]
        if family in ("对象", "指标") and matches:
            before = [m for m in matches if m.end() <= len(preceding[-1])]
            matches = before[-1:] or matches[:1]
        values = {names[int(m.lastgroup[1:])] for m in matches}
        if family == "证据" and values.intersection({"台架", "实车"}):
            values.discard("实测")
        if values:
            result[family] = "、".join(sorted(values))
    return result


def indexed(lines):
    result = defaultdict(list)
    for i, line in enumerate(lines, 1):
        for sentence in SENTENCE.findall(line):
            pairs, ambiguous = parallel(sentence)
            for m in MARK.finditer(sentence):
                if m.lastgroup == "quantity":
                    if ambiguous and m.start() in pairs:
                        continue
                    labels = context(sentence, m)
                    labels.update(pairs.get(m.start(), {}))
                    result[normalize(m.group())].append((i, labels))
    return result


def unmatched(rows, other):
    """Cancel unchanged associations even if paragraphs have moved."""
    counts = Counter(frozenset(info.items()) for _, info in other)
    for row in rows:
        key = frozenset(row[1].items())
        if counts[key]:
            counts[key] -= 1
        else:
            yield row


def compare_contexts(old, new):
    left, right = indexed(old), indexed(new)
    findings = []
    for value, rows in left.items():
        if value not in right:
            continue
        a = list(unmatched(rows, right[value]))
        b = list(unmatched(right[value], rows))
        for (i, before), (j, after) in zip(a, b):
            changed = {k: [before.get(k), after.get(k)] for k in LABELS
                       if before.get(k) != after.get(k)}
            if changed:
                findings.append({"数值": value, "原稿段": i, "修订稿段": j, "变化": changed,
                                 "同值多处": len(rows) > 1 or len(right[value]) > 1})
    return findings


def audit(src, dst=None):
    lines, obj = read(src)
    result = {"原稿提示": scan(lines), "范围": "正文段落及表格，提示需人工复核"}
    if dst:
        new, other = read(dst)
        a, b = markers(lines), markers(new)
        result.update({"修订稿提示": scan(new), "减少": Counter(a)-Counter(b),
                       "增加": Counter(b)-Counter(a), "标记序列变化": a != b,
                       "需复核": compare_contexts(lines, new)})
        result["Word对象XML变化"] = (
            {k: [len(obj[k]), len(other[k])] for k in obj if obj[k] != other[k]}
            if obj is not None and other is not None else "未比较")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("revision", type=Path, nargs="?")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        result = audit(args.source, args.revision)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, ET.ParseError, RuntimeError) as exc:
        parser.error(f"无法读取稿件，请检查格式、编码或文件是否损坏。{exc}")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
