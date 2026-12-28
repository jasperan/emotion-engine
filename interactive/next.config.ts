import type { NextConfig } from "next";

const basePath = process.env.NODE_ENV === "production" ? "/emotion-engine" : "";

const nextConfig: NextConfig = {
  output: "export",
  basePath,
  // Next prefixes its own links; plain <iframe> and <a> tags read this instead.
  env: { NEXT_PUBLIC_BASE_PATH: basePath },
  images: { unoptimized: true },
};

export default nextConfig;
