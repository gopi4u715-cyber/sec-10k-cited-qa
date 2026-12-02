"""Download a 10-K from SEC EDGAR. The SEC requires every download to identify the requester."""
import sys
import urllib.error
import urllib.request

URL = "https://www.sec.gov/Archives/edgar/data/73124/000007312426000016/ntrs-20251231.htm"
OUT = "ntrs_10k_2025.html"

who = input("The SEC asks downloads to identify themselves.\nType your name and email, then press Enter: ").strip()
if "@" not in who:
    sys.exit("That does not look like an email. Run it again.")

req = urllib.request.Request(URL, headers={"User-Agent": who, "Accept-Encoding": "identity"})
try:
    data = urllib.request.urlopen(req, timeout=120).read()
except urllib.error.HTTPError as e:
    sys.exit(f"SEC returned HTTP {e.code}: {e.reason}")
except Exception as e:
    sys.exit(f"Download failed: {type(e).__name__}: {e}")

with open(OUT, "wb") as f:
    f.write(data)
print(f"Saved {OUT} ({len(data):,} bytes)")
