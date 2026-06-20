import axios from "axios";
import { toast } from "sonner";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://localhost:8000/api/v1";

export const api = axios.create({
  baseURL: API_BASE,
  withCredentials: true,
  timeout: 30000,
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (axios.isAxiosError(error)) {
      const status = error.response?.status;

      if (status === 401) {
        if (typeof window !== "undefined") {
          const currentPath = window.location.pathname;
          if (
            currentPath !== "/" &&
            currentPath !== "/auth/callback"
          ) {
            window.location.href = "/";
          }
        }
      } else if (status === 403) {
        toast.error("Access denied", {
          description:
            error.response?.data?.error?.message ||
            "You don't have permission to perform this action.",
        });
      } else if (status && status >= 500) {
        toast.error("Server error", {
          description:
            "Something went wrong on our end. Please try again.",
        });
      } else if (!error.response) {
        toast.error("Connection lost", {
          description:
            "Unable to reach the server. Check your connection.",
        });
      }
    }
    return Promise.reject(error);
  }
);

export function getApiError(
  error: unknown
): string {
  if (axios.isAxiosError(error)) {
    return (
      error.response?.data?.error?.message ||
      error.message ||
      "An unexpected error occurred"
    );
  }
  if (error instanceof Error) return error.message;
  return "An unexpected error occurred";
}
