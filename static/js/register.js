(() => {
    const usernameInput = document.getElementById("username");
    const status = document.getElementById("username-status");
    const submitButton = document.getElementById("register-submit");

    if (!usernameInput || !status || !submitButton) {
        return;
    }

    const checkUrl = status.dataset.checkUrl;
    let debounceTimer;
    let requestNumber = 0;

    usernameInput.addEventListener("input", () => {
        window.clearTimeout(debounceTimer);
        requestNumber += 1;

        const currentRequest = requestNumber;
        const username = usernameInput.value.trim();

        if (!username) {
            status.textContent = "";
            status.removeAttribute("data-state");
            submitButton.disabled = false;
            return;
        }

        status.textContent = "Đang kiểm tra tên đăng nhập...";
        status.dataset.state = "checking";

        debounceTimer = window.setTimeout(async () => {
            try {
                const response = await fetch(
                    `${checkUrl}?username=${encodeURIComponent(username)}`,
                    { headers: { Accept: "application/json" } }
                );
                if (!response.ok) {
                    throw new Error(`Username check failed (${response.status}).`);
                }

                const result = await response.json();
                if (currentRequest !== requestNumber) {
                    return;
                }

                if (typeof result.available !== "boolean") {
                    throw new Error("Username check returned an invalid response.");
                }

                status.textContent = result.available
                    ? "Tên đăng nhập có thể sử dụng."
                    : "Tên đăng nhập đã tồn tại.";
                status.dataset.state = result.available ? "available" : "taken";
                submitButton.disabled = !result.available;
            } catch (error) {
                if (currentRequest !== requestNumber) {
                    return;
                }

                console.error("Không thể kiểm tra tên đăng nhập.", error);
                status.textContent =
                    "Chưa thể kiểm tra lúc này. Bạn vẫn có thể gửi form để kiểm tra.";
                status.dataset.state = "error";
                submitButton.disabled = false;
            }
        }, 300);
    });

    if (usernameInput.value.trim()) {
        usernameInput.dispatchEvent(new Event("input"));
    }
})();
