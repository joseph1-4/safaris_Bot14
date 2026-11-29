(function () {
    const chatWidget = document.getElementById("chatWidget");
    const openChatBtn = document.getElementById("openChatBtn");
    const heroChatBtn = document.getElementById("heroChatBtn");
    const closeChatBtn = document.getElementById("closeChatBtn");
    const chatMessages = document.getElementById("chatMessages");
    const chatInput = document.getElementById("chatInput");
    const sendMsgBtn = document.getElementById("sendMsgBtn");

    function openChat() {
        chatWidget.classList.remove("hidden");
        chatInput.focus();
    }

    function closeChat() {
        chatWidget.classList.add("hidden");
    }

    openChatBtn.addEventListener("click", openChat);
    heroChatBtn.addEventListener("click", openChat);
    closeChatBtn.addEventListener("click", closeChat);

    function addMessage(text, sender) {
        const messageDiv = document.createElement("div");
        messageDiv.classList.add("message", sender);

        const avatarDiv = document.createElement("div");
        avatarDiv.classList.add("avatar");
        avatarDiv.innerHTML =
            sender === "user" ? '<i class="fas fa-user"></i>' : '<i class="fas fa-robot"></i>';

        const bubbleDiv = document.createElement("div");
        bubbleDiv.classList.add("bubble");
        bubbleDiv.textContent = text;

        messageDiv.appendChild(avatarDiv);
        messageDiv.appendChild(bubbleDiv);
        chatMessages.appendChild(messageDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        return messageDiv;
    }

    function addTypingIndicator() {
        const div = addMessage("...", "bot");
        div.classList.add("typing");
        return div;
    }

    async function fetchBotReply(message) {
        const response = await fetch("/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message }),
        });
        if (!response.ok) {
            throw new Error(`Request failed with status ${response.status}`);
        }
        const data = await response.json();
        return data.response;
    }

    async function sendUserMessage() {
        const text = chatInput.value.trim();
        if (text === "") return;

        addMessage(text, "user");
        chatInput.value = "";
        chatInput.focus();
        sendMsgBtn.disabled = true;

        const typingIndicator = addTypingIndicator();
        try {
            const reply = await fetchBotReply(text);
            typingIndicator.remove();
            addMessage(reply, "bot");
        } catch (error) {
            typingIndicator.remove();
            addMessage("Sorry, I couldn't reach the concierge just now. Please try again.", "bot");
        } finally {
            sendMsgBtn.disabled = false;
        }
    }

    sendMsgBtn.addEventListener("click", sendUserMessage);
    chatInput.addEventListener("keypress", (event) => {
        if (event.key === "Enter") {
            event.preventDefault();
            sendUserMessage();
        }
    });
})();
