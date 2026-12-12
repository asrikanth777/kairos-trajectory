"""Convert report_section.md to an Overleaf-ready LaTeX file plus a Trajectory/ figure folder (build/overleaf/).

    python scripts/report_to_tex.py

Output (drop both into an Overleaf project, side by side):
    build/overleaf/report_section.tex   standalone document (pdfLaTeX); the body between the BEGIN/END markers can be
                                        pasted into an existing report instead
    build/overleaf/Trajectory/*.png     every figure the report uses, referenced as Trajectory/<name>.png

The prompt blockquotes and HTML comments are template guidance and are dropped. "**Table: X**" paragraphs become table
captions; the "**Figure: X**" paragraph after an image becomes that figure's caption. Unicode symbols are mapped to
LaTeX so the file compiles with Overleaf's default pdfLaTeX. Needs pandoc on PATH.
"""
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "report_section.md"
OUT = ROOT / "build" / "overleaf"
FIG = OUT / "Trajectory"

UNICODE = {
    "ΔV": r"$\Delta V$", "Δv": r"$\Delta v$", "Δ": r"$\Delta$", "σ": r"$\sigma$", "α": r"$\alpha$",
    "β": r"$\beta$", "φ": r"$\phi$", "ρ": r"$\rho$", "μ": r"$\mu$", "°": r"\textdegree{}", "²": r"\textsuperscript{2}",
    "≥": r"$\geq$", "≤": r"$\leq$", "−": r"$-$", "×": r"$\times$", "·": r"$\cdot$", "½": r"$\frac{1}{2}$",
    "₀": r"$_0$", "₁": r"$_1$", "³": r"\textsuperscript{3}", "₂": r"$_2$", "⁻⁸": r"$^{-8}$", "⁻⁴": r"$^{-4}$", "⁻⁵": r"$^{-5}$", "→": r"$\rightarrow$", "≈": r"$\approx$", "±": r"$\pm$",
}

PREAMBLE = r"""\documentclass[11pt]{article}
\usepackage[margin=1in]{geometry}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage{textcomp}
\usepackage{amsmath}
\usepackage{graphicx}
\usepackage{longtable,booktabs,array,calc}
\usepackage{caption}
\usepackage[hidelinks]{hyperref}
\captionsetup{font=small,labelfont=bf}
\setlength{\LTcapwidth}{\textwidth}
\providecommand{\tightlist}{\setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}}
\begin{document}
"""


LABELS = []


def slug(text, n=3):
    """'Launch azimuth from KSC LC-48' -> 'launch-azimuth-from-ksc' (first n words, lowercase, alphanumerics only)."""
    stop = {"and", "the", "of", "from", "by", "to", "on", "m", "s", "ksc", "lc"}
    words = [w for w in re.findall(r"[a-z0-9]+", re.sub(r"\(.*?\)", "", text.lower().replace("δv", "dv")))
             if w not in stop and not w.isdigit()]
    return "-".join(words[:n])


def preprocess(md):
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)                         # comments
    md = re.sub(r"(?m)^>.*\n?", "", md)                                     # prompt blockquotes
    # "**Table: X**" before a table -> pandoc caption after the table
    def table(m):
        lab = "tbl:traj-" + slug(m.group(1))
        LABELS.append(lab)
        return f"{m.group(2).rstrip()}\n\nTable: {m.group(1).strip()} {{#{lab}}}\n"
    md = re.sub(r"\*\*Table: ([^\n]*?)\*\*[ \t]*\n\s*\n((?:\|[^\n]*\n)+)", table, md)
    # image followed by "**Figure: X.** rest" -> figure with that caption; image path -> Trajectory/<name>
    def figure(m):
        path, title, rest = m.group(1), m.group(2).strip().rstrip("."), " ".join(m.group(3).split())
        cap = f"**{title}.** {rest}".strip()
        lab = "fig:traj-" + slug(title)
        LABELS.append(lab)
        return f"![{cap}](Trajectory/{Path(path).name}){{#{lab} width=100%}}\n"
    md = re.sub(r"!\[[^\]]*\]\(([^)]+)\)\s*\n\s*\n\*\*Figure: (.*?)\*\*(.*?)(?=\n\s*\n)", figure, md, flags=re.S)
    # pandoc needs a blank line before a list that follows a paragraph line
    out, prev = [], ""
    for line in md.split("\n"):
        is_item = re.match(r"(\d+\.|-) ", line) is not None
        if is_item and prev.strip() and not re.match(r"\s*(\d+\.|-) ", prev) and not prev.startswith(" "):
            out.append("")
        out.append(line)
        prev = line
    md = "\n".join(out)
    # pipe-table column widths: separator dashes proportional to each column's longest cell (pandoc uses them as
    # relative widths when a table is wider than --columns)
    def widths(m):
        rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in m.group(0).strip("\n").split("\n")]
        body = [r for r in rows if not set("".join(r)) <= set("-: ")]
        n = len(rows[0])
        w = [min(max(6, max(len(r[k]) if k < len(r) else 0 for r in body)), 45) for k in range(n)]
        sep = "|" + "|".join("-" * x for x in w) + "|"
        lines = m.group(0).strip("\n").split("\n")
        return "\n".join([lines[0], sep] + lines[2:]) + "\n"
    md = re.sub(r"(?m)(?:^\|[^\n]*\n){3,}", widths, md)
    return md


def main():
    md = SRC.read_text(encoding="utf-8")
    figs = re.findall(r"!\[[^\]]*\]\(([^)]+\.png)\)", md)
    FIG.mkdir(parents=True, exist_ok=True)
    for f in figs:
        shutil.copy2(ROOT / f, FIG / Path(f).name)
    body = subprocess.run(["pandoc", "-f", "markdown-auto_identifiers", "-t", "latex", "--columns=72"], input=preprocess(md),
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout
    for k, v in UNICODE.items():
        body = body.replace(k, v)
    body = re.sub(r"(\\section\{[^}]*\})", r"\1\\label{sec:trajectory}", body, count=1)   # other sections cite it
    body = body.replace(r"\pandocbounded{", "{")                            # pandoc 3 macro, not in plain LaTeX
    body = re.sub(r"(?<![A-Za-z\\])([A-Za-z])\\_([A-Za-z]+)", r"$\1_{\\mathrm{\2}}$", body)   # C\_D -> $C_{\mathrm{D}}$
    left = sorted({c for c in body if ord(c) > 127})
    if left:
        print("WARNING: unmapped non-ASCII characters:", ascii("".join(left)))
    tex = (PREAMBLE + "% ===== BEGIN report body (paste this part into an existing report) =====\n" + body
           + "% ===== END report body =====\n\\end{document}\n")
    (OUT / "report_section.tex").write_text(tex, encoding="utf-8")
    print(f"wrote {OUT / 'report_section.tex'} and {len(figs)} figures in {FIG}")
    print("labels: sec:trajectory, " + ", ".join(LABELS))


if __name__ == "__main__":
    main()
