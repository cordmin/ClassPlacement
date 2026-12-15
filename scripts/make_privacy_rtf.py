"""설치 화면에서 행·열이 보이도록 공용 방침을 RTF로 변환한다."""

from pathlib import Path
from xml.etree import ElementTree as ET


def escape(value):
    value = value.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")
    data = value.encode("utf-16-le")
    return "".join(
        chr(unit) if 32 <= unit < 127 else f"\\u{unit if unit < 32768 else unit - 65536}?"
        for unit in (int.from_bytes(data[i:i + 2], "little") for i in range(0, len(data), 2))
    )


def text(node):
    return " ".join("".join(node.itertext()).split())


def table(node):
    widths_by_count = {3: [1350, 2350, 2000], 4: [1000, 1450, 1650, 1600], 5: [1250, 1450, 1000, 1000, 1000]}
    for row in node.findall(".//tr"):
        widths = widths_by_count[len(row)]
        yield r"\trowd\trgaph80\trleft0"
        right = 0
        for width in widths:
            right += width
            yield r"\clbrdrt\brdrs\clbrdrl\brdrs\clbrdrb\brdrs\clbrdrr\brdrs"
            yield f"\\cellx{right}"
        for cell in row:
            value = escape(text(cell))
            if cell.tag == "th":
                value = r"\qc\b " + value + r"\b0 "
            yield r"\pard\intbl\sa40 " + value + r"\cell "
        yield r"\row" + "\n"
    yield r"\pard\par" + "\n"


def document(root):
    yield r"{\rtf1\ansi\ansicpg1252\deff0\uc1{\fonttbl{\f0 Malgun Gothic;}}\f0\fs19" + "\n"
    for block in root:
        if block.tag == "div":
            yield from table(block)
        elif block.tag in ("ul", "ol"):
            first = int(block.get("start", "1"))
            for n, item in enumerate(block, first):
                marker = "• " if block.tag == "ul" else f"{n}. "
                yield r"\pard\li200\sa70 " + escape(marker + text(item)) + r"\par" + "\n"
        elif block.tag.startswith("h"):
            yield r"\pard\sb140\sa90\b " + escape(text(block)) + r"\b0\par" + "\n"
        else:
            paragraph = text(block)
            for link in block.iter("a"):
                address = link.get("href", "")
                if address.startswith("https://") and address not in paragraph:
                    paragraph += " (" + address + ")"
            yield r"\pard\sa90 " + escape(paragraph) + r"\par" + "\n"
    yield "}\n"


if __name__ == "__main__":
    repo = Path(__file__).resolve().parent.parent
    policy = (repo / "src" / "static" / "privacy.md").read_text(encoding="utf-8")
    source = ET.fromstring(f"<article>{policy}</article>")
    output = repo / ".build" / "privacy.rtf"
    output.parent.mkdir(exist_ok=True)
    output.write_text("".join(document(source)), encoding="ascii")
