"""E-waste tracker website. Run: python app.py  then open http://localhost:8000"""
import csv, html, os
from collections import Counter
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

FILE = "ewaste_records.csv"
FIELDS = ["date", "item", "quantity", "source", "action", "destination"]
ACTIONS = ["Repair/reuse", "Recycle", "Dispose"]

def load():
    if not os.path.exists(FILE):
        return []
    with open(FILE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def save(row):
    new = not os.path.exists(FILE)
    with open(FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            writer.writeheader()
        writer.writerow(row)

def table_row(values):
    return "<tr>" + "".join(f"<td>{html.escape(str(v))}</td>" for v in values) + "</tr>"

def page():
    records = load()
    totals = Counter()
    for r in records:
        totals[r["action"]] += int(r["quantity"])
    with open("index.html", encoding="utf-8") as f:
        text = f.read()
    for i, action in enumerate(ACTIONS):
        text = text.replace(f"{{{{total{i}}}}}", str(totals[action]))
    rows = "".join(table_row(r[k] for k in FIELDS) for r in reversed(records))
    return text.replace("{{rows}}", rows or '<tr><td colspan="6">No records yet.</td></tr>')

class Handler(BaseHTTPRequestHandler):
    def send(self, body, kind):
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self.send(page(), "text/html")
        elif self.path == "/style.css":
            with open("style.css", encoding="utf-8") as f:
                self.send(f.read(), "text/css")
        else:
            self.send_error(404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        form = {k: v[0].strip() for k, v in parse_qs(self.rfile.read(length).decode()).items()}
        row = {k: form.get(k, "") for k in FIELDS[1:]}
        qty = row["quantity"]
        if not (all(row.values()) and qty.isdecimal() and int(qty) > 0 and row["action"] in ACTIONS):
            self.send_error(400, "Fill every field correctly")
            return
        row["date"] = date.today().isoformat()
        save(row)
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()

if __name__ == "__main__":
    print("Open http://localhost:8000")
    HTTPServer(("localhost", 8000), Handler).serve_forever()
