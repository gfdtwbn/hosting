import { NextRequest, NextResponse } from "next/server";

const PRIMARY_HOSTS = new Set(["localhost", "127.0.0.1", "0.0.0.0", "[::1]"]);

export function middleware(req: NextRequest) {
  const { pathname, search } = req.nextUrl;

  if (
    pathname.startsWith("/_next") ||
    pathname.startsWith("/api/") ||
    pathname.startsWith("/site/") ||
    pathname.startsWith("/preview/") ||
    pathname.startsWith("/gallery/")
  ) {
    return NextResponse.next();
  }

  const hostHeader = (req.headers.get("host") || "").toLowerCase();
  const hostNoPort = hostHeader.split(":", 1)[0].trim();
  const isIp = /^\d{1,3}(?:\.\d{1,3}){3}$/.test(hostNoPort);
  const primaryEnv = (process.env.RAILWAY_PUBLIC_DOMAIN || process.env.AUTOHOST_PRIMARY_HOST || "").toLowerCase().trim();
  const isPlatformHost =
    PRIMARY_HOSTS.has(hostNoPort) ||
    (primaryEnv && hostNoPort === primaryEnv) ||
    hostNoPort.endsWith(".up.railway.app") ||
    hostNoPort.endsWith(".railway.app") ||
    hostNoPort.endsWith(".trycloudflare.com");

  if (!hostNoPort || isIp || isPlatformHost) {
    return NextResponse.next();
  }

  // Subdomain routing on *.localhost (e.g. mybrand.localhost:3000 -> /site/mybrand/...)
  if (hostNoPort.endsWith(".localhost")) {
    const sub = hostNoPort.slice(0, -".localhost".length).trim();
    if (sub && !sub.includes(".") && !["www", "api", "admin"].includes(sub)) {
      const target = new URL(`/site/${sub}${pathname}${search}`, req.url);
      return NextResponse.rewrite(target);
    }
  }

  // Custom domains (e.g. hosting.myurl:3000) -> proxy directly to backend port 8000 with original Host
  const firstLabel = hostNoPort.split(".", 1)[0];
  if (firstLabel && !["www", "api", "admin"].includes(firstLabel)) {
    const apiBase = process.env.AUTOHOST_INTERNAL_API_URL || "http://127.0.0.1:8000";
    const target = new URL(`${pathname}${search}`, apiBase);
    return NextResponse.rewrite(target);
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"],
};
