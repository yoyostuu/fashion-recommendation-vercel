const productSelect = document.querySelector("#productSelect");
const categoryFilter = document.querySelector("#categoryFilter");
const topN = document.querySelector("#topN");
const topNLabel = document.querySelector("#topNLabel");
const recommendButton = document.querySelector("#recommendButton");

let catalog = [];

const money = (value) => `INR ${Number(value).toLocaleString("en-IN")}`;

function setText(id, value) {
  document.querySelector(`#${id}`).textContent = value;
}

function option(label, value = label) {
  const item = document.createElement("option");
  item.value = value;
  item.textContent = label;
  return item;
}

function populateControls(products) {
  const categories = [...new Set(products.map((item) => item.category))].sort();
  categories.forEach((category) => categoryFilter.appendChild(option(category)));
  populateProducts();
}

function populateProducts() {
  const selectedCategory = categoryFilter.value;
  const visibleProducts =
    selectedCategory === "All"
      ? catalog
      : catalog.filter((item) => item.category === selectedCategory);

  productSelect.innerHTML = "";
  visibleProducts
    .slice()
    .sort((a, b) => a.product_name.localeCompare(b.product_name))
    .forEach((product) => productSelect.appendChild(option(product.product_name)));
}

function renderStats(stats) {
  setText("catalogSize", stats.catalog_size);
  setText("averageRating", `${stats.average_rating}/5`);
  setText("averagePrice", money(stats.average_price));
  setText("topCategory", stats.top_category);
}

function renderBarChart(containerId, rows, formatter = (value) => value) {
  const container = document.querySelector(`#${containerId}`);
  const maxValue = Math.max(...rows.map((row) => Number(row.value)), 1);
  container.innerHTML = rows
    .map((row) => {
      const width = Math.max((Number(row.value) / maxValue) * 100, 4);
      return `
        <div class="bar-row">
          <strong>${row.label}</strong>
          <span class="bar-track">
            <span class="bar-fill" style="width:${width}%"></span>
          </span>
          <span class="bar-value">${formatter(row.value)}</span>
        </div>
      `;
    })
    .join("");
}

function renderSelectedProduct(product) {
  setText("selectedName", product.product_name);
  setText("selectedBadge", `${product.category} / ${product.sub_category}`);
  setText("selectedDescription", product.description);

  document.querySelector("#selectedFacts").innerHTML = `
    <div class="fact">
      <span class="fact-label">Brand</span>
      <span class="fact-value">${product.brand}</span>
    </div>
    <div class="fact">
      <span class="fact-label">Price</span>
      <span class="fact-value">${money(product.price)}</span>
    </div>
    <div class="fact">
      <span class="fact-label">Rating</span>
      <span class="fact-value">${product.rating}/5</span>
    </div>
    <div class="fact">
      <span class="fact-label">Use Case</span>
      <span class="fact-value">${product.usage}</span>
    </div>
  `;
}

function renderRecommendations(data) {
  renderSelectedProduct(data.selected_product);
  setText(
    "modelMetric",
    `Avg similarity ${data.metrics.average_top_similarity}`
  );

  document.querySelector("#recommendations").innerHTML = data.recommendations
    .map(
      (product) => `
        <article class="product-card">
          <h3>${product.product_name}</h3>
          <p class="product-meta">
            ${product.brand} | ${product.category} | ${product.sub_category}<br />
            ${product.gender} | ${product.color} | ${product.fabric} | ${product.usage}
          </p>
          <div class="score-row">
            <span>${money(product.price)}</span>
            <span>${product.rating}/5 rating</span>
            <span>${product.similarity_score} score</span>
          </div>
        </article>
      `
    )
    .join("");
}

async function loadCatalog() {
  const response = await fetch("/api/catalog");
  if (!response.ok) {
    throw new Error("Could not load catalog API.");
  }
  const data = await response.json();
  catalog = data.products;

  renderStats(data.stats);
  renderBarChart("categoryChart", data.eda.category_counts);
  renderBarChart("usageChart", data.eda.usage_counts);
  renderBarChart("priceChart", data.eda.price_by_category, money);
  populateControls(catalog);
}

async function getRecommendations() {
  recommendButton.disabled = true;
  recommendButton.textContent = "Scoring products...";

  try {
    const response = await fetch("/api/recommend", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        product_name: productSelect.value,
        top_n: Number(topN.value),
      }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "Recommendation request failed.");
    }
    renderRecommendations(data);
  } catch (error) {
    document.querySelector("#recommendations").innerHTML = `
      <div class="error">${error.message}</div>
    `;
  } finally {
    recommendButton.disabled = false;
    recommendButton.textContent = "Get Recommendations";
  }
}

categoryFilter.addEventListener("change", () => {
  populateProducts();
  getRecommendations();
});

topN.addEventListener("input", () => {
  topNLabel.textContent = `${topN.value} products`;
});

recommendButton.addEventListener("click", getRecommendations);

loadCatalog().then(getRecommendations).catch((error) => {
  setText("selectedName", "API not ready");
  document.querySelector("#recommendations").innerHTML = `
    <div class="error">${error.message}</div>
  `;
});
