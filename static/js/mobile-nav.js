(() => {
    const sidebar = document.querySelector(".sidebar");
    const toggle = document.querySelector(".sidebar-toggle");
    const backdrop = document.querySelector(".sidebar-backdrop");
    const navigation = document.querySelector("#primary-navigation");
    const mobileQuery = window.matchMedia("(max-width: 650px)");

    if (!sidebar || !toggle || !backdrop || !navigation) {
        return;
    }

    document.body.classList.add("nav-js");

    const setOpen = (open, restoreFocus = false) => {
        sidebar.classList.toggle("is-open", open);
        backdrop.hidden = !open;
        toggle.setAttribute("aria-expanded", String(open));
        toggle.setAttribute(
            "aria-label",
            open ? "Đóng menu điều hướng" : "Mở menu điều hướng"
        );
        sidebar.inert = mobileQuery.matches && !open;

        if (open) {
            const firstLink = navigation.querySelector("a");
            if (firstLink) {
                firstLink.focus();
            }
        } else if (restoreFocus) {
            toggle.focus();
        }
    };

    const syncViewport = () => {
        setOpen(false);
        sidebar.inert = mobileQuery.matches;
    };

    toggle.addEventListener("click", () => {
        setOpen(toggle.getAttribute("aria-expanded") !== "true");
    });
    backdrop.addEventListener("click", () => setOpen(false, true));
    navigation.addEventListener("click", (event) => {
        if (event.target instanceof Element && event.target.closest("a")) {
            setOpen(false);
        }
    });
    document.addEventListener("keydown", (event) => {
        if (
            event.key === "Escape"
            && toggle.getAttribute("aria-expanded") === "true"
        ) {
            setOpen(false, true);
        }
    });

    if (mobileQuery.addEventListener) {
        mobileQuery.addEventListener("change", syncViewport);
    } else {
        mobileQuery.addListener(syncViewport);
    }

    syncViewport();
})();
