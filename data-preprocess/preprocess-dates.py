import pandas as pd

# Load CSV
df = pd.read_csv("./important-dates.csv")
df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
# print(df["Place Name"].unique())
filtered_df = df[
    (df["Country"].str.strip().str.lower() == "usa") &
    (df["Year"] >= 1990)
]

# Save filtered dataset
filtered_df.to_csv("usa_1990_2020.csv", index=False)

print(filtered_df.head())
print(f"Number of incidents: {len(filtered_df)}")