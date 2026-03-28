import pandas as pd

df = pd.read_csv("brands.csv")

def check_brand_certification(text):
    text = text.lower()

    # Check certification keywords directly
    if "gots" in text:
        return "GOTS"
    if "b-corp" in text:
        return "B-Corp"
    if "fair trade" in text:
        return "Fair Trade"

    # Check brand fallback using the new brands.csv schema
    for brand in df["brand_name"]:
        if isinstance(brand, str) and brand.lower() in text:
            return df[df["brand_name"] == brand]["certification"].values[0]

    return "Not Found"