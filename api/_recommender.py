"""Shared recommendation logic for Vercel Python serverless functions."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import OneHotEncoder, StandardScaler


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = BASE_DIR / "data" / "fashion_products.csv"

TEXT_COLUMNS = [
    "product_name",
    "brand",
    "category",
    "sub_category",
    "gender",
    "color",
    "fabric",
    "season",
    "usage",
    "description",
]
NUMERIC_COLUMNS = ["price", "discount_percent", "rating", "reviews"]


def clean_catalog(df: pd.DataFrame) -> pd.DataFrame:
    """Clean raw e-commerce catalog data before creating recommendations."""
    cleaned = df.copy()
    cleaned.columns = (
        cleaned.columns.str.strip().str.lower().str.replace(" ", "_", regex=False)
    )
    cleaned = cleaned.drop_duplicates()
    cleaned = cleaned.drop_duplicates(subset=["product_id"], keep="first")

    for column in TEXT_COLUMNS:
        cleaned[column] = (
            cleaned[column]
            .fillna("unknown")
            .astype(str)
            .str.strip()
            .replace("", "unknown")
        )

    for column in NUMERIC_COLUMNS:
        cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")
        cleaned[column] = cleaned[column].fillna(cleaned[column].median())

    cleaned["price"] = cleaned["price"].clip(lower=100)
    cleaned["discount_percent"] = cleaned["discount_percent"].clip(lower=0, upper=90)
    cleaned["rating"] = cleaned["rating"].clip(lower=1, upper=5)
    cleaned["reviews"] = cleaned["reviews"].clip(lower=0).astype(int)
    return cleaned.reset_index(drop=True)


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create model features from cleaned fashion product data."""
    featured = df.copy()
    featured["discounted_price"] = (
        featured["price"] * (1 - featured["discount_percent"] / 100)
    ).round(2)
    featured["review_log"] = np.log1p(featured["reviews"])
    featured["popularity_score"] = (
        featured["rating"] * 0.7 + featured["review_log"] * 0.3
    ).round(3)
    featured["combined_text"] = (
        featured["product_name"]
        + " "
        + featured["brand"]
        + " "
        + featured["category"]
        + " "
        + featured["sub_category"]
        + " "
        + featured["gender"]
        + " "
        + featured["color"]
        + " "
        + featured["fabric"]
        + " "
        + featured["season"]
        + " "
        + featured["usage"]
        + " "
        + featured["description"]
    ).str.lower()
    return featured


@lru_cache(maxsize=1)
def load_catalog() -> pd.DataFrame:
    """Load and prepare the product catalog once per serverless instance."""
    raw = pd.read_csv(DATA_PATH)
    return engineer_features(clean_catalog(raw))


@lru_cache(maxsize=1)
def build_similarity_model():
    """Build product vectors and the cosine similarity matrix."""
    catalog = load_catalog()
    categorical_features = [
        "brand",
        "category",
        "sub_category",
        "gender",
        "color",
        "fabric",
        "season",
        "usage",
    ]
    numeric_features = [
        "price",
        "discount_percent",
        "rating",
        "reviews",
        "discounted_price",
        "popularity_score",
    ]

    preprocessor = ColumnTransformer(
        transformers=[
            (
                "text",
                TfidfVectorizer(stop_words="english", ngram_range=(1, 2)),
                "combined_text",
            ),
            ("category", OneHotEncoder(handle_unknown="ignore"), categorical_features),
            ("number", StandardScaler(), numeric_features),
        ],
        transformer_weights={"text": 3.0, "category": 8.0, "number": 0.2},
        remainder="drop",
    )
    product_vectors = preprocessor.fit_transform(catalog)
    similarity_matrix = cosine_similarity(product_vectors)
    return catalog, similarity_matrix


def get_catalog_payload() -> dict:
    """Return products and EDA values used by the browser interface."""
    catalog = load_catalog()
    products = catalog[
        [
            "product_id",
            "product_name",
            "brand",
            "category",
            "sub_category",
            "gender",
            "color",
            "fabric",
            "season",
            "usage",
            "price",
            "discount_percent",
            "rating",
            "reviews",
            "description",
        ]
    ].to_dict(orient="records")

    category_counts = (
        catalog["category"].value_counts().rename_axis("label").reset_index(name="value")
    )
    usage_counts = (
        catalog["usage"].value_counts().rename_axis("label").reset_index(name="value")
    )
    price_by_category = (
        catalog.groupby("category")["price"]
        .mean()
        .round(0)
        .rename_axis("label")
        .reset_index(name="value")
    )

    return {
        "products": products,
        "stats": {
            "catalog_size": int(len(catalog)),
            "average_rating": float(round(catalog["rating"].mean(), 2)),
            "average_price": float(round(catalog["price"].mean(), 0)),
            "top_category": str(catalog["category"].mode().iloc[0]),
        },
        "eda": {
            "category_counts": category_counts.to_dict(orient="records"),
            "usage_counts": usage_counts.to_dict(orient="records"),
            "price_by_category": price_by_category.to_dict(orient="records"),
        },
    }


def recommend_products(product_name: str, top_n: int = 5) -> dict:
    """Return top-N similar products for the selected product name."""
    catalog, similarity_matrix = build_similarity_model()
    matches = catalog.index[catalog["product_name"] == product_name].tolist()
    if not matches:
        raise ValueError(f"Product not found: {product_name}")

    product_index = matches[0]
    scores = list(enumerate(similarity_matrix[product_index]))
    ranked_scores = sorted(scores, key=lambda item: item[1], reverse=True)
    ranked_scores = [item for item in ranked_scores if item[0] != product_index]
    top_scores = ranked_scores[:top_n]

    recommendations = catalog.iloc[[index for index, _ in top_scores]].copy()
    recommendations["similarity_score"] = [
        round(float(score), 3) for _, score in top_scores
    ]

    return {
        "selected_product": catalog.iloc[product_index].to_dict(),
        "recommendations": recommendations[
            [
                "product_id",
                "product_name",
                "brand",
                "category",
                "sub_category",
                "gender",
                "color",
                "fabric",
                "season",
                "usage",
                "price",
                "discount_percent",
                "rating",
                "reviews",
                "description",
                "similarity_score",
            ]
        ].to_dict(orient="records"),
        "metrics": {
            "catalog_size": int(len(catalog)),
            "average_top_similarity": float(
                round(recommendations["similarity_score"].mean(), 3)
            ),
            "model_type": "Content-based filtering",
            "similarity_method": "Cosine similarity",
        },
    }
