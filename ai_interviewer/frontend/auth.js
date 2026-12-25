async function authSubmit(event, endpoint, successUrl) {
  event.preventDefault();
  const form = event.currentTarget;
  const button = form.querySelector("button[type='submit']");
  const error = document.getElementById("auth-error");
  error.textContent = "";
  button.disabled = true;

  const data = Object.fromEntries(new FormData(form).entries());
  try {
    const response = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.detail || "Unable to continue.");
    window.location.href = successUrl;
  } catch (err) {
    error.textContent = err.message;
  } finally {
    button.disabled = false;
  }
}
