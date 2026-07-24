import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

export async function GET(request: NextRequest) {
  const redirect = request.nextUrl.searchParams.get('redirect') || '/dashboard';
  const loginUrl = new URL(`${API_URL}/auth/login`);
  loginUrl.searchParams.set('redirect', redirect);
  return NextResponse.redirect(loginUrl);
}
