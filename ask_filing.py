"""Ask questions about the Northern Trust FY2025 10-K. Answers must cite and quote the filing.
Pipeline: TF-IDF retrieval -> Claude answers from the excerpts only -> every quote is checked against the filing text."""
import json
import re

import anthropic
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

MODEL = "claude-sonnet-5-5"
CHUNKS_FILE = "chunks.json"
TOP_K = 8

client = anthropic.Anthropic(default_headers={"Accept-Encoding": "identity"})

SYSTEM = """You answer questions about a company's 10-K filing using ONLY the numbered excerpts provided.
Rules:
- If the excerpts do not contain the answer, set found to false and say so. Do not use outside knowledge.
- Every claim in your answer must be supported by a citation: the chunk_id and a short quote (max 200 characters)
  copied EXACTLY, character for character, from that excerpt.
- Keep the answer short and include units and the year for any number.
Return ONLY a JSON object: {"found": true/false, "answer": "...", "citations": [{"chunk_id": 12, "quote": "..."}]}"""


def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip().lower()


class Index:
    def __init__(self, path=CHUNKS_FILE):
        self.chunks = json.load(open(path))
        docs = [f"{c['item_title']} {c['heading']} {c['text']}" for c in self.chunks]
        self.vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english", min_df=1)
        self.matrix = self.vec.fit_transform(docs)

    def search(self, question, k=TOP_K):
        scores = linear_kernel(self.vec.transform([question]), self.matrix).ravel()
        order = scores.argsort()[::-1][:k]
        return [self.chunks[i] for i in order]


def llm(user_text):
    r = client.messages.create(model=MODEL, max_tokens=1000, system=SYSTEM,
                               messages=[{"role": "user", "content": user_text}])
    return "".join(b.text for b in r.content if getattr(b, "type", None) == "text")


def parse_json(text):
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start:end + 1])


def ask(question, index):
    hits = index.search(question)
    excerpts = "\n\n".join(
        f"[{c['id']}] ({c['item']} {c['item_title']} / {c['heading']})\n{c['text']}" for c in hits)
    prompt = f"Excerpts:\n{excerpts}\n\nQuestion: {question}"
    by_id = {c["id"]: c for c in hits}
    try:
        data = parse_json(llm(prompt))
    except Exception as e:
        return {"question": question, "found": False, "answer": f"(could not parse model reply: {e})",
                "citations": [], "retrieved": [c["id"] for c in hits], "all_verified": False}
    cites = []
    for c in data.get("citations", []):
        cid, quote = c.get("chunk_id"), c.get("quote", "")
        chunk = by_id.get(cid)
        ok = bool(chunk) and norm(quote) in norm(chunk["text"]) and len(norm(quote)) > 0
        cites.append({"chunk_id": cid, "quote": quote, "verified": ok,
                      "where": f"{chunk['item']} / {chunk['heading']}" if chunk else "not in retrieved excerpts"})
    found = bool(data.get("found"))
    return {"question": question, "found": found, "answer": data.get("answer", ""), "citations": cites,
            "retrieved": [c["id"] for c in hits],
            "all_verified": bool(cites) and all(c["verified"] for c in cites)}


def show(r):
    print("\nAnswer:", r["answer"])
    if r["found"] and not r["citations"]:
        print("WARNING: answer has no citations, do not trust it.")
    for c in r["citations"]:
        mark = "verified" if c["verified"] else "NOT FOUND IN FILING TEXT"
        print(f"  [{c['chunk_id']}] {c['where']} ({mark})\n      \"{c['quote']}\"")
    if r["found"] and r["citations"] and not r["all_verified"]:
        print("WARNING: at least one quote could not be verified. Treat this answer as unreliable.")


if __name__ == "__main__":
    index = Index()
    print(f"Loaded {len(index.chunks)} passages. Ask about the Northern Trust FY2025 10-K. Empty line to quit.")
    while True:
        q = input("\nQuestion: ").strip()
        if not q:
            break
        show(ask(q, index))
