(function () {
  "use strict";

  const api = window.MOMENTO_API_BASE_URL || "http://127.0.0.1:8000/api";
  const token = localStorage.getItem("momento_token");
  const form = document.getElementById("checkoutForm");
  const nextButton = document.getElementById("checkoutNextButton");
  const backButton = document.getElementById("checkoutBackButton");
  const feedback = document.getElementById("checkoutFeedback");
  const stages = Array.from(document.querySelectorAll("[data-stage]"));
  const stepLinks = Array.from(document.querySelectorAll("[data-step-link]"));
  const primaryCart = readCart();
  let currentStep = 1;
  let appliedPromo = "";
  let currentOrderId = null;
  let store = { currency: "INR", prices: {}, gateways: [] };

  function readCart() {
    try {
      const value = JSON.parse(localStorage.getItem("momento_cart") || "[]");
      return Array.isArray(value) ? value.filter(function (item) {
        return item && typeof item.title === "string" && Number(item.qty) > 0;
      }).map(function (item) {
        return { title: item.title, price: Number(item.price) || 0, qty: Math.min(10, Math.max(1, Number(item.qty) || 1)) };
      }) : [];
    } catch (_) { return []; }
  }

  function escapeHtml(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (character) {
      return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[character];
    });
  }

  function money(value) { return new Intl.NumberFormat(undefined, { style: "currency", currency: store.currency || "INR" }).format(Number(value || 0)); }
  function priceFor(title, fallback) { return Number(store.prices[title] || fallback || 0); }
  function checkedValue(name) { return form.querySelector('input[name="' + name + '"]:checked')?.value || ""; }

  function getItems() {
    const items = primaryCart.map(function (item) { return { title: item.title, price: item.price, qty: item.qty }; });
    document.querySelectorAll("[data-extra-product]:checked").forEach(function (checkbox) {
      const quantity = Number(checkbox.closest(".checkout-extra-card")?.querySelector("[data-extra-quantity]")?.value || 1);
      items.push({ title: checkbox.dataset.extraProduct, price: priceFor(checkbox.dataset.extraProduct, checkbox.dataset.extraPrice), qty: quantity });
    });
    return items;
  }

  function getSubtotal(items) {
    return items.reduce(function (sum, item) { return sum + Number(item.price) * Number(item.qty); }, 0);
  }

  function getDiscount(items) {
    const eligible = items.some(function (item) {
      const product = (store.products || []).find(function (entry) { return entry.name === item.title; });
      return product && (product.category === "life_story" || product.category === "baby_book");
    });
    return appliedPromo === "HOLIDAY15" && eligible ? Math.min(15, getSubtotal(items)) : 0;
  }

  function renderSummary() {
    primaryCart.forEach(function (item) { item.price = priceFor(item.title, item.price); });
    document.querySelectorAll(".checkout-extra-price").forEach(function (el) { el.textContent = money(el.dataset.productPrice); });
    const items = getItems();
    const itemsContainer = document.getElementById("checkoutSummaryItems");
    if (!items.length) {
      itemsContainer.innerHTML = '<p class="checkout-empty-bag">Your bag is empty. Add a keepsake before checkout.</p>';
    } else {
      itemsContainer.innerHTML = items.map(function (item) {
        return '<div class="checkout-summary-item"><span><strong>' + escapeHtml(item.title) + '</strong><small>Qty ' + Number(item.qty) + '</small></span><b>' + money(Number(item.price) * Number(item.qty)) + '</b></div>';
      }).join("");
    }
    const subtotal = getSubtotal(items);
    const discount = getDiscount(items);
    document.getElementById("checkoutSubtotal").textContent = money(subtotal);
    document.getElementById("checkoutDiscount").textContent = "-" + money(discount);
    document.getElementById("checkoutDiscountRow").hidden = !discount;
    document.getElementById("checkoutTotal").textContent = money(subtotal - discount);
    nextButton.disabled = !items.length;
    if (currentStep === 5) renderReview();
  }

  function showStep(step) {
    currentStep = step;
    stages.forEach(function (stage) { stage.hidden = Number(stage.dataset.stage) !== step; });
    stepLinks.forEach(function (button) {
      const buttonStep = Number(button.dataset.stepLink);
      button.classList.toggle("is-current", buttonStep === step);
      button.classList.toggle("is-complete", buttonStep < step);
      if (buttonStep === step) button.setAttribute("aria-current", "step"); else button.removeAttribute("aria-current");
      button.disabled = buttonStep >= step;
    });
    document.getElementById("checkoutProgressFill").style.width = (step * 20) + "%";
    backButton.hidden = step === 1;
    document.getElementById("checkoutContinueShopping").hidden = step > 1;
    nextButton.textContent = step === 5 ? (store.gateways.length ? "Continue to payment" : "Save order") : "Continue";
    feedback.textContent = "";
    if (step === 5) renderReview();
    window.scrollTo({ top: document.querySelector(".checkout-page").offsetTop, behavior: "smooth" });
  }

  function validateCurrentStep() {
    const activeStage = document.querySelector('[data-stage="' + currentStep + '"]');
    const fields = Array.from(activeStage.querySelectorAll("input, select, textarea")).filter(function (field) { return field.required; });
    for (const field of fields) {
      if (!field.checkValidity()) { field.reportValidity(); return false; }
    }
    return true;
  }

  function textValue(id) { return document.getElementById(id).value.trim(); }

  function deliveryLines() {
    const name = [textValue("recipientFirstName"), textValue("recipientLastName")].filter(Boolean).join(" ");
    const address = [textValue("shippingAddress1"), textValue("shippingAddress2"), [textValue("shippingCity"), textValue("shippingRegion"), textValue("shippingPostal")].filter(Boolean).join(", "), textValue("shippingCountry")].filter(Boolean);
    return [name, textValue("recipientEmail")].concat(address);
  }

  function renderReview() {
    const isGift = checkedValue("storyteller") === "loved_one";
    document.getElementById("reviewStoryteller").textContent = isGift ? "A loved one will tell their story." : "I will tell my own story.";
    document.getElementById("reviewDelivery").innerHTML = deliveryLines().map(escapeHtml).join("<br>") + (textValue("giftFrom") ? "<br>Gift from: " + escapeHtml(textValue("giftFrom")) : "") + (textValue("giftMessage") ? "<br>Message: &ldquo;" + escapeHtml(textValue("giftMessage")) + "&rdquo;" : "") + (textValue("deliveryDate") ? "<br>Requested date: " + escapeHtml(textValue("deliveryDate")) : "");
    const extras = getItems().slice(primaryCart.length).map(function (item) { return item.title + (item.qty > 1 ? " (" + item.qty + ")" : ""); });
    document.getElementById("reviewExtras").textContent = extras.length ? extras.join(", ") : "No extras selected.";
  }

  function prefillFromProfile(user) {
    if (checkedValue("storyteller") !== "self") return;
    const parts = String(user.name || "").trim().split(/\s+/);
    document.getElementById("recipientFirstName").value = parts.shift() || "";
    document.getElementById("recipientLastName").value = parts.join(" ");
    document.getElementById("recipientEmail").value = user.email || "";
    document.getElementById("recipientPhone").value = user.phone_number || "";
    document.getElementById("shippingAddress1").value = user.address_line_1 || "";
    document.getElementById("shippingAddress2").value = user.address_line_2 || "";
    document.getElementById("shippingCity").value = user.city || "";
    document.getElementById("shippingRegion").value = user.state_region || "";
    document.getElementById("shippingPostal").value = user.postal_code || "";
    const country = document.getElementById("shippingCountry");
    const userCountry = Array.from(country.options).find(function (option) { return option.value.toLowerCase() === String(user.country || "").toLowerCase() || option.text.toLowerCase() === String(user.country || "").toLowerCase(); });
    if (userCountry) country.value = userCountry.value;
  }

  async function loadProfile() {
    try {
      const response = await fetch(api + "/auth/profile/", { headers: { Authorization: "Token " + token }, cache: "no-store" });
      const result = await response.json();
      if (response.ok && result.user) prefillFromProfile(result.user);
    } catch (_) { /* The delivery form remains available for manual entry. */ }
  }

  function checkoutDetails() {
    return {
      storyteller: checkedValue("storyteller"),
      recipient: {
        first_name: textValue("recipientFirstName"), last_name: textValue("recipientLastName"),
        email: textValue("recipientEmail"), phone: textValue("recipientPhone")
      },
      address: {
        address_line_1: textValue("shippingAddress1"), address_line_2: textValue("shippingAddress2"),
        city: textValue("shippingCity"), state_region: textValue("shippingRegion"),
        postal_code: textValue("shippingPostal"), country: textValue("shippingCountry")
      },
      gift_from: textValue("giftFrom"), gift_message: textValue("giftMessage"), delivery_date: textValue("deliveryDate")
    };
  }

  async function saveOrder() {
    nextButton.disabled = true;
    nextButton.textContent = "Saving order...";
    feedback.textContent = "";
    try {
      let result = { order_id: currentOrderId };
      if (!currentOrderId) {
        const response = await fetch(api + "/orders/create/", {
          method: "POST",
          headers: { Authorization: "Token " + token, "Content-Type": "application/json" },
          body: JSON.stringify({ items: getItems(), promo_code: appliedPromo, checkout_details: checkoutDetails() })
        });
        result = await response.json().catch(function () { return {}; });
        if (!response.ok) throw new Error(result.message || result.detail || "We couldn't save your order. Please review your details and try again.");
        currentOrderId = result.order_id;
      }
      const selected = document.querySelector('input[name="payment_provider"]:checked');
      if (store.gateways.length && selected) {
        feedback.textContent = "Preparing secure payment…";
        const paymentResponse = await fetch(api + "/orders/" + result.order_id + "/payment/", {
          method: "POST", headers: { Authorization: "Token " + token, "Content-Type": "application/json" },
          body: JSON.stringify({ provider: selected.value })
        });
        const payment = await paymentResponse.json().catch(function () { return {}; });
        if (!paymentResponse.ok) throw new Error(payment.message || "Unable to start payment.");
        if (payment.provider === "stripe") { window.location.assign(payment.checkout_url); return; }
        const sdk = document.createElement("script"); sdk.src = "https://checkout.razorpay.com/v1/checkout.js";
        sdk.onload = function () {
          const checkout = new window.Razorpay({ key: payment.key_id, amount: payment.amount, currency: payment.currency,
            name: payment.name, description: payment.description, order_id: payment.order_id,
            prefill: { email: payment.email }, theme: { color: "#1c352d" },
            handler: async function (response) {
              try {
                const verified = await fetch(api + "/orders/" + result.order_id + "/payment/verify/", { method: "POST", headers: { Authorization: "Token " + token, "Content-Type": "application/json" }, body: JSON.stringify(response) });
                const state = await verified.json(); if (!verified.ok) throw new Error(state.message || "Payment verification failed.");
                localStorage.removeItem("momento_cart"); localStorage.removeItem("momento_promo_code");
                window.location.href = "orders.html?new=" + encodeURIComponent(result.order_id) + "&payment=success";
              } catch (err) { feedback.textContent = err.message; feedback.setAttribute("role", "alert"); nextButton.disabled = false; }
            }, modal: { ondismiss: function () { feedback.textContent = "Payment was not completed. Your order remains pending."; nextButton.disabled = false; nextButton.textContent = "Continue to payment"; } }
          }); checkout.open();
        };
        sdk.onerror = function () { feedback.textContent = "Payment window failed to load. Check your connection and retry."; nextButton.disabled = false; };
        document.head.appendChild(sdk); return;
      }
      localStorage.removeItem("momento_cart"); localStorage.removeItem("momento_promo_code");
      window.location.href = "orders.html?new=" + encodeURIComponent(result.order_id);
    } catch (error) {
      feedback.textContent = error.message || "We couldn't reach Momento. Please try again.";
      feedback.setAttribute("role", "alert");
      nextButton.disabled = false;
      nextButton.textContent = store.gateways.length ? "Continue to payment" : "Save order";
    }
  }

  document.getElementById("checkoutStepper").addEventListener("click", function (event) {
    const button = event.target.closest("[data-step-link]");
    if (button && Number(button.dataset.stepLink) < currentStep) showStep(Number(button.dataset.stepLink));
  });
  document.querySelectorAll("[data-edit-step]").forEach(function (button) { button.addEventListener("click", function () { showStep(Number(button.dataset.editStep)); }); });
  backButton.addEventListener("click", function () { if (currentStep > 1) showStep(currentStep - 1); });
  nextButton.addEventListener("click", function () {
    if (currentStep === 5) { saveOrder(); return; }
    if (!validateCurrentStep()) return;
    showStep(currentStep + 1);
  });
  form.addEventListener("submit", function (event) { event.preventDefault(); });

  document.getElementById("checkoutExtrasCatalog").addEventListener("change", renderSummary);
  document.getElementById("checkoutServicesCatalog").addEventListener("change", renderSummary);
  document.getElementById("giftMessage").addEventListener("input", function () {
    document.getElementById("giftMessageCount").textContent = String(this.value.length);
  });
  document.querySelectorAll('input[name="storyteller"]').forEach(function (radio) {
    radio.addEventListener("change", function () {
      document.getElementById("deliveryIntro").textContent = this.value === "loved_one"
        ? "Enter your loved one’s details and the address where their keepsake should arrive."
        : "Add the recipient and shipping information for your own keepsake.";
    });
  });

  document.getElementById("applyPromoButton").addEventListener("click", function () {
    const code = document.getElementById("promoCode").value.trim().toUpperCase();
    const message = document.getElementById("promoFeedback");
    const hasBook = getItems().some(function (item) { const product = (store.products || []).find(function (entry) { return entry.name === item.title; }); return product && (product.category === "life_story" || product.category === "baby_book"); });
    if (code === "HOLIDAY15" && hasBook) {
      appliedPromo = code;
      message.textContent = "HOLIDAY15 applied — " + money(15) + " off your book.";
      message.className = "is-success";
      localStorage.setItem("momento_promo_code", appliedPromo);
    } else if (code === "HOLIDAY15") {
      appliedPromo = "";
      message.textContent = "This code applies to a Life Story Book or Baby Book in your bag.";
      message.className = "is-error";
    } else {
      appliedPromo = "";
      message.textContent = code ? "That promo code isn’t valid." : "Enter a promo code first.";
      message.className = "is-error";
      localStorage.removeItem("momento_promo_code");
    }
    renderSummary();
  });

  async function loadStoreConfig() {
    try {
      const response = await fetch(api + "/store/config/", { cache: "no-store" });
      if (response.ok) store = await response.json();
    } catch (_) { /* Keep the local INR defaults and pending-order path. */ }
    const methods = document.getElementById("paymentMethods");
    function drawExtras(category, targetId) {
      const target = document.getElementById(targetId);
      const products = (store.products || []).filter(function (product) { return product.category === category; });
      target.innerHTML = products.length ? products.map(function (product) {
        const quantities = Array.from({ length: 10 }, function (_, index) { const qty = index + 1; return '<option value="' + qty + '">' + qty + '</option>'; }).join("");
        return '<label class="checkout-extra-card"><input type="checkbox" data-extra-product="' + escapeHtml(product.name) + '" data-extra-price="' + Number(product.price) + '"><span class="checkout-extra-art" aria-hidden="true">' + escapeHtml(product.name.slice(0, 1)) + '</span><span class="checkout-extra-copy"><strong>' + escapeHtml(product.name) + '</strong><small>' + escapeHtml(product.description) + '</small><b class="checkout-extra-price" data-product-price="' + Number(product.price) + '">' + money(product.price) + '</b></span><span class="checkout-quantity"><span class="visually-hidden">Quantity</span><select data-extra-quantity aria-label="Quantity for ' + escapeHtml(product.name) + '">' + quantities + '</select></span><span class="checkout-extra-action">Add</span></label>';
      }).join("") : '<p>No products are available in this section.</p>';
    }
    drawExtras("extra", "checkoutExtrasCatalog");
    drawExtras("service", "checkoutServicesCatalog");
    if (store.gateways.length) {
      methods.innerHTML = store.gateways.map(function (gateway, index) { return '<label class="checkout-payment-choice"><input type="radio" name="payment_provider" value="' + escapeHtml(gateway.id) + '" ' + (index === 0 ? "checked" : "") + '><span><strong>' + escapeHtml(gateway.name) + '</strong><small>Secure ' + escapeHtml(store.payment_mode || "test") + ' checkout</small></span></label>'; }).join("");
      document.getElementById("paymentHelpText").textContent = "Choose a payment method. Your order is marked paid only after the provider confirms it.";
    } else {
      methods.innerHTML = '<p>No payment gateway is enabled yet. You can save the order as pending.</p>';
      document.getElementById("paymentHelpText").textContent = "Enable a test gateway in the developer panel to accept test payments.";
    }
    document.getElementById("checkoutCurrencyNote").textContent = "Prices are displayed in " + store.currency + " and set by Momento.";
    renderSummary();
  }
  document.getElementById("deliveryDate").min = new Date().toISOString().slice(0, 10);
  if (!token) { window.location.replace("login.html?next=checkout.html"); return; }
  if (!primaryCart.length) {
    document.getElementById("checkoutSummaryItems").innerHTML = '<p class="checkout-empty-bag">Your bag is empty. <a href="life-story-book.html">Shop keepsakes</a> to start an order.</p>';
    nextButton.disabled = true;
    feedback.textContent = "Add a product to your bag before starting checkout.";
  }
  appliedPromo = localStorage.getItem("momento_promo_code") === "HOLIDAY15" ? "HOLIDAY15" : "";
  if (appliedPromo) document.getElementById("promoCode").value = appliedPromo;
  renderSummary();
  loadStoreConfig();
  loadProfile();
})();
