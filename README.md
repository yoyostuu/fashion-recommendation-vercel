# Fashion Product Recommendation System - Vercel Version

This is a Vercel-ready version of the Fashion Product Recommendation System. It keeps the machine learning logic in Python and replaces the Streamlit interface with a static browser UI plus Python serverless APIs.

## Live Architecture

```text
Browser UI
  |
  |-- GET /api/catalog
  |-- POST /api/recommend
  |
Vercel Python Serverless Functions
  |
Pandas + NumPy + Scikit-learn
  |
Cosine Similarity Recommendation Engine
```

## Tech Stack

- Python
- Pandas
- NumPy
- Scikit-learn
- Cosine similarity
- HTML, CSS, JavaScript
- Vercel Python serverless functions

## Project Structure

```text
fashion-recommendation-vercel/
|
|-- api/
|   |-- _recommender.py
|   |-- catalog.py
|   |-- recommend.py
|-- data/
|   |-- fashion_products.csv
|-- public/
|   |-- index.html
|   |-- styles.css
|   |-- script.js
|-- requirements.txt
|-- vercel.json
|-- README.md
```

## How It Works

1. The browser loads the catalog from `/api/catalog`.
2. The user selects a product and number of recommendations.
3. The frontend sends the selected product to `/api/recommend`.
4. The Python API cleans the dataset, engineers features, and builds product vectors.
5. The model calculates cosine similarity between the selected product and all other products.
6. The API returns the top similar products with similarity scores.

## ML Logic

The recommender is content-based. It uses product information instead of user purchase history.

Feature processing:

- TF-IDF for product names and descriptions.
- One-hot encoding for category, brand, gender, color, fabric, season, and usage.
- Standard scaling for price, discount, rating, reviews, discounted price, and popularity score.
- Cosine similarity to rank similar products.

## Deploy on Vercel

1. Push this repository to GitHub.
2. Open [Vercel](https://vercel.com).
3. Click **Add New Project**.
4. Import this GitHub repository.
5. Keep the default settings.
6. Click **Deploy**.

Vercel will install the Python packages from `requirements.txt` and expose the API files inside `api/` as serverless functions.

## Local Testing

You can test the recommendation logic locally:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -c "from api._recommender import recommend_products; print(recommend_products('Minimal White Sneakers', 5)['recommendations'])"
```

To test the complete Vercel app locally, install the Vercel CLI and run:

```bash
npm i -g vercel
vercel dev
```

## Notes for Resume

- Converted a Streamlit machine learning app into a Vercel-deployable web application using static frontend assets and Python serverless functions.
- Built a content-based recommendation API using Pandas, NumPy, Scikit-learn, TF-IDF, one-hot encoding, feature scaling, and cosine similarity.
- Designed a clean browser UI with product selection, EDA summaries, top-N recommendations, and similarity score explanations.

## Limitations

- The dataset is small, so recommendations are useful for learning but not production scale.
- There is no user behavior data such as clicks, cart activity, or purchase history.
- Serverless functions may have cold starts because the model loads Python ML libraries.

## Future Improvements

- Add a larger fashion catalog.
- Cache precomputed vectors for faster cold starts.
- Add image-based recommendations using product image embeddings.
- Add user behavior data and build a hybrid recommender.
- Track click-through rate and add-to-cart rate for real evaluation.
