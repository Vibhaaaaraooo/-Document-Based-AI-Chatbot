document.addEventListener("DOMContentLoaded", () => {
    const chatMessages = document.getElementById("chat-messages");
    const chatForm     = document.getElementById("chat-form");
    const questionInput= document.getElementById("question-input");
    const sendBtn      = document.getElementById("send-btn");
    const fileInput    = document.getElementById("file-input");
    const uploadStatus = document.getElementById("upload-status");
    const docList      = document.getElementById("doc-list");
    const chunkCount   = document.getElementById("chunk-count");
    const clearDocsBtn = document.getElementById("clear-docs-btn");
    const resetChatBtn = document.getElementById("reset-chat-btn");

    // ── Helpers ──────────────────────────────────────────────────────────────

    function scrollToBottom() {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function addMessage(text, type, sources) {
        const div = document.createElement("div");
        div.className = `message ${type}-message`;

        let html = `<div class="message-content"><p>${escapeHtml(text)}</p>`;
        if (sources && sources.length > 0) {
            html += `<div class="sources">📎 Sources: ${sources.map(escapeHtml).join(", ")}</div>`;
        }
        html += `</div>`;
        div.innerHTML = html;

        chatMessages.appendChild(div);
        scrollToBottom();
    }

    function showTyping() {
        const div = document.createElement("div");
        div.className = "message bot-message typing-msg";
        div.innerHTML = `<div class="typing-indicator"><span></span><span></span><span></span></div>`;
        chatMessages.appendChild(div);
        scrollToBottom();
        return div;
    }

    function removeTyping(el) {
        if (el && el.parentNode) el.parentNode.removeChild(el);
    }

    function escapeHtml(str) {
        const d = document.createElement("div");
        d.appendChild(document.createTextNode(str));
        return d.innerHTML;
    }

    function showUploadStatus(msg, isError) {
        uploadStatus.textContent = msg;
        uploadStatus.className = `upload-status ${isError ? "error" : "success"}`;
        uploadStatus.classList.remove("hidden");
        setTimeout(() => uploadStatus.classList.add("hidden"), 5000);
    }

    // ── Load Document List ───────────────────────────────────────────────────

    async function loadDocuments() {
        try {
            const res = await fetch("/api/documents");
            const data = await res.json();
            docList.innerHTML = "";
            data.files.forEach(f => {
                const li = document.createElement("li");
                li.textContent = f;
                docList.appendChild(li);
            });
            chunkCount.textContent = data.total_chunks > 0
                ? `${data.total_chunks} chunks indexed`
                : "No documents indexed";
        } catch { /* ignore */ }
    }

    loadDocuments();

    // ── Upload ───────────────────────────────────────────────────────────────

    fileInput.addEventListener("change", async () => {
        const file = fileInput.files[0];
        if (!file) return;

        const formData = new FormData();
        formData.append("file", file);

        showUploadStatus("Uploading & indexing...", false);

        try {
            const res = await fetch("/api/upload", { method: "POST", body: formData });
            const data = await res.json();
            if (res.ok) {
                showUploadStatus(data.message, false);
                addMessage(`📄 Document "${data.filename}" uploaded (${data.chunks} chunks indexed).`, "bot");
                loadDocuments();
            } else {
                showUploadStatus(data.error || "Upload failed", true);
            }
        } catch (err) {
            showUploadStatus("Network error during upload", true);
        }

        fileInput.value = "";
    });

    // ── Ask Question ─────────────────────────────────────────────────────────

    chatForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const question = questionInput.value.trim();
        if (!question) return;

        addMessage(question, "user");
        questionInput.value = "";
        sendBtn.disabled = true;

        const typingEl = showTyping();

        try {
            const res = await fetch("/api/ask", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ question }),
            });
            const data = await res.json();
            removeTyping(typingEl);

            if (res.ok) {
                addMessage(data.answer, "bot", data.sources);
            } else {
                addMessage(data.error || "Something went wrong.", "bot");
            }
        } catch {
            removeTyping(typingEl);
            addMessage("Network error. Please try again.", "bot");
        }

        sendBtn.disabled = false;
        questionInput.focus();
    });

    // ── Clear & Reset ────────────────────────────────────────────────────────

    clearDocsBtn.addEventListener("click", async () => {
        if (!confirm("Delete all documents and chat history?")) return;
        try {
            await fetch("/api/clear", { method: "POST" });
            chatMessages.innerHTML = "";
            addMessage("All documents and chat history cleared.", "bot");
            loadDocuments();
        } catch { /* ignore */ }
    });

    resetChatBtn.addEventListener("click", async () => {
        try {
            await fetch("/api/reset-chat", { method: "POST" });
            chatMessages.innerHTML = "";
            addMessage("Chat history reset. Documents are still available.", "bot");
        } catch { /* ignore */ }
    });
});
