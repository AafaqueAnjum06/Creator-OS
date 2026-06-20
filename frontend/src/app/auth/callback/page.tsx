"use client";

import { useEffect } from "react";
import { getMe } from "@/services/auth.service";
import { Loader2 } from "lucide-react";
import { toast } from "sonner";

export default function CallbackPage() {
  useEffect(() => {
    async function verify() {
      try {
        await getMe();
        window.location.href = "/dashboard";
      } catch {
        toast.error("Sign-in failed", {
          description: "Unable to complete authentication. Please try again.",
        });
        setTimeout(() => {
          window.location.href = "/";
        }, 2000);
      }
    }
    verify();
  }, []);

  return (
    <div className="flex h-screen items-center justify-center bg-background">
      <div className="flex flex-col items-center gap-4">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
        <p className="text-sm text-muted-foreground">
          Completing sign-in...
        </p>
      </div>
    </div>
  );
}
