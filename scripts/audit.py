"""Read-only technical marker comparison for Chinese engineering manuscripts."""
import argparse
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
MARK = re.compile(
    r"[\[［]\s*\d+(?:[\s,，、–—~-]+\d+)*\s*[\]］]|"
    r"(?:图|表|式)\s*[（(]?\d+(?:[.－–-]\d+)*[）)]?|"
    r"(?:≤|≥|<|>|=|≈)?[+±−-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?"
    r"(?:\s*(?:N[·⋅ ]m|m/s²|km/h|[A-Za-zμΩ°℃%％]+[²³]?))?|"
    r"[α-ωΑ-Ω]+|[A-Za-z]+(?:_\w+)?"
)
STYLE = re.compile(r"具有重要意义|显著提升|众所周知|不言而喻|奠定了坚实基础|安全可靠|充分证明")


def read(path):
    if path.suffix.lower() in (".txt", ".md"):
        return path.read_text(encoding="utf-8-sig").splitlines(), None
    if path.suffix.lower() != ".docx":
        raise ValueError("仅支持 txt、md、docx")
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    lines = []
    for p in root.iter(W+"p"):
        lines.append("".join((n.text or "") if n.tag == W+"t" else
                             " " + (n.text or "") + " "
                             for n in p.iter() if n.tag in (W+"t", M+"t")))
    objects = {}
    for name, tag in [("表格", W+"tbl"), ("绘图", W+"drawing"), ("域", W+"instrText"),
                      ("公式", M+"oMath"), ("书签", W+"bookmarkStart")]:
        objects[name] = [ET.tostring(n, encoding="unicode") for n in root.iter(tag)]
    return lines, objects


def scan(lines):
    issues = []
    previous = ""
    for i, line in enumerate(lines, 1):
        reasons = STYLE.findall(line)
        if len(re.findall(r"(?:研究|分析|提出|验证|探讨|阐明)了", line)) >= 3:
            reasons.append("连续动宾")
        if re.search(r"的[^，。；]{1,14}的[^，。；]{1,14}的", line):
            reasons.append("多层定语")
        for sent in re.split(r"[。！？\n]", line):
            start = sent.strip()[:6]
            if len(start) == 6 and start == previous:
                reasons.append("相邻句起句相同")
            if start:
                previous = start
        if reasons:
            issues.append({"段": i, "提示": reasons})
    return issues


def markers(lines):
    return [re.sub(r"\s+", "", m) for line in lines for m in MARK.findall(line)]


def audit(src, dst=None):
    lines, obj = read(src)
    result = {"原稿提示": scan(lines), "范围": "正文段落及表格，提示需人工复核"}
    if dst:
        new, other = read(dst)
        a, b = markers(lines), markers(new)
        result.update({"修订稿提示": scan(new), "减少": Counter(a)-Counter(b),
                       "增加": Counter(b)-Counter(a), "标记序列变化": a != b})
        result["Word对象XML变化"] = (
            {k: [len(obj[k]), len(other[k])] for k in obj if obj[k] != other[k]}
            if obj is not None and other is not None else "未比较")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("revision", type=Path, nargs="?")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(audit(args.source, args.revision), ensure_ascii=False, indent=2))

