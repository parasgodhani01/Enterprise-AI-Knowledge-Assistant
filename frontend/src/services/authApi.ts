import { fetchAuthSession } from "aws-amplify/auth";

const API_URL =
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000";

export async function fetchWithAuth(
  url: string,
  options: RequestInit = {}
) {
  const session = await fetchAuthSession();

  const token = session.tokens?.accessToken.toString();

  if (!token) {
    throw new Error("Authentication required");
  }

  const headers = new Headers(options.headers);

  headers.set("Authorization", `Bearer ${token}`);

  return fetch(url, {
    ...options,
    headers,
    signal: options.signal ?? AbortSignal.timeout(120000)
  });
}

export async function authenticatedFetch(
  path: string,
  options: RequestInit = {}
) {
  const response = await fetchWithAuth(
    `${API_URL}${path}`,
    options
  );

  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }

  return response.json();
}

export async function getEmployee() {
  return authenticatedFetch("/me");
}