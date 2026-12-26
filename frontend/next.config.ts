import type { NextConfig } from "next";

const backend = (process.env.BACKEND_URL || "http://localhost:8000").replace(/\/$/, "");

const config: NextConfig = {
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${backend}/api/v1/:path*` }];
  },
};

export default config;
