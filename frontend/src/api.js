export async function api(path, options = {}) {
  const hasBody = options.body !== undefined;

  const response = await fetch(`/api/v1${path}`, {
    method: options.method || "GET",
    headers: hasBody ? { "Content-Type": "application/json" } : undefined,
    body: hasBody ? JSON.stringify(options.body) : undefined,
    credentials: "same-origin",
  });

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  let error = payload?.error || "Request failed";
  if (response.status === 429) {
    error = "Too many attempts. Please wait a minute and try again.";
  }

  return {
    status: response.status,
    ok: response.ok && payload?.success === true,
    data: payload?.data,
    error,
  };
}