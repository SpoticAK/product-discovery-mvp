import streamlit as st
import pandas as pd
import numpy as np
import re
import requests
from PIL import Image
import io
import matplotlib.pyplot as plt

st.set_page_config(page_title="Product Discovery MVP", layout="wide")

PRICE_MAX = 20
SALES_MAX = 25
RATING_MAX = 20
REVIEWS_MAX = 15
IMAGE_MAX = 20

def price_score(p):
    try:
        p = float(p)
    except:
        return None
    if p < 200: return 10
    if p <= 2000: return 20
    if p <= 5000: return 15
    return 10

def parse_sales(s):
    if pd.isna(s): return None
    s = str(s).lower().strip()
    if "k" in s:
        m = re.match(r"(\d+)", s)
        return int(m.group(1)) * 1000 if m else None
    m2 = re.match(r"(\d+)", s.replace(",", ""))
    return int(m2.group(1)) if m2 else None

def sales_score(s):
    if s is None: return None
    if s <= 200: return 10
    if s <= 2000: return 25
    if s <= 5000: return 15
    return 10

def parse_rating(r):
    if pd.isna(r): return None
    m = re.match(r"([\d\.]+)", str(r))
    return float(m.group(1)) if m else None

def rating_score(r):
    if r is None: return None
    if r < 3.6: return 7
    if r < 3.8: return 9
    if r < 4.0: return 13
    if r < 4.2: return 16
    return 20

def reviews_score(rv):
    try:
        rv = int(rv)
    except:
        return None
    if rv <= 100: return 4
    if rv <= 500: return 15
    if rv <= 1000: return 10
    return 4

def download_image(url):
    try:
        r = requests.get(url, timeout=8)
        r.raise_for_status()
        return Image.open(io.BytesIO(r.content)).convert("RGB")
    except:
        return None

def img_resolution_score(img):
    if img is None: return 0, None
    L = max(img.size)
    if L >= 1200: return 10, L
    if L >= 800: return 7, L
    if L >= 500: return 4, L
    return 2, L

def img_white_score(img):
    if img is None: return 0, None
    arr = np.array(img)
    white_mask = np.all(arr >= 245, axis=2)
    pct = white_mask.mean() * 100
    if pct >= 80: return 10, pct
    if pct >= 40: return 5, pct
    return 0, pct

def compute_scores(row):
    ps = price_score(row["Price"])
    s_num = parse_sales(row["Monthly Sales"])
    ss = sales_score(s_num)
    rating_num = parse_rating(row["Ratings"])
    rs = rating_score(rating_num)
    rvs = reviews_score(row["Review"])

    if isinstance(row["Image"], str) and row["Image"].startswith("http"):
        img = download_image(row["Image"])
        res_sc, _ = img_resolution_score(img)
        white_sc, _ = img_white_score(img)
        img_total = res_sc + white_sc
    else:
        img_total = None

    components = {
        "price": (ps, PRICE_MAX),
        "sales": (ss, SALES_MAX),
        "rating": (rs, RATING_MAX),
        "reviews": (rvs, REVIEWS_MAX),
        "image": (img_total, IMAGE_MAX),
    }

    earned = 0
    available = 0

    for score, maxp in components.values():
        if score is not None:
            earned += score
            available += maxp

    final = round((earned / available) * 100, 2) if available > 0 else None

    return ps, ss, rs, rvs, img_total, final

st.title("Product Discovery MVP")

uploaded = st.sidebar.file_uploader("Upload CSV file", type=["csv"])

if uploaded:
    df = pd.read_csv(uploaded)
else:
    st.write("Upload your file to continue.")
    st.stop()

scores = df.apply(lambda row: compute_scores(row), axis=1)

df["Price Score"] = [s[0] for s in scores]
df["Sales Score"] = [s[1] for s in scores]
df["Rating Score"] = [s[2] for s in scores]
df["Reviews Score"] = [s[3] for s in scores]
df["Image Score"] = [s[4] for s in scores]
df["Final Score"] = [s[5] for s in scores]

st.write("### Scored Products")
st.dataframe(df[["Title","Final Score","Price","Ratings","Review","Monthly Sales"]])
