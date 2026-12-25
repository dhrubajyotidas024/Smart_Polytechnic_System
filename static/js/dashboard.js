"use strict";

const sidebar = document.getElementById("sidebar");

const menuToggle = document.getElementById("menuToggle");

const sidebarOverlay =
    document.getElementById("sidebarOverlay");


function openSidebar() {

    sidebar.classList.add("open");

    sidebarOverlay.classList.add("open");

    menuToggle.setAttribute(
        "aria-expanded",
        "true"
    );

}


function closeSidebar() {

    sidebar.classList.remove("open");

    sidebarOverlay.classList.remove("open");

    menuToggle.setAttribute(
        "aria-expanded",
        "false"
    );

}


menuToggle.addEventListener("click", () => {

    if (sidebar.classList.contains("open")) {

        closeSidebar();

    } else {

        openSidebar();

    }

});


sidebarOverlay.addEventListener(
    "click",
    closeSidebar
);


document.addEventListener("keydown", (event) => {

    if (event.key === "Escape") {

        closeSidebar();

    }

});


document.querySelectorAll(".nav-link")
    .forEach(link => {

        link.addEventListener(
            "click",
            closeSidebar
        );

    });

/* Delete User Confirmation */

;(() => {

    const dialog = document.getElementById("deleteUserDialog");

    if (!dialog) {
        return;
    }

    const deleteForm = document.getElementById("deleteUserForm");

    const userName = document.getElementById("deleteUserName");

    const cancelButton = document.getElementById("cancelDelete");

    const deleteButtons = document.querySelectorAll(
        ".delete-user-button"
    );

    deleteButtons.forEach(button => {

        button.addEventListener("click", () => {

            userName.textContent = button.dataset.name;

            deleteForm.action = button.dataset.url;

            dialog.showModal();

        });

    });

    cancelButton.addEventListener("click", () => {

        dialog.close();

    });

    dialog.addEventListener("close", () => {

        deleteForm.removeAttribute("action");

    });

    deleteForm.addEventListener("submit", event => {

        if (!deleteForm.hasAttribute("action")) {

            event.preventDefault();

        }

    });

})();


/* Administrator Notification Badges */

;(() => {

    const notificationNavigation = document.querySelector(
        "[data-notification-url]"
    );

    if (!notificationNavigation) {

        return;

    }

    const notificationUrl =
        notificationNavigation.dataset.notificationUrl;

    const notificationBadges =
        notificationNavigation.querySelectorAll(
            "[data-notification-key]"
        );

    let isRefreshing = false;


    function updateNotificationBadge(badge, count) {

        if (!Number.isInteger(count) || count < 0) {

            return;

        }

        if (count === 0) {

            badge.hidden = true;

            badge.textContent = "";

            badge.removeAttribute("title");

            badge.removeAttribute("aria-label");

            return;

        }

        badge.textContent = count > 99 ? "99+" : String(count);

        badge.setAttribute(
            "title",
            `${count} pending requests`
        );

        badge.setAttribute(
            "aria-label",
            `${count} pending requests`
        );

        badge.hidden = false;

    }


    async function refreshNotifications() {

        if (isRefreshing || document.hidden) {

            return;

        }

        isRefreshing = true;

        const controller = new AbortController();

        const timeout = setTimeout(() => {

            controller.abort();

        }, 10000);

        try {

            const response = await fetch(
                notificationUrl,
                {
                    method: "GET",

                    credentials: "same-origin",

                    cache: "no-store",

                    headers: {
                        "Accept": "application/json"
                    },

                    signal: controller.signal
                }
            );

            if (!response.ok || response.redirected) {

                return;

            }

            const notificationCounts = await response.json();

            notificationBadges.forEach(badge => {

                const notificationKey =
                    badge.dataset.notificationKey;

                updateNotificationBadge(
                    badge,
                    notificationCounts[notificationKey]
                );

            });

        } catch (error) {

            console.warn(
                "Unable to refresh notification counts."
            );

        } finally {

            clearTimeout(timeout);

            isRefreshing = false;

        }

    }


    // Load notification counts immediately.

    refreshNotifications();


    // Refresh pending request counts every 15 seconds.

    setInterval(
        refreshNotifications,
        15000
    );


    // Refresh immediately when the administrator returns to the tab.

    document.addEventListener("visibilitychange", () => {

        if (!document.hidden) {

            refreshNotifications();

        }

    });

})();