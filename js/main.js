// =========================================
// ROKIBELLE COLLECTIONS
// MAIN JAVASCRIPT
// =========================================
let WHATSAPP_NUMBER = "2349160215618";
console.log("Rokibelle Collections website loaded.");

/* =========================================
   MOBILE NAVIGATION
========================================= */

const mobileMenuButton = document.querySelector(".mobile-menu-button");

const mobileNavigation = document.querySelector(".mobile-navigation");

if (mobileMenuButton && mobileNavigation) {
  mobileMenuButton.addEventListener("click", () => {
    mobileNavigation.classList.toggle("open");

    mobileMenuButton.classList.toggle("open");

    mobileMenuButton.setAttribute(
      "aria-expanded",
      mobileNavigation.classList.contains("open"),
    );
  });
}

/* =========================================
   SEARCH
========================================= */

const searchTrigger = document.querySelector(".search-trigger");

const searchOverlay = document.querySelector(".search-overlay");

const searchClose = document.querySelector(".search-close");

const searchForms = document.querySelectorAll(".search-form");

const accountTriggers = document.querySelectorAll(".account-trigger");

const accountDialog = document.createElement("dialog");

accountDialog.className = "account-dialog";
accountDialog.innerHTML = `
    <div class="account-dialog-content">
        <button type="button" class="account-dialog-close" aria-label="Close account dialog">×</button>
        <p class="section-eyebrow">ROKIBELLE COLLECTIONS</p>
        <h2>Account features coming soon</h2>
        <p>Sign in, saved details and order history will be available when the customer account system is connected.</p>
    </div>
`;

document.body.appendChild(accountDialog);

accountTriggers.forEach((trigger) => {
  trigger.addEventListener("click", () => {
    accountDialog.showModal();
  });
});

accountDialog.addEventListener("click", (event) => {
  if (
    event.target === accountDialog ||
    event.target.closest(".account-dialog-close")
  ) {
    accountDialog.close();
  }
});

if (searchTrigger && searchOverlay) {
  searchTrigger.addEventListener("click", () => {
    searchOverlay.classList.add("open");

    searchOverlay.setAttribute("aria-hidden", "false");

    const input = searchOverlay.querySelector("input");

    if (input) {
      setTimeout(() => input.focus(), 300);
    }
  });
}

if (searchClose && searchOverlay) {
  searchClose.addEventListener("click", () => {
    searchOverlay.classList.remove("open");

    searchOverlay.setAttribute("aria-hidden", "true");
  });
}

searchForms.forEach((form) => {
  form.addEventListener("submit", (event) => {
    event.preventDefault();

    const input = form.querySelector("input");
    const query = input?.value.trim();

    if (!query) return;

    window.location.href = `shop.html?search=${encodeURIComponent(query)}`;
  });
});

document.querySelectorAll(".search-suggestions button").forEach((button) => {
  button.addEventListener("click", () => {
    const form = button
      .closest(".search-overlay")
      ?.querySelector(".search-form");
    const input = form?.querySelector("input");

    if (!form || !input) return;

    input.value = button.textContent.trim();
    form.requestSubmit();
  });
});

/*
    Close search with Escape
*/

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && searchOverlay) {
    searchOverlay.classList.remove("open");

    searchOverlay.setAttribute("aria-hidden", "true");
  }
});

/* =========================================
   SHOP FILTERING
========================================= */

const shopProductGrid = document.querySelector(".shop-product-grid");

const visibleProductCount = document.querySelector("#visible-product-count");

const shopCategoryFilters = document.querySelector("#shop-category-filters");

const sortProducts = document.querySelector("#sort-products");

let shopCategories = [
  { slug: "jewelry", label: "Jewelry" },
  { slug: "beauty", label: "Beauty" },
  { slug: "fragrance", label: "Fragrance" },
  { slug: "watches", label: "Watches" },
  { slug: "gifts", label: "Gifts" },
  { slug: "accessories", label: "Accessories" },
  { slug: "other", label: "Other products" },
];

async function loadPublicCategories() {
  try {
    const response = await fetch("/api/categories/");
    if (!response.ok) {
      throw new Error(`Category API returned ${response.status}.`);
    }
    const result = await response.json();
    if (!Array.isArray(result.categories)) return;

    shopCategories = result.categories.map((category) => ({
      slug: category.slug,
      label: category.name,
      image: category.image,
    }));
    selectedShopCategory = shopCategories.some(
      ({ slug }) => slug === categoryQuery,
    )
      ? categoryQuery
      : "";
    selectedShopSubcategory = selectedShopCategory ? subcategoryQuery : "";

    const categoryGrid = document.querySelector(".category-grid");
    if (!categoryGrid) return;

    const existingCards = new Map(
      Array.from(categoryGrid.querySelectorAll(".category-card")).map((card) => [
        card.dataset.category,
        card,
      ]),
    );
    categoryGrid.replaceChildren();

    shopCategories.forEach((category, index) => {
      const card =
        existingCards.get(category.slug) || createHomepageCategoryCard(category.slug);
      card.dataset.category = category.slug;
      card.href = `shop.html?category=${encodeURIComponent(category.slug)}`;
      card.classList.add(`category-${category.slug}`);

      const content = card.querySelector(".category-content");
      const title = content?.querySelector("h3");
      const description = content?.querySelector(".category-description");
      const link = content?.querySelector(".category-link");
      const number = content?.querySelector(":scope > span:first-child");
      if (title) title.textContent = category.label;
      if (description && !existingCards.has(category.slug)) {
        description.textContent = `Explore ${category.label.toLowerCase()} in our collection.`;
      }
      if (link) link.textContent = `Shop ${category.label} →`;
      if (number) number.textContent = String(index + 1).padStart(2, "0");
      if (category.image) {
        card.style.backgroundImage =
          `linear-gradient(180deg, #1d171333, #1d171399), url("${category.image}")`;
        card.style.backgroundSize = "cover";
        card.style.backgroundPosition = "center";
      }
      categoryGrid.appendChild(card);
    });
  } catch (error) {
    console.error("Unable to load store categories:", error);
  }
}

function createHomepageCategoryCard(slug) {
  const card = document.createElement("a");
  card.className = "category-card";

  const overlay = document.createElement("div");
  overlay.className = "category-overlay";
  card.appendChild(overlay);

  const content = document.createElement("div");
  content.className = "category-content";
  const number = document.createElement("span");
  const title = document.createElement("h3");
  const description = document.createElement("p");
  description.className = "category-description";
  const link = document.createElement("span");
  link.className = "category-link";
  const status = document.createElement("span");
  status.className = "category-status";
  status.hidden = true;
  status.textContent = "Coming soon";
  content.append(number, title, description, link, status);
  card.appendChild(content);
  return card;
}

async function loadPublicStoreContent() {
  try {
    const response = await fetch("/api/store-content/", { cache: "no-store" });
    if (!response.ok) {
      throw new Error(`Store content API returned ${response.status}.`);
    }
    const content = await response.json();
    const threshold = Number(content.free_delivery_threshold);
    let announcement = content.announcement || "";
    if (Number.isFinite(threshold) && /free delivery/i.test(announcement)) {
      announcement = announcement.replace(
        /₦\s?[\d,]+(?:\.\d{1,2})?/g,
        `₦${threshold.toLocaleString("en-NG")}`,
      );
    }
    document.querySelectorAll("[data-store-announcement]").forEach((element) => {
      element.textContent = announcement;
      element.hidden = !announcement;
    });

    document.querySelectorAll(".announcement-bar").forEach((bar) => {
      [
        ["promotional_message", "store-promotion-message"],
        ["availability_notice", "store-availability-notice"],
      ].forEach(([field, className]) => {
        let element = bar.querySelector(`.${className}`);
        if (!content[field]) {
          element?.remove();
          return;
        }
        if (!element) {
          element = document.createElement("span");
          element.className = className;
          bar.appendChild(element);
        }
        element.textContent = content[field];
      });
    });

    document.querySelectorAll("[data-store-free-delivery]").forEach((element) => {
      if (Number.isFinite(threshold)) {
        element.textContent =
          `Free delivery on orders over ₦${threshold.toLocaleString("en-NG")}.`;
        element.hidden = false;
      }
    });

    document.querySelectorAll("[data-store-delivery-information]").forEach((element) => {
      element.textContent = content.delivery_information || "";
      element.hidden = !content.delivery_information;
    });
    document.querySelectorAll("[data-store-phone]").forEach((element) => {
      element.hidden = !content.contact_phone;
      if (content.contact_phone) {
        element.href = `tel:${content.contact_phone.replace(/[^\d+]/g, "")}`;
        const value = element.querySelector("[data-contact-value]");
        if (value) value.textContent = content.contact_phone;
        else element.textContent = content.contact_phone;
      }
    });
    document.querySelectorAll("[data-store-email]").forEach((element) => {
      element.hidden = !content.contact_email;
      if (content.contact_email) {
        element.href = `mailto:${content.contact_email}`;
        const value = element.querySelector("[data-contact-value]");
        if (value) value.textContent = content.contact_email;
        else element.textContent = content.contact_email;
      }
    });
    document.querySelectorAll("[data-store-instagram]").forEach((element) => {
      element.hidden = !content.instagram_url;
      if (content.instagram_url) element.href = content.instagram_url;
    });

    const heroTitle = document.querySelector("[data-store-hero-title]");
    const heroSubtitle = document.querySelector("[data-store-hero-subtitle]");
    const heroImage = document.querySelector("[data-store-hero-image]");
    const heroCaption = document.querySelector("[data-store-hero-caption]");
    if (heroTitle && content.hero_title) heroTitle.textContent = content.hero_title;
    if (heroSubtitle && content.hero_subtitle) {
      heroSubtitle.textContent = content.hero_subtitle;
    }
    if (heroImage && content.hero_image) heroImage.src = content.hero_image;
    if (heroCaption && content.hero_caption) {
      heroCaption.textContent = content.hero_caption;
    }
    if (/^\d{8,20}$/.test(content.whatsapp_number || "")) {
      WHATSAPP_NUMBER = content.whatsapp_number;
    }
    document.querySelectorAll("[data-store-whatsapp]").forEach((element) => {
      element.href = `https://wa.me/${WHATSAPP_NUMBER}`;
      element.target = "_blank";
      element.rel = "noopener noreferrer";
    });
  } catch (error) {
    console.error("Unable to load store content:", error);
  }
}

const categoryQuery =
  new URLSearchParams(window.location.search)
    .get("category")
    ?.trim()
    .toLowerCase() || "";

const subcategoryQuery =
  new URLSearchParams(window.location.search)
    .get("subcategory")
    ?.trim() || "";

let selectedShopCategory = shopCategories.some(
  ({ slug }) => slug === categoryQuery,
)
  ? categoryQuery
  : "";

let selectedShopSubcategory = selectedShopCategory ? subcategoryQuery : "";

const searchQuery =
  new URLSearchParams(window.location.search)
    .get("search")
    ?.trim()
    .toLowerCase() || "";

const localProductImages = {
  "gold-anchor-pendant-necklace": "/images/Necklaces/IMG_2584.PNG",
  "gold-silver-bracelet": "/images/Bracelet/IMG_2566.JPG",
  "gold-chain-bracelet": "/images/Bracelet/IMG_2589.PNG",
  "earring-collection": "/images/Earring/Cute%20earring%20board.JPG",
  "minimalist-jewelry-set": "/images/Minimalist%20Jewelry.JPG",
  "decorative-nail-collection": "/images/Nails/WhatsApp%20Image%202026-12-07%20at%2012.46.09.jpeg",
  "fashion-wristwatch": "/images/Watches/WhatsApp%20Image%202026-12-06%20at%2011.34.56.jpeg",
  "red-strap-wristwatch": "/images/Watches/IMG_2591.PNG",
  "black-strap-wristwatch": "/images/Watches/IMG_2592.PNG",
  "gold-floral-leg-chain": "/images/Leg%20chains/IMG_2586.PNG",
  "silver-pendant-necklace": "/images/Necklaces/WhatsApp%20Image%202026-12-06%20at%2015.12.31.jpeg",
  "acrylic-bangles": "/images/Bracelet/WhatsApp%20Image%202026-12-01%20at%2018.24.26.jpeg",
};

function hasProductPrice(product) {
  return product.price !== null && product.price !== undefined && product.price !== "";
}

function formatProductPrice(price) {
  if (price === null || price === undefined || price === "") {
    return "Price coming soon";
  }
  return `₦${Number(price).toLocaleString("en-NG")}`;
}

function canPurchaseProduct(product) {
  return (
    product.availability === "ready_stock" &&
    hasProductPrice(product) &&
    Number.isFinite(Number(product.price)) &&
    Number(product.stock) > 0
  );
}

function quickAddMarkup(product) {
  if (
    product.availability === "pre_order" ||
    product.availability === "preorder"
  ) {
    return `
      <button class="quick-add preorder-button" type="button">
        PRE-ORDER
      </button>
    `;
  }
  if (
    product.availability === "confirm" ||
    product.availability === "confirma_availability"
  ) {
   return `
  <button class="quick-add enquiry-button" type="button">
    ENQUIRE ON WHATSAPP
  </button>
`;
  }
  if (canPurchaseProduct(product)) {
    return '<button class="quick-add" type="button">QUICK ADD</button>';
  }
   return `
    <button class="quick-add" type="button" disabled>
      ${hasProductPrice(product) ? "OUT OF STOCK" : "PRICE COMING SOON"}
    </button>
  `;
}

function availabilityMarkup(product) {
    const badges = {
        ready_stock: `
            <span class="availability-badge availability-badge--ready">
                READY STOCK
            </span>
        `,
        preorder: `
            <span class="availability-badge availability-badge--preorder">
                PRE-ORDER
            </span>
        `,
        confirm: `
            <span class="availability-badge availability-badge--confirm">
                CONFIRM AVAILABILITY
            </span>
        `,
        unavailable: `
            <span class="availability-badge availability-badge--unavailable">
                UNAVAILABLE
            </span>
        `
    };

    const availabilityAliases = {
        pre_order: "preorder",
        confirma_availability: "confirm",
    };
    const availability =
        availabilityAliases[product.availability] || product.availability;

    return badges[availability] || "";
}

async function loadHomepageProducts() {
  console.log("Loadinghomepage products...");
  const grids = document.querySelectorAll(".product-grid");
  if (!grids.length) return;
  const homepageProductsStatus = document.querySelector(
    "#homepage-products-status",
  );
  grids.forEach((grid) => {
    grid.hidden = true;
  });

  const relatedProductsStatus = document.querySelector(
    "#related-products-status",
  );
  const isProductPage = Boolean(
    document.querySelector(".product-detail-info"),
  );
  const selectedProductSlug = isProductPage
    ? new URLSearchParams(window.location.search).get("product")
    : null;

  try {
    await loadPublicCategories();
    const response = await fetch("/api/products/?featured_first=1");
    if (!response.ok) {
      throw new Error(`Product API returned ${response.status}.`);
    }

    const result = await response.json();
    const products = Array.isArray(result.products) ? result.products : [];
    updateHomepageCategoryAvailability(products);
    const visibleProducts = selectedProductSlug
      ? products.filter((product) => product.slug !== selectedProductSlug)
      : products;

    if (!visibleProducts.length) {
      const emptyStatus = relatedProductsStatus || homepageProductsStatus;
      if (emptyStatus) {
        emptyStatus.textContent = relatedProductsStatus
          ? "There are no other products to show right now."
          : "New arrivals are on their way. Please check back soon.";
        emptyStatus.hidden = false;
      }
      return;
    }

    grids.forEach((grid, gridIndex) => {
      const start = gridIndex * 4;
      const gridProducts = visibleProducts.slice(start, start + 4);
      if (!gridProducts.length) return;

      grid.innerHTML = gridProducts.map((product) => {
        const image = product.image || localProductImages[product.slug] || "";
        const price = hasProductPrice(product) ? Number(product.price) : "";
        const category = (product.category || "product").toUpperCase();
        console.log("Product availability:", product.name, product.availability);
        const imageMarkup = image
          ? `<img class="product-image-photo" src="${image}" alt="${product.name}" loading="lazy">`
          : `<div class="product-image-placeholder">${category}</div>`;

        return `
          <article class="product-card" data-id="${product.id}" data-name="${product.name}" data-price="${price}" data-stock="${product.stock}" data-category="${product.category}" data-image="${image}">
            <div class="product-image">
              <a href="product.html?product=${encodeURIComponent(product.slug)}" class="product-image-link" aria-label="View ${product.name}">
                <span class="product-badge">${gridIndex === 1 ? "MORE TO LOVE" : "IN THE SHOP"}</span>
                ${imageMarkup}
              </a>
              ${availabilityMarkup(product)}
              <button class="wishlist-button" type="button" aria-label="Add ${product.name} to wishlist" ${hasProductPrice(product) ? "" : "disabled"}>♡</button>
              ${quickAddMarkup(product)}
            </div>
            <div class="product-info">
              <p class="product-category">${category}</p>
              <a href="product.html?product=${encodeURIComponent(product.slug)}" class="product-title-link">
                <h3>${product.name}</h3>
              </a>
              <p class="product-price">${formatProductPrice(product.price)}</p>
            </div>
          </article>
        `;
      }).join("");
      grid.hidden = false;
    });

    if (relatedProductsStatus) {
      relatedProductsStatus.hidden = true;
    }
    if (homepageProductsStatus) {
      homepageProductsStatus.hidden = true;
    }

    updateWishlistButtons();
  } catch (error) {
    console.error("Unable to load homepage products:", error);
    showHomepageCategoryAvailabilityError();
    const errorStatus = relatedProductsStatus || homepageProductsStatus;
    if (errorStatus) {
      errorStatus.textContent = relatedProductsStatus
        ? "We couldn't load related products. Please try again later."
        : "New arrivals could not be loaded. Please try again later.";
      errorStatus.hidden = false;
    }
  }
}

function updateHomepageCategoryAvailability(products) {
  document.querySelectorAll(".category-card[data-category]").forEach((card) => {
    const hasProducts = products.some(
      (product) => product.category === card.dataset.category,
    );
    const status = card.querySelector(".category-status");
    const description = card.querySelector(".category-description");

    card.classList.toggle("category-coming-soon", !hasProducts);
    if (status) {
      status.hidden = hasProducts;
    }
    if (description && !hasProducts) {
      description.textContent = "No items just yet. Check back soon.";
    }
  });
}

function showHomepageCategoryAvailabilityError() {
  document.querySelectorAll(".category-card[data-category]").forEach((card) => {
    const status = card.querySelector(".category-status");
    const description = card.querySelector(".category-description");

    if (status) {
      status.textContent = "Availability unavailable";
      status.hidden = false;
    }
    if (description) {
      description.textContent = "We couldn't check availability. Try again soon.";
    }
  });
}

function updateVisibleProductCount() {
  if (!visibleProductCount) return;

  const visibleProducts = document.querySelectorAll(
    ".shop-product:not(.hidden)",
  );

  visibleProductCount.textContent = visibleProducts.length;
}

function matchesSearch(product, query) {
  if (!query) return true;

  const searchableText = [
    product.dataset.name,
    product.dataset.category,
    product.textContent,
  ]
    .filter(Boolean)
    .join(" ")
    .toLowerCase();

  return searchableText.includes(query);
}

function updateShopCategoryFilterStates() {
  if (!shopCategoryFilters) return;

  shopCategoryFilters
    .querySelectorAll(".shop-category-control")
    .forEach((control) => {
      const isSelected = control.dataset.category === selectedShopCategory;
      control.classList.toggle("is-active", isSelected);
      control
        .querySelector(".shop-subcategory-dropdown")
        ?.classList.toggle(
          "is-active",
          isSelected && Boolean(selectedShopSubcategory),
        );
    });

  shopCategoryFilters
    .querySelectorAll(".shop-category-button")
    .forEach((button) => {
      const isSelected = button.dataset.category === selectedShopCategory;
      button.classList.toggle("is-active", isSelected);
      button.setAttribute("aria-pressed", String(isSelected));
    });

  shopCategoryFilters
    .querySelectorAll(".shop-subcategory-option")
    .forEach((button) => {
      const isSelected =
        button.dataset.category === selectedShopCategory &&
        button.dataset.subcategory === selectedShopSubcategory;
      button.classList.toggle("is-active", isSelected);
      button.setAttribute("aria-pressed", String(isSelected));
    });
}

function populateShopCategoryFilters(products) {
  if (!shopCategoryFilters) return;

  shopCategoryFilters.replaceChildren();

  shopCategories.forEach(({ slug, label }) => {
    const categoryProducts = products.filter(
      (product) => product.category === slug,
    );
    if (!categoryProducts.length) return;

    const subcategories = [
      ...new Set(
        categoryProducts
          .map((product) => product.subcategory)
          .filter(Boolean),
      ),
    ].sort((a, b) => a.localeCompare(b));

    if (
      selectedShopCategory === slug &&
      selectedShopSubcategory &&
      !subcategories.includes(selectedShopSubcategory)
    ) {
      selectedShopSubcategory = "";
    }

    const control = document.createElement("div");
    control.className = "shop-category-control";
    control.dataset.category = slug;

    const categoryButton = document.createElement("button");
    categoryButton.className = "shop-category-button";
    categoryButton.type = "button";
    categoryButton.dataset.category = slug;
    categoryButton.setAttribute("aria-pressed", "false");
    categoryButton.textContent = label;
    control.appendChild(categoryButton);

    const details = document.createElement("details");
    details.className = "shop-subcategory-dropdown";
    details.addEventListener("toggle", () => {
      if (!details.open) return;

      shopCategoryFilters
        .querySelectorAll(".shop-subcategory-dropdown[open]")
        .forEach((openDropdown) => {
          if (openDropdown !== details) openDropdown.open = false;
        });
    });
    const summary = document.createElement("summary");
    summary.setAttribute("aria-label", `Show ${label} subcollections`);
    const menu = document.createElement("div");
    menu.className = "shop-subcategory-menu";

    if (subcategories.length) {
      subcategories.forEach((subcategory) => {
        const option = document.createElement("button");
        option.className = "shop-subcategory-option";
        option.type = "button";
        option.dataset.category = slug;
        option.dataset.subcategory = subcategory;
        option.setAttribute("aria-pressed", "false");
        option.textContent = subcategory;
        menu.appendChild(option);
      });
    } else {
      const emptyMessage = document.createElement("p");
      emptyMessage.className = "shop-subcategory-empty";
      emptyMessage.textContent = "No subcollections in this category.";
      menu.appendChild(emptyMessage);
    }

    details.append(summary, menu);
    control.appendChild(details);
    shopCategoryFilters.appendChild(control);
  });

  updateShopCategoryFilterStates();
}

function renderShopFilters() {
  const shopProducts = document.querySelectorAll(".shop-product");

  shopProducts.forEach((product) => {
    const categoryMatches =
      !selectedShopCategory ||
      product.dataset.category === selectedShopCategory;
    const subcategoryMatches =
      !selectedShopSubcategory ||
      product.dataset.subcategory === selectedShopSubcategory;
    const searchMatches = matchesSearch(product, searchQuery);

    product.classList.toggle(
      "hidden",
      !(categoryMatches && subcategoryMatches && searchMatches),
    );
  });

  updateVisibleProductCount();

  if (
    !shopProductGrid ||
    (!shopProducts.length && shopProductGrid.querySelector(".shop-loading")) ||
    shopProductGrid.querySelector(".shop-empty[data-error='true']")
  ) {
    return;
  }

  const visibleProducts = [...shopProducts].filter(
    (product) => !product.classList.contains("hidden"),
  );
  let emptyState = shopProductGrid.querySelector(".shop-empty");

  if (visibleProducts.length) {
    emptyState?.remove();
    return;
  }

  if (!emptyState) {
    emptyState = document.createElement("div");
    emptyState.className = "shop-empty";
    const heading = document.createElement("h3");
    const message = document.createElement("p");
    const link = document.createElement("a");
    link.href = "shop.html";
    link.textContent = "Clear filters";
    emptyState.append(heading, message, link);
    shopProductGrid.appendChild(emptyState);
  }

  const categoryHasProducts = [...shopProducts].some(
    (product) =>
      (!selectedShopCategory ||
        product.dataset.category === selectedShopCategory) &&
      (!selectedShopSubcategory ||
        product.dataset.subcategory === selectedShopSubcategory),
  );
  const heading = emptyState.querySelector("h3");
  const message = emptyState.querySelector("p");

  if (searchQuery) {
    heading.textContent = "No products match your search.";
    message.textContent = "Try another search or clear the filters.";
  } else if (selectedShopCategory && !categoryHasProducts) {
    heading.textContent = "Nothing in this selection just yet.";
    message.textContent = "Please check back soon.";
  } else {
    heading.textContent = "No products to show.";
    message.textContent = "Please check back soon.";
  }
}

shopCategoryFilters?.addEventListener("click", (event) => {
  if (!(event.target instanceof Element)) return;

  const categoryButton = event.target.closest(".shop-category-button");
  const subcategoryButton = event.target.closest(".shop-subcategory-option");
  const filterButton = categoryButton || subcategoryButton;
  if (!filterButton || !shopCategoryFilters.contains(filterButton)) return;

  const category = filterButton.dataset.category || "";
  if (categoryButton) {
    if (selectedShopCategory === category && !selectedShopSubcategory) {
      selectedShopCategory = "";
      selectedShopSubcategory = "";
    } else {
      selectedShopCategory = category;
      selectedShopSubcategory = "";
    }
  } else {
    const subcategory = filterButton.dataset.subcategory || "";
    selectedShopCategory = category;
    selectedShopSubcategory =
      selectedShopSubcategory === subcategory ? "" : subcategory;
    filterButton.closest("details").open = false;
  }

  updateShopCategoryFilterStates();
  renderShopFilters();
});

async function loadShopProducts() {
 
  if (!shopProductGrid) return;

  try {
    await loadPublicCategories();
    const response = await fetch("/api/products/");
    if (!response.ok) {
      throw new Error(`Product API returned ${response.status}.`);
    }

    const result = await response.json();
    const products = Array.isArray(result.products) ? result.products : [];

    console.log(
      "Shop product availability:",
      products.map(product => ({
        name: product.name,
        availability: product.availability
     }))
    );
    
    if (!products.length) {
      if (visibleProductCount) {
        visibleProductCount.textContent = "0";
      }
      shopProductGrid.innerHTML = `
        <div class="shop-empty">
          <h3>No products available yet.</h3>
          <p>Please check back soon.</p>
        </div>
      `;
      return;
    }
    

    shopProductGrid.innerHTML = products
      .map((product) => {
        const safeCategory = (product.category || "product").toUpperCase();
        const price = hasProductPrice(product) ? Number(product.price) : "";
        const productId = product.id || product.slug || product.name;
        const image = product.image || localProductImages[product.slug] || "";
        const imageMarkup = image
          ? `<img class="product-image-photo" src="${image}" alt="${product.name || "Product"}" loading="lazy">`
          : `<div class="product-image-placeholder">${safeCategory}</div>`;

        return `
          <article
            class="product-card shop-product"
            data-id="${productId}"
            data-category="${product.category || "product"}"
            data-price="${price}"
            data-stock="${product.stock}"
            data-subcategory="${product.subcategory || ""}"
            data-name="${product.name || "Product"}"
            data-image="${image}"
          >
            <div class="product-image">
             <a href="product.html?product=${encodeURIComponent(product.slug || product.name)}" class="product-image-link" aria-label="View ${product.name}">
                ${imageMarkup}
              </a>
              ${availabilityMarkup(product)}
              <button class="wishlist-button" type="button" aria-label="Add ${product.name} to wishlist" ${hasProductPrice(product) ? "" : "disabled"}>♡</button>
              ${quickAddMarkup(product)}
            </div>
            <div class="product-info">
              <p class="product-category">${safeCategory}</p>
              <a href="product.html?product=${encodeURIComponent(product.slug || product.name)}" class="product-title-link">
                <h3>${product.name}</h3>
              </a>
              <p class="product-price">${formatProductPrice(product.price)}</p>
            </div>
          </article>
        `;
      })
      .join("");

    populateShopCategoryFilters(products);
    renderShopFilters();

    if (sortProducts) {
      sortProducts.dispatchEvent(new Event("change"));
    }
  } catch (error) {
    console.error("Unable to load products:", error);
    shopProductGrid.innerHTML = `
      <div class="shop-empty" data-error="true">
        <h3>Products could not be loaded.</h3>
        <p>Check the API connection and Django server status.</p>
      </div>
    `;
  }
}

if (sortProducts && shopProductGrid) {
  sortProducts.addEventListener("change", () => {
    const productsArray = Array.from(document.querySelectorAll(".shop-product"));

    if (sortProducts.value === "low-high") {
      productsArray.sort((a, b) => Number(a.dataset.price) - Number(b.dataset.price));
    }

    if (sortProducts.value === "high-low") {
      productsArray.sort((a, b) => Number(b.dataset.price) - Number(a.dataset.price));
    }

    if (sortProducts.value === "name") {
      productsArray.sort((a, b) => a.dataset.name.localeCompare(b.dataset.name));
    }

    productsArray.forEach((product) => {
      shopProductGrid.appendChild(product);
    });

    renderShopFilters();
  });
}

if (shopProductGrid) {
  loadShopProducts();
}

if (document.querySelector(".product-grid") && !shopProductGrid) {
  loadHomepageProducts();
}

loadPublicStoreContent();

/* =========================================
   ROKIBELLE CART
========================================= */

let cart = JSON.parse(localStorage.getItem("rokibelleCart")) || [];

const cartDrawer = document.querySelector(".cart-drawer");

const cartOverlay = document.querySelector(".cart-overlay");

const cartClose = document.querySelector(".cart-close");

const cartItemsContainer = document.querySelector("#cart-items");

const cartSubtotal = document.querySelector("#cart-subtotal");

const cartCountElements = document.querySelectorAll(".cart-count");

const cartTriggers = document.querySelectorAll(".cart-trigger");

let wishlist = JSON.parse(localStorage.getItem("rokibelleWishlist")) || [];

const wishlistItemsContainer = document.querySelector("#wishlist-items");

/* =========================================
   FORMAT NAIRA
========================================= */

function formatNaira(amount) {
  return "₦" + Number(amount).toLocaleString("en-NG");
}

function getWishlistProduct(button) {
  const productCard = button.closest(".product-card");
  const productInfo = button.closest(".product-detail-info");
  const source = productCard || productInfo;

  if (!source) return null;

  const name =
    source.dataset.name ||
    source.dataset.productName ||
    source.querySelector("h3, h1")?.textContent.trim();

  const price = Number(
    source.dataset.price ||
      source.dataset.productPrice ||
      source
        .querySelector(".product-price, .product-detail-price")
        ?.textContent.replace(/[^\d]/g, "") ||
      0,
  );

  const category =
    source.dataset.category ||
    source.dataset.productCategory ||
    source
      .querySelector(".product-category, .product-detail-category")
      ?.textContent.trim() ||
    "Product";
  const image =
    source.dataset.image ||
    source.dataset.productImage ||
    "";

  if (!name || !price) return null;

  return {
    id:
      source.dataset.id ||
      source.dataset.productId ||
      name.toLowerCase().replace(/[^a-z0-9]+/g, "-"),
    name,
    price,
    category,
    image,
  };
}

function saveWishlist() {
  localStorage.setItem("rokibelleWishlist", JSON.stringify(wishlist));
}

function updateWishlistButtons() {
  document.querySelectorAll(".wishlist-button").forEach((button) => {
    const product = getWishlistProduct(button);
    const isSaved = product && wishlist.some((item) => item.id === product.id);

    button.textContent = isSaved ? "♥" : "♡";
    button.setAttribute("aria-pressed", Boolean(isSaved));
  });
}

function renderWishlist() {
  if (!wishlistItemsContainer) return;

  if (wishlist.length === 0) {
    wishlistItemsContainer.innerHTML = `
            <div class="wishlist-empty">
                <h2>Your wishlist is empty</h2>
                <p>Save pieces here while you explore the collection.</p>
                <a href="shop.html">SHOP THE COLLECTION</a>
            </div>
        `;
    return;
  }

  wishlistItemsContainer.innerHTML = wishlist
    .map(
      (item) => `
        <article class="wishlist-card">
           <div class="wishlist-card-image">${item.image ? `<img src="${item.image}" alt="${item.name}" loading="lazy">` : (item.category || "Product").toUpperCase()}</div>
            <p>${item.category}</p>
            <h2>${item.name}</h2>
            <strong>${formatNaira(item.price)}</strong>
            <button type="button" data-wishlist-remove="${item.id}">REMOVE</button>
        </article>
    `,
    )
    .join("");
}

document.addEventListener("click", (event) => {
  const wishlistButton = event.target.closest(".wishlist-button");
  const removeButton = event.target.closest("[data-wishlist-remove]");

  if (wishlistButton) {
    const product = getWishlistProduct(wishlistButton);
    if (!product) return;

    const existingIndex = wishlist.findIndex((item) => item.id === product.id);

    if (existingIndex >= 0) {
      wishlist.splice(existingIndex, 1);
    } else {
      wishlist.push(product);
    }

    saveWishlist();
    updateWishlistButtons();
    renderWishlist();
    return;
  }

  if (removeButton) {
    wishlist = wishlist.filter(
      (item) => item.id !== removeButton.dataset.wishlistRemove,
    );

    saveWishlist();
    updateWishlistButtons();
    renderWishlist();
  }
});

/* =========================================
   SAVE CART
========================================= */

function saveCart() {
  localStorage.setItem("rokibelleCart", JSON.stringify(cart));
}

/* =========================================
   UPDATE CART COUNT
========================================= */

function updateCartCount() {
  const totalQuantity = cart.reduce((total, item) => total + item.quantity, 0);

  cartCountElements.forEach((element) => {
    element.textContent = totalQuantity;
  });
}

/* =========================================
   RENDER CART
========================================= */

function renderCart() {
  if (!cartItemsContainer) return;

  if (cart.length === 0) {
    cartItemsContainer.innerHTML = `

            <div class="empty-cart">

                <div class="empty-cart-icon">
                    ♡
                </div>

                <h3>Your cart is empty</h3>

                <p>
                    Discover something beautiful from
                    Rokibelle Collections.
                </p>

                <a
                    href="shop.html"
                    class="empty-cart-button"
                >
                    SHOP NOW
                </a>

            </div>

        `;

    if (cartSubtotal) {
      cartSubtotal.textContent = "₦0";
    }

    return;
  }

  cartItemsContainer.innerHTML = "";

  let subtotal = 0;

  cart.forEach((item) => {
    subtotal += item.price * item.quantity;

    const cartItem = document.createElement("div");

    cartItem.className = "cart-item";

    cartItem.innerHTML = `

            <div class="cart-item-image">
                    ${item.image ? `<img src="${item.image}" alt="${item.name}" loading="lazy">` : (item.category || "Product").toUpperCase()}
            </div>


            <div class="cart-item-info">

                <p class="cart-item-category">
                    ${item.category}
                </p>

                <h3 class="cart-item-name">
                    ${item.name}
                </h3>

                <p class="cart-item-price">
                    ${formatNaira(item.price)}
                </p>


                <div class="cart-item-controls">

                    <button
                        class="cart-quantity-button"
                        data-action="decrease"
                        data-id="${item.id}"
                        type="button"
                    >
                        −
                    </button>

                    <span class="cart-quantity">
                        ${item.quantity}
                    </span>

                    <button
                        class="cart-quantity-button"
                        data-action="increase"
                        data-id="${item.id}"
                        type="button"
                    >
                        +
                    </button>

                </div>

            </div>


            <button
                class="cart-item-remove"
                data-action="remove"
                data-id="${item.id}"
                type="button"
            >
                Remove
            </button>

        `;

    cartItemsContainer.appendChild(cartItem);
  });

  if (cartSubtotal) {
    cartSubtotal.textContent = formatNaira(subtotal);
  }
}

/* =========================================
   ADD TO CART
========================================= */

function addToCart(product) {
  const existingProduct = cart.find((item) => item.id === product.id);

  if (existingProduct) {
    existingProduct.quantity += 1;
  } else {
    cart.push({
      ...product,

      quantity: 1,
    });
  }

  saveCart();

  updateCartCount();

  renderCart();

  openCart();
}

/* =========================================
   OPEN CART
========================================= */

function openCart() {
  if (!cartDrawer) return;

  cartDrawer.classList.add("open");

  cartOverlay?.classList.add("open");

  document.body.classList.add("cart-open");
}

/* =========================================
   CLOSE CART
========================================= */

function closeCart() {
  cartDrawer?.classList.remove("open");

  cartOverlay?.classList.remove("open");

  document.body.classList.remove("cart-open");
}

/* =========================================
   CART TRIGGERS
========================================= */

cartTriggers.forEach((trigger) => {
  trigger.addEventListener("click", openCart);
});

cartClose?.addEventListener("click", closeCart);

cartOverlay?.addEventListener("click", closeCart);

/* =========================================
   QUICK ADD
========================================= */

document.addEventListener("click", (event) => {
  const quickAdd = event.target.closest(".quick-add");
  if (!quickAdd) {
    return;
  }

  const productCard = quickAdd.closest(".product-card");
  if (!productCard || quickAdd.disabled) {
    return;
  }

  const productName =
    productCard.dataset.name ||
    productCard.querySelector(".product-info h3")?.textContent.trim();

  if (!productName) {
    console.error("Unable to identify product:", productCard);
    return;
  }

  if (quickAdd.classList.contains("preorder-button")) {
    const message = `Hello Rokibelle Collections, I'd like to place a pre-order for ${productName}. Please confirm the estimated availability and payment instructions.`;
    const whatsappURL = `https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent(message)}`;
    window.open(whatsappURL, "_blank", "noopener,noreferrer");
    return;
  }

  if (quickAdd.classList.contains("enquiry-button")) {
    const message = `Hello Rokibelle Collections, I'm interested in ${productName}. Please confirm its availability and price.`;
    const whatsappURL = `https://wa.me/${WHATSAPP_NUMBER}?text=${encodeURIComponent(message)}`;
    window.open(whatsappURL, "_blank", "noopener,noreferrer");
    return;
  }

  /* -----------------------------------------
       Get product price
       ----------------------------------------- */

  let productPrice = productCard.dataset.price;

  if (!productPrice) {
    const priceText =
      productCard.querySelector(".product-price")?.textContent.trim() || "0";

    productPrice = Number(priceText.replace(/[^\d]/g, ""));
  } else {
    productPrice = Number(productPrice);
  }

  /* -----------------------------------------
       Get category
       ----------------------------------------- */

  let productCategory = productCard.dataset.category;

  if (!productCategory) {
    productCategory =
      productCard
        .querySelector(".product-category")
        ?.textContent.trim()
        .toLowerCase() || "product";
  }

  /* -----------------------------------------
       Make sure we have valid data
       ----------------------------------------- */

  if (!productName || !productPrice) {
    console.error("Unable to identify product:", productCard);

    return;
  }
  if (productCard.dataset.stock && Number(productCard.dataset.stock) < 1) {
    return;
  }

  /* -----------------------------------------
       Create stable product ID
       ----------------------------------------- */

  const productId =
    productCard.dataset.id ||
    productName
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "");
  const productImage = productCard.dataset.image || "";

  /* -----------------------------------------
       Add product
       ----------------------------------------- */

  addToCart({
    id: productId,

    name: productName,

    price: productPrice,

    category: productCategory,

    image: productImage,
  });
});

/* =========================================
   CART ITEM ACTIONS
========================================= */

cartItemsContainer?.addEventListener("click", (event) => {
  const button = event.target.closest("[data-action]");

  if (!button) return;

  const id = button.dataset.id;

  const action = button.dataset.action;

  const item = cart.find((product) => product.id === id);

  if (!item) return;

  if (action === "increase") {
    item.quantity += 1;
  }

  if (action === "decrease") {
    item.quantity -= 1;

    if (item.quantity <= 0) {
      cart = cart.filter((product) => product.id !== id);
    }
  }

  if (action === "remove") {
    cart = cart.filter((product) => product.id !== id);
  }

  saveCart();

  updateCartCount();

  renderCart();
});

/* =========================================
   CHECKOUT
========================================= */

const checkoutButton = document.querySelector("#checkout-button");

checkoutButton?.addEventListener("click", () => {
  if (cart.length === 0) {
    alert("Your cart is empty.");

    return;
  }

  window.location.href = "checkout.html";
});

/* =========================================
   ESCAPE KEY
========================================= */

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    closeCart();
  }
});

/* =========================================
   INITIAL CART
========================================= */

updateCartCount();

renderCart();

updateWishlistButtons();

renderWishlist();
