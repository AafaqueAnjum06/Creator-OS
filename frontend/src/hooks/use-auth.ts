"use client";

import { useQuery } from "@tanstack/react-query";
import { getMe } from "@/services/auth.service";
import type { User } from "@/types/api";

export function useAuth() {
  const {
    data: user,
    isLoading,
    isError,
    refetch,
  } = useQuery<User>({
    queryKey: ["auth", "me"],
    queryFn: getMe,
    retry: false,
    staleTime: 5 * 60 * 1000,
  });

  return {
    user: user ?? null,
    isLoading,
    isAuthenticated: !isLoading && !isError && !!user,
    isError,
    refetch,
  };
}
