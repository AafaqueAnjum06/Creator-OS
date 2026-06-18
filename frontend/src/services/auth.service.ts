import { api } from "@/lib/api";
import type { SuccessResponse, User } from "@/types/api";

export async function getMe(): Promise<User> {
  const { data } = await api.get<SuccessResponse<User>>(
    "/auth/me"
  );
  return data.data;
}
