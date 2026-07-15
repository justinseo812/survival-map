const DEFAULT_MAP_CENTER = [37.5665, 126.9780];
const DEFAULT_MAP_ZOOM = 12;

const state = {
    map: null,
    markerLayer: null,
    restaurants: [],
    markerByRestaurantId: new Map(),
    selectedRestaurantId: null,
};


function formatPrice(price) {
    return `${Number(price).toLocaleString("ko-KR")}원`;
}


function escapeHtml(value) {
    return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}


function initializeMap() {
    state.map = L.map("map").setView(
        DEFAULT_MAP_CENTER,
        DEFAULT_MAP_ZOOM
    );

    L.tileLayer(
        "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
        {
            maxZoom: 19,
            attribution:
                '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
        }
    ).addTo(state.map);

    state.markerLayer = L.layerGroup().addTo(state.map);
}


function getFilters() {
    const maxPriceInput =
        document.querySelector("#max-price").value;

    const category =
        document.querySelector("#category").value;

    const location =
        document.querySelector("#location").value;

    const minRating =
        document.querySelector("#min-rating").value;

    return {
        maxPrice: maxPriceInput
            ? Number(maxPriceInput)
            : null,
        category: category || null,
        location: location || null,
        minRating: minRating
            ? Number(minRating)
            : null,
    };
}


function setStatusMessage(message, isError = false) {
    const statusElement =
        document.querySelector("#status-message");

    statusElement.textContent = message;
    statusElement.classList.toggle(
        "error",
        isError
    );
}


function setAIStatus(message, isError = false) {
    const statusElement =
        document.querySelector("#ai-status");

    statusElement.textContent = message;
    statusElement.classList.toggle(
        "error",
        isError
    );
}


function populateSelect(
    selectElement,
    values,
    defaultLabel
) {
    selectElement.innerHTML = "";

    const defaultOption = document.createElement("option");
    defaultOption.value = "";
    defaultOption.textContent = defaultLabel;

    selectElement.appendChild(defaultOption);

    values.forEach((value) => {
        const option = document.createElement("option");

        option.value = value;
        option.textContent = value;

        selectElement.appendChild(option);
    });
}


async function loadFilterOptions() {
    const options =
        await window.GeojimapApi.getFilterOptions();

    populateSelect(
        document.querySelector("#category"),
        options.categories,
        "전체 카테고리"
    );

    populateSelect(
        document.querySelector("#location"),
        options.locations,
        "전체 지역"
    );
}


function createPopupContent(restaurant) {
    return `
        <div>
            <strong class="popup-title">
                ${escapeHtml(restaurant.name)}
            </strong>

            <div>
                ${escapeHtml(restaurant.menu_name)}
            </div>

            <div class="popup-price">
                ${formatPrice(restaurant.price)}
            </div>

            <div>
                평점 ${Number(restaurant.rating).toFixed(1)}
            </div>
        </div>
    `;
}


function renderMarkers(restaurants) {
    state.markerLayer.clearLayers();
    state.markerByRestaurantId.clear();

    restaurants.forEach((restaurant) => {
        const marker = L.marker([
            restaurant.latitude,
            restaurant.longitude,
        ]);

        marker.bindPopup(
            createPopupContent(restaurant)
        );

        marker.on("click", () => {
            selectRestaurant(restaurant.id, false);
        });

        marker.addTo(state.markerLayer);

        state.markerByRestaurantId.set(
            restaurant.id,
            marker
        );
    });

    if (restaurants.length === 0) {
        state.map.setView(
            DEFAULT_MAP_CENTER,
            DEFAULT_MAP_ZOOM
        );

        return;
    }

    const markerCoordinates = restaurants.map(
        (restaurant) => [
            restaurant.latitude,
            restaurant.longitude,
        ]
    );

    if (markerCoordinates.length === 1) {
        state.map.setView(
            markerCoordinates[0],
            15
        );
    } else {
        state.map.fitBounds(
            markerCoordinates,
            {
                padding: [40, 40],
            }
        );
    }
}


function createRestaurantCard(restaurant) {
    const button = document.createElement("button");

    button.type = "button";
    button.className = "restaurant-card";
    button.dataset.restaurantId =
        String(restaurant.id);

    button.innerHTML = `
        <div class="restaurant-card-header">
            <h3>
                ${escapeHtml(restaurant.name)}
            </h3>

            <span class="restaurant-price">
                ${formatPrice(restaurant.price)}
            </span>
        </div>

        <p class="restaurant-menu">
            ${escapeHtml(restaurant.menu_name)}
        </p>

        <div class="restaurant-meta">
            <span>
                ${escapeHtml(restaurant.category)}
            </span>

            <span>
                ${escapeHtml(restaurant.location)}
            </span>

            <span>
                평점 ${Number(restaurant.rating).toFixed(1)}
            </span>
        </div>
    `;

    button.addEventListener("click", () => {
        selectRestaurant(restaurant.id, true);
    });

    return button;
}


function renderRestaurantList(restaurants) {
    const listElement =
        document.querySelector("#restaurant-list");

    listElement.innerHTML = "";

    if (restaurants.length === 0) {
        listElement.innerHTML = `
            <div class="empty-result">
                조건에 맞는 식당이 없습니다.<br>
                최대 금액이나 검색 조건을 변경해보세요.
            </div>
        `;

        return;
    }

    restaurants.forEach((restaurant) => {
        listElement.appendChild(
            createRestaurantCard(restaurant)
        );
    });
}


function showRestaurantDetail(restaurant) {
    const detailSection =
        document.querySelector("#restaurant-detail");

    document.querySelector("#detail-name").textContent =
        restaurant.name;

    document.querySelector("#detail-menu").textContent =
        restaurant.menu_name;

    document.querySelector("#detail-price").textContent =
        formatPrice(restaurant.price);

    document.querySelector("#detail-category").textContent =
        restaurant.category;

    document.querySelector("#detail-rating").textContent =
        `${Number(restaurant.rating).toFixed(1)}점`;

    document.querySelector("#detail-address").textContent =
        restaurant.address;

    document.querySelector(
        "#detail-description"
    ).textContent =
        restaurant.description ||
        "등록된 식당 설명이 없습니다.";

    detailSection.classList.remove("hidden");
}


function updateSelectedCard() {
    document
        .querySelectorAll(".restaurant-card")
        .forEach((card) => {
            const restaurantId =
                Number(card.dataset.restaurantId);

            card.classList.toggle(
                "selected",
                restaurantId ===
                    state.selectedRestaurantId
            );
        });
}


function selectRestaurant(
    restaurantId,
    moveMap = true
) {
    const restaurant = state.restaurants.find(
        (item) => item.id === restaurantId
    );

    if (!restaurant) {
        return;
    }

    state.selectedRestaurantId = restaurantId;

    showRestaurantDetail(restaurant);
    updateSelectedCard();

    if (moveMap) {
        state.map.setView(
            [
                restaurant.latitude,
                restaurant.longitude,
            ],
            16
        );

        const marker =
            state.markerByRestaurantId.get(
                restaurantId
            );

        if (marker) {
            marker.openPopup();
        }
    }
}


function renderRestaurants(restaurants) {
    state.restaurants = restaurants;
    state.selectedRestaurantId = null;

    document.querySelector(
        "#result-count"
    ).textContent = restaurants.length;

    document
        .querySelector("#restaurant-detail")
        .classList.add("hidden");

    renderMarkers(restaurants);
    renderRestaurantList(restaurants);
}


function setRatingFilterValue(value) {
    const selectElement =
        document.querySelector("#min-rating");

    selectElement
        .querySelectorAll(
            'option[data-ai-generated="true"]'
        )
        .forEach((option) => option.remove());

    if (value === null || value === undefined) {
        selectElement.value = "";
        return;
    }

    const stringValue = String(Number(value));

    const existingOption = Array.from(
        selectElement.options
    ).find(
        (option) =>
            Number(option.value) === Number(value)
    );

    if (existingOption) {
        selectElement.value = existingOption.value;
        return;
    }

    const aiOption = document.createElement("option");

    aiOption.value = stringValue;
    aiOption.textContent =
        `${Number(value).toFixed(1)}점 이상 (AI)`;

    aiOption.dataset.aiGenerated = "true";

    selectElement.appendChild(aiOption);
    selectElement.value = stringValue;
}


function synchronizeFilters(conditions) {
    document.querySelector("#max-price").value =
        conditions.max_price ?? "";

    document.querySelector("#category").value =
        conditions.category ?? "";

    document.querySelector("#location").value =
        conditions.location ?? "";

    setRatingFilterValue(
        conditions.min_rating
    );
}


function renderAIConditions(response) {
    const summaryElement =
        document.querySelector(
            "#ai-condition-summary"
        );

    const conditions = response.conditions;
    const conditionItems = [];

    if (conditions.location) {
        conditionItems.push(
            `<span>지역: ${escapeHtml(conditions.location)}</span>`
        );
    }

    if (conditions.max_price !== null) {
        conditionItems.push(
            `<span>예산: ${formatPrice(conditions.max_price)} 이하</span>`
        );
    }

    if (conditions.category) {
        conditionItems.push(
            `<span>종류: ${escapeHtml(conditions.category)}</span>`
        );
    }

    if (conditions.min_rating !== null) {
        conditionItems.push(
            `<span>평점: ${Number(
                conditions.min_rating
            ).toFixed(1)}점 이상</span>`
        );
    }

    if (conditionItems.length === 0) {
        conditionItems.push(
            "<span>전체 조건으로 검색</span>"
        );
    }

    summaryElement.innerHTML = `
        <p>${escapeHtml(response.summary)}</p>

        <div class="ai-condition-tags">
            ${conditionItems.join("")}
        </div>
    `;

    summaryElement.classList.remove("hidden");
}


async function searchRestaurants() {
    const filters = getFilters();

    if (
        filters.maxPrice !== null &&
        filters.maxPrice <= 0
    ) {
        setStatusMessage(
            "최대 금액은 0원보다 크게 입력해주세요.",
            true
        );

        return;
    }

    setStatusMessage(
        "조건에 맞는 식당을 찾는 중입니다."
    );

    try {
        const restaurants =
            await window.GeojimapApi.getRestaurants(
                filters
            );

        renderRestaurants(restaurants);

        if (restaurants.length === 0) {
            setStatusMessage(
                "조건에 맞는 식당을 찾지 못했습니다."
            );
        } else {
            setStatusMessage(
                "샘플 식당 검색이 완료되었습니다."
            );
        }
    } catch (error) {
        console.error(error);

        renderRestaurants([]);

        setStatusMessage(
            error.message ||
                "식당 정보를 불러오지 못했습니다.",
            true
        );
    }
}


async function requestAIRecommendations() {
    const messageInput =
        document.querySelector("#ai-message");

    const button =
        document.querySelector(
            "#ai-recommend-button"
        );

    const userMessage = messageInput.value.trim();

    if (userMessage.length < 2) {
        setAIStatus(
            "두 글자 이상의 식사 조건을 입력해주세요.",
            true
        );
        return;
    }

    button.disabled = true;
    button.textContent = "AI 분석 중...";

    setAIStatus(
        "AI가 요청에서 검색 조건을 분석하고 있습니다."
    );

    try {
        const response =
            await window.GeojimapApi
                .getAIRecommendations(userMessage);

        synchronizeFilters(response.conditions);
        renderRestaurants(response.recommendations);
        renderAIConditions(response);

        setAIStatus(
            "AI 생존 식사 추천이 완료되었습니다."
        );

        setStatusMessage(
            `AI 추천 결과 ${response.recommendations.length}개를 표시했습니다.`
        );
    } catch (error) {
        console.error(error);

        setAIStatus(
            error.message ||
                "AI 추천 요청에 실패했습니다.",
            true
        );
    } finally {
        button.disabled = false;
        button.textContent = "AI 추천 받기";
    }
}


function registerEventListeners() {
    const filterForm =
        document.querySelector("#filter-form");

    const resetButton =
        document.querySelector("#reset-button");

    const aiForm =
        document.querySelector(
            "#ai-recommend-form"
        );

    filterForm.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();
            await searchRestaurants();
        }
    );

    resetButton.addEventListener(
        "click",
        async () => {
            filterForm.reset();

            document
                .querySelector(
                    "#ai-condition-summary"
                )
                .classList.add("hidden");

            setAIStatus(
                "자연어로 원하는 식사 조건을 입력해주세요."
            );

            await searchRestaurants();
        }
    );

    aiForm.addEventListener(
        "submit",
        async (event) => {
            event.preventDefault();
            await requestAIRecommendations();
        }
    );
}


async function initializeApplication() {
    initializeMap();
    registerEventListeners();

    try {
        await loadFilterOptions();
        await searchRestaurants();
    } catch (error) {
        console.error(error);

        setStatusMessage(
            "애플리케이션 초기화에 실패했습니다.",
            true
        );
    }
}


document.addEventListener(
    "DOMContentLoaded",
    initializeApplication
);