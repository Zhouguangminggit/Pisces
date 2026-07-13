(() => {
  const shell = document.querySelector(".messaging-shell[data-poll-url]");
  if (!shell) return;
  const thread = document.querySelector("#message-thread");
  let lastId = Number(thread?.lastElementChild?.dataset.messageId || 0);
  const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]")?.value || "";

  const escapeText = (value) => {
    const node = document.createElement("span");
    node.textContent = value;
    return node.innerHTML;
  };

  const appendMessage = (item) => {
    if (!thread || document.querySelector(`[data-message-id="${item.id}"]`)) return;
    const article = document.createElement("article");
    article.dataset.messageId = item.id;
    if (String(item.sender_id) === shell.dataset.userId) article.className = "is-own";
    const content = item.kind === "image"
      ? `<img src="${escapeText(item.image_url)}" alt="会话图片">`
      : `<p>${escapeText(item.text)}</p>`;
    article.innerHTML = `<strong>${escapeText(item.sender)}</strong>${content}<small>${escapeText(item.created_at)} · 消息 #${item.id}</small>`;
    thread.appendChild(article);
    lastId = Math.max(lastId, item.id);
  };

  const poll = async () => {
    if (document.hidden) return;
    try {
      const response = await fetch(`${shell.dataset.pollUrl}?after=${lastId}`, {headers: {"X-Requested-With": "XMLHttpRequest"}});
      if (!response.ok) return;
      const payload = await response.json();
      payload.messages.forEach(appendMessage);
      if (payload.messages.length) {
        await fetch(shell.dataset.readUrl, {
          method: "POST",
          headers: {"Content-Type": "application/x-www-form-urlencoded", "X-CSRFToken": csrfToken},
          body: `through=${lastId}`,
        });
      }
    } catch (_) {
      // A later polling cycle retries transient network failures.
    }
  };
  window.setInterval(poll, 5000);
})();
