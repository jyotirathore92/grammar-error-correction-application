"""Lists every test sentence with our app's answer. Run with: python -m evaluation.sentences

The brief asks for results on at least 30 sentences; the score tables only show totals.
Two copies: Markdown is readable on GitHub, HTML opens in any browser from the zip.
"""
from html import escape

import pandas as pd

from evaluation.check_test_set import SEPARATOR, TEST_SET
from evaluation.evaluate import is_exact
from evaluation.run_modes import PREDICTIONS, RESULTS
from evaluation.tables import make_table

SENTENCES_MD = RESULTS / "sentences.md"
SENTENCES_HTML = RESULTS / "sentences.html"
TITLE = "Our app on the 60 test sentences"
HEADER = ["No.", "Input", "Accepted answers", "Our app", "Types found", "Result"]
STYLE = """body { font: 15px/1.5 system-ui, sans-serif; max-width: 1100px; margin: 2rem auto; padding: 0 1rem; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 1px solid #bbb; padding: .4rem .6rem; text-align: left; vertical-align: top; }
th { background: #eef2ff; position: sticky; top: 0; }
.fail { color: #b91c1c; font-weight: bold; }"""


def judge(row):
    """Say Pass or Fail, and for a correct sentence that it was left alone."""
    if not is_exact(row):
        return "Fail"
    return "Pass (left unchanged)" if row.is_correct else "Pass"


def make_rows(answers):
    """One row per sentence, with the accepted answers as a list; formatting comes later."""
    return [[row.id, row.source, row.references.split(SEPARATOR), row.output,
             row.output_categories or "-", judge(row)]
            for row in answers.itertuples()]


def to_markdown(rows, summary):
    """"|" would break a Markdown table, so the accepted answers go on separate lines."""
    cells = [[number, source, " <br>or ".join(answers), output, types,
              "**Fail**" if result == "Fail" else result]
             for number, source, answers, output, types, result in rows]
    return "\n".join([f"# {TITLE}", "", summary, "", *make_table(HEADER, cells)])


def to_html(rows, summary):
    """Every text is escaped, so a sentence can never be read as HTML."""
    def row_html(number, source, answers, output, types, result):
        result_cell = f'<td class="fail">{result}</td>' if result == "Fail" else f"<td>{result}</td>"
        accepted = "<br>or ".join(escape(answer) for answer in answers)
        return (f"<tr><td>{number}</td><td>{escape(source)}</td><td>{accepted}</td>"
                f"<td>{escape(output)}</td><td>{escape(types)}</td>{result_cell}</tr>")
    head = "".join(f"<th>{name}</th>" for name in HEADER)
    body = "\n".join(row_html(*row) for row in rows)
    return (f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="UTF-8">\n'
            f"<title>{TITLE}</title>\n<style>\n{STYLE}\n</style>\n</head>\n<body>\n"
            f"<h1>{TITLE}</h1>\n<p>{summary}</p>\n<table>\n<tr>{head}</tr>\n{body}\n"
            "</table>\n</body>\n</html>\n")


def main():
    predictions = pd.read_csv(PREDICTIONS, keep_default_na=False)
    test = pd.read_csv(TEST_SET, keep_default_na=False)
    answers = predictions[(predictions["set"] == "test") & (predictions["mode"] == "hybrid")]
    answers = answers.merge(test, on="id", validate="one_to_one")
    rows = make_rows(answers)
    passed = sum(row[5] != "Fail" for row in rows)
    summary = f"{passed} of {len(rows)} sentences are exactly right."
    SENTENCES_MD.write_text(to_markdown(rows, summary), encoding="utf-8")
    SENTENCES_HTML.write_text(to_html(rows, summary), encoding="utf-8")
    print(f"Wrote {SENTENCES_MD.name} and {SENTENCES_HTML.name}: {summary}")


if __name__ == "__main__":
    main()
