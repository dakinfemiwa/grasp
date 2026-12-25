import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Browser tests run their own dev server in a separate folder so they never fight a dev server you have open.
  distDir: process.env.NEXT_DIST_DIR || ".next",
  // A stray package-lock.json in the user home dir confuses root detection.
  turbopack: { root: __dirname },
  async rewrites() {
    return [
      {
        source: "/api-proxy/:path*",
        destination: `${process.env.API_PROXY_TARGET ?? "http://127.0.0.1:8000"}/:path*`,
      },
    ];
  },
};

export default nextConfig;
