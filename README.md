# Cited Q&A over an SEC 10-K Filing

Ask questions about a company's annual report (10-K) and get a short answer that **cites the filing and quotes it**. A checker then confirms every quote really appears in the filing text, so a made-up quote is flagged instead of trusted.

Built and tested on the Northern Trust Corporation FY2025 Form 10-K (public filing on SEC EDGAR). This project is not affiliated with or endorsed by Northern Trust.

## Why I built it

Annual reports are long (this one is about 700,000 characters), and the figures analysts need are buried in tables and notes. An LLM can answer quickly, but in finance an answer with no source, or an invented number, is worse than no answer. The point of this project is the controls around the model: answer only from retrieved passages, cite and quote every claim, verify the quotes, and decline when the filing doesn't say.

## How it works

1. `fetch_filing.py` downloads the filing from EDGAR (the SEC requires requests to identify the requester, so it asks for your name and email at run time).
2. `build_index.py` converts the HTML to text, keeps table rows intact (`label | 2025 | 2024 | 2023`), and splits the filing into 757 passages tagged with their Item and nearest heading.
3. `ask_filing.py` finds the 8 passages most similar to the question (TF-IDF over words and word pairs), then asks Claude (`claude-sonnet-5-5`) to answer **only** from them, returning JSON: found / not found, the answer, and citations (passage id plus an exact quote).
4. Each quote is checked against the text of the passage it cites. Unverified quotes are labelled `NOT FOUND IN FILING TEXT`, and an answer with no citations gets a warning.

Example:

```
Question: How many employees did Northern Trust have?

Answer: Northern Trust employed approximately 23,800 full-time equivalent employees as of December 31, 2025.
  [42] Item 1 / Human Capital Management (verified)
      "Northern Trust employed approximately 23,800 full-time equivalent employees as of December 31, 2025."
```

## Test

`eval_filing.py` runs 20 questions. For 17 answerable questions I found the fact in the filing text myself (employees, total assets, net income, revenue, fees, net interest income, EPS, dividends, stockholders of record, offices, auditor, buyback size, assets under custody, ticker, CEO tenure, capital buffer) and recorded acceptable answer strings and an evidence string. The other 3 questions cannot be answered from the filing (2019 net income, a stock price on a date after the filing, the CEO's compensation, which the 10-K only incorporates by reference from the proxy statement), so the correct behaviour is to decline.

| Measure | Result |
|---|---|
| Retrieval returned a passage containing the evidence | 17 / 17 |
| Answer contained the correct figure | 17 / 17 |
| Quotes verified and cited passage contains the evidence | 16 / 17 |
| Unanswerable questions correctly declined | 3 / 3 |
| Quotes not found in the filing text | 0 |

**The one "not grounded" result.** For diluted EPS the answer was correct ($8.74) and all quotes were real, but my grader only accepted one specific table line as evidence. The same figure appears in two other places in the filing (including the earnings-per-share note), and the model most likely cited one of those. That is a limitation of my grader, not an error by the model, but I have kept it counted as a miss. (The results file stores answers but not the cited passages, so I could not confirm exactly which passage was cited.)

I also ran the pipeline with a stand-in model that invents quotes. The verifier flagged all 17 invented quotes and the grounded score dropped to 0 of 17, which shows the check does catch fabrication.

## Limitations

- 20 questions, one filing, one run. The answerable questions are mostly direct fact and figure lookups. I did not test multi-step questions, comparisons across years, or "why" questions, which are harder.
- I wrote the questions after reading the filing, so they target facts I knew were present. Real users will phrase things differently, and keyword retrieval may miss paraphrases.
- The quote check proves the quote exists in the cited passage. It does not prove the quote logically supports the claim.
- Answer grading is a string match on the figure. It would miss a correct answer written in a form I did not list.
- Tables are flattened to text rows, so complex tables can lose structure. Citations give the Item and heading, not page numbers.
- Not investment advice. Check figures against the filing itself.

## Run it

```
pip install anthropic scikit-learn beautifulsoup4 lxml
python fetch_filing.py      # downloads ntrs_10k_2025.html (asks for your name and email)
python build_index.py       # writes chunks.json
export ANTHROPIC_API_KEY=your-key     # never commit your key
python ask_filing.py        # ask questions
python eval_filing.py       # runs the 20-question test, writes eval_filing_results.csv
```

The `Accept-Encoding: identity` header in `ask_filing.py` works around a decompression error I hit on my machine; you may not need it.

## Files

- `fetch_filing.py` downloads the 10-K from EDGAR
- `build_index.py` parses the HTML and builds the passages
- `ask_filing.py` retrieval, cited answers and quote verification
- `eval_filing.py` the 20-question test
- `eval_filing_results.csv` output of my run

## Tools

Python, scikit-learn (TF-IDF), BeautifulSoup, Anthropic API (Claude)
