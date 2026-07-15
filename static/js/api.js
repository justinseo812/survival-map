(function () {
    const API_BASE_URL = "/api";

    function getErrorMessage(errorData) {
        if (!errorData) {
            return "요청 처리 중 오류가 발생했습니다.";
        }

        if (typeof errorData.detail === "string") {
            return errorData.detail;
        }

        if (Array.isArray(errorData.detail)) {
            return errorData.detail
                .map((item) => item.msg)
                .filter(Boolean)
                .join(", ");
        }

        return "요청 처리 중 오류가 발생했습니다.";
    }

    async function request(url, options = {}) {
        const response = await fetch(url, options);

        if (!response.ok) {
            let message =
                "요청 처리 중 오류가 발생했습니다.";

            try {
                const errorData = await response.json();
                message = getErrorMessage(errorData);
            } catch (error) {
                console.error(
                    "오류 응답을 읽지 못했습니다.",
                    error
                );
            }

            throw new Error(message);
        }

        return response.json();
    }

    function createQueryString(filters) {
        const searchParams = new URLSearchParams();

        if (filters.maxPrice) {
            searchParams.set(
                "max_price",
                filters.maxPrice
            );
        }

        if (filters.category) {
            searchParams.set(
                "category",
                filters.category
            );
        }

        if (filters.location) {
            searchParams.set(
                "location",
                filters.location
            );
        }

        if (filters.minRating) {
            searchParams.set(
                "min_rating",
                filters.minRating
            );
        }

        const queryString = searchParams.toString();

        return queryString
            ? `?${queryString}`
            : "";
    }

    async function getRestaurants(filters = {}) {
        const queryString =
            createQueryString(filters);

        return request(
            `${API_BASE_URL}/restaurants${queryString}`
        );
    }

    async function getRestaurant(restaurantId) {
        return request(
            `${API_BASE_URL}/restaurants/${restaurantId}`
        );
    }

    async function getFilterOptions() {
        return request(
            `${API_BASE_URL}/restaurants/options`
        );
    }

    async function getAIRecommendations(message) {
        return request(
            `${API_BASE_URL}/ai/recommend`,
            {
                method: "POST",
                headers: {
                    "content-type": "application/json",
                },
                body: JSON.stringify({
                    message,
                }),
            }
        );
    }

    window.GeojimapApi = {
        getRestaurants,
        getRestaurant,
        getFilterOptions,
        getAIRecommendations,
    };
})();