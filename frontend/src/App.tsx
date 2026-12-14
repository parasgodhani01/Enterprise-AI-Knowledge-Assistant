import { useState, useEffect, useRef } from "react";
import type { FormEvent } from "react";

import {
  BrainCircuit,
  Send,
  Plus,
  FileText,
  User,
  LoaderCircle,
  MessageSquare
} from "lucide-react";

import { sendMessage } from "./services/api";
import type { Message } from "./types/chat";


function App() {

  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const bottomRef = useRef<HTMLDivElement>(null);

  const suggestions = [
    "What is our refund policy?",
    "How many paid vacation days do I get?",
    "What is the minimum password length?",
    "How do I escalate a failed automation?"
  ];

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages, loading]);


  async function handleSubmit(e: FormEvent) {

    e.preventDefault();

    const input = question.trim();

    if (!input || loading) return;

    setMessages(previous => [
      ...previous,
      {
        id: crypto.randomUUID(),
        role: "user",
        content: input
      }
    ]);

    setQuestion("");
    setLoading(true);
    setError("");

    try {

      const response = await sendMessage(input);

      setMessages(previous => [
        ...previous,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: response.answer,
          sources: response.sources
        }
      ]);

    } catch {

      setError(
        "Unable to get an answer. Please check the backend and try again."
      );

      setQuestion(input);

    } finally {

      setLoading(false);
    }
  }


  function newChat() {

    setMessages([]);
    setQuestion("");
    setError("");
  }


  return (

    <div className="flex h-dvh bg-slate-950 text-white">

      {/* Sidebar */}

      <aside className="hidden md:flex w-64 shrink-0 flex-col
                        border-r border-slate-800
                        bg-slate-900 p-5">

        <div className="flex items-center gap-3 mb-8">

          <BrainCircuit className="text-indigo-400" />

          <div>
            <h1 className="text-xl font-bold">
              Nexora AI
            </h1>

            <p className="text-xs text-slate-400">
              Enterprise Workspace
            </p>
          </div>

        </div>

        <button
          onClick={newChat}
          disabled={loading}
          className="flex items-center justify-center gap-2
                     bg-indigo-600 hover:bg-indigo-500
                     rounded-lg p-3"
        >
          <Plus size={18} />
          New Chat
        </button>

        <div className="mt-8">

          <p className="text-xs text-slate-500 mb-4">
            WORKSPACE
          </p>

          <div className="flex items-center gap-3
                          bg-slate-800 rounded-lg p-3">

            <MessageSquare size={18} />

            AI Assistant

          </div>

        </div>

        <div className="mt-8">

          <p className="text-xs text-slate-500 mb-3">
            SUGGESTED QUESTIONS
          </p>

          {suggestions.map(item => (

            <button
              key={item}
              disabled={loading}
              onClick={() => setQuestion(item)}
              className="block text-left text-sm text-slate-400
                         hover:bg-slate-800 rounded-lg
                         p-3 w-full"
            >
              {item}
            </button>

          ))}

        </div>

        <div className="mt-auto border-t
                        border-slate-800 pt-5">

          <p>Employee</p>

          <p className="text-sm text-slate-400">
            Engineering Department · Demo
          </p>

        </div>

      </aside>


      {/* Main chat area */}

      <main className="flex flex-col flex-1 min-w-0">

        <header className="border-b border-slate-800
                           px-6 py-4 flex justify-between">

          <div>

            <h2 className="text-lg font-semibold">
              Knowledge Assistant
            </h2>

            <p className="text-sm text-slate-400">
              Powered by Enterprise RAG
            </p>

          </div>

          <button
            onClick={newChat}
            disabled={loading}
            className="md:hidden text-indigo-400"
            aria-label="New chat"
          >
            <Plus />
          </button>

        </header>


        <section className="flex-1 overflow-y-auto p-6">

          <div className="max-w-3xl mx-auto space-y-6">

            {messages.length === 0 && (

              <div className="text-center py-20">

                <BrainCircuit
                  size={52}
                  className="mx-auto text-indigo-400 mb-5"
                />

                <h1 className="text-3xl font-bold">
                  How can I help you?
                </h1>

                <p className="text-slate-400 mt-3">
                  Ask questions about company policies,
                  procedures and technical documentation.
                </p>

                <div className="grid sm:grid-cols-2 gap-3 mt-8">

                  {suggestions.map(item => (

                    <button
                      key={item}
                      onClick={() => setQuestion(item)}
                      className="border border-slate-800
                                 hover:bg-slate-800
                                 rounded-xl p-4 text-sm"
                    >
                      {item}
                    </button>

                  ))}

                </div>

              </div>

            )}


            {messages.map(message => (

              <div
                key={message.id}
                className={`flex gap-3 ${
                  message.role === "user"
                    ? "justify-end"
                    : "justify-start"
                }`}
              >

                {message.role === "assistant" && (

                  <BrainCircuit
                    className="text-indigo-400 shrink-0 mt-2"
                  />

                )}

                <div className={`rounded-xl p-4 max-w-[85%] ${
                  message.role === "user"
                    ? "bg-indigo-600"
                    : "bg-slate-900 border border-slate-800"
                }`}>

                  <p className="whitespace-pre-wrap leading-relaxed">

                    {message.content}

                  </p>

                  {!!message.sources?.length && (

                    <div className="mt-5 space-y-2">

                      <p className="text-xs text-slate-400">
                        SUPPORTING SOURCES
                      </p>

                      {message.sources.map((source, index) => (

                        <div
                          key={`${source.doc_id}-${source.page}-${index}`}
                          className="flex items-center gap-3
                                     bg-slate-800 rounded-lg p-3"
                        >

                          <FileText
                            size={20}
                            className="text-indigo-400 shrink-0"
                          />

                          <div>

                            <p className="text-sm font-medium">
                              {source.title}
                            </p>

                            <p className="text-xs text-slate-400">
                              {source.doc_id} · Page {source.page}
                            </p>

                          </div>

                        </div>

                      ))}

                    </div>

                  )}

                </div>

                {message.role === "user" && (

                  <User className="shrink-0 mt-2" />

                )}

              </div>

            ))}


            {loading && (

              <div className="flex items-center gap-3
                              text-slate-400">

                <LoaderCircle
                  className="animate-spin text-indigo-400"
                />

                Searching company documents...

              </div>

            )}


            {error && (

              <div role="alert" className="rounded-lg
                                          bg-red-950
                                          text-red-300 p-4">
                {error}
              </div>

            )}

            <div ref={bottomRef} />

          </div>

        </section>


        {/* Message input */}

        <footer className="border-t border-slate-800 p-5">

          <form
            onSubmit={handleSubmit}
            className="max-w-3xl mx-auto flex items-center
                       gap-3 bg-slate-900 border
                       border-slate-700 rounded-xl p-3"
          >

            <input
              value={question}
              onChange={e => setQuestion(e.target.value)}
              placeholder="Ask about company policies..."
              aria-label="Your question"
              maxLength={2000}
              disabled={loading}
              className="flex-1 min-w-0 bg-transparent
                         outline-none px-2"
            />

            <button
              type="submit"
              disabled={loading || !question.trim()}
              aria-label="Send message"
              className="bg-indigo-600 hover:bg-indigo-500
                         disabled:opacity-40 rounded-lg p-3"
            >

              <Send size={20} />

            </button>

          </form>

          <p className="text-xs text-center
                        text-slate-500 mt-3">

            AI answers may contain errors.
            Verify supporting sources.

          </p>

        </footer>

      </main>

    </div>

  );
}

export default App;