import type { ChatResponse } from "../types/chat";

const API_URL =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export async function sendMessage(
  question: string
): Promise<ChatResponse> {

  const response = await fetch(`${API_URL}/chat`, {
    method: "POST",

    headers: {
      "Content-Type": "application/json"
    },

    body: JSON.stringify({ question }),

    signal: AbortSignal.timeout(120000)
  });

  if (!response.ok) {
    throw new Error(
      `Request failed: ${response.status}`
    );
  }

  return response.json();
}