"use client";

import { useEffect } from "react";

export default function CallbackPage() {
  useEffect(() => {
    // The httpOnly cookie was already set by the backend during OAuth callback.
    // Just redirect to the dashboard.
    window.location.href = "/dashboard";
  }, []);

  return <div>Logging in...</div>;
}
