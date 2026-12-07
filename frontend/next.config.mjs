/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone",
  skipTrailingSlashRedirect: true,
  async rewrites() {
    const apiBase = process.env.AUTOHOST_INTERNAL_API_URL || "http://127.0.0.1:8000";
    return [
      { source: "/api/:path*", destination: `${apiBase}/api/:path*` },
      { source: "/preview/:path*", destination: `${apiBase}/preview/:path*` },
      { source: "/site/:path*", destination: `${apiBase}/site/:path*` },
    ];
  },
};

export default nextConfig;
