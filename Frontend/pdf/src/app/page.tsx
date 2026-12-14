"use client";

import { useEffect, useState, useRef } from "react";
import { Send, Bot, User, Loader2 } from "lucide-react";

interface Message {
  role: "user" | "assistant";
  content: string;
  sources?: {
    document_id: string;
    filename: string;
    page_number: number;
    distance: number;
  }[];
}

interface ChatResponse {
  conversation_id: string;
  answer: string;
  sources: Message["sources"];
}

const API_URL = process.env.NEXT_PUBLIC_API_URL;

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const savedId = sessionStorage.getItem("conversation_id");

    if (savedId) {
      setConversationId(savedId);
    }
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, loading]);

  async function sendMessage(e: React.FormEvent) {
    e.preventDefault();

    const currentQuestion = question.trim();

    if (!currentQuestion || loading) return;

    if (!API_URL) {
      alert("Backend API URL is not configured.");
      return;
    }

    const userMessage: Message = {
      role: "user",
      content: currentQuestion,
    };

    setMessages((prev) => [...prev, userMessage]);
    setQuestion("");
    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/chat/ask`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: currentQuestion,
          conversation_id: conversationId,
        }),
      });

      if (!response.ok) {
        throw new Error("Unable to get a response from the server.");
      }

      const data: ChatResponse = await response.json();

      setConversationId(data.conversation_id);

      sessionStorage.setItem(
        "conversation_id",
        data.conversation_id
      );

      const assistantMessage: Message = {
        role: "assistant",
        content: data.answer,
        sources: data.sources,
      };

      setMessages((prev) => [...prev, assistantMessage]);

    } catch (error) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            error instanceof Error
              ? error.message
              : "Something went wrong. Please try again.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen bg-slate-100 flex justify-center items-center p-4">

      <div className="w-full max-w-3xl h-[85vh] bg-white rounded-2xl shadow-xl flex flex-col overflow-hidden">

        {/* Header */}
        <header className="bg-emerald-800 text-white p-5 flex items-center gap-3">
          <div className="bg-white/20 p-3 rounded-full">
            <Bot size={24} />
          </div>

          <div>
            <h1 className="text-xl font-semibold">
              Resort Assistant
            </h1>
            <p className="text-sm text-emerald-100">
              Ask us anything about your stay
            </p>
          </div>
        </header>

        {/* Messages */}
        <section className="flex-1 overflow-y-auto p-5 space-y-5">

          {messages.length === 0 && (
            <div className="text-center mt-20">
              <Bot
                size={45}
                className="mx-auto text-emerald-700 mb-4"
              />

              <h2 className="text-xl font-semibold text-slate-800">
                Welcome!
              </h2>

              <p className="text-slate-500 mt-2">
                How can I help you today?
              </p>
            </div>
          )}

          {messages.map((message, index) => (
            <div
              key={index}
              className={`flex gap-3 ${
                message.role === "user"
                  ? "justify-end"
                  : "justify-start"
              }`}
            >
              {message.role === "assistant" && (
                <div className="h-9 w-9 rounded-full bg-emerald-100 flex items-center justify-center text-emerald-800 shrink-0">
                  <Bot size={19} />
                </div>
              )}

              <div
                className={`max-w-[80%] rounded-2xl p-4 ${
                  message.role === "user"
                    ? "bg-emerald-700 text-white"
                    : "bg-slate-100 text-slate-800"
                }`}
              >
                <p className="whitespace-pre-wrap text-sm leading-6">
                  {message.content}
                </p>

                {message.sources && message.sources.length > 0 && (
                  <div className="mt-4 border-t border-slate-300 pt-3">
                    <p className="text-xs font-semibold mb-2">
                      Sources
                    </p>

                    {message.sources.map((source, sourceIndex) => (
                      <div
                        key={sourceIndex}
                        className="text-xs text-slate-600 mb-1"
                      >
                        {source.filename} — Page {source.page_number}
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {message.role === "user" && (
                <div className="h-9 w-9 rounded-full bg-slate-200 flex items-center justify-center text-slate-700 shrink-0">
                  <User size={19} />
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="flex items-center gap-3 text-slate-500">
              <Loader2 className="animate-spin" size={20} />
              <span className="text-sm">
                Preparing your answer...
              </span>
            </div>
          )}

          <div ref={messagesEndRef} />

        </section>

        {/* Input */}
        <form
          onSubmit={sendMessage}
          className="border-t p-4 flex gap-3"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about rooms, facilities, booking..."
            maxLength={2000}
            disabled={loading}
            className="flex-1 border border-slate-300 rounded-xl px-4 py-3 outline-none focus:ring-2 focus:ring-emerald-600"
          />

          <button
            type="submit"
            disabled={loading || !question.trim()}
            className="bg-emerald-700 text-white px-5 rounded-xl hover:bg-emerald-800 disabled:opacity-50"
          >
            <Send size={20} />
          </button>
        </form>

      </div>

    </main>
  );
}