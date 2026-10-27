/* Same-origin session authentication; read the rotated CSRF cookie for every write. */
window.BallumAPI = {
  async request(path, { method = "GET", data, signal } = {}) {
    const token = document.cookie.split("; ").find(part => part.startsWith("csrftoken="))?.split("=").slice(1).join("=") || "";
    const headers = { Accept: "application/json" };
    if (method !== "GET") headers["X-CSRFToken"] = decodeURIComponent(token);
    if (data !== undefined) headers["Content-Type"] = "application/json";
    const response = await fetch(path, { method, headers, credentials: "same-origin", signal, body: data === undefined ? undefined : JSON.stringify(data) });
    const result = response.status === 204 ? null : await response.json().catch(() => ({ detail: "Не удалось прочитать ответ сервера." }));
    if (!response.ok) {
      const error = new Error(result?.detail || "Проверьте введённые данные.");
      error.fields = result; error.status = response.status; throw error;
    }
    return result;
  }
};
