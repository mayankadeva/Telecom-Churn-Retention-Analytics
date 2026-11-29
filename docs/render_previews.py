"""Render README figures from the report's customer export (requires Pillow)."""

import csv
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


DOCS = Path(__file__).resolve().parent
with (DOCS.parent / "data/processed/power_bi_customers.csv").open(encoding="utf-8-sig", newline="") as source:
    customers = list(csv.DictReader(source))

INK, MUTED, TEAL, RUST = "#172c42", "#475b67", "#28665c", "#a33f2b"
bands = sorted({r["tenure_band"] for r in customers}, key=lambda b: min(
    int(r["tenure_band_order"]) for r in customers if r["tenure_band"] == b))


def font(size, bold):
    for name in (("segoeuib.ttf", "DejaVuSans-Bold.ttf") if bold else ("segoeui.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def label(draw, xy, content, size=22, color=INK, bold=False, anchor="lt"):
    draw.text(xy, content, fill=color, font=font(size, bold), anchor=anchor)


def canvas(title, subtitle):
    img = Image.new("RGB", (1500, 660), "#f4eee3")
    d = ImageDraw.Draw(img)
    label(d, (40, 30), title, 46, bold=True)
    label(d, (42, 102), subtitle, 25, MUTED)
    for x in (40, 765):
        d.rounded_rectangle((x, 174, x + 694, 585), 16, fill="#fffcf6", outline="#dfd6c7")
    label(d, (42, 615), "Q2 2022   /   California telecom customer snapshot", 19, MUTED)
    return img, d


def churn_rate(rows):
    denominator = sum(int(r["existing_customer_count"]) for r in rows)
    return 100 * sum(int(r["churned_customer_count"]) for r in rows) / denominator if denominator else None


img, d = canvas("Churn overview", "7,043 customers in the snapshot   ·   28.4% existing-customer churn")
label(d, (68, 205), "Customer status", 29, bold=True)
counts = Counter(r["customer_status"] for r in customers)
start = -90
for i, (status, color) in enumerate(zip(("Stayed", "Churned", "Joined"), (TEAL, RUST, "#577898"))):
    share = counts[status] / len(customers)
    end = start + 360 * share
    d.pieslice((74, 275, 329, 530), start, end, fill=color)
    start = end
    y = 303 + i * 74
    d.ellipse((371, y, 387, y + 16), fill=color)
    label(d, (402, y - 4), status, 22, bold=True)
    label(d, (402, y + 24), f"{counts[status]:,}   ·   {share:.1%}", 20, MUTED)
d.ellipse((137, 338, 266, 467), fill="#fffcf6")
label(d, (792, 205), "Churn by tenure", 29, bold=True)
label(d, (794, 253), "Existing-customer churn (%)", 20, MUTED)
for tick in (0, 20, 40, 60):
    y = 505 - tick * 3
    d.line((856, y, 1424, y), fill="#ded8cf")
    label(d, (841, y), str(tick), 18, MUTED, anchor="rm")
for i, band in enumerate(bands):
    rate = churn_rate([r for r in customers if r["tenure_band"] == band])
    x = 923 + 139 * i
    y = 505 - 3 * rate
    d.rectangle((x - 33, y, x + 33, 505), fill=RUST)
    label(d, (x, y - 8), f"{rate:.1f}%", 20, bold=True, anchor="mb")
    label(d, (x, 523), band, 17, MUTED, anchor="mt")
img.save(DOCS / "images/churn-overview.png")

img, d = canvas("Retention priorities", "First-year month-to-month customers   ·   68.0% churn   ·   889 active customers")
label(d, (68, 205), "Churn by contract and tenure", 29, bold=True)
label(d, (68, 255), "Existing-customer churn (%)", 20, MUTED)
contracts = ("Month-to-Month", "One Year", "Two Year")
rates = {(c, b): churn_rate([r for r in customers if r["contract"] == c and r["tenure_band"] == b])
         for c in contracts for b in bands}
maximum = max(r for r in rates.values() if r is not None)
for j, band in enumerate(bands):
    label(d, (280 + 119 * j, 322), band, 17, MUTED, anchor="mm")
for i, contract in enumerate(contracts):
    y = 351 + i * 66
    label(d, (68, y + 26), contract, 18, bold=True, anchor="lm")
    for j, band in enumerate(bands):
        rate = rates[contract, band]
        t = (rate or 0) / maximum
        color = tuple(round(a + (b - a) * t) for a, b in zip((255, 242, 220), (217, 120, 89)))
        x = 224 + j * 119
        d.rectangle((x, y, x + 111, y + 54), fill=color)
        label(d, (x + 55, y + 27), "—" if rate is None else f"{rate:.1f}%", 20, bold=True, anchor="mm")
label(d, (793, 205), "Top reasons first-year customers left", 28, bold=True)
label(d, (793, 255), "Churned customers on month-to-month contracts", 20, MUTED)
reasons = Counter(r["churn_reason"] for r in customers if r["is_first_year_month_to_month"] == "t"
                  and r["customer_status"] == "Churned")
for i, (reason, count) in enumerate(sorted(reasons.items(), key=lambda item: (-item[1], item[0]))[:5]):
    y = 301 + 53 * i
    label(d, (794, y), reason, 19)
    width = round(505 * count / max(reasons.values()))
    d.rectangle((795, y + 25, 795 + width, y + 35), fill=TEAL)
    label(d, (808 + width, y + 30), str(count), 18, bold=True, anchor="lm")
img.save(DOCS / "images/retention-priorities.png")
