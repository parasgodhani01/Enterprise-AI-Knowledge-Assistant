import { useEffect, useRef, useState } from "react";

import {
  BrainCircuit,
  Send,
  Plus,
  FileText,
  User,
  LoaderCircle,
  MessageSquare
} from "lucide-react";

import {
  sendMessage,
  getConversations,
  getMessages
} from "./services/api";

import type {
  Message,
  Conversation
} from "./types/chat";

import EmployeeProfile from "./components/EmployeeProfile";


interface AppProps {
  email: string;
  onSignOut?: () => void;
}


const suggestedQuestions = [
  "What is our refund policy?",
  "How many paid vacation days do I get?",
  "What is the minimum password length?",
  "How do I escalate a failed automation?"
];


function App({ email, onSignOut }: AppProps) {

  const [messages, setMessages] =
    useState<Message[]>([]);

  const [input, setInput] = useState("");

  const [loading, setLoading] = useState(false);

  const [error, setError] = useState("");

  const [conversationId, setConversationId] =
    useState<string | null>(null);

  const [conversations, setConversations] =
    useState<Conversation[]>([]);

  const messagesEndRef =
    useRef<HTMLDivElement>(null);


  // Load conversation history

  useEffect(() => {
    let active = true;

    getConversations()
      .then((history) => {
        if (active) {
          setConversations(history);
        }
      })
      .catch(() => {
        if (active) {
          setError("Unable to load conversation history.");
        }
      });

    return () => {
      active = false;
    };
  }, []);


  // Automatically scroll to the latest message

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages, loading]);


  // Refresh conversation history

  async function refreshHistory() {
    try {
      const history = await getConversations();

      setConversations(history);

    } catch {
      setError("Unable to refresh conversation history.");
    }
  }


  // Start a new conversation

  function newChat() {

    if (loading) return;

    setMessages([]);
    setConversationId(null);
    setInput("");
    setError("");
  }


  // Open an existing conversation

  async function openChat(id: string) {

    if (loading) return;

    setLoading(true);
    setError("");

    try {

      const history = await getMessages(id);

      setMessages(history);
      setConversationId(id);

    } catch {

      setError("Unable to load conversation.");

    } finally {

      setLoading(false);
    }
  }


  // Send a question to FastAPI

  async function handleSend(question: string) {

    const text = question.trim();

    if (!text || loading) return;

    setError("");
    setLoading(true);
    setInput("");

    const userMessage: Message = {
      id: crypto.randomUUID(),
      role: "user",
      content: text,
      sources: []
    };

    setMessages((previous) => [
      ...previous,
      userMessage
    ]);

    try {

      const response = await sendMessage(
        text,
        conversationId
      );

      const assistantMessage: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: response.answer,
        sources: response.sources
      };

      setMessages((previous) => [
        ...previous,
        assistantMessage
      ]);

      setConversationId(
        response.conversation_id
      );

      await refreshHistory();

    } catch {

      setMessages((previous) =>
        previous.filter(
          (message) => message.id !== userMessage.id
        )
      );

      setInput(text);

      setError(
        "Unable to process your question. Please try again."
      );

    } finally {

      setLoading(false);
    }
  }


  return (

    <div className="flex h-screen overflow-hidden
                    bg-slate-950 text-white">

      {/* SIDEBAR */}

      <aside className="w-64 shrink-0 bg-slate-900
                        border-r border-slate-800
                        flex flex-col p-5">

        {/* Logo */}

        <div className="flex items-center gap-3 mb-8">

          <BrainCircuit
            className="text-indigo-400"
            size={30}
          />

          <div>

            <h1 className="text-xl font-bold">
              Nexora AI
            </h1>

            <p className="text-xs text-slate-400">
              Enterprise Workspace
            </p>

          </div>

        </div>


        {/* New Chat */}

        <button
          onClick={newChat}
          disabled={loading}
          className="flex items-center justify-center
                     gap-2 bg-indigo-600
                     hover:bg-indigo-700
                     rounded-lg py-3 mb-8
                     disabled:opacity-50"
        >
          <Plus size={18} />

          New Chat

        </button>


        {/* Workspace */}

        <p className="text-xs text-slate-500 mb-3">
          WORKSPACE
        </p>

        <div className="flex items-center gap-3
                        bg-slate-800 rounded-lg
                        p-3 mb-6">

          <MessageSquare size={18} />

          AI Assistant

        </div>


        {/* Suggested Questions */}

        <p className="text-xs text-slate-500 mb-3">
          SUGGESTED QUESTIONS
        </p>

        <div className="space-y-2 mb-6">

          {suggestedQuestions.map((question) => (

            <button
              key={question}
              disabled={loading}
              onClick={() => handleSend(question)}
              className="text-left text-sm
                         text-slate-400
                         hover:bg-slate-800
                         hover:text-white
                         rounded-lg p-2 w-full
                         disabled:opacity-50"
            >
              {question}

            </button>

          ))}

        </div>


        {/* Conversation History */}

        <p className="text-xs text-slate-500 mb-3">
          CHAT HISTORY
        </p>

        <div className="flex-1 min-h-0
                        overflow-y-auto space-y-2">

          {conversations.length === 0 && (

            <p className="text-xs text-slate-500 p-2">
              No conversations yet.
            </p>

          )}

          {conversations.map((conversation) => (

            <button
              key={conversation.id}
              disabled={loading}
              onClick={() => openChat(conversation.id)}
              className={`flex items-center gap-2
                          w-full text-left text-sm
                          p-3 rounded-lg
                          disabled:opacity-50
                          ${
                            conversationId === conversation.id
                              ? "bg-slate-700 text-white"
                              : "text-slate-400 hover:bg-slate-800"
                          }`}
            >

              <MessageSquare
                size={16}
                className="shrink-0"
              />

              <span className="truncate">
                {conversation.title}
              </span>

            </button>

          ))}

        </div>


        {/* Authenticated Employee Profile */}

        <div className="mt-4">

          <EmployeeProfile
            email={email}
            onSignOut={onSignOut}
          />

        </div>

      </aside>


      {/* MAIN CHAT AREA */}

      <main className="flex-1 min-w-0
                       flex flex-col">


        {/* Header */}

        <header className="border-b border-slate-800
                           px-6 py-4">

          <h2 className="font-semibold text-lg">
            Knowledge Assistant
          </h2>

          <p className="text-sm text-slate-400">
            Powered by Enterprise RAG
          </p>

        </header>


        {/* Messages */}

        <div className="flex-1 overflow-y-auto
                        px-6 py-8">

          <div className="max-w-4xl mx-auto space-y-8">


            {/* Welcome Screen */}

            {messages.length === 0 && !loading && (

              <div className="text-center mt-24">

                <BrainCircuit
                  size={55}
                  className="mx-auto text-indigo-400 mb-5"
                />

                <h2 className="text-3xl font-bold mb-3">
                  Welcome to Nexora AI
                </h2>

                <p className="text-slate-400">
                  Ask questions about company policies,
                  procedures and internal documentation.
                </p>

              </div>

            )}


            {/* Render Messages */}

            {messages.map((message) => (

              <div
                key={message.id}
                className={`flex items-start gap-3 ${
                  message.role === "user"
                    ? "justify-end"
                    : "justify-start"
                }`}
              >

                {message.role === "assistant" && (

                  <BrainCircuit
                    size={24}
                    className="text-indigo-400
                               mt-2 shrink-0"
                  />

                )}


                <div
                  className={`max-w-[85%] rounded-xl
                              p-4 text-sm ${
                    message.role === "user"
                      ? "bg-indigo-600"
                      : "bg-slate-900 border border-slate-800"
                  }`}
                >

                  <p className="whitespace-pre-wrap
                                leading-relaxed break-words">

                    {message.content}

                  </p>


                  {/* Supporting Sources */}

                  {message.sources && message.sources.length > 0 && (

                    <div className="mt-5">

                      <p className="text-xs
                                    text-slate-400 mb-2">

                        SUPPORTING SOURCES

                      </p>

                      <div className="space-y-2">

                        {message.sources.map(
                          (source, index) => (

                            <div
                              key={index}
                              className="flex items-center
                                         gap-3 bg-slate-800
                                         rounded-lg p-3"
                            >

                              <FileText
                                size={20}
                                className="text-indigo-400
                                           shrink-0"
                              />

                              <div>

                                <p className="text-sm
                                              text-white">

                                  {source.title}

                                </p>

                                <p className="text-xs
                                              text-slate-400">

                                  {source.doc_id}
                                  {" · Page "}
                                  {source.page}

                                </p>

                              </div>

                            </div>

                          )
                        )}

                      </div>

                    </div>

                  )}

                </div>


                {message.role === "user" && (

                  <User
                    size={22}
                    className="mt-2 shrink-0"
                  />

                )}

              </div>

            ))}


            {/* Loading Indicator */}

            {loading && (

              <div className="flex items-center gap-3
                              text-slate-400">

                <LoaderCircle
                  size={22}
                  className="animate-spin
                             text-indigo-400"
                />

                Processing...

              </div>

            )}


            {/* Error Message */}

            {error && (

              <div className="bg-red-950
                              border border-red-900
                              text-red-300
                              rounded-lg p-4">

                {error}

              </div>

            )}


            <div ref={messagesEndRef} />

          </div>

        </div>


        {/* Chat Input */}

        <footer className="border-t border-slate-800
                           p-5">

          <form
            onSubmit={(event) => {
              event.preventDefault();
              handleSend(input);
            }}
            className="max-w-4xl mx-auto"
          >

            <div className="flex items-center
                            bg-slate-900
                            border border-slate-700
                            rounded-xl p-3">

              <input
                type="text"
                value={input}
                disabled={loading}
                onChange={(event) =>
                  setInput(event.target.value)
                }
                placeholder="Ask about company policies..."
                className="flex-1 min-w-0 bg-transparent
                           outline-none text-sm px-2"
              />

              <button
                type="submit"
                disabled={loading || !input.trim()}
                className="bg-indigo-600
                           hover:bg-indigo-700
                           disabled:opacity-40
                           rounded-lg p-3"
              >

                <Send size={18} />

              </button>

            </div>

            <p className="text-xs text-slate-500
                          text-center mt-3">

              AI answers may contain errors.
              Verify supporting sources.

            </p>

          </form>

        </footer>

      </main>

    </div>

  );
}

export default App;