(function () {
  "use strict";
  // Resolve the backend directly on local/LAN previews so a previously cached
  // deployed URL cannot send a local page to a different API instance.
  const host = window.location.hostname;
  const localHost = /^(localhost|127(?:\.\d{1,3}){3}|10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})$/i.test(host);
  const api = localHost ? window.location.protocol + "//" + host + ":8000/api" : (window.MOMENTO_API_BASE_URL || "https://momento-api-tyfh.onrender.com/api");
  const container = document.querySelector("[data-momento-catalog]");
  if (!container) return;
  const category = container.dataset.momentoCatalog;
  const escape = (value) => String(value || "").replace(/[&<>"']/g, (c) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const money = (amount, currency) => new Intl.NumberFormat(undefined, { style: "currency", currency }).format(Number(amount || 0));
  fetch(api + "/store/config/", { cache: "no-store" }).then((response) => {
    if (!response.ok) throw new Error("Catalog API returned HTTP " + response.status + " from " + api + ".");
    return response.json();
  }).then((store) => {
    window.MOMENTO_STORE_CONFIG = store;
    const products = (store.products || []).filter((product) => product.category === category);
    if (!products.length) {
      container.innerHTML = '<div class="catalog-empty"><h3>More keepsakes are on the way</h3><p>There are no products in this collection at the moment.</p></div>';
      return;
    }
    container.innerHTML = products.map((product) => {
      const image = /^https?:\/\//i.test(product.image_url || "") ? '<img loading="lazy" src="' + escape(product.image_url) + '" alt="' + escape(product.name) + '">' : '<div class="catalog-art" aria-hidden="true">M</div>';
      return '<article class="product-card catalog-product">' + image + '<div class="product-body"><p class="catalog-category">' + escape(product.category.replaceAll("_", " ")) + '</p><h3>' + escape(product.name) + '</h3><div class="product-price">' + money(product.price, store.currency) + '</div><p>' + escape(product.description) + '</p><button type="button" class="btn btn-primary" data-catalog-add="' + escape(product.name) + '" data-catalog-price="' + Number(product.price) + '">Add to Bag</button></div></article>';
    }).join("");
  }).catch((error) => { console.error("Momento catalog request failed:", error); container.innerHTML = '<p class="catalog-error">Could not load products from ' + escape(api) + '. Check that Django is running on port 8000, then reload.</p>'; });
  container.addEventListener("click", (event) => {
    const button = event.target.closest("[data-catalog-add]");
    if (button) window.addToCart(button.dataset.catalogAdd, Number(button.dataset.catalogPrice));
  });
})();
