export interface Source {
  doc_id: string;
  title: string;
  page: number;
  score: number;
  score_type: string;
}

export interface ChatResponse {
  answer: string;
  sources: Source[];
}

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
}