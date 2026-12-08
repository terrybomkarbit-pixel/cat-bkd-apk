document.addEventListener("DOMContentLoaded", () => {
    const cards = [...document.querySelectorAll(".question-card")];
    if (!cards.length) return;

    let current = 0;
    // Timer berbasis waktu nyata (tidak melambat saat app di background)
    const deadline = Date.now() + window.CAT_CONFIG.duration * 1000;
    let finished = false;
    let saving = 0;

    const timer = document.getElementById("timer");
    const number = document.getElementById("number");
    const category = document.getElementById("category");
    const answered = document.getElementById("answered");
    const status = document.getElementById("save-status");
    const buttons = [...document.querySelectorAll(".number-btn")];

    function countAnswered() {
        return cards.filter(card =>
            card.querySelector("input:checked")
        ).length;
    }

    function updateStats() {
        answered.textContent = countAnswered() + "/" + cards.length;

        cards.forEach((card, i) => {
            buttons[i].classList.toggle(
                "answered",
                !!card.querySelector("input:checked")
            );
        });
    }

    function showQuestion(index) {
        current = Math.max(0, Math.min(index, cards.length - 1));

        cards.forEach((card, i) => {
            card.style.display = i === current ? "block" : "none";
        });

        number.textContent = "Soal " + (current + 1);
        category.textContent =
            cards[current].querySelector(".question-text")
                ? "SOAL " + (current + 1)
                : "";

        buttons.forEach((btn, i) => {
            btn.classList.toggle("active", i === current);
        });

        window.scrollTo({top: 0, left: 0, behavior: "instant"});

        document.getElementById("previous").disabled = current === 0;
        document.getElementById("next").disabled =
            current === cards.length - 1;
    }

    async function saveAnswer(card, selected) {
        saving++;
        status.textContent = "Menyimpan jawaban...";

        try {
            const response = await fetch(
                "/answer/" + window.CAT_CONFIG.sessionId,
                {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({
                        answer_id: card.dataset.answerId,
                        selected: selected
                    })
                }
            );

            const result = await response.json();

            if (!result.ok) throw new Error("Gagal menyimpan");

            status.textContent = "Jawaban tersimpan otomatis";
        } catch (error) {
            status.textContent =
                "Gagal menyimpan. Periksa koneksi ke server.";
        } finally {
            saving--;
        }
    }

    cards.forEach(card => {
        card.querySelectorAll("input").forEach(input => {
            input.addEventListener("change", () => {
                saveAnswer(card, input.value);
                updateStats();
            });
        });
    });

    buttons.forEach(btn => {
        btn.addEventListener("click", () => {
            showQuestion(Number(btn.dataset.number));
        });
    });

    document.getElementById("previous").onclick =
        () => showQuestion(current - 1);

    document.getElementById("next").onclick =
        () => showQuestion(current + 1);

    document.querySelectorAll(".doubt-button").forEach(btn => {
        const card = btn.closest(".question-card");

        function renderDoubt() {
            const active = btn.getAttribute("aria-pressed") === "true";
            btn.textContent = active
                ? "★ Ragu-ragu"
                : "☆ Tandai Ragu-ragu";
            btn.classList.toggle("doubt-active", active);
            const index = Number(card.dataset.index);
            buttons[index].classList.toggle("doubt-marked", active);
        }

        renderDoubt();

        btn.addEventListener("click", async () => {
            const next = btn.getAttribute("aria-pressed") !== "true";
            btn.disabled = true;

            try {
                const response = await fetch(
                    "/doubt/" + window.CAT_CONFIG.sessionId,
                    {
                        method: "POST",
                        headers: {"Content-Type": "application/json"},
                        body: JSON.stringify({
                            answer_id: btn.dataset.answerId,
                            doubtful: next
                        })
                    }
                );

                const result = await response.json();
                if (!result.ok) throw new Error("Gagal menyimpan");

                btn.setAttribute("aria-pressed", String(next));
                renderDoubt();
                status.textContent = "Penanda ragu-ragu tersimpan";
            } catch (error) {
                status.textContent = "Gagal menyimpan penanda";
            } finally {
                btn.disabled = false;
            }
        });
    });

    function updateTimer() {
        if (finished) return;
        const remaining = Math.max(
            0, Math.ceil((deadline - Date.now()) / 1000)
        );
        const h = Math.floor(remaining / 3600);
        const m = Math.floor((remaining % 3600) / 60);
        const s = remaining % 60;

        timer.textContent =
            [h, m, s].map(v => String(v).padStart(2, "0")).join(":");

        if (remaining <= 300) {
            timer.classList.add("danger");
        }

        if (remaining <= 0) {
            finished = true;
            clearInterval(tick);
            const form = document.getElementById("finish-form");
            const submitNow = () => form.submit();
            if (saving > 0) {
                const wait = setInterval(() => {
                    if (saving === 0) { clearInterval(wait); submitNow(); }
                }, 200);
            } else {
                submitNow();
            }
        }
    }

    document.getElementById("finish-form").addEventListener(
        "submit", async event => {
            if (!confirm("Apakah kamu yakin ingin menyelesaikan ujian?")) {
                event.preventDefault();
                return;
            }

            if (saving > 0) {
                event.preventDefault();
                status.textContent = "Tunggu sampai jawaban tersimpan...";
                const wait = setInterval(() => {
                    if (saving === 0) {
                        clearInterval(wait);
                        document.getElementById("finish-form").submit();
                    }
                }, 200);
            }
        }
    );

    showQuestion(0);
    updateStats();
    const tick = setInterval(updateTimer, 1000);
    updateTimer();
});
