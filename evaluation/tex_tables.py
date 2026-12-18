"""Read the numeric content of LaTeX tables: {table label: {row label: [cells]}} (helper for check_numbers.py)."""
import re


def parse(tex):
    tables, inside, label = {}, False, None
    for line in tex.splitlines():
        if re.search(r'\\begin\{table', line):
            inside, label = True, None
            continue
        if re.search(r'\\end\{table\*?\}', line):
            inside = False
            continue
        if not inside:
            continue
        m = re.search(r'\\label\{([^}]+)\}', line)
        if m and label is None:
            label = m.group(1); tables[label] = {}
            continue
        if label and '&' in line and line.rstrip().endswith('\\\\') and not re.search(r'\\(toprule|midrule|cmidrule)', line):
            cells = [c.strip() for c in line.rstrip()[:-2].split('&')]
            if any(re.fullmatch(r'[\d,./]+|--|-', c) for c in cells[1:]):
                tables[label][cells[0]] = cells[1:]
    return {k: v for k, v in tables.items() if v}
