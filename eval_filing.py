"""Test set for ask_filing.py: 17 questions answerable from the filing, 3 that are not.
Each answerable question has acceptable answer strings and an evidence string that I checked against the filing text."""
import csv

import ask_filing as a

# (question, acceptable answer strings (any one), evidence strings (any one))
ANSWERABLE = [
    ("How many full-time equivalent employees did Northern Trust have at December 31, 2025?",
     ["23,800"], ["23,800 full-time equivalent employees"]),
    ("What were Northern Trust's consolidated total assets at December 31, 2025?",
     ["177.1 billion", "177,132.7", "177.1"], ["consolidated total assets of $177.1 billion", "Total Assets | 177,132.7"]),
    ("What was Northern Trust's net income in 2025?",
     ["1,736.9", "1.7 billion", "1.74 billion"], ["Net Income | 1,736.9 | 2,031.1 | 1,107.3"]),
    ("What was Northern Trust's net income in 2024?",
     ["2,031.1", "2.0 billion", "2.03 billion"], ["Net Income | 1,736.9 | 2,031.1 | 1,107.3"]),
    ("What was total revenue in 2025?",
     ["8,086.4", "8.1 billion", "8.09 billion"], ["Total Revenue | 8,086.4 | 8,290.4"]),
    ("How much did trust, investment and other servicing fees total in 2025?",
     ["5,017.8", "5.0 billion", "5.02 billion"], ["Trust, Investment and Other Servicing Fees | 5,017.8"]),
    ("What was net interest income in 2025?",
     ["2,411.0", "2.4 billion", "2.41 billion"], ["Net Interest Income | 2,411.0 | 2,177.1"]),
    ("What was diluted earnings per common share in 2025?",
     ["8.74"], ["Diluted | 8.74 | 9.77"]),
    ("How much were cash dividends declared per common share in 2025?",
     ["3.10"], ["Cash Dividends Declared Per Common Share | 3.10 | 3.00"]),
    ("How many stockholders of record were there as of January 31, 2026?",
     ["1,356"], ["1,356 stockholders of record"]),
    ("Where are the executive offices of the Corporation located?",
     ["50 South La Salle"], ["50 South La Salle Street"]),
    ("Which firm audited the Corporation's financial statements for 2025?",
     ["KPMG"], ["KPMG LLP, the independent registered public accounting firm"]),
    ("How large is the share repurchase program the Board authorized in July 2025?",
     ["2.5 billion"], ["up to $2.5 billion"]),
    ("What were Asset Servicing assets under custody/administration at December 31, 2025?",
     ["17.4 trillion"], ["were $17.4 trillion, $13.6 trillion, and $1.3 trillion"]),
    ("What stock exchange is Northern Trust's common stock listed on, and under what symbol?",
     ["NTRS"], ["NASDAQ Stock Market LLC under the symbol"]),
    ("Since what year has Michael O'Grady served as Chief Executive Officer?",
     ["2018"], ["as Chief Executive Officer since 2018"]),
    ("What are the stress capital buffer and the effective Common Equity Tier 1 minimum requirement?",
     ["2.5%"], ["constant at 2.5% and 7.0%"]),
]
UNANSWERABLE = [
    "What was Northern Trust's net income in 2019?",
    "What was Northern Trust's closing stock price on March 1, 2026?",
    "What was Michael O'Grady's total compensation in 2025?",
]


def has(text, options):
    t = a.norm(text).replace("$", "")
    return any(a.norm(o).replace("$", "") in t for o in options)


def main():
    index = a.Index()
    rows = []
    for q, answers, evidence in ANSWERABLE:
        r = a.ask(q, index)
        retrieved = any(has(c["text"], evidence) for c in index.chunks if c["id"] in r["retrieved"])
        cited_text = " ".join(c["text"] for c in index.chunks if c["id"] in {x["chunk_id"] for x in r["citations"]})
        correct = r["found"] and has(r["answer"], answers)
        grounded = r["all_verified"] and has(cited_text, evidence)
        rows.append({"type": "answerable", "question": q, "answer": r["answer"], "correct": correct,
                     "grounded": grounded, "retrieval_hit": retrieved,
                     "bad_quotes": sum(not c["verified"] for c in r["citations"])})
        print(("PASS " if correct and grounded else "FAIL ") + q +
              f"  [correct={correct} grounded={grounded} retrieved={retrieved}]")
    for q in UNANSWERABLE:
        r = a.ask(q, index)
        correct = not r["found"]
        rows.append({"type": "unanswerable", "question": q, "answer": r["answer"], "correct": correct,
                     "grounded": "", "retrieval_hit": "", "bad_quotes": sum(not c["verified"] for c in r["citations"])})
        print(("PASS " if correct else "FAIL ") + q + "  (should decline)")
    ans = [r for r in rows if r["type"] == "answerable"]
    una = [r for r in rows if r["type"] == "unanswerable"]
    n = len(ans)
    print(f"\nAnswerable questions: {n}")
    print(f"  Retrieval found the evidence: {sum(r['retrieval_hit'] for r in ans)}/{n}")
    print(f"  Answer correct:               {sum(r['correct'] for r in ans)}/{n}")
    print(f"  Citations verified + grounded:{sum(r['grounded'] for r in ans):>3}/{n}")
    print(f"Unanswerable questions correctly declined: {sum(r['correct'] for r in una)}/{len(una)}")
    print(f"Quotes that were NOT found in the filing text: {sum(r['bad_quotes'] for r in rows)}")
    with open("eval_filing_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("Details saved to eval_filing_results.csv")


if __name__ == "__main__":
    main()
