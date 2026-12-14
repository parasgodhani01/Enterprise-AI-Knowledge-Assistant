import { fetchWithAuth } from "./authApi";

import type {
  ChatResponse,
  Conversation,
  Message
} from "../types/chat";

const API_URL =
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000";


export async function sendMessage(
  question: string,
  conversationId: string | null = null
): Promise<ChatResponse> {

  const response = await fetchWithAuth(
    `${API_URL}/chat`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        question,
        conversation_id: conversationId
      })
    }
  );

  if (!response.ok) {
    throw new Error("Chat request failed");
  }

  return response.json();
}


export async function getConversations():
  Promise<Conversation[]> {

  const response = await fetchWithAuth(
    `${API_URL}/conversations`
  );

  if (!response.ok) {
    throw new Error("Unable to load conversations");
  }

  return response.json();
}


export async function getMessages(
  conversationId: string
): Promise<Message[]> {

  const response = await fetchWithAuth(
    `${API_URL}/conversations/${encodeURIComponent(conversationId)}`
  );

  if (!response.ok) {
    throw new Error("Unable to load messages");
  }

  return response.json();
}