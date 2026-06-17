"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://localhost:8000/api/v1";

export default function DashboardPage() {
  const [status, setStatus] = useState<
    "loading" | "authenticated" | "unauthenticated"
  >("loading");

  useEffect(() => {
    api
      .get("/auth/me")
      .then(() => setStatus("authenticated"))
      .catch(() => setStatus("unauthenticated"));
  }, []);

  if (status === "loading") {
    return (
      <main className="min-h-screen flex items-center justify-center">
        <p>Loading...</p>
      </main>
    );
  }

  if (status === "unauthenticated") {
    return (
      <main className="min-h-screen flex items-center justify-center">
        <button
          onClick={() =>
            (window.location.href = `${API_BASE}/auth/login`)
          }
          className="border px-6 py-3 rounded-lg"
        >
          Login with Google
        </button>
      </main>
    );
  }

  return (
    <main className="min-h-screen flex items-center justify-center">
      <h1 className="text-4xl font-bold">
        Creator Analytics Assistant
      </h1>
    </main>
  );
}
