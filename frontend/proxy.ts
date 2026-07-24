import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

const PUBLIC_PATHS = ['/auth/callback', '/onboarding', '/api/auth/login'];

export default function proxy(request: NextRequest) {
  const { pathname, searchParams } = request.nextUrl;

  const isPublic = PUBLIC_PATHS.some((path) => pathname.startsWith(path)) || pathname === '/';

  if (isPublic) {
    return NextResponse.next();
  }

  const isRSCRequest = searchParams.has('_rsc');
  if (isRSCRequest) {
    const accessToken = request.cookies.get('access_token')?.value;
    if (!accessToken) {
      return NextResponse.next({
        headers: { 'X-Auth-Redirect': 'true' },
      });
    }
    const response = NextResponse.next();
    response.headers.set('X-Auth-Checked', 'true');
    return response;
  }

  const accessToken = request.cookies.get('access_token')?.value;

  if (!accessToken) {
    const loginUrl = new URL('/api/auth/login', request.nextUrl.origin);
    loginUrl.searchParams.set('redirect', request.nextUrl.origin + pathname);
    return NextResponse.redirect(loginUrl);
  }

  const response = NextResponse.next();
  response.headers.set('X-Auth-Checked', 'true');
  return response;
}

export const config = {
  matcher: [
    '/((?!_next/static|_next/image|_next/data|favicon.ico|icon\\.svg|manifest|robots\\.txt|sitemap\\.xml|fonts/).*)',
  ],
};
