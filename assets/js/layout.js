/**
 * Momento Single-Source Header & Footer + Cart & Auth Controller
 * Works seamlessly on GitHub Pages with relative paths and localStorage state.
 */
(function () {
  // LAN previews call Django on the same computer that serves the static site.
  const currentHost = window.location.hostname;
  const isPrivateLanHost = /^(localhost|127(?:\.\d{1,3}){3}|10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})$/i.test(currentHost);
  const defaultApiHost = isPrivateLanHost ? currentHost : "127.0.0.1";
  // After deploying the Django API, put its URL here (for example:
  // https://momento-api.onrender.com/api). Local and LAN development keep
  // using port 8000 until this is set.
  const DEPLOYED_API_BASE_URL = "https://momento-api-tyfh.onrender.com/api";
  const LOCAL_API_BASE_URL = `${window.location.protocol}//${defaultApiHost}:8000/api`;
  const API_BASE_URL = window.MOMENTO_API_BASE_URL || (isPrivateLanHost ? LOCAL_API_BASE_URL : DEPLOYED_API_BASE_URL);
  window.MOMENTO_API_BASE_URL = API_BASE_URL;
  window.MOMENTO_API_BASE_URL_VALUE = API_BASE_URL;
  window.MOMENTO_STORE_CONFIG = { currency: "INR", prices: {} };
  const formatStoreMoney = (amount) => new Intl.NumberFormat(undefined, { style: "currency", currency: window.MOMENTO_STORE_CONFIG.currency || "INR" }).format(Number(amount || 0));
  const currentPage = window.location.pathname.split("/").pop() || "index.html";

  const HEADER_HTML = `
    <div class="announcement-bar">
      Save <span data-momento-promo-value>₹15</span> OFF your first keepsake book with code <span class="code" onclick="navigator.clipboard?.writeText('HOLIDAY15'); alert('Promo code HOLIDAY15 copied!');">HOLIDAY15</span>
    </div>
    <header class="site-header">
      <div class="container header-inner">
        <a href="index.html" class="brand-logo" aria-label="Momento Home">
          <svg viewBox="0 0 24 24" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"></path>
            <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"></path>
            <line x1="9" y1="7" x2="15" y2="7"></line>
            <line x1="9" y1="11" x2="15" y2="11"></line>
          </svg>
          <span>Momento</span>
        </a>

        <nav class="main-nav" id="mainNav">
          <a href="life-story-book.html" class="${currentPage === 'life-story-book.html' ? 'active' : ''}">Shop Life Story Book</a>
          <a href="baby-book.html" class="${currentPage === 'baby-book.html' ? 'active' : ''}">Shop Baby Book of Firsts</a>
          <a href="ornaments.html" class="${currentPage === 'ornaments.html' ? 'active' : ''}">Shop Ornaments</a>
          <a href="our-story.html" class="${currentPage === 'our-story.html' ? 'active' : ''}">Our Story</a>
          <a href="faq.html" class="${currentPage === 'faq.html' ? 'active' : ''}">FAQ</a>
          <a href="blog.html" class="${currentPage === 'blog.html' ? 'active' : ''}">Blog</a>
        </nav>

        <div class="header-actions">
          <span id="authNavSlot"></span>
          <button class="cart-btn" id="openCartBtn" aria-label="Open shopping bag">
            Bag <span class="cart-badge" id="cartCount">0</span>
          </button>
          <a href="life-story-book.html" class="btn btn-primary btn-sm">Buy now</a>
          <button class="mobile-menu-toggle" id="mobileMenuBtn" aria-label="Toggle Menu">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <line x1="3" y1="6" x2="21" y2="6"></line>
              <line x1="3" y1="12" x2="21" y2="12"></line>
              <line x1="3" y1="18" x2="21" y2="18"></line>
            </svg>
          </button>
        </div>
      </div>
    </header>
  `;

  const FOOTER_HTML = `
    <footer class="site-footer">
      <div class="container">
        <div class="footer-top">
          <div class="footer-tagline">
            Recorded memories become a book of written stories.
          </div>
          <div>
            <form class="newsletter-form" id="footerNewsletterForm">
              <input type="email" placeholder="Enter your email" required aria-label="Email address" />
              <button type="submit">Subscribe</button>
            </form>
            <p class="newsletter-disclaimer">
              By providing your email, you agree to receive storytelling tips and updates from Momento. You can unsubscribe at any time.
            </p>
          </div>
        </div>

        <div class="footer-links-grid">
          <div class="footer-col">
            <h4>The Life Story Book</h4>
            <ul>
              <li><a href="life-story-book.html">The Life Story Book</a></li>
              <li><a href="index.html#how-it-works">How it works</a></li>
              <li><a href="index.html#inside-books">Inside our books</a></li>
              <li><a href="index.html#reviews">Reviews</a></li>
            </ul>
          </div>
          <div class="footer-col">
            <h4>The Baby Book of Firsts</h4>
            <ul>
              <li><a href="baby-book.html">The Baby Book of Firsts</a></li>
              <li><a href="baby-book.html#milestones">Weekly Prompts</a></li>
              <li><a href="baby-book.html#voice-qr">Voice QR Keepsakes</a></li>
            </ul>
          </div>
          <div class="footer-col">
            <h4>Ornaments</h4>
            <ul>
              <li><a href="ornaments.html">Personalized Photo Ornaments</a></li>
              <li><a href="ornaments.html#baby-first">Baby's First Christmas</a></li>
              <li><a href="ornaments.html#married">First Christmas Married</a></li>
              <li><a href="ornaments.html#travel">Family Travel Ornament</a></li>
            </ul>
          </div>
          <div class="footer-col">
            <h4>Company</h4>
            <ul>
              <li><a href="our-story.html">Our story</a></li>
              <li><a href="blog.html">Blog</a></li>
              <li><a href="faq.html">Frequently asked questions (FAQ)</a></li>
              <li><a href="contact.html">Contact us</a></li>
            </ul>
          </div>
          <div class="footer-col">
            <h4>Account & Legal</h4>
            <ul>
              <li><a href="login.html">Storyteller Login</a></li>
              <li><a href="profile.html">My profile</a></li>
              <li><a href="dashboard.html">My stories</a></li>
              <li><a href="orders.html">My orders</a></li>
              <li><a href="logout.html">Log out</a></li>
              <li><a href="privacy.html">Privacy Policy</a></li>
              <li><a href="terms.html">Terms of Service</a></li>
            </ul>
          </div>
        </div>

        <div class="footer-bottom">
          <div>&copy; ${new Date().getFullYear()} Momento Keepsakes Inc. All rights reserved.</div>
          <div class="footer-legal-links">
            <a href="privacy.html">Privacy Policy</a>
            <a href="terms.html">Terms of Service</a>
            <a href="contact.html">Support</a>
          </div>
        </div>
      </div>
    </footer>

    <div class="floating-promo" id="floatingPromo">
      <span>Get <span data-momento-promo-value>₹15</span> Off — Code HOLIDAY15</span>
      <button onclick="document.getElementById('floatingPromo').style.display='none'" aria-label="Dismiss">&times;</button>
    </div>

    <aside class="cart-drawer" id="cartDrawer" aria-hidden="true">
      <div class="cart-header">
        <h3>Your Keepsake Bag</h3>
        <button id="closeCartBtn" style="background:none;border:none;font-size:1.5rem;cursor:pointer;">&times;</button>
      </div>
      <div class="cart-items" id="cartItemsList"></div>
      <div style="border-top:1px solid var(--border-subtle);padding-top:16px;">
        <div style="display:flex;justify-content:space-between;font-weight:700;margin-bottom:14px;">
          <span>Total</span>
          <span id="cartTotal">$0.00</span>
        </div>
        <button class="btn btn-primary" style="width:100%;" onclick="window.momentoCheckout()">Proceed to Checkout</button>
      </div>
    </aside>
  `;

  // Inject Header and Footer
  const headerMount = document.getElementById("site-header-mount");
  const footerMount = document.getElementById("site-footer-mount");
  if (headerMount) headerMount.innerHTML = HEADER_HTML;
  if (footerMount) footerMount.innerHTML = FOOTER_HTML;

  // Mobile Menu Toggle
  const mobileBtn = document.getElementById("mobileMenuBtn");
  const mainNav = document.getElementById("mainNav");
  if (mobileBtn && mainNav) {
    mobileBtn.addEventListener("click", () => mainNav.classList.toggle("open"));
  }

  // Auth State Management (GitHub Pages client-side session)
  function renderAuthSlot() {
    const slot = document.getElementById("authNavSlot");
    if (!slot) return;
    let user = null;
    try { user = JSON.parse(localStorage.getItem("momento_user") || "null"); } catch (_) { localStorage.removeItem("momento_user"); }
    if (user && user.email) {
      const safeName = escapeHTML(user.name || "Storyteller");
      const safeEmail = escapeHTML(user.email);
      let avatar = "assets/images/default-avatar.svg";
      if (user.avatar_url) {
        try { const candidate = new URL(user.avatar_url, API_BASE_URL); if (["http:", "https:"].includes(candidate.protocol)) avatar = candidate.href; } catch (_) { /* Keep the default avatar. */ }
      }
      slot.innerHTML = `<div class="account-menu"><a href="profile.html" class="account-profile-link" title="Signed in as ${safeEmail}"><img class="account-avatar" src="${escapeHTML(avatar)}" alt="" onerror="this.onerror=null;this.src='assets/images/default-avatar.svg'" /><span>Hi, ${safeName}</span></a><button type="button" class="account-logout" id="headerLogoutButton">Log out</button></div>`;
      document.getElementById("headerLogoutButton")?.addEventListener("click", async (event) => {
        const button = event.currentTarget;
        button.disabled = true;
        button.textContent = "Signing out...";
        const token = localStorage.getItem("momento_token");
        try {
          if (token) await fetch(`${API_BASE_URL}/auth/logout/`, { method: "POST", headers: { Authorization: `Token ${token}` } });
        } catch (_) { /* Clear the local session even when the API is unavailable. */ }
        finally {
          localStorage.removeItem("momento_token");
          localStorage.removeItem("momento_user");
          window.location.href = "logout.html?complete=1";
        }
      });
    } else {
      slot.innerHTML = `<a href="login.html" class="nav-login-link">Log in</a>`;
    }
  }
  renderAuthSlot();

  // Shopping Bag State
  function getCart() {
    return JSON.parse(localStorage.getItem("momento_cart") || "[]");
  }

  function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, (char) => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]));
  }

  function saveCart(cart) {
    localStorage.setItem("momento_cart", JSON.stringify(cart));
    renderCart();
  }

  window.addToCart = function (title, price) {
    price = Number(window.MOMENTO_STORE_CONFIG.prices?.[title] || price);
    const cart = getCart();
    const existing = cart.find((i) => i.title === title);
    if (existing) {
      existing.qty += 1;
    } else {
      cart.push({ title, price, qty: 1 });
    }
    saveCart(cart);
    document.getElementById("cartDrawer")?.classList.add("open");
  };

  window.removeFromCart = function (index) {
    const cart = getCart();
    cart.splice(index, 1);
    saveCart(cart);
  };

  window.momentoCheckout = function () {
    const cart = getCart();
    if (!cart.length) {
      alert("Your keepsake bag is currently empty.");
      return;
    }
    const token = localStorage.getItem("momento_token");
    window.location.href = token ? "checkout.html" : "login.html?next=checkout.html";
  };

  function renderCart() {
    const cart = getCart();
    const countEl = document.getElementById("cartCount");
    const listEl = document.getElementById("cartItemsList");
    const totalEl = document.getElementById("cartTotal");
    if (!countEl || !listEl || !totalEl) return;

    const totalQty = cart.reduce((acc, item) => acc + item.qty, 0);
    const totalPrice = cart.reduce((acc, item) => acc + item.price * item.qty, 0);
    countEl.textContent = totalQty;
    totalEl.textContent = formatStoreMoney(totalPrice);

    if (!cart.length) {
      listEl.innerHTML = `<p style="color:var(--text-muted);text-align:center;margin-top:40px;">Your keepsake bag is empty.</p>`;
      return;
    }

    listEl.innerHTML = cart
      .map(
        (item, idx) => `
      <div class="cart-item">
        <div>
          <strong>${escapeHTML(item.title)}</strong>
          <div style="font-size:0.85rem;color:var(--text-muted);">${formatStoreMoney(window.MOMENTO_STORE_CONFIG.prices?.[item.title] || item.price)} &times; ${Number(item.qty)}</div>
        </div>
        <button onclick="window.removeFromCart(${idx})" style="background:none;border:none;color:var(--burgundy);cursor:pointer;font-size:0.85rem;">Remove</button>
      </div>
    `
      )
      .join("");
  }
  renderCart();
  fetch(`${API_BASE_URL}/store/config/`, { cache: "no-store" }).then((response) => response.ok ? response.json() : null).then((config) => {
    if (!config) return;
    window.MOMENTO_STORE_CONFIG = config;
    const cart = getCart().map((item) => ({ ...item, price: Number(config.prices?.[item.title] || item.price) }));
    saveCart(cart);
    document.querySelectorAll("[data-momento-product-price]").forEach((element) => {
      const title = element.dataset.momentoProductPrice;
      const price = config.prices?.[title];
      if (price != null) element.textContent = formatStoreMoney(price);
    });
    document.querySelectorAll(".product-price s").forEach((element) => { element.hidden = config.currency !== "USD"; });
    document.querySelectorAll("[data-momento-promo-value]").forEach((element) => { element.textContent = formatStoreMoney(15); });
    document.querySelectorAll("[data-momento-product-button]").forEach((element) => {
      const title = element.dataset.momentoProductButton;
      const price = config.prices?.[title];
      if (price != null && title.includes("Life Story Book")) element.innerHTML = `Add to Bag &mdash; ${formatStoreMoney(price)}`;
      if (price != null && title.includes("Baby Book")) element.innerHTML = `Add to Bag &mdash; ${formatStoreMoney(price)}`;
    });
    renderCart();
  }).catch(() => {});

  document.getElementById("openCartBtn")?.addEventListener("click", () => {
    document.getElementById("cartDrawer")?.classList.add("open");
  });
  document.getElementById("closeCartBtn")?.addEventListener("click", () => {
    document.getElementById("cartDrawer")?.classList.remove("open");
  });

  // Newsletter handler
  document.getElementById("footerNewsletterForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const button = form.querySelector("button[type=submit], button:not([type])");
    const input = form.querySelector("input[type=email]");
    let feedback = form.parentElement.querySelector(".newsletter-feedback");
    if (!feedback) { feedback = document.createElement("p"); feedback.className = "newsletter-feedback"; feedback.setAttribute("role", "status"); form.insertAdjacentElement("afterend", feedback); }
    if (button) { button.disabled = true; button.dataset.originalText = button.textContent; button.textContent = "Subscribing..."; }
    try {
      const response = await fetch(`${API_BASE_URL}/newsletter/`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email: input.value.trim() }) });
      const result = await response.json();
      if (!response.ok) throw new Error(result.message || "Subscription failed. Please try again.");
      feedback.textContent = result.message; feedback.setAttribute("role", "status"); form.reset();
    } catch (error) { feedback.textContent = error.message || "Unable to subscribe right now."; feedback.setAttribute("role", "alert"); }
    finally { if (button) { button.disabled = false; button.textContent = button.dataset.originalText; } }
  });

  // FAQ Accordion Handler
  document.querySelectorAll(".faq-question").forEach((btn) => {
    btn.addEventListener("click", () => {
      const item = btn.closest(".faq-item");
      item.classList.toggle("open");
      const icon = btn.querySelector(".faq-icon");
      if (icon) icon.textContent = item.classList.contains("open") ? "−" : "+";
    });
  });

  // Simulated Voice QR Audio Player
  const playBtn = document.getElementById("demoVoicePlayBtn");
  const progressBar = document.getElementById("demoVoiceProgress");
  let playing = false;
  let timer = null;
  let pct = 35;

  if (playBtn && progressBar) {
    playBtn.addEventListener("click", () => {
      playing = !playing;
      playBtn.textContent = playing ? "❚❚" : "▶";
      if (playing) {
        timer = setInterval(() => {
          pct = pct >= 100 ? 0 : pct + 2;
          progressBar.style.width = pct + "%";
        }, 250);
      } else {
        clearInterval(timer);
      }
    });
  }
})();
