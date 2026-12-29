(() => {
  "use strict";

  const menu = JSON.parse(document.getElementById("menuData")?.textContent || "[]");
  const restaurants = JSON.parse(document.getElementById("restaurantData")?.textContent || "[]");
  const menuById = new Map(menu.map(item => [item.id, item]));
  const cart = new Map();
  const $ = id => document.getElementById(id);

  let activeRestaurant = "all";
  let toastTimer;
  let isSubmitting = false;

  const money = value => new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0
  }).format(value);

  /*
   * Restaurant-specific food photography.
   * Photos are served by Unsplash; a restaurant's dishes use
   * different images selected deterministically from its photo set.
   */
  const restaurantPhotos = {
    "spice-route": [
      "photo-1585937421612-70a008356fbe",
      "photo-1546833999-b9f581a1996d",
      "photo-1565557623262-b51c2513a641",
      "photo-1547592180-85f173990554"
    ],
    "pizza-parlour": [
      "photo-1571407970349-bc81e7e96d47",
      "photo-1513104890138-7c749659a591",
      "photo-1579751626657-72bc17010498",
      "photo-1473093295043-cdd812d0e601"
    ],
    "burger-barn": [
      "photo-1568901346375-23c9450c58cd",
      "photo-1550547660-d9450f859349",
      "photo-1561758033-d89a9ad46330",
      "photo-1573080496219-bb080dd4f877"
    ],
    "wok-express": [
      "photo-1569718212165-3a8278d5f624",
      "photo-1585032226651-759b368d7246",
      "photo-1512058564366-18510be2db19",
      "photo-1548507200-7a6e1aef9a8a"
    ],
    "south-spoon": [
      "photo-1630384060421-cb20d0e0649d",
      "photo-1589301760014-d929f3979dbc",
      "photo-1601050690597-df0568f70950",
      "photo-1547592180-85f173990554"
    ],
    "biryani-house": [
      "photo-1563379091339-03246963d96c",
      "photo-1589302168068-964664d93dc0",
      "photo-1565557623262-b51c2513a641",
      "photo-1596797038530-2c107229654b"
    ],
    "sweet-treats": [
      "photo-1578985545062-69928b1d9587",
      "photo-1563805042-7684c019e1cb",
      "photo-1551024506-0bccd828d307",
      "photo-1572490122747-3968b75cc699"
    ]
  };

  const fallbackPhotos = [
    "photo-1546069901-ba9599a7e63c",
    "photo-1565299624946-b28f40a0ae38",
    "photo-1540189549336-e6e99c3679fe"
  ];

  function hashString(value) {
    let hash = 0;
    for (let i = 0; i < value.length; i++) {
      hash = (hash * 31 + value.charCodeAt(i)) | 0;
    }
    return Math.abs(hash);
  }

  function photoUrl(photoId, width = 800) {
    return `https://images.unsplash.com/${photoId}?auto=format&fit=crop&w=${width}&q=85`;
  }

  function assignFoodImages() {
    document.querySelectorAll(".food-image").forEach(image => {
      const id = image.dataset.foodId;
      const item = menuById.get(id);
      if (!item) return;

      const photos = restaurantPhotos[item.restaurant_id] || fallbackPhotos;
      const index = hashString(id) % photos.length;

      const orderedPhotos = [
        ...photos.slice(index),
        ...photos.slice(0, index),
        ...fallbackPhotos
      ];

      image.dataset.photoOptions = JSON.stringify(orderedPhotos);
      image.dataset.photoAttempt = "0";
      image.src = photoUrl(orderedPhotos[0]);
      image.alt = item.name;

      image.addEventListener("error", () => {
        const options = JSON.parse(image.dataset.photoOptions || "[]");
        const next = Number(image.dataset.photoAttempt || "0") + 1;

        if (next < options.length) {
          image.dataset.photoAttempt = String(next);
          image.src = photoUrl(options[next]);
        } else {
          image.classList.add("food-image-unavailable");
          image.removeAttribute("src");
        }
      });
    });
  }

  function toast(message, kind = "success") {
    const el = $("toast");
    if (!el) return;

    el.textContent = message;
    el.className = `toast show ${kind}`;

    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 2800);
  }

  function cartCount() {
    return [...cart.values()].reduce((sum, qty) => sum + qty, 0);
  }

  function subtotal() {
    return [...cart.entries()].reduce(
      (sum, [id, qty]) => sum + (menuById.get(id)?.price || 0) * qty,
      0
    );
  }

  /*
   * Keep each menu card's Add button and quantity selector
   * synchronized with the central cart Map.
   */
  function renderCardQuantities() {
    menu.forEach(item => {
      const quantity = cart.get(item.id) || 0;
      const addButton = document.querySelector(`[data-card-cart="${item.id}"] .add-button`);
      const quantityBox = document.querySelector(`[data-card-quantity="${item.id}"]`);
      const quantityValue = document.querySelector(`[data-quantity-value="${item.id}"]`);

      if (quantityValue) quantityValue.textContent = quantity;
      if (addButton) addButton.classList.toggle("hidden", quantity > 0);
      if (quantityBox) quantityBox.classList.toggle("hidden", quantity === 0);

      const plusButton = quantityBox?.querySelector('[data-quantity-change="1"]');
      if (plusButton) plusButton.disabled = quantity >= 20;
    });
  }

  function renderCart() {
    const items = $("cartItems");
    const count = cartCount();
    const sub = subtotal();
    const fee = count ? (sub >= 499 ? 0 : 30) : 0;

    $("cartCount").textContent = count;
    $("cartSummary").textContent = count
      ? `${count} item${count === 1 ? "" : "s"} in your bag`
      : "Nothing in your bag just yet.";

    $("subtotal").textContent = money(sub);
    $("deliveryFee").textContent = fee ? money(fee) : (count ? "FREE" : money(0));
    $("grandTotal").textContent = money(sub + fee);
    $("placeOrderButton").disabled = count === 0 || isSubmitting;

    renderCardQuantities();

    if (!count) {
      items.innerHTML = `
        <div class="cart-empty">
          <span>🍽️</span>
          <strong>Your cart is taking a little nap.</strong>
          <small>Add something delicious from the menu above.</small>
        </div>`;
      return;
    }

    items.replaceChildren();

    for (const [id, qty] of cart) {
      const item = menuById.get(id);
      if (!item) continue;

      const row = document.createElement("div");
      row.className = "cart-item";

      const details = document.createElement("div");
      details.className = "cart-item-details";

      const name = document.createElement("strong");
      name.textContent = item.name;

      const restaurant = document.createElement("small");
      restaurant.textContent = item.restaurant_name || "BiteBox";

      const price = document.createElement("small");
      price.textContent = `${money(item.price)} each`;

      details.append(name, restaurant, price);

      const controls = document.createElement("div");
      controls.className = "quantity-control";

      const minus = document.createElement("button");
      minus.type = "button";
      minus.textContent = "−";
      minus.setAttribute("aria-label", `Remove one ${item.name}`);
      minus.addEventListener("click", () => setQuantity(id, qty - 1));

      const quantity = document.createElement("span");
      quantity.textContent = qty;

      const plus = document.createElement("button");
      plus.type = "button";
      plus.textContent = "+";
      plus.disabled = qty >= 20;
      plus.setAttribute("aria-label", `Add one ${item.name}`);
      plus.addEventListener("click", () => setQuantity(id, qty + 1));

      controls.append(minus, quantity, plus);

      const total = document.createElement("strong");
      total.className = "cart-line-total";
      total.textContent = money(item.price * qty);

      row.append(details, controls, total);
      items.append(row);
    }
  }

  function setQuantity(id, quantity) {
    if (!menuById.has(id)) return;

    if (quantity <= 0) {
      cart.delete(id);
    } else {
      cart.set(id, Math.min(quantity, 20));
    }

    renderCart();
  }

  function addToCart(id) {
    const item = menuById.get(id);
    if (!item) {
      toast("This menu item is unavailable.", "error");
      return;
    }

    const currentQuantity = cart.get(id) || 0;

    if (currentQuantity >= 20) {
      toast("You can add up to 20 of each item.", "error");
      return;
    }

    setQuantity(id, currentQuantity + 1);
    toast(`${item.name} added to your cart`);
  }

  function updateActiveFilters() {
    document.querySelectorAll("[data-restaurant-filter]").forEach(button => {
      const selected = button.dataset.restaurantFilter === activeRestaurant;
      button.classList.toggle("selected", selected);
      button.classList.toggle("restaurant-card-active", selected);
      button.setAttribute("aria-pressed", String(selected));
    });
  }

  function updateMenuHeading(visibleCount) {
    const restaurant = restaurants.find(item => item.id === activeRestaurant);

    $("menuHeading").textContent = restaurant
      ? restaurant.name
      : "A little bit of everything.";

    $("menuSubheading").textContent = restaurant
      ? `${restaurant.description} Explore its menu below.`
      : "Explore all the flavours waiting for you.";

    $("menuResultCount").textContent =
      `${visibleCount} dish${visibleCount === 1 ? "" : "es"} to discover`;
  }

  function filterMenu() {
    const query = ($("menuSearch").value || "").trim().toLowerCase();
    let visible = 0;

    document.querySelectorAll(".food-card").forEach(card => {
      const item = menuById.get(card.dataset.id);

      const matchesText =
        card.dataset.name.includes(query) ||
        card.dataset.restaurantName.includes(query) ||
        card.dataset.category.includes(query) ||
        (item?.description || "").toLowerCase().includes(query);

      const matchesRestaurant =
        activeRestaurant === "all" ||
        card.dataset.restaurant === activeRestaurant;

      const matches = matchesText && matchesRestaurant;
      card.classList.toggle("hidden", !matches);

      if (matches) visible++;
    });

    $("noResults").classList.toggle("hidden", visible > 0);
    updateMenuHeading(visible);
    updateActiveFilters();
  }

  function sortMenu() {
    const grid = $("menuGrid");
    const cards = [...grid.querySelectorAll(".food-card")];
    const sort = $("sortMenu").value;

    cards.sort((a, b) => {
      if (sort === "low") return Number(a.dataset.price) - Number(b.dataset.price);
      if (sort === "high") return Number(b.dataset.price) - Number(a.dataset.price);
      if (sort === "name") return a.dataset.name.localeCompare(b.dataset.name);

      return menu.findIndex(item => item.id === a.dataset.id) -
        menu.findIndex(item => item.id === b.dataset.id);
    });

    cards.forEach(card => grid.append(card));
    filterMenu();
  }

  function selectRestaurant(id, scrollToMenu = false) {
    activeRestaurant = id;
    filterMenu();

    if (scrollToMenu) {
      $("menu").scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  // Delegated click handlers work after sorting and filtering.
  $("menuGrid").addEventListener("click", event => {
    const addButton = event.target.closest("[data-add]");
    if (addButton) {
      addToCart(addButton.dataset.add);
      return;
    }

    const quantityButton = event.target.closest("[data-quantity-change]");
    if (quantityButton) {
      const id = quantityButton.dataset.quantityId;
      const delta = Number(quantityButton.dataset.quantityChange);
      setQuantity(id, (cart.get(id) || 0) + delta);
    }
  });

  document.querySelectorAll("[data-restaurant-filter]").forEach(button => {
    button.addEventListener("click", () => {
      selectRestaurant(button.dataset.restaurantFilter, true);
    });
  });

  $("menuSearch").addEventListener("input", filterMenu);

  $("heroSearchForm").addEventListener("submit", event => {
    event.preventDefault();
    filterMenu();
    $("menu").scrollIntoView({ behavior: "smooth", block: "start" });
  });

  $("resetSearch").addEventListener("click", () => {
    $("menuSearch").value = "";
    $("sortMenu").value = "featured";
    activeRestaurant = "all";
    sortMenu();
    $("menu").scrollIntoView({ behavior: "smooth", block: "start" });
  });

  $("showAllButton").addEventListener("click", () => {
    $("menuSearch").value = "";
    activeRestaurant = "all";
    $("sortMenu").value = "featured";
    sortMenu();
  });

  $("sortMenu").addEventListener("change", sortMenu);

  $("cartJump").addEventListener("click", () => {
    $("cart").scrollIntoView({ behavior: "smooth", block: "start" });
  });

  $("continueShopping").addEventListener("click", () => {
    $("menu").scrollIntoView({ behavior: "smooth", block: "start" });
  });

  $("checkoutForm").addEventListener("submit", async event => {
    event.preventDefault();
    if (isSubmitting) return;

    const customerName = $("customerName").value.trim();

    if (customerName.length < 2) {
      toast("Please enter your name (at least 2 characters).", "error");
      $("customerName").focus();
      return;
    }

    if (!cart.size) {
      toast("Add at least one item to your cart.", "error");
      return;
    }

    const button = $("placeOrderButton");
    isSubmitting = true;
    button.disabled = true;
    button.innerHTML = '<span class="spinner"></span> Placing your order…';

    try {
      const response = await fetch("/api/orders", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          customer_name: customerName,
          items: [...cart.entries()].map(([id, quantity]) => ({ id, quantity }))
        })
      });

      const responseText = await response.text();
      let data;

      try {
        data = JSON.parse(responseText);
      } catch {
        console.error("Server returned non-JSON:", responseText);
        throw new Error(
          `Server returned an unexpected response (HTTP ${response.status}). Check the Flask terminal.`
        );
      }

      if (!response.ok) {
        throw new Error(data.error || `Order failed (HTTP ${response.status}).`);
      }

      if (!data.success || !data.order_id) {
        throw new Error(data.error || "The server did not confirm the order.");
      }

      cart.clear();
      renderCart();

      const result = $("result");
      result.replaceChildren();

      const success = document.createElement("div");
      success.className = "order-success";

      const icon = document.createElement("span");
      icon.textContent = "🎉";

      const heading = document.createElement("h3");
      heading.textContent = "Your order is in!";

      const message = document.createElement("p");
      message.textContent =
        `Order ${data.order_id} has been placed. Your order subtotal is ${money(data.total_amount)}.`;

      const track = document.createElement("a");
      track.href = `/track?order=${encodeURIComponent(data.order_id)}`;
      track.textContent = "Track your order →";

      success.append(icon, heading, message, track);
      result.append(success);

      $("customerName").value = "";
      toast("Order placed successfully!");
      success.scrollIntoView({ behavior: "smooth", block: "nearest" });
    } catch (error) {
      console.error("Checkout failed:", error);
      toast(error.message || "Something went wrong. Please try again.", "error");
    } finally {
      isSubmitting = false;
      button.innerHTML = 'Place my order <span>→</span>';
      button.disabled = cartCount() === 0;
    }
  });

  $("trackForm").addEventListener("submit", event => {
    event.preventDefault();
    const id = $("trackOrderId").value.trim();
    if (id) window.location.href = `/track?order=${encodeURIComponent(id)}`;
  });

  $("year").textContent = new Date().getFullYear();

  const params = new URLSearchParams(window.location.search);
  if (params.get("order")) $("trackOrderId").value = params.get("order");

  assignFoodImages();
  renderCart();
  filterMenu();
})();
